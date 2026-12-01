"""Write a current-result report with a two-page summary and evidence appendices."""
import json
import csv
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2];HW=ROOT/'HW4'
NAMES=['Plan3','Eccentric_Core_Demonstrator','OpenSees_Public_Frame']
BREAK='\n<!-- PAGEBREAK -->\n'


def table(headers,rows):
    return '\n'.join(['| '+' | '.join(headers)+' |','|'+'|'.join(['---']*len(headers))+'|']+
                     ['| '+' | '.join(str(v)for v in row)+' |'for row in rows])+'\n'


def img(label,name):return f'![{label}](HW4/outputs/figures_R3/{name})\n'


def summary_rows(r):
    cases=[('Static, no accidental offset',r['static']['zero']['quantities']),('Static, +5% offset',r['static']['plus']['quantities']),
           ('Static, -5% offset',r['static']['minus']['quantities']),('Response spectrum, CQC',r['spectrum']['CQC']),('Response spectrum, SRSS',r['spectrum']['SRSS'])]
    return [[name,f'{q["summary"]["base_shear_kN"]:.2f}',f'{q["summary"]["roof_CM_x_mm"]:.3f}',
             f'{100*q["summary"]["max_corner_drift_ratio"]:.4f}',f'{q["summary"]["max_torsion_ratio"]:.3f}']for name,q in cases]


def build_review_report(results=None):
    if results is None:results=[json.loads((HW/'outputs'/name/'results.json').read_text())for name in NAMES]
    r=results[0];c=r['config'];meta=r['condensed']['metadata'];q=r['spectrum']['CQC']['summary'];v=r['validations'];sen=r['sensitivities']
    sections=[]
    sections.append('''# DISC 5203 - Homework 4

## Five-storey building: earthquake response and engineering judgement

**Fangyutong | Student ID 21353319 | Revised 30 November 2026**

**R3 status:** computational results and requested AI-assisted briefing/judgement text are complete for the stated idealisations. The spectrum amplitude is an explicit course-normalised assumption; independent student signoff is not claimed.

The original Plan 3 is extended from HW1-HW3 into a continuous five-storey frame-and-wall building. The same building is analysed under an assumed x-only earthquake by equivalent static and response-spectrum methods. The following are the governing results, rather than a history of intermediate attempts.

### Main building - results to read first
'''+table(['Analysis','Base shear (kN)','Roof CM x (mm)','Max corner drift (%)','Max torsion ratio'],summary_rows(r))+f'''
The fundamental period is **{r['modal']['periods_s'][0]:.4f} s**. Six modes reach 90% effective x mass; all 15 inertial modes are retained. CQC is the primary spectrum result because the coupled modes are close. Under the adverse -5% accidental offset, the static torsion ratio is **{r['static']['minus']['quantities']['summary']['max_torsion_ratio']:.3f}**, above the assignment's 1.4 extreme threshold.

'''+img('Plan 3: actual continuous spatial model','Plan3_3D_Model.png')+'''
**Interpretation:** torsion is consequential even in this relatively short building. Raw drifts above are elastic displacements under q = 3 reduced design demand; they are not a verified site-specific safety or nonlinear-capacity assessment.
''')
    sections.append('''## 1. What is modelled, and what still needs a decision

The original, unmodified HW3 walls are used; the separate T9/T10 alignment proposal is not substituted. O1/O2 remain voids. S1 remains a separate equivalent-horizontal mass zone. Frame vertical/rocking freedoms are retained rather than suppressing them to force a 15-equation model.

'''+table(['Item','Adopted value / meaning'],[
        ['Height and supports','Five storeys of 3 m; 15 m total; fixed base'],
        ['Frames and walls','9 columns and 12 walls per storey; 25 inherited beam labels, 26 segments after splitting D03 at C1'],
        ['Mass convention',f'8.75 kN/m2 divided by 9.81; {c["mass_per_floor_t"]:.6f} t/floor; no additional member inertial mass'],
        ['Cracking','E = 30 GPa, Poisson ratio 0.2; E and G both multiplied by 0.5'],
        ['Floors and constraints','One rigidDiaphragm per CM master; Transformation; mass assigned once'],
        ['Model size',f'{meta["node_count"]} nodes; {meta["element_count"]} elements; 15 inertial coordinates and {meta["massless_fe_dof_count"]} massless equations'],
        ['Earthquake','x only; assumed EC8-shaped spectrum; q = 3, damping 5%, lambda = 1']])+'''
### Predicted mechanism, observed result, judgement
'''+table(['Prediction / independent check','Observed result','Judgement'],[
        ['15 m period screen: 0.381-0.572 s',f'T1 = {r["modal"]["periods_s"][0]:.4f} s; coupled Rayleigh = {v["coupled_Rayleigh_period_s"]:.4f} s','Consistent order; Rayleigh differs by 3.66%'],
        ['Five-floor height loading: M/(VH) = 11/15',f'{v["static_M_over_VH"]:.6f}','Signed load path and reactions agree'],
        ['Omitting 0.5 stiffness gives T / sqrt(2), displacement / 2','All period ratios agree within 8.4e-15; drift ratio = 0.5','Fault identified without changing mass or geometry'],
        ['Retained HW3 wall stiffness, matched to new material/J convention','Relative matrix difference = 1.17e-10','Source/local-axis benchmark passed']])+'''
### Open decisions - not completed approvals

- **Course spectrum:** the Type1 B shape is independently sourced and its amplitude is calibrated to the assignment's illustrative 7%-weight plateau. L10 Appendix A remains unavailable; this is not an authenticated Hong Kong hazard.
- **Connections:** review the explicit 0.45 m beam-end association and the D03/C1 split against the drawing; original source coordinates remain recorded.
- **Writing and authorship:** the requested complete briefing and engineering judgement are provided as AI-assisted text. The prospective mass experiment was predicted in Git before its new solve; it is not relabelled as an independently written student prediction.
- **Third building:** the main comparison now uses a fully specified public OpenSees frame. The earlier uncertain NIST study is retained as supplemental evidence.
''')
    sections.append('''## 2. Continuous 3D assembly and analysis definition

### Inherited geometry and actual load path

The floor mass domain is 184.615 m2 including the separately treated S1 zone, with 179.25 m2 ordinary slab. Coordinates are image-derived. The retained mass centre is (4.963771, 8.326083) m. The old single-floor wall-only CR and stiffness remain a benchmark, not an asserted load-independent CR for the connected five-storey frame.

Columns and beams use elasticBeamColumn. Each rectangular wall uses one ElasticTimoshenkoBeam per storey, continuous through intermediate floors. Its local x axis is vertical, local y follows the wall length, and Iz is the strong-axis second moment. Positive rectangular Saint-Venant torsion is included; this is an explicit change from the old zero-J diagnostic model.

Each wall centroid connects to four section corners by stiff elastic arms. There is no chained rigidLink constraint. Floor nodes are slaves only to their floor diaphragm. Masters have uz, rx and ry fixed; physical frame nodes retain massless vertical and rocking freedoms. These are essential for beam bending and column axial overturning.

The assigned floor polar inertia is m(Bx2 + By2)/12 = 7421.669632 t m2. The exact inherited irregular-domain value, 6416.764916 t m2, is separately tested. Gravity G+Q is applied as a separate floor-level nodal load case. Member gravity is not silently added to the prescribed uniform seismic mass; the two accounting conventions are documented separately.

### Spectrum and accidental eccentricity

The assumed design spectrum has ag = 0.07g, S = 1.2, TB = 0.15 s, TC = 0.5 s, TD = 2 s, beta = 0.2 and q = 3. Its plateau is 0.07g. The FE model is elastic; q does not demonstrate ductility. A true q = 1 elastic-spectrum sensitivity uses the same assumed hazard and a separately evaluated short-period branch.

The Type1 B shape is checked against [European Commission JRC training material](https://eurocodes.jrc.ec.europa.eu/sites/default/files/2022-06/S6_EC8-Lisbon_A%20PLUMIER.pdf). Setting the assignment's illustrative plateau to 0.07g gives ag/g = 0.07q/(2.5S) = 0.07. This is an auditable educational calibration, not a measured site hazard or an invented course Appendix. The full basis is retained separately.

Static base shear is Sd(Tx) times total mass times lambda, with lambda = 1. Tx is the dominant x-effective-mass period. This directional convention is stated because the global first mode can be y dominated. Floor forces are proportional to mass times elevation. At the CM, accidental offset ea adds Tz = -ea Fx for ea = 0, +0.05By and -0.05By. Inherent torsion already exists and is not applied a second time.

### One response-reading function

The production quantities() function receives signed floor motions, floor forces and member results. For each corner it calculates signed interstorey displacement before taking an envelope. With x excitation:

```text
corner ux = floor ux - (corner y - CM y) * floor rotation
corner drift = [corner ux(i) - corner ux(i-1)] / storey height
TR = 2*pi*sqrt[(q^T M q)/(f^T q)]
R_CQC = sqrt[sum_i sum_j rho(i,j) * R(i) * R(j)]
```

For the spectrum, each mode has its own signed FE solve and response quantities, then CQC/SRSS combines each scalar. Combining floor-force envelopes before summing them, subtracting displacement envelopes, or combining modal torsion ratios is not used. Figures read results.json, not a separate set of solver variables.
''')
    sections.append('''## 3. Modes and directional participation

The first three Plan 3 modes are coupled x, y and torsion-dominant motions. A visual y or torsion label is not a reason to discard a mode with nonzero x participation. Static condensation removes massless freedoms without deleting their stiffness contribution; direct OpenSees eigenpairs independently corroborate the retained modes.

'''+table(['Mode','Period (s)','Effective x mass','Cumulative x mass','Effective y mass'],[
        [row['mode'],f'{row["period_s"]:.5f}',f'{row["effective_mass_x_fraction"]:.2%}',f'{row["cumulative_x_fraction"]:.2%}',f'{row["effective_mass_y_fraction"]:.2%}']for row in r['modal']['rows']])+ '\n'+img('First three roof modes: amplitudes enlarged arbitrarily','Plan3_Roof_Modes.png')+'''
The first six modes cross 90% x mass. All 15 are used in the reported spectrum response, so the 90% criterion is not treated as proof that local drift has already converged. Full versus truncated results remain in results.json.
''')
    rho=r['spectrum']['CQC_correlation_matrix'];vs=[case['quantities']['base_shear_x_kN']for case in r['modal_cases']]
    added=r['spectrum']['CQC']['base_shear_x_kN']**2-r['spectrum']['SRSS']['base_shear_x_kN']**2
    pairs=sorted([(2*rho[i][j]*vs[i]*vs[j],i,j)for i in range(len(vs))for j in range(i+1,len(vs))],reverse=True)[:3]
    diffrows=[]
    for label,a,b in [('CQC versus static 0',r['spectrum']['CQC'],r['static']['zero']['quantities']),
                      ('CQC versus SRSS',r['spectrum']['CQC'],r['spectrum']['SRSS']),
                      ('Static +5% versus 0',r['static']['plus']['quantities'],r['static']['zero']['quantities']),
                      ('Static -5% versus 0',r['static']['minus']['quantities'],r['static']['zero']['quantities'])]:
        diffrows.append([label]+[f'{a["summary"][k]/b["summary"][k]-1:+.2%}'for k in('base_shear_kN','roof_CM_x_mm','max_corner_drift_ratio','max_torsion_ratio')])
    sections.append('''## 4. Explain the response differences

'''+img('Plan 3: storey shear, corner drift and torsion by case','Plan3_Response_Profiles.png')+'\n'+table(['Difference','Base shear','Roof x','Max drift','Max eta'],diffrows)+'''
### Why CQC matters here

The x and y-dominant periods are only 0.3844 and 0.3617 s apart. Their correlation coefficient is 0.7281; the first and third modes also correlate. The following signed modal pairs account for most of the increase in **base-shear variance**, not an equivalent percentage of base-shear amplitude:

'''+table(['Modal pair','rho','Added variance (kN2)','Share of CQC-SRSS variance'],[
        [f'{i+1}-{j+1}',f'{rho[i][j]:.4f}',f'{value:.1f}',f'{value/added:.1%}']for value,i,j in pairs])+'''
CQC increases base shear by 13.85% and roof displacement by more than 10% relative to SRSS. The drift change is smaller and can have the opposite sign because individual corner modal responses differ in sign. A single percentage multiplier cannot replace quantity-by-quantity modal combination.

### Why static and spectrum disagree

Static height forces approximate one shape and assign the total base demand by a directional period. The spectrum uses all modal participation, changing ordinates and higher-mode sign reversals. For Plan 3, CQC base shear and roof displacement are lower by more than 10%; this is a change in dynamic approximation, not a different building. No automatic code minimum-base-shear rescaling is asserted because the governing course/code spectrum has not been confirmed.

### Why the accidental-offset cases differ

Their base shear is unchanged. Positive y offset adds negative torque and reduces the governing nominal twist for this layout; negative offset amplifies it. The approximately 18% changes in maximum drift/torsion therefore follow the added torque. Classification changes from nominal CQC irregularity to an extreme static accidental case; results must name the case.

''')
    members=json.loads((HW/'outputs/Step_07_Member_and_Stability_Readout.json').read_text())[0]
    sections.append('''## 5. Eight critical quantities and the load-sharing judgement

'''+table(['Quantity','Current readout / where it is measured'],[
        ['1. Periods and modes','Whole building: T1 = 0.38445 s; roof mode plans and directional table above'],
        ['2. Effective modal mass','Six modes reach 90% x mass; all 15 retained; complete mass accounting'],
        ['3. Base shear / overturning',f'CQC {q["base_shear_kN"]:.2f} kN and {q["base_overturning_kN_m"]:.2f} kN m; signed per-mode base reactions including axial lever arms'],
        ['4. Storey shear and wall/frame split','Cut each storey; signed member end-force sums; separately combined group maxima are not additive'],
        ['5. Interstorey drift',f'CQC maximum {q["max_corner_drift_ratio"]*100:.4f}%, storey {q["governing_drift_storey"]}, actual corner {q["governing_corner_xy_m"]} m'],
        ['6. Torsion ratio','Same-storey transverse edge drifts; CQC max 1.317; adverse static max 1.513'],
        ['7. Floor acceleration','Excluded by the no-time-history assignment scope; no actual floor-acceleration history claimed'],
        ['8. Member forces',f'C5 gravity N = {members["gravity_N_kN"]:.2f} kN; CQC earthquake axial magnitude = {members["CQC_N_kN"]:.2f} kN; largest individual wall-base My peak = {members["largest_individual_wall_base_My_peak_kN_m"]:.2f} kN m ({members["wall_id"]})']])+'''
Raw drift is the elastic response under reduced q = 3 design forces. q times the maximum CQC drift is 0.1102%; multiplying that estimate by damage-reduction nu = 0.5 gives 0.0551%. These are labelled displacement diagnostics, not a nonlinear simulation or a certified damage-limit check. Poisson ratio 0.2 and damage-reduction nu 0.5 are unrelated.

### Demonstrated wrong shortcut

The correct CQC base shear is 355.79 kN. Combining floor forces first gives 417.39 kN, a 17.31% overestimate. Higher-mode floor-force sign cancellations have been lost. The lecture's 29% belongs to its reference building and is not imposed as a target.

### The simplified split is a nonmatch that needs explanation

Isolated wall and frame roof compliances give a scalar wall-share estimate of 66.87%, but the connected static model gives 93.17%. Those are not matching boundary conditions: isolated CM roof displacement contains torsion; the loading pattern differs; and coupling beams share vertical/rocking freedoms with wall arms and columns. Eliminating these freedoms changes the condensed mechanisms.

A controlled calculation removes the coupling beams. Independently condensed wall and column matrices then add to the compatible complete stiffness within 2.92e-12, and predict/recover the same 98.02% wall share. Restoring the actual beams changes it to 93.17%. The mismatch is diagnosed rather than corrected by tuning stiffness. The retained one-floor HW3 stiffness comparison separately checks local section orientation and constitutive stiffness.

### Equilibrium, gravity and stability

Static reactions and the discrete-height resultant M/(VH) = 11/15 agree with the hand sums. Gravity reaction error is 1.29e-12 relative. Global gravity equilibrium does not require each connected-column axial force to equal the old isolated-support tributary value; beam compatibility redistributes member forces. CQC component maxima are not simultaneous load combinations.

The indicative P*q*corner-drift/V screen reaches 0.02596. It combines separate peak envelopes and is not a code stability coefficient or a P-Delta analysis. A geometric-stiffness rerun and verified load combination would settle the actual second-order contribution.
''')
    broken=sen['broken_model']
    sections.append('''## 6. Broken model: eliminate explanations, then repair

The deliberate change omits the 0.5 cracking factor, doubling both E and G, including arms, while mass, geometry and imposed static loads remain fixed. Before accepting a repair, the following hypotheses are tested against mass, topology, reactions and mechanics:

'''+table(['Hypothesis','Test / finding','Verdict'],[[x['hypothesis'],x['test']+'. '+x['finding'],x['verdict']]for x in broken['hypotheses']])+ '\n'+img('Missing cracking factor: predicted and observed scaling','Plan3_Broken_Model.png')+f'''
Maximum error in the period ratio 1/sqrt(2) is {broken['max_period_ratio_error']:.2e}; fixed-load drift is exactly half the corrected value. The broken model still has M/(VH) = {broken['M_over_VH']:.6f} and wall share {broken['wall_static_shear_share']:.4%}. Correcting the material factor restores both response size and the declared mechanism, rather than disguising the fault by changing mass or constraints. The correct baseline and broken outputs are retained independently.
''')
    comparison=[];differences=[]
    for x in results:
        s=x['spectrum']['CQC']['summary'];st=x['static']['zero']['quantities']['summary']
        comparison.append([x['building'].replace('_',' '),x['config']['storeys'],f'{x["modal"]["periods_s"][0]:.4f}',x['modal']['modes_to_90_percent_x'],f'{s["base_shear_kN"]:.1f}',f'{s["max_corner_drift_ratio"]*100:.4f}',f'{s["max_torsion_ratio"]:.3f}'])
        differences.append([x['building'].replace('_',' ')]+[f'{s[k]/st[k]-1:+.1%}'for k in('base_shear_kN','roof_CM_x_mm','max_corner_drift_ratio')])
    sections.append('''## 7. Generalisation: three declared buildings

'''+table(['Building','Storeys','T1 (s)','Modes to 90% x','CQC V (kN)','Drift (%)','Eta'],comparison)+'\n'+img('Same analysis procedure on three different declared buildings','Three_Building_Comparison.png')+'''
The second case is a fully specified original 24 x 18 m, eight-storey demonstrator: 600 mm square columns, 350 x 650 mm beams and four 6 m wall members forming an eccentric-core representation. It is not an observed building. Its first mode is y dominated, so the x-Rayleigh value 0.6886 s is compared with Tx = 0.6891 s, rather than global T1 = 0.8682 s. The global-period empirical screen remains an approximate review check, not a calibration target.

The third case uses the published [OpenSees RigidFrame3D benchmark](https://opensees.berkeley.edu/OpenSees/manuals/ExamplesManual/HTML/800.htm): three 3.6576 m storeys, a 6.096 m square plan, four corner columns and perimeter beams. Explicit column A/I/J and beam dimensions/torsion are retained in SI; beam bending is linearised and material/mass are course-normalised. It has no walls, explaining a longer period than the taller wall-rich Plan3. Its static M/(VH) matches the three-floor value 7/9. This is a public numerical benchmark, not its original nonlinear time-history response.

'''+table(['CQC versus static 0','V difference','Roof difference','Drift difference'],differences)+'''
For each building, differences above 10% arise from total-height static force shape versus signed multi-mode demand and different modal ordinates. Plan 3 has the strongest x-induced torsion. The demonstrator's core eccentricity is mainly along x, while x loading couples torsion through a y lever arm. The public frame is exactly symmetric: its nominal x torsion ratio is 1 and accidental offset produces torsion. Its repeated x/y modes are compared as subspaces, without perturbing the source geometry.

What generalised was the builder, mass assignment, signed quantities(), analyses and numerical verification. Source uncertainty remains explicit for the original image-derived plan and supplemental NIST study. In the exactly repeated public-frame pair, individual mode direction and SRSS values depend on the eigenbasis; grouped CQC is invariant. A small SRSS difference for one chosen basis does not validate SRSS for repeated modes.
''')
    sections.append('''## 8. Sensitivities, limitations and acceptance decisions

'''+table(['Sensitivity / limit','Observed impact','What would settle it'],[
        ['Arm stiffness 100 to 1000','Maximum Plan 3 static drift changes -0.173%; weaker factor 10 changes +1.600%','Keep convergence evidence; do not use an arbitrary arm factor'],
        ['Exact irregular-floor inertia','T1 changes from 0.38445 to 0.37790 s (-1.70%)','Confirm required inertia convention; exact legacy result retained'],
        ['True elastic q = 1 spectrum',f'CQC base shear is {sen["elastic_spectrum_q1"]["base_shear_ratio_to_design"]:.4f} times reduced-design demand','Confirm hazard and q convention; this is not ductility validation'],
        ['Uniform 0.5 cracking','Uniform scaling test gives sqrt(2) period change','Section/axial-load-specific stiffness and reinforcement data'],
        ['Rigid floors, no physical offsets','Changes torsion and joint compatibility','Membrane/shell-floor and verified-offset comparisons'],
        ['Fixed base and first-order elasticity','No foundation flexibility or nonlinear/geometric feedback','Soil/foundation data, P-Delta and capacity studies'],
        ['x-only excitation, no time history','No independent y demand or actual acceleration history','Additional directional/record analyses outside current scope'],
        ['Public-frame adaptation','Original beam nonlinearity and load/material values are not reproduced','Explicit source property mapping and course normalisation retained; NIST remains supplemental']])+'''
### Current judgement

The retained idealisation passes numerical consistency, force equilibrium, the one-floor hand benchmark and the controlled compatibility experiment. It supports a comparative explanation of periods, modal correlation, drift and torsion under the stated educational input. It does not establish site-specific hazard, reinforcement capacity, source geometry certainty or complete code compliance.

The requested complete [briefing and engineering judgement](HW4/Step_11_Briefing_and_Engineering_Judgement.md) are provided with AI assistance and actual timing disclosed. Independent student review/signoff is not fabricated. The original baseline is preserved; the following new experiment was predicted by the agent in commit d1a37b1 and mapped in 8976e29 before its first solve.

### Prospective mass-definition experiment
'''+table(['Quantity','8.75 kN/m2/g baseline','1 t/m2 new case','Prediction / judgement'],[
        ['Floor mass','164.666794 t','184.615000 t','Ratio 9.81/8.75 = 1.121143'],
        ['First period','0.384449 s','0.407070 s','All periods scale by sqrt(r) = 1.058840'],
        ['Static base shear','565.383 kN','633.876 kN','Same plateau; V scales by r'],
        ['Static roof displacement','3.989550 mm','4.472856 mm','Same K; displacement scales by r'],
        ['Mode shapes / participation','Original modes','Same physical shapes and fractions','Minimum MAC = 1; seven declared comparisons pass']])+'''
The mode normalisation changes with mass, not the physical shapes. Higher-mode periods move on the short-period branch, so CQC response is not assumed to be an exact global r multiple. This is genuine prospective agent workflow evidence, not a backdated claim of student authorship.
''')
    for x in results[1:]:
        name=x['building'];rows=x['modal']['rows'][:6]
        if x['modal']['modes_to_90_percent_x']>6:
            rows=rows[:5]+[x['modal']['rows'][x['modal']['modes_to_90_percent_x']-1]]
        sections.append(f'## Appendix A - {name.replace("_"," ")} details\n\n'+
            table(['Selected mode','Period (s)','Effective x mass','Cumulative x mass'],[[z['mode'],f'{z["period_s"]:.5f}',f'{z["effective_mass_x_fraction"]:.2%}',f'{z["cumulative_x_fraction"]:.2%}']for z in rows])+ '\n'+
            img('First three roof modes: arbitrary magnified amplitude',name+'_Roof_Modes.png')+'\n'+
            table(['Analysis','V (kN)','Roof (mm)','Drift (%)','Eta'],summary_rows(x))+'\n'+
            img('Same quantities: storey shear, corner drift and torsion',name+'_Response_Profiles.png'))
    sections.append('''## Appendix B - Evidence, workflow and reproduction

The original Step 09 review is retained in [the earlier continuous report](HW4_Step_09_Review_Report.md). Historical files remain evidence rather than competing current-status paragraphs in the body. The original student instruction, pre-solve proposal, failed attempts, numerical results and later revisions remain separate.

The [R2 report](HW4_Review_Report_R2.md), original figure directory and R2 PDF/ZIP remain preserved. NIST and the new mass case are supplemental studies, while the primary comparison is Plan3, the specified eccentric core, and the public OpenSees frame.

'''+table(['Evidence','Location / purpose'],[
        ['Student instruction / proposal','[Actual instruction](HW4/records/Step_00_Student_Instructions.md); [agent proposal and pre-solve predictions](HW4/records/Step_00_PreSolve_Briefing_Proposal.md)'],
        ['Connection / source audit','[Plan 3 input mapping](HW4/inputs/Plan3.json); [paired source hashes](HW4/records/Step_01_Inherited_Source_Hashes_R2.json)'],
        ['Primary result / same pipeline','[Plan 3 results](HW4/outputs/Plan3/results.json); [demonstrator](HW4/outputs/Eccentric_Core_Demonstrator/results.json); [public frame](HW4/outputs/OpenSees_Public_Frame/results.json)'],
        ['Independent numerical review','[Original 2037 checks](HW4/records/Step_05_Independent_Validation.json); [1048 new-case checks](HW4/records/Step_11_New_Cases_Independent_Validation.json); numerical agreement is not student signoff'],
        ['Actual hook rejection / repair','[Staged malformed and numerically corrupted fixtures](HW4/records/Step_05_Actual_Hook_Exercise.json); original index object restored'],
        ['Hand / mechanism benchmark','[Retained HW3 hand comparison and compatibility experiment](HW4/outputs/Plan3/Step_07_Compatibility_Diagnostic.json)'],
        ['Member demand / stability','[Detailed force and qualified stability readout](HW4/Step_07_Member_Forces_and_Stability.md)'],
        ['Readable history / iterations','[English Git history and patches](HW4/records/git_evidence/History_English.md); [actual iteration log](HW4/records/Iteration_Log.md)'],
        ['Briefing and judgement','[Complete AI-assisted text](HW4/Step_11_Briefing_and_Engineering_Judgement.md); [actual mass prediction comparison](HW4/outputs/Step_11_Mass_Prediction_Comparison.json)'],
        ['Source completeness','[Public frame source values](HW4/sources/OpenSees_Public_Frame_Parameters.json); [spectrum basis](HW4/records/Step_11_Spectrum_Basis.md)']])+'''
Use [the reproduction guide](HW4/README.md) and the actual runtime versions in [project verification](HW4/records/Step_08_Project_Verification.json). No API key or Git is needed to inspect retained calculations. Run numerical scripts in a separate copy to preserve original timestamps and evidence. No fresh model reading, student prediction or source survey is fabricated by replaying a script.

The report and figures are generated from the retained results.json files. The reading PDF embeds actual images and rendered tables; it is not a printout of Markdown syntax. Local Markdown links resolve in the repository; PDF evidence links point to the public HW4 branch for portability.

```text
python HW4/scripts/make_report.py
python HW4/scripts/render_report.py --revision R3
python HW4/scripts/verify_project.py
```

Rendering requires reportlab and pypdf in addition to the numerical environment. The bundled document runtime was used for the delivered reading edition; the tested numerical environment remains separately recorded. The [original assignment](HW4/sources/HW4_Assignment.md) controls the required deliverables.
''')
    text=(BREAK.join(sections)).replace('kN2','kN^2')
    (ROOT/'HW4_Final_Report.md').write_text(text+'\n',encoding='utf-8',newline='\n')
    with (HW/'outputs/Comparison_R3.csv').open('w',encoding='utf-8',newline='')as f:
        writer=csv.writer(f);writer.writerow(['building','analysis','base_shear_kN','roof_CM_x_mm','max_corner_drift_percent','max_torsion_ratio'])
        for case in results:
            for row in summary_rows(case):writer.writerow([case['building'],*row])
    print('Rebuilt current report with',len(sections),'planned sections/pages; old Step09 retained')


if __name__=='__main__':build_review_report()
