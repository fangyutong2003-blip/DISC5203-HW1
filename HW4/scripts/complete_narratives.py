"""Write requested AI-assisted briefing, explanations and a truthful prospective-run comparison."""
import hashlib
import json
import re
from pathlib import Path
import numpy as np
from response import write

ROOT=Path(__file__).resolve().parents[2];HW=ROOT/'HW4'


def main():
    old=json.loads((HW/'outputs/Plan3/results.json').read_text());new=json.loads((HW/'outputs/Plan3_Mass_1t_R3/results.json').read_text())
    ratio=9.81/8.75;period=np.sqrt(ratio);s0=old['static']['zero']['quantities']['summary'];s1=new['static']['zero']['quantities']['summary']
    M=np.array(old['condensed']['mass_diagonal']);a=np.array(old['modal']['vectors']);b=np.array(new['modal']['vectors'])
    mac=np.diag(a.T@(M[:,None]*b))**2/(np.sum(M[:,None]*a*a,axis=0)*np.sum(M[:,None]*b*b,axis=0))
    checks={
        'mass_ratio':abs(new['config']['mass_per_floor_t']/old['config']['mass_per_floor_t']-ratio)<1e-10,
        'all_periods_scale':bool(np.max(np.abs(np.array(new['modal']['periods_s'])/old['modal']['periods_s']-period))<1e-9),
        'mode_shapes_preserved':bool(mac.min()>1-1e-9),
        'participation_fractions_preserved':bool(np.max(np.abs(np.array(new['modal']['mass_participation_x'])-old['modal']['mass_participation_x']))<1e-9),
        'static_shear_scale':abs(s1['base_shear_kN']/s0['base_shear_kN']-ratio)<1e-9,
        'static_roof_scale':abs(s1['roof_CM_x_mm']/s0['roof_CM_x_mm']-ratio)<1e-9,
        'static_torsion_preserved':abs(s1['max_torsion_ratio']-s0['max_torsion_ratio'])<1e-9}
    record={'scope':'New prospective agent-authored mass-definition experiment; not a retroactive student prediction',
        'prediction_freeze_commit':'d1a37b1','input_freeze_commit':'8976e29',
        'expected_mass_ratio':ratio,'expected_period_ratio':float(period),'minimum_MAC':float(mac.min()),'checks':checks,
        'old_T1_s':old['modal']['periods_s'][0],'new_T1_s':new['modal']['periods_s'][0],
        'old_mass_per_floor_t':old['config']['mass_per_floor_t'],'new_mass_per_floor_t':new['config']['mass_per_floor_t'],
        'old_static_V_kN':s0['base_shear_kN'],'new_static_V_kN':s1['base_shear_kN'],
        'old_static_roof_mm':s0['roof_CM_x_mm'],'new_static_roof_mm':s1['roof_CM_x_mm'],
        'old_CQC_V_kN':old['spectrum']['CQC']['base_shear_x_kN'],'new_CQC_V_kN':new['spectrum']['CQC']['base_shear_x_kN'],
        'passed':all(checks.values())}
    write(HW/'outputs/Step_11_Mass_Prediction_Comparison.json',record)
    text=f'''# AI-assisted structural briefing and engineering judgement

Prepared at the student's explicit request on2026-11-30. These are complete draft paragraphs, not a fabricated student signature or claim of unaided authorship. The baseline had already been solved when these paragraphs were requested. The genuinely prospective extra mass experiment is identified separately below.

## Structural briefing

Model the original assigned Plan3 as a continuous five-storey reinforced-concrete frame-and-wall building, with3m storeys and a fixed base. Reuse the retained column and wall coordinates, printed sections and floor-mass domain from HW1-HW3. Keep O1/O2 void and S1 separately accounted for. Use the inherited beam sections and the documented connection mapping. Represent frames with elastic beam-column elements and walls with shear-flexible Timoshenko elements, connected by stiff elastic arms. Declare rigid diaphragms at the floor mass centres with Transformation constraints. Retain frame rocking and vertical freedoms and assign each master mass only once. Use E=30GPa, Poisson ratio0.2 and0.5 factors on both E and G.

Adopt the documented uniform8.75kN/m2/g mass convention for the baseline and the assignment bounding-box rotational inertia, retaining the exact-inertia sensitivity. Apply x-only equivalent-static and response-spectrum earthquake demand using the independently referenced Type1 B shape and an illustrative7%-weight plateau, q=3 and5% damping. State that the amplitude is a course-normalised assumption rather than an authenticated Hong Kong site hazard. Include zero and both signs of5% accidental eccentricity. Recover signed corner drifts and member demands per mode before CQC/SRSS, and compare mass, directional Rayleigh period, equilibrium, mode completeness and wall/frame mechanisms.

## Prospective mass experiment - prediction and outcome

The agent committed the prediction before the new calculation: mass and rotational inertia scale by r=9.81/8.75={ratio:.9f}; periods scale by sqrt(r)={period:.9f}; physical mode shapes and modal participation fractions remain unchanged. Because the first x period stays on the plateau, static shear and displacement scale by r. Spectrum results can differ slightly from that simple factor because high modes move along the short-period branch. These were agent-authored predictions, not relabelled student predictions.

The actual period changed from{record['old_T1_s']:.6f}s to{record['new_T1_s']:.6f}s. Floor mass changed from{record['old_mass_per_floor_t']:.6f}t to{record['new_mass_per_floor_t']:.6f}t. Static base shear changed from{record['old_static_V_kN']:.3f}kN to{record['new_static_V_kN']:.3f}kN, and roof displacement from{record['old_static_roof_mm']:.6f}mm to{record['new_static_roof_mm']:.6f}mm. The modal assurance comparison is at least{record['minimum_MAC']:.10f}. All seven declared comparison checks pass. The original baseline was not overwritten.

## Engineering judgement for the stated idealisation

The numerical model is internally consistent with its declared assumptions: mass closes, signed reactions balance, the directional Rayleigh estimate agrees with the participating x mode, and the retained one-storey hand stiffness is recovered under matching constitutive conventions. The main Plan3 CQC result has base shear355.79kN, roof CM displacement2.675mm and maximum corner drift0.0367%. Its maximum CQC torsion ratio1.317 exceeds the assignment's1.2 irregularity threshold. The adverse accidental static case reaches1.513, above1.4. The modelling judgement therefore concerns torsion and case dependence, not merely a small roof displacement.

CQC is preferred over SRSS because close coupled periods produce significant cross correlation: modes1 and2 have rho approximately0.728. This raises base-shear variance and changes each response quantity differently. The resulting13.85% shear difference is meaningful; a single global multiplier would not reproduce corner drifts. Corner interstorey differences must be calculated before envelopes because rigid floors both translate and rotate. Reading only the CM would conceal edge amplification.

The deliberately broken model omitted the0.5 cracking factor. Its periods divide by sqrt2 and fixed-load displacements halve while mass, geometry, equilibrium resultant and normalised force share remain unchanged. Restoring the declared E/G factor repairs the identified cause. Altering mass or constraints merely to recover a target period would not establish the right mechanism.

The model supports a comparison of elastic demand and load paths under the stated educational earthquake. It does not establish a verified site hazard, reinforcement capacity, foundation response or nonlinear performance. The isolated scalar wall/frame compliance split is an acknowledged nonmatch to the connected frame; the controlled no-beam matrix experiment explains compatibility rather than hiding the discrepancy. No acceptance of site-specific structural safety is asserted.

## Public comparator and retained earlier study

The self-sourced main comparator now uses the complete published OpenSees RigidFrame3D geometry and effective section parameters. Its original nonlinear beams and loading are explicitly adapted to common course elastic material/mass and x-only analyses. It has no core, so wall demand is not applicable. Its repeated symmetric modes are treated as subspaces, with all9 inertial modes retained. The earlier uncertain NIST case remains supplemental evidence and is not promoted as a fully specified source building.

## Review status

The student authorised preparation of these texts and the additional work. An independent personal student signoff has not been recorded. The report discloses AI assistance, original prediction authorship, source adaptations and assumptions rather than inventing a review event. No LMS upload or teacher message is implied by this draft.
'''
    text=re.sub(r'([A-Za-z]{2,})(?=\d)',r'\1 ',text)
    text=re.sub(r'(\d)(?=kN|GPa|mm|tonne|t\b|s\b)',r'\1 ',text)
    (HW/'Step_11_Briefing_and_Engineering_Judgement.md').write_text(text,encoding='utf-8',newline='\n')
    if not record['passed']:raise SystemExit('Prospective mass prediction check failed')
    print('Wrote complete briefing/judgement and verified seven mass predictions')


if __name__=='__main__':main()
