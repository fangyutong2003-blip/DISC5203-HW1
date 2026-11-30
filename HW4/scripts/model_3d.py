"""Actual OpenSeesPy spatial frame/wall model (kN, m, tonne, second).

``build`` replaces the process-global OpenSees domain and returns a JSON-safe
context. ``solve`` applies N rows [Fx, Fy, Tz] at floor CMs. ``condense`` obtains
the 3N flexibility by actual FE unit-load solves on one reused domain, then
inverts its symmetric part. ``solve_gravity`` is a separate linear load case.
``verify_response_spectrum`` captures actual OpenSees spectrum-command modes.
All floor orders are bottom to top; all storey numbers are one-based.

Assumptions: linear small-displacement elasticity, constant sections, no member
mass, no P-delta, no foundation flexibility. E and G are both multiplied by
cracked_factor and stiffness_multiplier. Positive rectangular Saint-Venant J
is a deliberate HW4 departure from legacy zero intrinsic wall torsion.
Floor masses occur once, at the CM, in DOFs [1,2,6]. Structural floor nodes
retain free vertical translation and rocking; no nested MP constraints occur.

Optional config keys: node_round_decimals=8, arm_stiffness_factor=100,
soft_storey_factor=0.1, mass_fault_factor=1000, eigen_modes=6,
compute_direct_eigen=True, direct_eigen_dense_limit=600,
reciprocity_tolerance=1e-7. ``soft_storey`` is an
integer storey or {"storey": integer, "factor": positive number}; it reduces
vertical elements and floor beams/arms belonging to that storey. ``mass_fault``
scales both M and J by mass_fault_factor (default kg/tonne conversion error).
Scalar height and mass inputs repeat on all floors; height/mass/J may also be
N-entry sequences, and CM may be one XY pair or N XY pairs. Heights are storey
heights. Beam endpoints may be unsupported intermediate joints; intersections
are joined only when explicitly supplied as segment endpoints. parent_id is
retained when a reconciled input beam is split. No offsets are invented.

Calls are not thread-safe: OpenSeesPy owns one process-global model. No files
are read or written. NumPy and OpenSeesPy are the only required dependencies.
"""

import math

import numpy as np
import openseespy.opensees as ops


def _positive(value, name):
    value = float(value)
    if not math.isfinite(value) or value <= 0:
        raise ValueError(f"{name} must be finite and positive")
    return value


def _xy(value, name):
    a = np.asarray(value, dtype=float)
    if a.shape != (2,) or not np.isfinite(a).all():
        raise ValueError(f"{name} must be a finite XY pair")
    return a.tolist()


def _floors(value, n, name):
    a = np.asarray(value, dtype=float)
    if a.ndim == 0:
        a = np.full(n, float(a))
    if a.shape != (n,) or not np.isfinite(a).all() or (a <= 0).any():
        raise ValueError(f"{name} must be positive scalar or {n} positive values")
    return a


def _rectangle(a, b):
    """A, Iy, Iz, J with section dimensions along local y and local z."""
    a, b = _positive(a, "section y size"), _positive(b, "section z size")
    long, short = max(a, b), min(a, b)
    ratio = short / long
    # Standard Saint-Venant rectangular approximation; positive even at a=b.
    j = long * short**3 * (1 / 3 - 0.21 * ratio * (1 - ratio**4 / 12))
    return a * b, a * b**3 / 12, b * a**3 / 12, j


def _source_section(record, default):
    """Retain explicit effective source properties without changing old inputs."""
    supplied=record.get('section_properties',{})
    return tuple(_positive(supplied.get(key,value),key)for key,value in zip(
        ('A_m2','Iy_m4','Iz_m4','J_m4'),default))


def _analysis():
    ops.wipeAnalysis()
    ops.constraints("Transformation")
    ops.numberer("RCM")
    ops.system("UmfPack")
    ops.test("NormUnbalance", 1e-10, 10)
    ops.algorithm("Linear")
    ops.integrator("LoadControl", 1.0)
    ops.analysis("Static")


def build(config, stiffness_multiplier=1.0, include_frames=True,
          include_walls=True, mass_fault=False, soft_storey=None):
    """Build a new domain; return tags, coordinates, records and model metadata.

    ``vertical_elements`` records include tag, bottom/top node tags, group
    (column/wall), source id, storey, and globalcoords=[bottomXYZ,topXYZ].
    ``mass_vector`` / ``mass_diagonal`` have 3N entries [M,M,J,...].
    Build performs a zero-load solve to verify stability and number equations.
    """
    n = int(config["storeys"])
    if n < 1 or n != config["storeys"]:
        raise ValueError("storeys must be a positive integer")
    heights = _floors(config["height_m"], n, "height_m")
    masses = _floors(config["mass_per_floor_t"], n, "mass_per_floor_t")
    polar = _floors(config["polar_mass_t_m2"], n, "polar_mass_t_m2")
    cm = np.asarray(config["CM_m"], dtype=float)
    if cm.shape == (2,):
        cm = np.tile(cm, (n, 1))
    if cm.shape != (n, 2) or not np.isfinite(cm).all():
        raise ValueError("CM_m must be XY or one XY pair per floor")
    e = _positive(config["E_kN_m2"], "E_kN_m2")
    nu = float(config["nu"])
    if not math.isfinite(nu) or not -1 < nu < 0.5:
        raise ValueError("nu must satisfy -1 < nu < 0.5")
    e *= _positive(config["cracked_factor"], "cracked_factor")
    e *= _positive(stiffness_multiplier, "stiffness_multiplier")
    g = e / (2 * (1 + nu))
    arm_factor = _positive(config.get("arm_stiffness_factor", 100),
                           "arm_stiffness_factor")
    fault_factor = (_positive(config.get("mass_fault_factor", 1000),
                              "mass_fault_factor") if mass_fault else 1.0)
    masses, polar = masses * fault_factor, polar * fault_factor
    soft_level, soft_factor = None, 1.0
    if soft_storey is not None:
        soft_level = (soft_storey["storey"] if isinstance(soft_storey, dict)
                      else soft_storey)
        if int(soft_level) != soft_level or not 1 <= int(soft_level) <= n:
            raise ValueError("soft_storey must identify a storey in 1..N")
        soft_level = int(soft_level)
        soft_factor = _positive(
            soft_storey.get("factor", config.get("soft_storey_factor", 0.1))
            if isinstance(soft_storey, dict)
            else config.get("soft_storey_factor", 0.1), "soft_storey factor")
    decimals = config.get("node_round_decimals", 8)
    if int(decimals) != decimals or not 3 <= int(decimals) <= 12:
        raise ValueError("node_round_decimals must be an integer from 3 to 12")
    decimals = int(decimals)
    columns = config.get("columns", []) if include_frames else []
    walls = config.get("walls", []) if include_walls else []
    beams = config.get("beams", []) if include_frames else []
    if not columns and not walls:
        raise ValueError("At least one active column or wall is required")
    ids = [str(r["id"]) for r in [*columns, *walls]]
    if len(ids) != len(set(ids)):
        raise ValueError("Active column/wall IDs must be unique")
    beam_ids = [str(r["id"]) for r in beams]
    if len(beam_ids) != len(set(beam_ids)):
        raise ValueError("Beam IDs must be unique")

    ops.wipe()
    ops.model("basic", "-ndm", 3, "-ndf", 6)
    z = np.r_[0.0, np.cumsum(heights)]
    nodes, coords, floor_nodes = {}, {}, [[] for _ in range(n + 1)]
    masters, bases, vertical, horizontal, arms = [], [], [], [], []
    adjacency, fixed_nodes = {}, set()
    next_node, next_element, next_transform = 1, 1, 1

    def node(floor, xy):
        nonlocal next_node
        xy = _xy(xy, "node coordinates")
        key = (floor, round(xy[0], decimals), round(xy[1], decimals))
        if key not in nodes:
            tag = next_node
            next_node += 1
            nodes[key] = tag
            # Use rounded coordinates consistently for coincident candidates.
            coords[tag] = [key[1], key[2], float(z[floor])]
            ops.node(tag, *coords[tag])
            floor_nodes[floor].append(tag)
            adjacency[tag] = set()
            if floor == 0:
                ops.fix(tag, 1, 1, 1, 1, 1, 1)
                bases.append(tag)
                fixed_nodes.add(tag)
        return nodes[key]

    def element(kind, bottom, top, section, reference, factor, record):
        nonlocal next_element, next_transform
        if bottom == top or np.linalg.norm(
                np.subtract(coords[top], coords[bottom])) < 10**(-decimals):
            raise ValueError(f"Zero-length element: {record}")
        tag, transf = next_element, next_transform
        next_element += 1
        next_transform += 1
        ops.geomTransf("Linear", transf, *reference)
        area, iy, iz, torsion = section
        if kind == "wall":
            ops.element("ElasticTimoshenkoBeam", tag, bottom, top,
                        e * factor, g * factor, area, torsion, iy, iz,
                        5 * area / 6, 5 * area / 6, transf)
        else:
            ops.element("elasticBeamColumn", tag, bottom, top,
                        area, e * factor, g * factor, torsion, iy, iz, transf)
        adjacency[bottom].add(top)
        adjacency[top].add(bottom)
        return dict(record, tag=tag, bottom=bottom, top=top,
                    globalcoords=[coords[bottom], coords[top]],
                    A_m2=area, Iy_m4=iy, Iz_m4=iz, J_m4=torsion,
                    E_kN_m2=e * factor, G_kN_m2=g * factor)

    for floor in range(1, n + 1):
        factor = soft_factor if floor == soft_level else 1.0
        for c in columns:
            section = _source_section(c,_rectangle(*c["size_m"]))
            bottom, top = node(floor - 1, c["centre_m"]), node(floor, c["centre_m"])
            vertical.append(element("column", bottom, top, section,
                                    [0, 1, 0], factor,
                                    dict(group="column", id=c["id"], storey=floor)))
        for w in walls:
            centre = np.asarray(_xy(w["centre_m"], "wall centre"))
            length = _positive(w["length_m"], "wall length")
            thickness = _positive(w["thickness_m"], "wall thickness")
            angle = float(w["angle_deg"])
            if not math.isfinite(angle):
                raise ValueError("wall angle_deg must be finite")
            theta = math.radians(angle)
            along = np.array([math.cos(theta), math.sin(theta)])
            normal = np.array([-math.sin(theta), math.cos(theta)])
            bottom, top = node(floor - 1, centre), node(floor, centre)
            section = _rectangle(length, thickness)
            vertical.append(element("wall", bottom, top, section,
                                    [*normal.tolist(), 0], factor,
                                    dict(group="wall", id=w["id"], storey=floor)))
            # Elastic arms transmit all six components without a second MP
            # constraint. Arm reference z is perpendicular to horizontal arms.
            arm_section = _rectangle(thickness, length)
            for a, b in ((-1, -1), (-1, 1), (1, -1), (1, 1)):
                corner = centre + a * length / 2 * along + b * thickness / 2 * normal
                node(0, corner)  # All declared base corner nodes are fixed.
                corner_tag = node(floor, corner)
                arms.append(element("arm", top, corner_tag, arm_section,
                                    [0, 0, 1], factor * arm_factor,
                                    dict(group="arm", id=w["id"], storey=floor)))
        for b in beams:
            bottom, top = node(floor, b["start_m"]), node(floor, b["end_m"])
            horizontal.append(element(
                "beam", bottom, top, _source_section(b,_rectangle(b["width_m"], b["depth_m"])),
                [0, 0, 1], factor,
                dict(group="beam", id=b["id"], storey=floor,
                     parent_id=b.get("parent_id", b["id"]))))

    # A disconnected beam island would have spare massless rigid-body modes
    # in z/Rx/Ry despite its diaphragm. Reject instead of silently restraining it.
    reachable, pending = set(fixed_nodes), list(fixed_nodes)
    while pending:
        for other in adjacency[pending.pop()]:
            if other not in reachable:
                reachable.add(other)
                pending.append(other)
    if len(reachable) != len(coords):
        missing = sorted(set(coords) - reachable)
        raise ValueError(f"Structural nodes lack an elastic path to base: {missing}")

    for floor in range(1, n + 1):
        master = next_node
        next_node += 1
        master_xyz = [*cm[floor - 1].tolist(), float(z[floor])]
        ops.node(master, *master_xyz)
        coords[master] = master_xyz
        # This is a separate retained node even when CM equals a physical node.
        ops.fix(master, 0, 0, 1, 1, 1, 0)
        ops.mass(master, float(masses[floor - 1]), float(masses[floor - 1]),
                 0.0, 0.0, 0.0, float(polar[floor - 1]))
        ops.rigidDiaphragm(3, master, *floor_nodes[floor])
        masters.append(master)

    mass_vector = np.column_stack([masses, masses, polar]).ravel().tolist()
    metadata = dict(
        id=config.get("id", "unnamed"), solver_version=ops.version(),
        units=dict(force="kN", length="m", mass="tonne", time="s"),
        ndm=3, ndf=6, storeys=n, node_count=len(coords),
        structural_node_count=len(adjacency), master_count=n,
        base_node_count=len(bases), element_count=next_element - 1,
        column_count=sum(r["group"] == "column" for r in vertical),
        wall_count=sum(r["group"] == "wall" for r in vertical),
        beam_count=len(horizontal), arm_count=len(arms),
        diaphragm_count=n, mass_assignments=n, mass_dof_count=3 * n,
        master_mass_vectors=[[float(m), float(m), 0, 0, 0, float(j)]
                             for m, j in zip(masses, polar)],
        constraints="Transformation", nested_mp_constraints=False,
        master_fixity=[0, 0, 1, 1, 1, 0], structural_floor_fixity=[0] * 6,
        node_round_decimals=decimals, node_round_tolerance_m=10**(-decimals),
        arm_stiffness_factor=arm_factor, stiffness_multiplier=float(stiffness_multiplier),
        cracked_factor=float(config["cracked_factor"]),
        include_frames=bool(include_frames), include_walls=bool(include_walls),
        mass_fault=bool(mass_fault), mass_fault_factor=fault_factor,
        soft_storey=soft_level, soft_storey_factor=soft_factor,
        wall_local_axes="x vertical; y along length; Iz strong; Iy weak",
        wall_shear_area_factor=5 / 6,
        torsion="Positive rectangular Saint-Venant approximation; HW4 departure from legacy zero J",
        source_geometry="Image-derived unless input provenance establishes original CAD coordinates",
        member_mass=False, geometric_nonlinearity=False,
        element_force_order="Fx,Fy,Fz,Mx,My,Mz at bottom/start then top/end; global axes",
        condensed_dof_order="floor 1 ux,uy,rz; floor 2 ux,uy,rz; ...")
    context = dict(masters=masters, base_nodes=bases, vertical_elements=vertical,
                   beams=horizontal, arms=arms,
                   node_coordinates={str(k): v for k, v in coords.items()},
                   floor_nodes=floor_nodes[1:], mass_vector=mass_vector,
                   mass_diagonal=mass_vector, metadata=metadata)
    _analysis()
    if ops.analyze(1) != 0:
        raise RuntimeError("OpenSees zero-load stability solve failed")
    equations = int(ops.systemSize())
    expected = 3 * n + 3 * sum(len(tags) for tags in floor_nodes[1:])
    metadata.update(actual_equation_count=equations,
                    global_fe_free_dof_count=equations,
                    expected_transformed_equation_count=expected,
                    unconstrained_dof_count=6 * len(coords),
                    physical_free_dof_before_mp=6 * len(adjacency) - 6 * len(bases) + 3 * n,
                    massless_fe_dof_count=equations - 3 * n)
    if equations != expected:
        raise RuntimeError(f"Unexpected Transformation equation count: {equations} != {expected}")
    ops.reset()
    ops.setTime(0.0)
    return context


def _displacements(context):
    return [[float(ops.nodeDisp(tag, d)) for d in (1, 2, 6)]
            for tag in context["masters"]]


def _load_case(context, floor_loads=None, nodal_loads=None):
    """Reuse the domain, removing the preceding pattern and resetting state."""
    ops.remove("loadPattern", 900001)
    ops.remove("timeSeries", 900001)
    ops.reset()
    ops.setTime(0.0)
    ops.timeSeries("Constant", 900001)
    ops.pattern("Plain", 900001, 900001)
    if floor_loads is not None:
        for tag, (fx, fy, tz) in zip(context["masters"], floor_loads):
            ops.load(tag, float(fx), float(fy), 0.0, 0.0, 0.0, float(tz))
    if nodal_loads:
        for tag, load in nodal_loads.items():
            ops.load(tag, *[float(v) for v in load])
    if ops.analyze(1) != 0:
        raise RuntimeError("OpenSees linear load case failed")


def _results(context):
    ops.reactions()
    reactions = []
    for tag in context["base_nodes"]:
        xyz = context["node_coordinates"][str(tag)]
        reaction = [float(v) for v in ops.nodeReaction(tag)]
        reactions.append(dict(node=tag, xyz=xyz, reaction=reaction,
                              global_reactions6=reaction))
    forces = []
    for element in context["vertical_elements"]:
        force = [float(v) for v in ops.eleForce(element["tag"])]
        if len(force) != 12 or not np.isfinite(force).all():
            raise RuntimeError("Invalid vertical element global force response")
        forces.append(dict(element, global_end_forces12=force))
    return dict(master_displacements=_displacements(context),
                base_reactions=reactions, member_forces=forces,
                metadata=context["metadata"], mass_diagonal=context["mass_diagonal"],
                solver_exit=0)


def solve(config, floor_loads, **options):
    """Solve finite N-by-3 CM loads; options are exactly the build options."""
    loads = np.asarray(floor_loads, dtype=float)
    if loads.shape != (int(config["storeys"]), 3) or not np.isfinite(loads).all():
        raise ValueError("floor_loads must be a finite N-by-3 array [Fx,Fy,Tz]")
    context = build(config, **options)
    _load_case(context, loads)
    result = _results(context)
    result["floor_loads"] = loads.tolist()
    return result


def solve_gravity(config, **options):
    """Apply supplied positive G+Q downward at each vertical element top.

    gravity_loads_per_floor is either {column/wallID: kN}, repeated on every
    floor, or an N-entry sequence of such maps. Missing IDs receive zero;
    unknown IDs are rejected. No member self-weight is added. Loads on shared
    nodes are accumulated. All reactions/forces follow the solve() schema.
    """
    context = build(config, **options)
    loads = config["gravity_loads_per_floor"]
    n = len(context["masters"])
    if isinstance(loads, dict):
        loads = [loads] * n
    if len(loads) != n or not all(isinstance(row, dict) for row in loads):
        raise ValueError("gravity_loads_per_floor must be a map or N maps")
    active_ids = {str(r["id"]) for r in context["vertical_elements"]}
    normalized = []
    for row in loads:
        row = {str(k): float(v) for k, v in row.items()}
        if set(row) - active_ids:
            raise ValueError(f"Unknown/inactive gravity IDs: {sorted(set(row) - active_ids)}")
        if any(not math.isfinite(v) or v < 0 for v in row.values()):
            raise ValueError("Gravity loads must be finite nonnegative downward kN")
        normalized.append(row)
    nodal = {}
    for r in context["vertical_elements"]:
        load = normalized[r["storey"] - 1].get(str(r["id"]), 0.0)
        nodal.setdefault(r["top"], [0.0] * 6)[2] -= load
    _load_case(context, nodal_loads=nodal)
    result = _results(context)
    result["applied_downward_load_kN"] = -sum(v[2] for v in nodal.values())
    result["structural_node_displacements6"] = {
        str(tag): [float(v) for v in ops.nodeDisp(tag)]
        for tags in context["floor_nodes"] for tag in tags}
    return result


def verify_response_spectrum(config, periods_table, accelerations_table, modes=6):
    """Capture independent direct-command modal responses for global X input.

    Periods are seconds and Sa is absolute acceleration in m/s^2, not g units.
    Supply equal-length finite tables, at least two entries, starting at zero
    period and strictly increasing through the longest requested modal period.
    Sa must be nonnegative; no gravity conversion or spectrum scaling is added.
    Endpoint coverage permits 1e-10 * max(1, longest period) seconds of roundoff;
    the delivered table itself is retained unchanged in the actual commands.
    OpenSees interpolates the supplied table; exact modal-period ordinates may
    be inserted by the caller. No modal combination or equivalent loads are
    calculated here. Every case retains signed CM displacements and vertical
    member forces from _results(), after its actual responseSpectrumAnalysis.

    Returns eigenvalues/periods, raw master eigenvectors (columns, in original
    OpenSees mode order), modal_properties_actual (unmodified runtime report),
    and status='ok' with cases containing mode, raw=_results(context), actual
    command arguments and return values. Existing flat response fields remain
    available for compatibility; raw contains only the unmodified FE response.
    The built domain is reused, with a reset before every mode and a zero-load
    verification afterwards. Existing model configuration and APIs are intact.

    Official command arguments and prerequisites:
    https://opensees.github.io/OpenSeesDocumentation/user/manual/analysis/responseSpectrumAnalysis.html
    https://openseespydoc.readthedocs.io/en/latest/src/modalProperties.html
    """
    periods_table = np.asarray(periods_table, dtype=float)
    accelerations_table = np.asarray(accelerations_table, dtype=float)
    if (periods_table.ndim != 1 or len(periods_table) < 2 or
            accelerations_table.shape != periods_table.shape or
            not np.isfinite(periods_table).all() or
            not np.isfinite(accelerations_table).all()):
        raise ValueError("Spectrum tables must be equal-length finite vectors with at least two entries")
    if periods_table[0] != 0 or (np.diff(periods_table) <= 0).any():
        raise ValueError("Spectrum periods must start at zero and strictly increase")
    if (accelerations_table < 0).any():
        raise ValueError("Spectrum accelerations must be nonnegative absolute m/s^2")
    if isinstance(modes, bool) or int(modes) != modes or not 1 <= int(modes) <= 3 * int(config["storeys"]):
        raise ValueError("modes must be an integer in 1..3N")
    count = int(modes)
    context = build(config)
    # Preserve the actual solver's order: -mode k and modalProperties both use
    # those one-based identifiers, so sorting eigenvalues alone would be wrong.
    solver = "-fullGenLapack" if count == len(context["mass_vector"]) else "-genBandArpack"
    eigen_command = ["eigen", solver, count]
    eigen_attempts = []
    try:
        values = np.atleast_1d(ops.eigen(*eigen_command[1:])).astype(float)
    except Exception as exc:
        eigen_attempts.append(dict(command=eigen_command, error=str(exc)))
        if (solver == "-fullGenLapack" or
                context["metadata"]["actual_equation_count"] >
                int(config.get("direct_eigen_dense_limit", 600))):
            raise RuntimeError("Direct response-spectrum eigen analysis failed") from exc
        eigen_command = ["eigen", "-fullGenLapack", count]
        values = np.atleast_1d(ops.eigen(*eigen_command[1:])).astype(float)
    if values.shape != (count,) or not np.isfinite(values).all() or (values <= 0).any():
        raise RuntimeError("Direct response-spectrum eigen analysis returned invalid eigenvalues")
    periods = 2 * np.pi / np.sqrt(values)
    coverage_tolerance = 1e-10 * max(1.0, float(np.max(periods)))
    if float(np.max(periods)) > periods_table[-1] + coverage_tolerance:
        raise ValueError("Spectrum table does not cover the longest requested modal period")
    modal_properties = ops.modalProperties("-return")
    if not isinstance(modal_properties, dict) or not modal_properties:
        raise RuntimeError("modalProperties('-return') did not return its actual report")
    raw_modes = [[float(ops.nodeEigenvector(tag, k, d))
                  for k in range(1, count + 1)]
                 for tag in context["masters"] for d in (1, 2, 6)]
    if not np.isfinite(raw_modes).all():
        raise RuntimeError("Nonfinite response-spectrum eigenvectors")
    tn, sa = periods_table.tolist(), accelerations_table.tolist()
    cases = []
    for k in range(1, count + 1):
        ops.reset()
        ops.setTime(0.0)
        command = ["responseSpectrumAnalysis", 1, "-Tn", *tn,
                   "-Sa", *sa, "-mode", k]
        code = ops.responseSpectrumAnalysis(*command[1:])
        if code is not None and code != 0:
            raise RuntimeError(f"responseSpectrumAnalysis failed for mode {k}: {code}")
        case = _results(context)
        if not np.isfinite(case["master_displacements"]).all():
            raise RuntimeError(f"Nonfinite spectrum displacement for mode {k}")
        case["raw"] = dict(case)
        case.update(mode=k, eigenvalue=float(values[k - 1]),
                    period_s=float(periods[k - 1]), direction=1,
                    command=command, command_return=code)
        cases.append(case)
    _load_case(context, np.zeros((len(context["masters"]), 3)))
    residual = float(np.max(np.abs(_displacements(context))))
    if residual > 1e-12:
        raise RuntimeError(f"Response-spectrum reset left nonzero displacement: {residual}")
    return dict(
        status="ok",
        eigenvalues=values.tolist(), periods_s=periods.tolist(),
        modes=raw_modes, eigen_command=eigen_command, eigen_attempts=eigen_attempts,
        modal_properties_command=["modalProperties", "-return"],
        modal_properties_actual=modal_properties, cases=cases,
        periods_table=tn, accelerations_table=sa, acceleration_units="m/s^2",
        direction=1, modal_combination=None,
        metadata=context["metadata"], mass_diagonal=context["mass_diagonal"],
        checks=dict(actual_response_spectrum_command_count=len(cases),
                    period_coverage_tolerance_s=coverage_tolerance,
                    zero_state_displacement=residual),
        documentation=[
            "https://opensees.github.io/OpenSeesDocumentation/user/manual/analysis/responseSpectrumAnalysis.html",
            "https://openseespydoc.readthedocs.io/en/latest/src/modalProperties.html"])


def condense(config, **options):
    """Static condensation by 3N FE solves, plus optional direct FE eigenpairs.

    Condensed modal shapes are mass-normalized columns in 3N floor DOF order.
    Direct FE modes are projected to those same coordinates and mass-normalized.
    Only finite positive eigenvalues are accepted; direct solver failure is
    reported explicitly, with independently condensed modes still available.
    """
    context = build(config, **options)
    size = len(context["mass_vector"])
    flexibility = np.empty((size, size))
    for j in range(size):
        loads = np.zeros(size)
        loads[j] = 1.0
        _load_case(context, loads.reshape(-1, 3))
        flexibility[:, j] = np.asarray(_displacements(context)).ravel()
    if not np.isfinite(flexibility).all():
        raise RuntimeError("Nonfinite unit-load flexibility")
    # A dimensionless correlation scaling avoids mixing m and radians in the
    # reciprocity check, and improves conditioning of the matrix inversion.
    diagonal = np.diag(flexibility)
    if (diagonal <= 0).any():
        raise RuntimeError("Nonpositive unit-load flexibility diagonal")
    scale = np.sqrt(diagonal)
    scaled = flexibility / np.outer(scale, scale)
    error = float(np.max(np.abs(scaled - scaled.T)))
    tolerance = _positive(config.get("reciprocity_tolerance", 1e-7),
                          "reciprocity_tolerance")
    if error > tolerance:
        raise RuntimeError(f"FE flexibility reciprocity error {error} exceeds {tolerance}")
    symmetric = (flexibility + flexibility.T) / 2
    scaled_symmetric = (scaled + scaled.T) / 2
    np.linalg.cholesky(scaled_symmetric)
    stiffness = np.linalg.solve(scaled_symmetric, np.eye(size)) / np.outer(scale, scale)
    stiffness = (stiffness + stiffness.T) / 2
    mass = np.asarray(context["mass_vector"])
    root_mass = np.sqrt(mass)
    eigenvalues, vectors = np.linalg.eigh(stiffness / np.outer(root_mass, root_mass))
    if (eigenvalues <= 0).any():
        raise RuntimeError("Nonpositive condensed eigenvalues")
    shapes = vectors / root_mass[:, None]
    periods = 2 * np.pi / np.sqrt(eigenvalues)
    # Finish at a verified unloaded state; do not leave the final unit load.
    _load_case(context, np.zeros((size // 3, 3)))
    residual = float(np.max(np.abs(_displacements(context))))
    if residual > 1e-12:
        raise RuntimeError(f"Unit-load reset left nonzero displacement: {residual}")
    result = dict(flexibility=flexibility.tolist(),
                  symmetric_flexibility=symmetric.tolist(),
                  stiffness=stiffness.tolist(), mass_diagonal=mass.tolist(),
                  periods_s=periods.tolist(), modes=shapes.tolist(),
                  eigenvalues=eigenvalues.tolist(),
                  metadata=context["metadata"],
                  checks=dict(unit_load_solve_count=size,
                              scaled_reciprocity_error=error,
                              reciprocity_tolerance=tolerance,
                              inverse_residual=float(np.max(np.abs(stiffness @ symmetric - np.eye(size)))),
                              scaled_flexibility_condition_number=float(np.linalg.cond(scaled_symmetric)),
                              zero_state_displacement=residual),
                  direct_eigen=dict(status="disabled", periods_s=[], modes=[]))
    if config.get("compute_direct_eigen", True):
        count = int(config.get("eigen_modes", min(6, size - 1)))
        if count < 1 or count > size:
            raise ValueError("eigen_modes must be in 1..3N")
        # ARPACK cannot reliably obtain every inertial mode of a domain with
        # singular mass. Use dense generalized LAPACK for that explicit request;
        # also allow a bounded dense fallback if Arnoldi breaks down.
        solver = "-fullGenLapack" if count == size else "-genBandArpack"
        attempts = []
        try:
            try:
                values = np.atleast_1d(ops.eigen(solver, count)).astype(float)
            except Exception as exc:
                attempts.append(dict(solver=solver, error=str(exc)))
                if (solver == "-fullGenLapack" or
                        context["metadata"]["actual_equation_count"] >
                        int(config.get("direct_eigen_dense_limit", 600))):
                    raise
                solver = "-fullGenLapack"
                values = np.atleast_1d(ops.eigen(solver, count)).astype(float)
            if len(values) != count or not np.isfinite(values).all() or (values <= 0).any():
                raise RuntimeError("Direct eigen solver returned invalid eigenvalues")
            order = np.argsort(values)
            values = values[order]
            raw = np.asarray([[ops.nodeEigenvector(tag, int(k) + 1, d)
                               for k in order]
                              for tag in context["masters"] for d in (1, 2, 6)])
            norm = np.sqrt(np.sum(mass[:, None] * raw**2, axis=0))
            if not np.isfinite(raw).all() or (norm <= 0).any():
                raise RuntimeError("Direct eigen solver returned invalid modes")
            direct_periods = 2 * np.pi / np.sqrt(values)
            result["direct_eigen"] = dict(
                status="ok", solver=solver, attempts=attempts, eigenvalues=values.tolist(),
                periods_s=direct_periods.tolist(), modes=(raw / norm).tolist(),
                max_relative_period_difference=float(np.max(
                    np.abs(direct_periods / periods[:count] - 1))))
        except Exception as exc:
            result["direct_eigen"] = dict(status="failed", solver=solver, attempts=attempts,
                                          error=str(exc), periods_s=[], modes=[])
    return result
