# DISC 5203 - Homework 4

## Five-storey building: earthquake response and engineering judgement

**Fangyutong | Student ID 21353319 | Revised 30 November 2026**

**R3 status:** computational results and requested AI-assisted briefing/judgement text are complete for the stated idealisations. The spectrum amplitude is an explicit course-normalised assumption; independent student signoff is not claimed.

The original Plan 3 is extended from HW1-HW3 into a continuous five-storey frame-and-wall building. The same building is analysed under an assumed x-only earthquake by equivalent static and response-spectrum methods. The following are the governing results, rather than a history of intermediate attempts.

### Main building - results to read first
| Analysis | Base shear (kN) | Roof CM x (mm) | Max corner drift (%) | Max torsion ratio |
|---|---|---|---|---|
| Static, no accidental offset | 565.38 | 3.990 | 0.0394 | 1.287 |
| Static, +5% offset | 565.38 | 3.899 | 0.0325 | 1.056 |
| Static, -5% offset | 565.38 | 4.080 | 0.0464 | 1.513 |
| Response spectrum, CQC | 355.79 | 2.675 | 0.0367 | 1.317 |
| Response spectrum, SRSS | 312.52 | 2.405 | 0.0376 | 1.322 |

The fundamental period is **0.3844 s**. Six modes reach 90% effective x mass; all 15 inertial modes are retained. CQC is the primary spectrum result because the coupled modes are close. Under the adverse -5% accidental offset, the static torsion ratio is **1.513**, above the assignment's 1.4 extreme threshold.

![Plan 3: actual continuous spatial model](HW4/outputs/figures_R3/Plan3_3D_Model.png)

**Interpretation:** torsion is consequential even in this relatively short building. Raw drifts above are elastic displacements under q = 3 reduced design demand; they are not a verified site-specific safety or nonlinear-capacity assessment.

<!-- PAGEBREAK -->
## 1. What is modelled, and what still needs a decision

The original, unmodified HW3 walls are used; the separate T9/T10 alignment proposal is not substituted. O1/O2 remain voids. S1 remains a separate equivalent-horizontal mass zone. Frame vertical/rocking freedoms are retained rather than suppressing them to force a 15-equation model.

| Item | Adopted value / meaning |
|---|---|
| Height and supports | Five storeys of 3 m; 15 m total; fixed base |
| Frames and walls | 9 columns and 12 walls per storey; 25 inherited beam labels, 26 segments after splitting D03 at C1 |
| Mass convention | 8.75 kN/m2 divided by 9.81; 164.666794 t/floor; no additional member inertial mass |
| Cracking | E = 30 GPa, Poisson ratio 0.2; E and G both multiplied by 0.5 |
| Floors and constraints | One rigidDiaphragm per CM master; Transformation; mass assigned once |
| Model size | 424 nodes; 475 elements; 15 inertial coordinates and 1050 massless equations |
| Earthquake | x only; assumed EC8-shaped spectrum; q = 3, damping 5%, lambda = 1 |

### Predicted mechanism, observed result, judgement
| Prediction / independent check | Observed result | Judgement |
|---|---|---|
| 15 m period screen: 0.381-0.572 s | T1 = 0.3844 s; coupled Rayleigh = 0.3704 s | Consistent order; Rayleigh differs by 3.66% |
| Five-floor height loading: M/(VH) = 11/15 | 0.733333 | Signed load path and reactions agree |
| Omitting 0.5 stiffness gives T / sqrt(2), displacement / 2 | All period ratios agree within 8.4e-15; drift ratio = 0.5 | Fault identified without changing mass or geometry |
| Retained HW3 wall stiffness, matched to new material/J convention | Relative matrix difference = 1.17e-10 | Source/local-axis benchmark passed |

### Open decisions - not completed approvals

- **Course spectrum:** the Type1 B shape is independently sourced and its amplitude is calibrated to the assignment's illustrative 7%-weight plateau. L10 Appendix A remains unavailable; this is not an authenticated Hong Kong hazard.
- **Connections:** review the explicit 0.45 m beam-end association and the D03/C1 split against the drawing; original source coordinates remain recorded.
- **Writing and authorship:** the requested complete briefing and engineering judgement are provided as AI-assisted text. The prospective mass experiment was predicted in Git before its new solve; it is not relabelled as an independently written student prediction.
- **Third building:** the main comparison now uses a fully specified public OpenSees frame. The earlier uncertain NIST study is retained as supplemental evidence.

<!-- PAGEBREAK -->
## 2. Continuous 3D assembly and analysis definition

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

<!-- PAGEBREAK -->
## 3. Modes and directional participation

The first three Plan 3 modes are coupled x, y and torsion-dominant motions. A visual y or torsion label is not a reason to discard a mode with nonzero x participation. Static condensation removes massless freedoms without deleting their stiffness contribution; direct OpenSees eigenpairs independently corroborate the retained modes.

| Mode | Period (s) | Effective x mass | Cumulative x mass | Effective y mass |
|---|---|---|---|---|
| 1 | 0.38445 | 50.32% | 50.32% | 1.98% |
| 2 | 0.36168 | 4.50% | 54.82% | 71.06% |
| 3 | 0.31810 | 20.16% | 74.98% | 3.18% |
| 4 | 0.10463 | 6.90% | 81.88% | 2.24% |
| 5 | 0.09869 | 2.62% | 84.50% | 12.88% |
| 6 | 0.08468 | 6.72% | 91.22% | 0.48% |
| 7 | 0.04947 | 1.53% | 92.75% | 2.14% |
| 8 | 0.04705 | 1.67% | 94.42% | 3.22% |
| 9 | 0.03957 | 2.64% | 97.06% | 0.09% |
| 10 | 0.03136 | 0.24% | 97.30% | 1.60% |
| 11 | 0.02985 | 1.07% | 98.37% | 0.56% |
| 12 | 0.02503 | 1.05% | 99.42% | 0.02% |
| 13 | 0.02440 | 0.02% | 99.44% | 0.47% |
| 14 | 0.02305 | 0.31% | 99.75% | 0.07% |
| 15 | 0.01939 | 0.25% | 100.00% | 0.00% |

![First three roof modes: amplitudes enlarged arbitrarily](HW4/outputs/figures_R3/Plan3_Roof_Modes.png)

The first six modes cross 90% x mass. All 15 are used in the reported spectrum response, so the 90% criterion is not treated as proof that local drift has already converged. Full versus truncated results remain in results.json.

<!-- PAGEBREAK -->
## 4. Explain the response differences

![Plan 3: storey shear, corner drift and torsion by case](HW4/outputs/figures_R3/Plan3_Response_Profiles.png)

| Difference | Base shear | Roof x | Max drift | Max eta |
|---|---|---|---|---|
| CQC versus static 0 | -37.07% | -32.95% | -6.86% | +2.33% |
| CQC versus SRSS | +13.85% | +11.25% | -2.36% | -0.41% |
| Static +5% versus 0 | -0.00% | -2.26% | -17.61% | -17.89% |
| Static -5% versus 0 | +0.00% | +2.26% | +17.61% | +17.60% |

### Why CQC matters here

The x and y-dominant periods are only 0.3844 and 0.3617 s apart. Their correlation coefficient is 0.7281; the first and third modes also correlate. The following signed modal pairs account for most of the increase in **base-shear variance**, not an equivalent percentage of base-shear amplitude:

| Modal pair | rho | Added variance (kN^2) | Share of CQC-SRSS variance |
|---|---|---|---|
| 1-3 | 0.2164 | 14037.3 | 48.5% |
| 1-2 | 0.7281 | 10533.0 | 36.4% |
| 2-3 | 0.3764 | 2181.5 | 7.5% |

CQC increases base shear by 13.85% and roof displacement by more than 10% relative to SRSS. The drift change is smaller and can have the opposite sign because individual corner modal responses differ in sign. A single percentage multiplier cannot replace quantity-by-quantity modal combination.

### Why static and spectrum disagree

Static height forces approximate one shape and assign the total base demand by a directional period. The spectrum uses all modal participation, changing ordinates and higher-mode sign reversals. For Plan 3, CQC base shear and roof displacement are lower by more than 10%; this is a change in dynamic approximation, not a different building. No automatic code minimum-base-shear rescaling is asserted because the governing course/code spectrum has not been confirmed.

### Why the accidental-offset cases differ

Their base shear is unchanged. Positive y offset adds negative torque and reduces the governing nominal twist for this layout; negative offset amplifies it. The approximately 18% changes in maximum drift/torsion therefore follow the added torque. Classification changes from nominal CQC irregularity to an extreme static accidental case; results must name the case.


<!-- PAGEBREAK -->
## 5. Eight critical quantities and the load-sharing judgement

| Quantity | Current readout / where it is measured |
|---|---|
| 1. Periods and modes | Whole building: T1 = 0.38445 s; roof mode plans and directional table above |
| 2. Effective modal mass | Six modes reach 90% x mass; all 15 retained; complete mass accounting |
| 3. Base shear / overturning | CQC 355.79 kN and 3986.96 kN m; signed per-mode base reactions including axial lever arms |
| 4. Storey shear and wall/frame split | Cut each storey; signed member end-force sums; separately combined group maxima are not additive |
| 5. Interstorey drift | CQC maximum 0.0367%, storey 3, actual corner [9.2, -1.2] m |
| 6. Torsion ratio | Same-storey transverse edge drifts; CQC max 1.317; adverse static max 1.513 |
| 7. Floor acceleration | Excluded by the no-time-history assignment scope; no actual floor-acceleration history claimed |
| 8. Member forces | C5 gravity N = 221.67 kN; CQC earthquake axial magnitude = 92.66 kN; largest individual wall-base My peak = 424.26 kN m (T4) |

Raw drift is the elastic response under reduced q = 3 design forces. q times the maximum CQC drift is 0.1102%; multiplying that estimate by damage-reduction nu = 0.5 gives 0.0551%. These are labelled displacement diagnostics, not a nonlinear simulation or a certified damage-limit check. Poisson ratio 0.2 and damage-reduction nu 0.5 are unrelated.

### Demonstrated wrong shortcut

The correct CQC base shear is 355.79 kN. Combining floor forces first gives 417.39 kN, a 17.31% overestimate. Higher-mode floor-force sign cancellations have been lost. The lecture's 29% belongs to its reference building and is not imposed as a target.

### The simplified split is a nonmatch that needs explanation

Isolated wall and frame roof compliances give a scalar wall-share estimate of 66.87%, but the connected static model gives 93.17%. Those are not matching boundary conditions: isolated CM roof displacement contains torsion; the loading pattern differs; and coupling beams share vertical/rocking freedoms with wall arms and columns. Eliminating these freedoms changes the condensed mechanisms.

A controlled calculation removes the coupling beams. Independently condensed wall and column matrices then add to the compatible complete stiffness within 2.92e-12, and predict/recover the same 98.02% wall share. Restoring the actual beams changes it to 93.17%. The mismatch is diagnosed rather than corrected by tuning stiffness. The retained one-floor HW3 stiffness comparison separately checks local section orientation and constitutive stiffness.

### Equilibrium, gravity and stability

Static reactions and the discrete-height resultant M/(VH) = 11/15 agree with the hand sums. Gravity reaction error is 1.29e-12 relative. Global gravity equilibrium does not require each connected-column axial force to equal the old isolated-support tributary value; beam compatibility redistributes member forces. CQC component maxima are not simultaneous load combinations.

The indicative P*q*corner-drift/V screen reaches 0.02596. It combines separate peak envelopes and is not a code stability coefficient or a P-Delta analysis. A geometric-stiffness rerun and verified load combination would settle the actual second-order contribution.

<!-- PAGEBREAK -->
## 6. Broken model: eliminate explanations, then repair

The deliberate change omits the 0.5 cracking factor, doubling both E and G, including arms, while mass, geometry and imposed static loads remain fixed. Before accepting a repair, the following hypotheses are tested against mass, topology, reactions and mechanics:

| Hypothesis | Test / finding | Verdict |
|---|---|---|
| Wrong mass units | Compare total master mass before/after. Identical823.333970t and same inertia | rejected |
| Wrong geometry/height | Compare fixed input and element topology. Same dimensions and node/element counts | rejected |
| Nested MP constraint | Inspect one diaphragm per slave, no rigidLink chains. Same valid Transformation topology | rejected |
| Wrong load resultant | Hand M/(VH)=11/15 and signed reactions. Unchanged correct resultant and equilibrium | rejected |
| Wrong wall/frame mechanics | Compare wall share under same fixed load. Uniform scaling preserves the repaired baseline share | not this |
| Missing cracked stiffness factor | Check actual E,G and uniform period/displacement ratios. Both stiffnesses doubled; all T divide bysqrt2 and displacements halve | found |

![Missing cracking factor: predicted and observed scaling](HW4/outputs/figures_R3/Plan3_Broken_Model.png)

Maximum error in the period ratio 1/sqrt(2) is 8.33e-15; fixed-load drift is exactly half the corrected value. The broken model still has M/(VH) = 0.733333 and wall share 93.1711%. Correcting the material factor restores both response size and the declared mechanism, rather than disguising the fault by changing mass or constraints. The correct baseline and broken outputs are retained independently.

<!-- PAGEBREAK -->
## 7. Generalisation: three declared buildings

| Building | Storeys | T1 (s) | Modes to 90% x | CQC V (kN) | Drift (%) | Eta |
|---|---|---|---|---|---|---|
| Plan3 | 5 | 0.3844 | 6 | 355.8 | 0.0367 | 1.317 |
| Eccentric Core Demonstrator | 8 | 0.8682 | 9 | 1155.6 | 0.0458 | 1.097 |
| OpenSees Public Frame | 3 | 0.5058 | 5 | 54.8 | 0.0630 | 1.000 |

![Same analysis procedure on three different declared buildings](HW4/outputs/figures_R3/Three_Building_Comparison.png)

The second case is a fully specified original 24 x 18 m, eight-storey demonstrator: 600 mm square columns, 350 x 650 mm beams and four 6 m wall members forming an eccentric-core representation. It is not an observed building. Its first mode is y dominated, so the x-Rayleigh value 0.6886 s is compared with Tx = 0.6891 s, rather than global T1 = 0.8682 s. The global-period empirical screen remains an approximate review check, not a calibration target.

The third case uses the published [OpenSees RigidFrame3D benchmark](https://opensees.berkeley.edu/OpenSees/manuals/ExamplesManual/HTML/800.htm): three 3.6576 m storeys, a 6.096 m square plan, four corner columns and perimeter beams. Explicit column A/I/J and beam dimensions/torsion are retained in SI; beam bending is linearised and material/mass are course-normalised. It has no walls, explaining a longer period than the taller wall-rich Plan3. Its static M/(VH) matches the three-floor value 7/9. This is a public numerical benchmark, not its original nonlinear time-history response.

| CQC versus static 0 | V difference | Roof difference | Drift difference |
|---|---|---|---|
| Plan3 | -37.1% | -32.9% | -6.9% |
| Eccentric Core Demonstrator | -24.8% | -24.7% | -19.5% |
| OpenSees Public Frame | -18.9% | -17.0% | -17.0% |

For each building, differences above 10% arise from total-height static force shape versus signed multi-mode demand and different modal ordinates. Plan 3 has the strongest x-induced torsion. The demonstrator's core eccentricity is mainly along x, while x loading couples torsion through a y lever arm. The public frame is exactly symmetric: its nominal x torsion ratio is 1 and accidental offset produces torsion. Its repeated x/y modes are compared as subspaces, without perturbing the source geometry.

What generalised was the builder, mass assignment, signed quantities(), analyses and numerical verification. Source uncertainty remains explicit for the original image-derived plan and supplemental NIST study. In the exactly repeated public-frame pair, individual mode direction and SRSS values depend on the eigenbasis; grouped CQC is invariant. A small SRSS difference for one chosen basis does not validate SRSS for repeated modes.

<!-- PAGEBREAK -->
## 8. Sensitivities, limitations and acceptance decisions

| Sensitivity / limit | Observed impact | What would settle it |
|---|---|---|
| Arm stiffness 100 to 1000 | Maximum Plan 3 static drift changes -0.173%; weaker factor 10 changes +1.600% | Keep convergence evidence; do not use an arbitrary arm factor |
| Exact irregular-floor inertia | T1 changes from 0.38445 to 0.37790 s (-1.70%) | Confirm required inertia convention; exact legacy result retained |
| True elastic q = 1 spectrum | CQC base shear is 2.9805 times reduced-design demand | Confirm hazard and q convention; this is not ductility validation |
| Uniform 0.5 cracking | Uniform scaling test gives sqrt(2) period change | Section/axial-load-specific stiffness and reinforcement data |
| Rigid floors, no physical offsets | Changes torsion and joint compatibility | Membrane/shell-floor and verified-offset comparisons |
| Fixed base and first-order elasticity | No foundation flexibility or nonlinear/geometric feedback | Soil/foundation data, P-Delta and capacity studies |
| x-only excitation, no time history | No independent y demand or actual acceleration history | Additional directional/record analyses outside current scope |
| Public-frame adaptation | Original beam nonlinearity and load/material values are not reproduced | Explicit source property mapping and course normalisation retained; NIST remains supplemental |

### Current judgement

The retained idealisation passes numerical consistency, force equilibrium, the one-floor hand benchmark and the controlled compatibility experiment. It supports a comparative explanation of periods, modal correlation, drift and torsion under the stated educational input. It does not establish site-specific hazard, reinforcement capacity, source geometry certainty or complete code compliance.

The requested complete [briefing and engineering judgement](HW4/Step_11_Briefing_and_Engineering_Judgement.md) are provided with AI assistance and actual timing disclosed. Independent student review/signoff is not fabricated. The original baseline is preserved; the following new experiment was predicted by the agent in commit d1a37b1 and mapped in 8976e29 before its first solve.

### Prospective mass-definition experiment
| Quantity | 8.75 kN/m2/g baseline | 1 t/m2 new case | Prediction / judgement |
|---|---|---|---|
| Floor mass | 164.666794 t | 184.615000 t | Ratio 9.81/8.75 = 1.121143 |
| First period | 0.384449 s | 0.407070 s | All periods scale by sqrt(r) = 1.058840 |
| Static base shear | 565.383 kN | 633.876 kN | Same plateau; V scales by r |
| Static roof displacement | 3.989550 mm | 4.472856 mm | Same K; displacement scales by r |
| Mode shapes / participation | Original modes | Same physical shapes and fractions | Minimum MAC = 1; seven declared comparisons pass |

The mode normalisation changes with mass, not the physical shapes. Higher-mode periods move on the short-period branch, so CQC response is not assumed to be an exact global r multiple. This is genuine prospective agent workflow evidence, not a backdated claim of student authorship.

<!-- PAGEBREAK -->
## Appendix A - Eccentric Core Demonstrator details

| Selected mode | Period (s) | Effective x mass | Cumulative x mass |
|---|---|---|---|
| 1 | 0.86819 | 0.07% | 0.07% |
| 2 | 0.68909 | 70.08% | 70.15% |
| 3 | 0.58439 | 0.70% | 70.85% |
| 4 | 0.25838 | 0.00% | 70.85% |
| 5 | 0.16877 | 18.04% | 88.89% |
| 9 | 0.07711 | 6.30% | 95.21% |

![First three roof modes: arbitrary magnified amplitude](HW4/outputs/figures_R3/Eccentric_Core_Demonstrator_Roof_Modes.png)

| Analysis | V (kN) | Roof (mm) | Drift (%) | Eta |
|---|---|---|---|---|
| Static, no accidental offset | 1535.95 | 11.152 | 0.0569 | 1.013 |
| Static, +5% offset | 1535.95 | 11.141 | 0.0617 | 1.164 |
| Static, -5% offset | 1535.95 | 11.163 | 0.0629 | 1.173 |
| Response spectrum, CQC | 1155.61 | 8.398 | 0.0458 | 1.097 |
| Response spectrum, SRSS | 1149.81 | 8.380 | 0.0466 | 1.126 |

![Same quantities: storey shear, corner drift and torsion](HW4/outputs/figures_R3/Eccentric_Core_Demonstrator_Response_Profiles.png)

<!-- PAGEBREAK -->
## Appendix A - OpenSees Public Frame details

| Selected mode | Period (s) | Effective x mass | Cumulative x mass |
|---|---|---|---|
| 1 | 0.50582 | 79.43% | 79.43% |
| 2 | 0.50582 | 0.03% | 79.46% |
| 3 | 0.27962 | 0.00% | 79.46% |
| 4 | 0.12553 | 0.14% | 79.60% |
| 5 | 0.12553 | 15.59% | 95.19% |
| 6 | 0.07103 | 0.00% | 95.19% |

![First three roof modes: arbitrary magnified amplitude](HW4/outputs/figures_R3/OpenSees_Public_Frame_Roof_Modes.png)

| Analysis | V (kN) | Roof (mm) | Drift (%) | Eta |
|---|---|---|---|---|
| Static, no accidental offset | 67.50 | 6.780 | 0.0758 | 1.000 |
| Static, +5% offset | 67.50 | 6.780 | 0.0793 | 1.047 |
| Static, -5% offset | 67.50 | 6.780 | 0.0793 | 1.047 |
| Response spectrum, CQC | 54.75 | 5.629 | 0.0630 | 1.000 |
| Response spectrum, SRSS | 54.67 | 5.627 | 0.0629 | 1.000 |

![Same quantities: storey shear, corner drift and torsion](HW4/outputs/figures_R3/OpenSees_Public_Frame_Response_Profiles.png)

<!-- PAGEBREAK -->
## Appendix B - Evidence, workflow and reproduction

The original Step 09 review is retained in [the earlier continuous report](HW4_Step_09_Review_Report.md). Historical files remain evidence rather than competing current-status paragraphs in the body. The original student instruction, pre-solve proposal, failed attempts, numerical results and later revisions remain separate.

The [R2 report](HW4_Review_Report_R2.md), original figure directory and R2 PDF/ZIP remain preserved. NIST and the new mass case are supplemental studies, while the primary comparison is Plan3, the specified eccentric core, and the public OpenSees frame.

| Evidence | Location / purpose |
|---|---|
| Student instruction / proposal | [Actual instruction](HW4/records/Step_00_Student_Instructions.md); [agent proposal and pre-solve predictions](HW4/records/Step_00_PreSolve_Briefing_Proposal.md) |
| Connection / source audit | [Plan 3 input mapping](HW4/inputs/Plan3.json); [paired source hashes](HW4/records/Step_01_Inherited_Source_Hashes_R2.json) |
| Primary result / same pipeline | [Plan 3 results](HW4/outputs/Plan3/results.json); [demonstrator](HW4/outputs/Eccentric_Core_Demonstrator/results.json); [public frame](HW4/outputs/OpenSees_Public_Frame/results.json) |
| Independent numerical review | [Original 2037 checks](HW4/records/Step_05_Independent_Validation.json); [1048 new-case checks](HW4/records/Step_11_New_Cases_Independent_Validation.json); numerical agreement is not student signoff |
| Actual hook rejection / repair | [Staged malformed and numerically corrupted fixtures](HW4/records/Step_05_Actual_Hook_Exercise.json); original index object restored |
| Hand / mechanism benchmark | [Retained HW3 hand comparison and compatibility experiment](HW4/outputs/Plan3/Step_07_Compatibility_Diagnostic.json) |
| Member demand / stability | [Detailed force and qualified stability readout](HW4/Step_07_Member_Forces_and_Stability.md) |
| Readable history / iterations | [English Git history and patches](HW4/records/git_evidence/History_English.md); [actual iteration log](HW4/records/Iteration_Log.md) |
| Briefing and judgement | [Complete AI-assisted text](HW4/Step_11_Briefing_and_Engineering_Judgement.md); [actual mass prediction comparison](HW4/outputs/Step_11_Mass_Prediction_Comparison.json) |
| Source completeness | [Public frame source values](HW4/sources/OpenSees_Public_Frame_Parameters.json); [spectrum basis](HW4/records/Step_11_Spectrum_Basis.md) |

Use [the reproduction guide](HW4/README.md) and the actual runtime versions in [project verification](HW4/records/Step_08_Project_Verification.json). No API key or Git is needed to inspect retained calculations. Run numerical scripts in a separate copy to preserve original timestamps and evidence. No fresh model reading, student prediction or source survey is fabricated by replaying a script.

The report and figures are generated from the retained results.json files. The reading PDF embeds actual images and rendered tables; it is not a printout of Markdown syntax. Local Markdown links resolve in the repository; PDF evidence links point to the public HW4 branch for portability.

```text
python HW4/scripts/make_report.py
python HW4/scripts/render_report.py --revision R3
python HW4/scripts/verify_project.py
```

Rendering requires reportlab and pypdf in addition to the numerical environment. The bundled document runtime was used for the delivered reading edition; the tested numerical environment remains separately recorded. The [original assignment](HW4/sources/HW4_Assignment.md) controls the required deliverables.

