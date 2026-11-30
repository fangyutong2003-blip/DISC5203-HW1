"""Agent-authored, read-only numerical review of HW4 result dictionaries.

Public API: check_results(results) -> {"checks": [...], "summary": {...}}.
No solver, producer module, file mutation, or producer validation is used.
Missing evidence is pending, malformed evidence fails, and neither is a pass.
All floor arrays run bottom to top; condensed DOFs are [ux, uy, rz] per
floor. Modal vectors are columns and participation is a fraction, not percent.
Units: kN, m, tonne, second, radian. Tolerances below are reviewer choices,
fixed independently of producer output (including producer tolerances).

Recognized quantity keys are documented in _quantity_checks. Signed modal
evidence may be spectrum.per_mode (or spectrum.modal_responses), a list of
records with raw.master_displacements, loads_floor and quantities. A record's
mode/mode_index, if supplied, is ONE-based; otherwise list order is used.
Modal records can include spectral_acceleration_m_s2 (or Sa_m_s2).
Missing signed modal evidence prevents a complete spectrum audit. Combined
envelopes are never treated as signed equilibrium states.

CLI: python -B independent_checks.py --self-test
     python -B independent_checks.py path/to/results.json [more paths ...]
Prints JSON; --report PATH explicitly writes a separate reviewer report only.
Exits nonzero for failures OR pending checks. check_results never writes files.
"""

import argparse
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path

import numpy as np


SYMMETRY_TOL = 1e-6
REL_TOL = 1e-6
ABS_TOL = 1e-9
ALGEBRA_TOL = 1e-10


def _array(value, shape=None):
    a = np.asarray(value, dtype=float)
    if not np.isfinite(a).all():
        raise ValueError("Nonfinite numerical evidence")
    if shape is not None and a.shape != shape:
        raise ValueError(f"Expected shape {shape}, received {a.shape}")
    return a


def _floors(value, n):
    a = _array(value)
    if a.ndim == 0:
        a = np.full(n, float(a))
    return _array(a, (n,))


def _first(record, *keys):
    for key in keys:
        if key in record:
            return record[key]
    raise KeyError(" / ".join(keys))


def _json(value):
    if isinstance(value, np.ndarray):
        return value.tolist()
    if isinstance(value, np.generic):
        return value.item()
    if isinstance(value, dict):
        return {str(k): _json(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_json(v) for v in value]
    return value


class _Review:
    def __init__(self):
        self.checks = []

    def add(self, name, status, **details):
        self.checks.append(dict(name=name, status=status, **_json(details)))

    def test(self, name, condition, **details):
        self.add(name, "pass" if bool(condition) else "fail", **details)

    def close(self, name, actual, expected, rtol=REL_TOL, atol=ABS_TOL):
        actual, expected = _array(actual), _array(expected)
        if actual.shape != expected.shape:
            self.add(name, "fail", actual_shape=actual.shape,
                     expected_shape=expected.shape)
            return
        error = float(np.max(np.abs(actual - expected), initial=0))
        self.test(name, np.allclose(actual, expected, rtol=rtol, atol=atol),
                  max_absolute_error=error, actual=actual, expected=expected,
                  relative_tolerance=rtol, absolute_tolerance=atol)

    def run(self, name, function):
        try:
            return function()
        except KeyError as exc:
            self.add(name, "pending", reason=f"Missing evidence: {exc}")
        except (ValueError, TypeError, IndexError, np.linalg.LinAlgError,
                ZeroDivisionError, OverflowError) as exc:
            self.add(name, "fail", reason=f"Invalid evidence: {exc}")
        return None


def cqc_correlation(omega, damping=0.05):
    """Equal modal damping CQC correlation, calculated independently."""
    w = _array(omega)
    if w.ndim != 1 or not len(w) or np.any(w <= 0):
        raise ValueError("Angular frequencies must be a positive vector")
    damping = float(damping)
    if not math.isfinite(damping) or not 0 < damping < 1:
        raise ValueError("CQC damping must be in (0, 1)")
    r = w[:, None] / w[None, :]
    return (8 * damping**2 * (1 + r) * r**1.5 /
            ((1 - r**2)**2 + 4 * damping**2 * r * (1 + r)**2))


def combine_scalar(signed_modal_values, correlation):
    """Combine one signed scalar's modal values, never an envelope vector."""
    v = _array(signed_modal_values)
    if v.ndim != 1 or not len(v):
        raise ValueError("A nonempty scalar-response vector is required")
    rho = _array(correlation, (len(v), len(v)))
    if not np.allclose(rho, rho.T, rtol=0, atol=ALGEBRA_TOL):
        raise ValueError("Correlation is not symmetric")
    if np.linalg.eigvalsh(rho).min() < -ALGEBRA_TOL:
        raise ValueError("Correlation is not positive semidefinite")
    # Independently coalesce identical correlation rows before forming a scalar
    # quadratic: repeated-mode cancellation is exact, not numerical noise.
    groups=[]
    for i in range(len(v)):
        found=next((g for g in groups if np.max(np.abs(rho[i]-rho[g[0]]))<1e-13),None)
        if found is None:groups.append([i])
        else:found.append(i)
    summed=np.array([math.fsum(float(v[i])for i in group)for group in groups])
    reduced=rho[np.ix_([g[0]for g in groups],[g[0]for g in groups])]
    square = float(summed @ reduced @ summed)
    # Only roundoff-scale negative quadratic forms may be clipped.
    if square < -ALGEBRA_TOL * max(float(v @ v), 1.0):
        raise ValueError("Negative CQC quadratic form")
    return math.sqrt(max(square, 0.0))


def coupled_rayleigh(stiffness, mass_diagonal, displacement, loads):
    """Full coupled lateral energy quotient; inputs include torsion and uy."""
    m = _array(mass_diagonal)
    q, p = _array(displacement, m.shape), _array(loads, m.shape)
    k = _array(stiffness, (m.size, m.size))
    inertia = float(np.dot(m * q, q))
    strain = float(q @ k @ q)
    work = float(p @ q)
    if np.any(m <= 0) or min(inertia, strain, work) <= 0:
        raise ValueError("Rayleigh mass, strain energy and load work must be positive")
    return dict(mass_quadratic=inertia, stiffness_quadratic=strain,
                load_work=work, period_s=2 * math.pi * math.sqrt(inertia / strain),
                work_period_s=2 * math.pi * math.sqrt(inertia / work))


def design_spectral_acceleration(period, parameters):
    """Independent evaluation of the declared EC8-shaped DESIGN spectrum.

    This implements the selected assumed reduced-demand convention, including
    its 2/3 short-period intercept and beta*ag floor. It does not certify site
    hazard, turn q=3 into elastic demand, or implement an elastic q=1 spectrum.
    """
    t = float(period)
    ag = float(parameters["ag_g"]) * float(parameters["g_m_s2"])
    soil, q = float(parameters["soil_S"]), float(parameters["q"])
    tb, tc, td = (float(parameters[key]) for key in ("TB_s", "TC_s", "TD_s"))
    beta = float(parameters["beta"])
    if not np.isfinite([t, ag, soil, q, tb, tc, td, beta]).all():
        raise ValueError("Nonfinite spectrum parameter")
    if t < 0 or min(ag, soil, q, tb, beta) <= 0 or not tb <= tc <= td:
        raise ValueError("Invalid design spectrum parameters")
    if not math.isclose(float(parameters["damping_ratio"]), .05, abs_tol=1e-12):
        raise ValueError("Declared design-spectrum convention reviewed only for 5% damping")
    plateau = ag * soil * 2.5 / q
    if t < tb:
        return ag * soil * (2 / 3 + (2.5 / q - 2 / 3) * t / tb)
    if t <= tc:
        return plateau
    decay = tc / t if t <= td else tc * td / t**2
    return max(plateau * decay, beta * ag)


def _geometry(config):
    n = int(config["storeys"])
    if n < 1 or n != config["storeys"]:
        raise ValueError("storeys must be a positive integer")
    h = _floors(config["height_m"], n)
    if np.any(h <= 0):
        raise ValueError("Storey heights must be positive")
    cm = _array(config["CM_m"])
    if cm.shape == (2,):
        cm = np.tile(cm, (n, 1))
    cm = _array(cm, (n, 2))
    bounds = _array(config["bounds_m"], (4,))
    if bounds[2] <= bounds[0] or bounds[3] <= bounds[1]:
        raise ValueError("bounds_m must be [xmin,ymin,xmax,ymax]")
    return n, h, np.cumsum(h), cm, bounds


def _signed_quantities(q, p, config):
    n, h, z, cm, bounds = _geometry(config)
    q, p = _array(q, (n, 3)), _array(p, (n, 3))
    corners = _array(config.get("outline_corners_m", [
        [bounds[0], bounds[1]], [bounds[2], bounds[1]],
        [bounds[2], bounds[3]], [bounds[0], bounds[3]]]))
    if corners.ndim != 2 or corners.shape[1] != 2 or len(corners) < 2:
        raise ValueError("Corner coordinates must be a nonempty XY array")
    # Absolute point displacement is formed BEFORE differencing floors. This
    # also handles different floor CMs without an incorrect delta-theta shortcut.
    corner_x = q[:, 0, None] - q[:, 2, None] * (corners[None, :, 1] - cm[:, None, 1])
    corner_y = q[:, 1, None] + q[:, 2, None] * (corners[None, :, 0] - cm[:, None, 0])
    inter_x = np.diff(corner_x, axis=0, prepend=np.zeros((1, len(corners))))
    inter_y = np.diff(corner_y, axis=0, prepend=np.zeros((1, len(corners))))
    drift_x, drift_y = inter_x / h[:, None], inter_y / h[:, None]
    shear = np.cumsum(p[::-1, 0])[::-1]
    cut_z = np.r_[0., z[:-1]]
    moment = np.array([np.dot(p[i:, 0], z[i:] - cut_z[i]) for i in range(n)])
    lower = np.isclose(corners[:, 1], corners[:, 1].min(), rtol=0, atol=ABS_TOL)
    upper = np.isclose(corners[:, 1], corners[:, 1].max(), rtol=0, atol=ABS_TOL)
    edge = np.column_stack([np.abs(drift_x[:, lower]).max(axis=1),
                            np.abs(drift_x[:, upper]).max(axis=1)])
    average = edge.mean(axis=1)
    eta = np.divide(edge.max(axis=1), average, out=np.zeros(n), where=average > ABS_TOL)
    return dict(master_displacements=q, corner_coordinates_m=corners,
                corner_displacements_x_m=corner_x, corner_displacements_y_m=corner_y,
                corner_interstorey_x_m=inter_x, corner_interstorey_y_m=inter_y,
                base_shear_kN=float(p[:, 0].sum()),
                base_overturning_kNm=float(np.dot(p[:, 0], z)),
                storey_shear_kN=shear, storey_overturning_kNm=moment,
                corner_drift_x_ratio=drift_x, corner_drift_y_ratio=drift_y,
                max_corner_drift_ratio=float(np.max(np.abs(drift_x))),
                roof_displacement_CM_m=float(q[-1, 0]),
                torsion_ratio_by_storey=eta, edge_drift_ratios=edge,
                max_torsion_ratio=float(eta.max()))


# Explicit aliases only: no unit conversion or inference from numerical values.
_QUANTITY_KEYS = {
    "base_shear_kN": ("base_shear_kN", "V_kN", "base_shear_x_kN"),
    "base_overturning_kNm": ("base_overturning_kNm", "base_moment_kNm", "M_kNm", "base_overturning_y_kN_m", "base_overturning_kN_m"),
    "storey_shear_kN": ("storey_shear_kN", "storey_shears_kN", "storey_shear_x_kN"),
    "storey_overturning_kNm": ("storey_overturning_kNm", "storey_overturning_y_kN_m"),
    "corner_drift_x_ratio": ("corner_drift_x_ratio", "corner_drift_ratio_x"),
    "corner_drift_y_ratio": ("corner_drift_y_ratio", "corner_drift_ratio_y"),
    "max_corner_drift_ratio": ("max_corner_drift_ratio", "max_drift_ratio"),
    "roof_displacement_CM_m": ("roof_displacement_CM_m", "roof_CM_x_m", "roof_cm_x_m"),
    "torsion_ratio_by_storey": ("torsion_ratio_by_storey",),
    "max_torsion_ratio": ("max_torsion_ratio",),
    "edge_drift_ratios": ("edge_drift_ratios",),
    **{key: (key,) for key in ("master_displacements", "corner_coordinates_m",
        "corner_displacements_x_m", "corner_displacements_y_m",
        "corner_interstorey_x_m", "corner_interstorey_y_m")},
}


def _quantity_checks(review, prefix, reported, expected, envelope=False, summary=False,
                     signed_mode=False):
    """Recognize only explicitly unit-labelled scalars/arrays; never percentages.

    Corner order is the explicitly supplied outline, or the four bounds corners.
    Summary force/displacement peaks are absolute; raw static quantities signed.
    """
    found = set()
    for key, aliases in _QUANTITY_KEYS.items():
        if key not in expected:
            continue
        for alias in aliases:
            if alias in reported:
                target = expected[key]
                if summary and key in ("base_shear_kN", "base_overturning_kNm", "roof_displacement_CM_m"):
                    target = np.abs(target)
                review.close(f"{prefix}.{alias}", reported[alias], target)
                found.add(key)
    if "roof_CM_x_mm" in reported:
        review.close(prefix + ".roof_CM_x_mm", reported["roof_CM_x_mm"],
                     abs(float(expected["roof_displacement_CM_m"])) * 1000)
        found.add("roof_displacement_CM_m")
    required = {"base_shear_kN", "base_overturning_kNm", "storey_shear_kN",
                "max_corner_drift_ratio", "roof_displacement_CM_m",
                "torsion_ratio_by_storey", "corner_drift_x_ratio"}
    # Production quantities keep scalar peak diagnostics in a nested summary.
    if not summary and "summary" in reported:
        _quantity_checks(review, prefix + ".summary", reported["summary"], expected,
                         envelope=envelope, summary=True)
        required -= {"max_corner_drift_ratio", "torsion_ratio_by_storey"}
    if summary:
        required = {"base_shear_kN", "base_overturning_kNm", "roof_displacement_CM_m",
                    "max_corner_drift_ratio", "torsion_ratio_by_storey"}
    if signed_mode:
        # Maxima and ratios are nonlinear diagnostics formed AFTER combination;
        # they are not required scalar ingredients of an individual modal case.
        required -= {"max_corner_drift_ratio", "torsion_ratio_by_storey"}
    missing = sorted(required - found)
    if missing:
        review.add(prefix + ".quantity_coverage", "pending", missing=missing,
                   reason="Missing recognized quantity keys; no numerical alias guessing")


def _matrix_checks(r, results):
    config, data = results["config"], results["condensed"]
    n = int(config["storeys"])
    size = 3 * n
    k = _array(data["stiffness"], (size, size))
    f = _array(data["flexibility"], (size, size))
    m = _array(data["mass_diagonal"], (size,))
    if np.any(m <= 0):
        raise ValueError("Every condensed mass entry must be positive")
    for name, a in (("stiffness", k), ("flexibility", f)):
        if np.any(a.diagonal() <= 0):
            raise ValueError(f"{name} has nonpositive diagonal")
        scaled = a / np.sqrt(np.outer(a.diagonal(), a.diagonal()))
        error = float(np.max(np.abs(scaled - scaled.T)))
        r.test(f"condensed.{name}.reciprocity", error <= SYMMETRY_TOL,
               actual=error, tolerance=SYMMETRY_TOL,
               definition="max |Aij-Aji| / sqrt(Aii Ajj), dimensionless")
        least = float(np.linalg.eigvalsh((scaled + scaled.T) / 2).min())
        r.test(f"condensed.{name}.positive_definite", least > 0,
               minimum_scaled_eigenvalue=least,
               scaled_condition_number=float(np.linalg.cond(scaled)))
    scale = np.sqrt(f.diagonal())
    product = (k * np.outer(scale, scale)) @ (f / np.outer(scale, scale))
    r.close("condensed.inverse_scaled", product, np.eye(size), rtol=0, atol=REL_TOL)
    masses = _floors(config["mass_per_floor_t"], n)
    polar = _floors(config["polar_mass_t_m2"], n)
    r.close("mass.diagonal_vs_config", m, np.column_stack([masses, masses, polar]).ravel())
    r.close("mass.x_total", m[::3].sum(), masses.sum())
    r.close("mass.y_total", m[1::3].sum(), masses.sum())
    if "mass_area_m2" in config and "mass_intensity_kN_m2" in config:
        g = float(config.get("spectrum", {}).get("g_m_s2", 9.81))
        expected = (_floors(config["mass_area_m2"], n) *
                    _floors(config["mass_intensity_kN_m2"], n) / g)
        r.close("mass.floor_area_accounting", masses, expected)
    else:
        r.add("mass.floor_area_accounting", "pending", reason="Missing area/intensity")
    return k, f, m


def _modal_checks(r, results, matrices):
    k, _, m = matrices
    modal = results["modal"]
    lam = _array(modal["eigenvalues"])
    if lam.ndim != 1 or not len(lam) or np.any(lam <= 0) or len(lam) > len(m):
        raise ValueError("Invalid positive modal eigenvalue vector")
    phi = _array(_first(modal, "vectors", "modes"), (len(m), len(lam)))
    r.test("modal.eigenvalue_order", np.all(np.diff(lam) >= 0), actual=lam)
    r.close("modal.periods", modal["periods_s"], 2 * np.pi / np.sqrt(lam))
    # Whitened residual avoids summing unlike translational/rotational units.
    root = np.sqrt(m)
    a = k / np.outer(root, root)
    v = root[:, None] * phi
    av, lv = a @ v, v * lam
    residual = np.linalg.norm(av - lv, axis=0) / np.maximum(
        np.linalg.norm(av, axis=0) + np.linalg.norm(lv, axis=0), np.finfo(float).tiny)
    r.test("modal.eigen_residual", np.all(residual <= REL_TOL),
           actual=residual, tolerance=REL_TOL)
    r.close("modal.mass_orthonormality", v.T @ v, np.eye(len(lam)),
            rtol=0, atol=REL_TOL)
    influence = np.zeros(len(m)); influence[::3] = 1
    modal_mass = np.sum(m[:, None] * phi**2, axis=0)
    if np.any(modal_mass <= 0):
        raise ValueError("Zero modal mass")
    projection = phi.T @ (m * influence)
    gamma = projection / modal_mass
    participation = projection**2 / modal_mass / m[::3].sum()
    r.close("modal.mass_participation_x", modal["mass_participation_x"], participation)
    r.close("modal.cumulative_mass_x", modal["cumulative_mass_x"], np.cumsum(participation))
    captured = float(participation.sum())
    r.test("modal.x_90_percent", captured >= .9 - REL_TOL,
           actual=captured, minimum=.9)
    if len(lam) == len(m):
        r.close("modal.complete_x_mass_closure", captured, 1.)
    else:
        r.add("modal.complete_x_mass_closure", "pending", captured_fraction=captured,
              reason="Truncated modal basis: complete-basis closure cannot be certified")
    if "participation_factors_x" in modal:
        r.close("modal.participation_factors_x", modal["participation_factors_x"], gamma)
    if "participation_factor_x" in modal:
        r.close("modal.participation_factor_x", modal["participation_factor_x"], gamma)
    return lam, phi, gamma


def _reaction_checks(r, prefix, raw, loads, config):
    n, _, z, cm, _ = _geometry(config)
    reaction = np.zeros(6)
    records = raw["base_reactions"]
    if not records:
        raise ValueError("Empty base reaction list")
    for record in records:
        xyz = _array(_first(record, "xyz", "coord", "coordinates"), (3,))
        six = _array(_first(record, "reaction", "reaction6", "global_reactions6"), (6,))
        reaction[:3] += six[:3]
        reaction[3:] += six[3:] + np.cross(xyz, six[:3])
    applied = np.zeros(6)
    for i in range(n):
        force = np.array([loads[i, 0], loads[i, 1], 0.])
        applied[:3] += force
        applied[3:] += np.cross([*cm[i], z[i]], force) + [0., 0., loads[i, 2]]
    # Absolute floors have force/moment units, and near-zero resultant components
    # are scaled by total applied force or moment, rather than by roundoff zero.
    force_scale = max(float(np.abs(loads[:, :2]).sum()), 1.)
    moment_scale = max(force_scale * float(z[-1]), float(np.abs(loads[:, 2]).sum()), 1.)
    r.close(prefix + ".base_force_equilibrium", reaction[:3], -applied[:3],
            atol=REL_TOL * force_scale)
    r.close(prefix + ".base_moment_equilibrium_origin", reaction[3:], -applied[3:],
            atol=REL_TOL * moment_scale)


def _member_checks(r, prefix, raw, loads, config, reported):
    """Check vertical-element identity, signed cut equilibrium and force mapping."""
    n, _, z, _, _ = _geometry(config)
    entries = raw["member_forces"]
    expected_ids = {(floor, group, str(row["id"]))
                    for floor in range(1, n + 1)
                    for group, key in (("wall", "walls"), ("column", "columns"))
                    for row in config[key]}
    keys, cuts, groups, member_bottom = [], np.zeros((n, 6)), {'wall':np.zeros(n),'column':np.zeros(n)}, {}
    end_errors = []
    for entry in entries:
        floor = int(entry["storey"])
        if floor != entry["storey"] or not 1 <= floor <= n:
            raise ValueError("Invalid member storey")
        group, label = entry["group"], str(entry["id"])
        key = (floor, group, label)
        keys.append(key)
        force = _array(entry["global_end_forces12"], (12,))
        xyz = _array(entry["globalcoords"], (2, 3))
        bottom, top = force[:6], force[6:]
        length = xyz[1] - xyz[0]
        end_errors.append(np.r_[bottom[:3] + top[:3],
                                bottom[3:] + top[3:] + np.cross(length, top[:3])])
        # The resisting demand is minus the bottom node's element end force.
        cut = np.r_[0., 0., z[floor - 2] if floor > 1 else 0.]
        cuts[floor - 1, :3] -= bottom[:3]
        cuts[floor - 1, 3:] -= bottom[3:] + np.cross(xyz[0] - cut, bottom[:3])
        groups.setdefault(group, np.zeros(n))[floor - 1] -= bottom[0]
        member_bottom[key] = bottom
    r.test(prefix + ".member_identity_coverage", set(keys) == expected_ids and len(keys) == len(set(keys)),
           missing=sorted(expected_ids - set(keys)), unexpected=sorted(set(keys) - expected_ids),
           duplicate_count=len(keys) - len(set(keys)))
    force_scale = max(1., float(np.abs(loads).max()))
    r.close(prefix + ".member_end_equilibrium", end_errors, np.zeros((len(entries), 6)),
            atol=REL_TOL * force_scale * max(1., float(z[-1])))
    expected_cut = np.zeros((n, 6))
    cm = _geometry(config)[3]
    for floor in range(n):
        cut_z = z[floor - 1] if floor else 0.
        for j in range(floor, n):
            force = [loads[j, 0], loads[j, 1], 0.]
            expected_cut[floor, :3] += force
            expected_cut[floor, 3:] += np.cross([*cm[j], z[j] - cut_z], force) + [0., 0., loads[j, 2]]
    r.close(prefix + ".signed_storey_cut_forces", cuts[:, :3], expected_cut[:, :3],
            atol=REL_TOL * force_scale * n)
    r.close(prefix + ".signed_storey_cut_moments", cuts[:, 3:], expected_cut[:, 3:],
            atol=REL_TOL * force_scale * n * max(1., float(z[-1])))
    if "group_storey_shear_x_kN" in reported:
        for group, values in groups.items():
            r.close(prefix + ".group_shear." + group,
                    reported["group_storey_shear_x_kN"][group], values)
    else:
        r.add(prefix + ".group_shear", "pending", reason="Missing reported group shear")
    if "member_bottom_forces" in reported:
        reported_rows = reported["member_bottom_forces"]
        reported_keys = [(int(row["storey"]), row["group"], str(row["id"])) for row in reported_rows]
        r.test(prefix + ".reported_member_identity", set(reported_keys) == set(keys)
               and len(reported_keys) == len(keys), actual_count=len(reported_keys), expected_count=len(keys))
        errors = [_array(row["bottom_global_Fx_Fy_Fz_Mx_My_Mz"], (6,)) - member_bottom[key]
                  for key, row in zip(reported_keys, reported_rows)]
        r.close(prefix + ".reported_member_forces", errors, np.zeros((len(errors), 6)))
    else:
        r.add(prefix + ".reported_member_forces", "pending", reason="Missing reported member force mapping")
    return groups, member_bottom


def _static_checks(r, results, matrices):
    k, _, m = matrices
    config = results["config"]
    n, _, z, _, _ = _geometry(config)
    masses = _floors(config["mass_per_floor_t"], n)
    static = results["static"]
    cases = {}
    for name in ("zero", "plus", "minus"):
        def one(name=name):
            case = static[name]
            p = _array(case["loads_floor"], (n, 3))
            raw = case["raw"]
            q = _array(raw["master_displacements"], (n, 3))
            prefix = "static." + name
            r.close(prefix + ".Kq_equals_signed_loads", k @ q.ravel(), p.ravel(),
                    atol=REL_TOL * max(1., float(np.max(np.abs(p)))))
            r.close(prefix + ".x_only", p[:, 1], np.zeros(n))
            total = float(p[:, 0].sum())
            if total <= 0:
                raise ValueError("Static case must apply a positive x resultant")
            r.close(prefix + ".height_weighted_distribution", p[:, 0] / total,
                    masses * z / np.dot(masses, z))
            def check_static_amplitude():
                modal = results["modal"]
                lam = _array(modal["eigenvalues"])
                phi = _array(_first(modal, "vectors", "modes"))
                influence = np.zeros(len(m)); influence[::3] = 1
                participation = (phi.T @ (m * influence))**2 / np.sum(
                    m[:, None] * phi**2, axis=0) / m[::3].sum()
                dominant = int(np.argmax(participation))
                period = 2 * math.pi / math.sqrt(lam[dominant])
                base = (design_spectral_acceleration(period, config["spectrum"]) *
                        masses.sum() * float(config["spectrum"]["lambda"]))
                r.close(prefix + ".independent_spectrum_base_shear", total, base)
            r.run(prefix + ".static_amplitude", check_static_amplitude)
            ratio = float(np.dot(p[:, 0], z) / (total * z[-1]))
            expected = float(np.dot(masses, z**2) / (np.dot(masses, z) * z[-1]))
            r.close(prefix + ".M_over_VH", ratio, expected)
            if n == 5 and np.allclose(np.diff(np.r_[0., z]), z[0]) and np.allclose(masses, masses[0]):
                r.close(prefix + ".five_floor_11_over_15", ratio, 11 / 15)
            offset = 0. if name == "zero" else (.05 if name == "plus" else -.05)
            by = float(config["By_m"])
            r.close(prefix + ".accidental_torque_sign", p[:, 2], -offset * by * p[:, 0])
            quantities = _signed_quantities(q, p, config)
            r.run(prefix + ".reported_quantities", lambda: _quantity_checks(
                r, prefix + ".quantities", case["quantities"], quantities))
            r.run(prefix + ".reactions", lambda: _reaction_checks(r, prefix, raw, p, config))
            r.run(prefix + ".members", lambda: _member_checks(r, prefix, raw, p, config, case["quantities"]))
            rayleigh = coupled_rayleigh(k, m, q.ravel(), p.ravel())
            r.close(prefix + ".rayleigh_work_equals_stiffness",
                    rayleigh["load_work"], rayleigh["stiffness_quadratic"])
            r.add(prefix + ".coupled_rayleigh", "pass", **rayleigh,
                  note="Independent quotient; not required to match a y-dominant T1 within 10%")
            if "modal" in results:
                periods = _array(results["modal"]["periods_s"])
                fractions = _array(results["modal"]["mass_participation_x"])
                dominant = int(np.argmax(fractions))
                r.add(prefix + ".rayleigh_period_comparison", "pass",
                      diagnostic_only=True, first_period_s=float(periods[0]),
                      dominant_x_mode=dominant + 1, dominant_x_period_s=float(periods[dominant]),
                      relative_to_first=rayleigh["period_s"] / float(periods[0]) - 1,
                      relative_to_dominant_x=rayleigh["period_s"] / float(periods[dominant]) - 1,
                      note="First-mode closeness is not an unconditional acceptance criterion")
            cases[name] = (p, q)
        r.run("static." + name, one)
    if all(name in cases for name in ("zero", "plus", "minus")):
        for index, label in ((0, "loads"), (1, "displacements")):
            r.close("static.accidental_superposition." + label,
                    (cases["plus"][index] + cases["minus"][index]) / 2,
                    cases["zero"][index])


def _spectrum_checks(r, results, matrices, modal_data):
    k, _, mass = matrices
    lam, phi, gamma = modal_data
    spectrum, config = results["spectrum"], results["config"]
    records = results.get("modal_cases")
    if records is None:
        records = _first(spectrum, "per_mode", "modal_responses")
    if not isinstance(records, list) or not records:
        raise ValueError("Signed per-mode evidence must be a nonempty list")
    n = int(config["storeys"])
    indices, derived, groups_by_mode, members_by_mode = [], [], [], []
    for position, record in enumerate(records):
        mode = record.get("mode", record.get("mode_index", position + 1))
        if int(mode) != mode or not 1 <= mode <= len(lam):
            raise ValueError("Modal response has invalid one-based mode index")
        j = int(mode) - 1
        indices.append(j)
        raw = record.get("raw", record)
        p = _array(_first(record, "loads_floor") if "loads_floor" in record
                   else raw["loads_floor"], (n, 3))
        q = _array(raw["master_displacements"], (n, 3))
        prefix = f"spectrum.mode_{j + 1}"
        r.close(prefix + ".signed_equation_Kq_p", k @ q.ravel(), p.ravel(),
                atol=REL_TOL * max(1., float(np.max(np.abs(p)))))
        r.close(prefix + ".signed_inertial_loads", p.ravel(), mass * q.ravel() * lam[j],
                atol=REL_TOL * max(1., float(np.max(np.abs(p)))))
        if abs(gamma[j]) <= 1e-12:
            r.close(prefix + ".zero_participation_response", q, np.zeros((n, 3)))
        sa = design_spectral_acceleration(2 * math.pi / math.sqrt(lam[j]), config["spectrum"])
        supplied_sa = record.get("spectral_acceleration_m_s2", record.get("Sa_m_s2"))
        if supplied_sa is not None:
            r.close(prefix + ".reported_spectral_acceleration", supplied_sa, sa)
        r.close(prefix + ".spectral_amplitude", q.ravel(), phi[:, j] * gamma[j] * sa / lam[j])
        value = _signed_quantities(q, p, config)
        derived.append(value)
        if "quantities" in record:
            r.run(prefix + ".reported_quantities", lambda: _quantity_checks(
                r, prefix + ".quantities", record["quantities"], value, signed_mode=True))
        r.run(prefix + ".reactions", lambda: _reaction_checks(r, prefix, raw, p, config))
        member_data = r.run(prefix + ".members", lambda: _member_checks(
            r, prefix, raw, p, config, record.get("quantities", {})))
        if member_data is not None:
            groups_by_mode.append(member_data[0]); members_by_mode.append(member_data[1])
    if len(set(indices)) != len(indices):
        raise ValueError("Duplicate modal response indices")
    supplied = set(indices)
    missing = [j + 1 for j in range(len(lam)) if j not in supplied and abs(gamma[j]) > 1e-12]
    r.test("spectrum.all_participating_modes_represented", not missing, missing_modes=missing)
    damping = config["spectrum"]["damping_ratio"]
    rho = cqc_correlation(np.sqrt(lam[indices]), damping)
    if "CQC_correlation_matrix" in spectrum:
        r.close("spectrum.reported_CQC_correlation", spectrum["CQC_correlation_matrix"], rho,
                rtol=0, atol=ALGEBRA_TOL)
    r.close("spectrum.CQC_unit_diagonal", rho.diagonal(), np.ones(len(indices)),
            rtol=0, atol=ALGEBRA_TOL)
    for method, correlation in (("CQC", rho), ("SRSS", np.eye(len(indices)))):
        expected = {}
        for key in ("master_displacements", "corner_displacements_x_m", "corner_displacements_y_m",
                    "corner_interstorey_x_m", "corner_interstorey_y_m",
                    "base_shear_kN", "base_overturning_kNm", "storey_shear_kN",
                    "storey_overturning_kNm", "corner_drift_x_ratio", "corner_drift_y_ratio",
                    "roof_displacement_CM_m"):
            stack = np.asarray([d[key] for d in derived])
            flat = stack.reshape(len(stack), -1)
            combined = np.array([combine_scalar(flat[:, j], correlation)
                                 for j in range(flat.shape[1])]).reshape(stack.shape[1:])
            expected[key] = combined
        expected["corner_coordinates_m"] = derived[0]["corner_coordinates_m"]
        drift = expected["corner_drift_x_ratio"]
        expected["max_corner_drift_ratio"] = float(drift.max())
        y = expected["corner_coordinates_m"][:, 1]
        edges = np.column_stack([drift[:, np.isclose(y, y.min(), rtol=0, atol=ABS_TOL)].max(axis=1),
                                 drift[:, np.isclose(y, y.max(), rtol=0, atol=ABS_TOL)].max(axis=1)])
        average = edges.mean(axis=1)
        expected["torsion_ratio_by_storey"] = np.divide(
            edges.max(axis=1), average, out=np.zeros(n), where=average > ABS_TOL)
        expected["edge_drift_ratios"] = edges
        expected["max_torsion_ratio"] = float(expected["torsion_ratio_by_storey"].max())
        reported = spectrum[method].get("quantities", spectrum[method])
        r.run("spectrum." + method + ".reported_quantities", lambda: _quantity_checks(
            r, "spectrum." + method, reported, expected, envelope=True))
        if len(groups_by_mode) == len(records):
            for group in ("wall", "column"):
                group_values = np.array([row[group] for row in groups_by_mode])
                target = [combine_scalar(group_values[:, floor], correlation) for floor in range(n)]
                r.run("spectrum." + method + ".group_shear." + group,
                      lambda group=group, target=target: r.close(
                          "spectrum." + method + ".group_shear." + group,
                          reported["group_storey_shear_x_kN"][group], target))
            def check_members():
                rows = reported["member_bottom_forces"]
                actual_keys = [(int(row["storey"]), row["group"], str(row["id"])) for row in rows]
                expected_keys = set(members_by_mode[0])
                r.test("spectrum." + method + ".member_identity", set(actual_keys) == expected_keys
                       and len(actual_keys) == len(expected_keys))
                errors = []
                for key, row in zip(actual_keys, rows):
                    stack = np.array([members[key] for members in members_by_mode])
                    target = [combine_scalar(stack[:, component], correlation) for component in range(6)]
                    errors.append(_array(row["bottom_global_Fx_Fy_Fz_Mx_My_Mz"], (6,)) - target)
                r.close("spectrum." + method + ".member_force_scalar_combination",
                        errors, np.zeros((len(errors), 6)))
            r.run("spectrum." + method + ".members", check_members)
        # CQC of subgroup envelopes is NOT an equilibrium check. The deliberately
        # incorrect floor-force-first method is reproduced only as a diagnostic.
        loads = np.array([_first(record, "loads_floor") if "loads_floor" in record
                          else record.get("raw", record)["loads_floor"] for record in records])
        shortcut = sum(combine_scalar(loads[:, floor, 0], correlation) for floor in range(n))
        correct = float(expected["base_shear_kN"])
        r.add("spectrum." + method + ".force_first_shortcut", "pass",
              correct_base_shear_kN=correct, shortcut_base_shear_kN=shortcut,
              relative_overestimate=None if correct <= ABS_TOL else shortcut / correct - 1,
              note="Diagnostic only; no required 29% target")


def self_checks():
    """Cheap analytic fixtures; no building model or numerical solver is run."""
    r = _Review()
    rho = cqc_correlation([1., 1.])
    r.close("fixture.CQC_equal_frequencies", rho, np.ones((2, 2)), rtol=0, atol=ALGEBRA_TOL)
    r.close("fixture.CQC_equal_signed_sum", combine_scalar([2., -1.], rho), 1.)
    r.close("fixture.CQC_equal_cancellation", combine_scalar([2., -2.], rho), 0.)
    r.close("fixture.SRSS_hand", combine_scalar([3., -4.], np.eye(2)), 5.)
    frequencies = np.array([1., 1.001, 2., 7.])
    values = np.array([2., -3., .4, 1.])
    rho = cqc_correlation(frequencies)
    r.close("fixture.CQC_diagonal", rho.diagonal(), np.ones(4), rtol=0, atol=ALGEBRA_TOL)
    r.close("fixture.CQC_symmetry", rho, rho.T, rtol=0, atol=ALGEBRA_TOL)
    r.test("fixture.CQC_positive_semidefinite", np.linalg.eigvalsh(rho).min() >= -ALGEBRA_TOL,
           minimum_eigenvalue=float(np.linalg.eigvalsh(rho).min()))
    order = [3, 1, 0, 2]
    r.close("fixture.CQC_permutation", combine_scalar(values, rho),
            combine_scalar(values[order], cqc_correlation(frequencies[order])))
    k = np.array([[4., 0., -1.], [0., 3., .5], [-1., .5, 2.]])
    q, p, m = np.array([1., 2., 3.]), np.array([1., 7.5, 6.]), np.array([2., 3., 4.])
    r.close("fixture.Rayleigh_hand_load", k @ q, p)
    rayleigh = coupled_rayleigh(k, m, q, p)
    r.close("fixture.Rayleigh_mass_hand", rayleigh["mass_quadratic"], 50.)
    r.close("fixture.Rayleigh_energy_hand", rayleigh["stiffness_quadratic"], 34.)
    r.close("fixture.Rayleigh_work_hand", rayleigh["load_work"], 34.)
    r.close("fixture.Rayleigh_period_hand", rayleigh["period_s"], 2 * math.pi * math.sqrt(50 / 34))
    params = dict(ag_g=.07, g_m_s2=9.81, soil_S=1.2, q=3., TB_s=.15,
                  TC_s=.5, TD_s=2., beta=.2, damping_ratio=.05)
    for period, expected in ((0., .54936), (.15, .6867), (.5, .6867),
                             (2., .171675), (4., .13734)):
        r.close(f"fixture.design_spectrum_T_{period}",
                design_spectral_acceleration(period, params), expected)
    r.close("fixture.five_floor_static_resultant", sum(i*i for i in range(1, 6)) /
            (5 * sum(range(1, 6))), 11 / 15)
    return r.checks


def check_results(results):
    """Return serializable checks and summary without mutating ``results``.

    An overall pass requires every requested section to be present and all
    independent checks to pass. Producer ``validations`` are deliberately ignored.
    This certifies numerical consistency only, not source accuracy or signoff.
    """
    r = _Review()
    r.checks.extend(self_checks())
    matrices = r.run("condensed.audit", lambda: _matrix_checks(r, results))
    modal = None
    if matrices is not None:
        modal = r.run("modal.audit", lambda: _modal_checks(r, results, matrices))
        r.run("static.audit", lambda: _static_checks(r, results, matrices))
    else:
        r.add("modal.audit", "pending", reason="Valid condensed matrices required")
        r.add("static.audit", "pending", reason="Valid condensed matrices required")
    if matrices is not None and modal is not None:
        r.run("spectrum.audit", lambda: _spectrum_checks(r, results, matrices, modal))
    else:
        r.add("spectrum.audit", "pending", reason="Valid condensed/modal evidence required")
    counts = {status: sum(c["status"] == status for c in r.checks)
              for status in ("pass", "fail", "pending")}
    status = "fail" if counts["fail"] else "pending" if counts["pending"] else "pass"
    config = results.get("config", {})
    return dict(checks=r.checks, summary=dict(
        id=config.get("id"), status=status, numerical_status=status, counts=counts,
        human_review_status="Not recorded by this numerical audit",
        reviewer="Agent-authored independent numerical audit; no student signoff",
        scope="Numerical consistency only; source geometry/hazard/engineering acceptance not certified",
        spectrum_basis=config.get("spectrum", {}),
        tolerances=dict(scaled_symmetry=SYMMETRY_TOL, relative=REL_TOL,
                        absolute=ABS_TOL, analytic_algebra=ALGEBRA_TOL)))


def audit_files(paths):
    """Read-only orchestration helper with hashes tying findings to actual bytes."""
    reports = []
    for value in paths:
        path = Path(value)
        try:
            source = path.read_bytes()
            result = check_results(json.loads(source.decode("utf-8-sig")))
            reports.append(dict(path=str(path.resolve()), sha256=hashlib.sha256(source).hexdigest(), **result))
        except (OSError, ValueError, TypeError) as exc:
            reports.append(dict(path=str(path), summary=dict(status="fail"), error=str(exc)))
    status = ("fail" if any(row["summary"]["status"] == "fail" for row in reports)
              else "pending" if any(row["summary"]["status"] == "pending" for row in reports)
              else "pass")
    return dict(prepared_utc=datetime.now(timezone.utc).isoformat(), status=status,
                numerical_status=status,
                human_review_status="Not recorded; numerical pass is not student signoff",
                hazard_review_status="Assumed design spectrum; source Appendix A remains unavailable",
                reviewer="Agent-authored independent review; no student signoff",
                script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                reports=reports)


def _main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("paths", nargs="*", type=Path)
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--report", type=Path, help="Write a separate reviewer JSON report")
    args = parser.parse_args()
    reports = []
    if args.self_test:
        checks = self_checks()
        reports.append(dict(self_checks=checks, status="pass" if all(
            c["status"] == "pass" for c in checks) else "fail"))
    document = audit_files(args.paths)
    reports.extend(document["reports"])
    if not reports:
        parser.error("Provide results paths or --self-test")
    document["reports"] = reports
    document["status"] = ("fail" if any(report.get("summary", report)["status"] == "fail" for report in reports)
                          else "pending" if any(report.get("summary", report)["status"] == "pending" for report in reports)
                          else "pass")
    document["numerical_status"] = document["status"]
    encoded = json.dumps(document, indent=2, allow_nan=False) + "\n"
    if args.report:
        args.report.write_text(encoded, encoding="utf-8", newline="\n")
        print(json.dumps(dict(report=str(args.report), status=document["status"],
                             buildings=[row.get("summary", row) for row in reports]), indent=2))
    else:
        print(encoded, end="")
    return 0 if all(report.get("summary", report)["status"] == "pass" for report in reports) else 1


if __name__ == "__main__":
    raise SystemExit(_main())
