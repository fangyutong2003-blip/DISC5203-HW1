# DISC 5203 Homework 4 - Three-dimensional building earthquake response

**Student:** Fangyutong  
**Student ID:** 21353319  
**Prepared:** 30 November 2026  
**Status:** Agent-prepared English review draft; student briefing confirmation, source-spectrum review and personal verdict remain pending. Final due 3 December 2026.

This report extends the retained HW3 state rather than starting a new project. It contains actual continuous spatial OpenSees analyses, not a repetition of isolated floor springs. The original Plan 3 and two declared additional buildings use the same builder, signed post-processing and x-only earthquake procedures. No time-history, nonlinear capacity or verified site-hazard acceptance is claimed.

Start with the [actual student instruction](HW4/records/Step_00_Student_Instructions.md), [agent-authored pre-solve briefing/predictions](HW4/records/Step_00_PreSolve_Briefing_Proposal.md), [interpretation register](HW4/records/Step_00_Requirements_and_Ambiguities.md), [task status](HW4/records/Task_Status.md), [iteration log](HW4/records/Iteration_Log.md), and [pending human review](HW4/records/Student_Review_Pending.md). Student predictions or approval are not backdated.

## 1. Preserved inputs, briefing and modelling decisions

The assigned drawing remains Plan 3 (student-ID final digit 9). All nine column sections and twelve wall rectangles/centres come from the original HW3 record; the separate T9/T10 redesign is not silently substituted. HW2 supplies 25 labelled beams. D03 is split at the actual C1 support, yielding 26 beam segments per floor. A declared 0.45m endpoint association threshold reconciles the old beam grid and image-derived axes; one unsupported shared beam joint remains a joint rather than an invented column. [Input and full connection audit](HW4/inputs/Plan3.json) retain original coordinates and all decisions.

The floor footprint and CM are reused without image re-extraction. O1/O2 remain void; S1 is a separately retained equivalent-horizontal mass zone. Prescribed floor mass stays 8.75 kN/m2 divided by 9.81, with no second addition of vertical-member mass. The primary polar inertia uses the assignment bounding-box formula; exact inherited irregular-floor inertia is separately tested.

| Decision | Primary model |
|---|---|
| Storeys and elevation | 5 at 3m; roof 15m |
| CM (m) | (4.963771,8.326083) |
| Mass | 164.666794 t/floor; 823.333970 t total |
| Polar inertia | 7421.669632t m2/floor; exact legacy 6416.764916 |
| Material | E=30e6 kN/m2, Poisson ratio 0.2; both E and G multiplied by 0.5 |
| Frames | elasticBeamColumn, inherited sections, no physical rigid offsets |
| Walls | One continuous ElasticTimoshenkoBeam segment per wall per storey; Av=5A/6 |
| Section axes | Local x vertical; local y along wall length; Iz strong, Iy weak |
| Intrinsic torsion | Positive rectangular Saint-Venant J; explicitly added to legacy zero-J convention |
| Wall connections | Four stiff elastic arms per wall/floor; nominal stiffness factor 100 |
| Floors and supports | Explicit rigidDiaphragm and Transformation; fixed ground bases |
| Mass assignment | One ops.mass call per CM master; translations ux,uy and rotational inertia rz |
| Size | 424 nodes, 475 elements; 1065 FE equations |
| Dynamic coordinates | 15 inertial coordinates; 1050additional massless equations |

The massless structural vertical displacements and rocking rotations remain free. Removing them merely to obtain 15 total FE equations would suppress frame bending and column axial overturning. Floor masters alone have uz,rx,ry fixed. There are no rigidLink chains: every structural floor node is slave to only its diaphragm, never retained by a second MP constraint. Mass entries are assembled once; the actual master vectors and element counts are retained in results.json.

![Actual Plan3 spatial model](HW4/outputs/figures/Plan3_3D_Model.png)

The [builder](HW4/scripts/model_3d.py), [input preparation](HW4/scripts/prepare_inputs.py) and [source-byte receipts](HW4/records/Step_01_Inherited_Source_Hashes.json) show the briefing-to-code mapping. [Paired EOL hashes](HW4/records/Step_01_Inherited_Source_Hashes_R2.json) distinguish Git line-ending conversion from source edits.

## 2. Hand expectations before the solve

The pre-solve proposal was committed before the first assigned-building solve. It is agent-authored, not claimed as handwritten or signed student work. For equal floor masses at 3,6,9,12,15m, Fi=V[1,2,3,4,5]/15 and storey shears=V[15,14,12,9,5]/15. The resultant height is 11m, so M/(VH)=11/15. Equal forces at five discrete floors give 0.6, whereas continuous uniform loading gives 0.5. A roof-only load gives 1.

Period screening uses CtH^0.75 with Ct=0.05 and 0.075. The coupled Rayleigh quotient is TR=2pi sqrt(q^T Mq/(f^T q)); q includes ux,uy and rotation and f includes torque work. A scalar x-only numerator that omits rotation is not this check. An x-load quotient is compared with the participating x mode, not automatically a y-dominated global first mode.

| Building | Empirical walls/frame screens(s) | Global T1(s) | Dominant x-mode T(s) | Coupled Rayleigh(s) | Rayleigh / Tx -1 | M/(VH), hand / FE |
|---|---:|---:|---:|---:|---:|---:|
| Plan 3 | 0.3811/0.5716 | 0.3844 | 0.3844 | 0.3704 | -3.66% | 0.733333/0.733333 |
| Eccentric_Core_Demonstrator | 0.5422/0.8132 | 0.8682 | 0.6891 | 0.6886 | -0.07% | 0.708333/0.708333 |
| NIST_Conditional | 0.3811/0.5716 | 0.5760 | 0.5729 | 0.5727 | -0.03% | 0.733333/0.733333 |

The eight-storey demonstrator has a y-dominated first mode; its x-Rayleigh estimate differs from global T1 by 20.7%, but agrees with its dominant x mode within 0.1%. Calling that a failed 10% x-period check would compare different mechanisms. Its global first period and the NIST period fall outside the empirical screens; those empirical formulas are not rigorous bounds. Their departures remain a review item, supported by direct FE/condensed eigen agreement and matched directional energy checks, not by tuning members to a target.

A stronger retained-hand check restores the original one-storey wall-only assumptions: predicted K=0.5K_HW3 plus sum(GJ/H) in the rotational diagonal. [Actual matched benchmark](HW4/outputs/Plan3/Step_07_Compatibility_Diagnostic.json) agrees within 1.17e-10 relative. Thus source geometry and local-axis stiffness are checked against the previous independent hand record, while the new multi-storey frame is kept distinct.

## 3. Earthquake definition and response methods

Only x ground excitation is applied. L10 and guidance Appendix A were not supplied. The present illustrative EC8-shaped type-1 B spectrum assumes ag=0.07g, S=1.2, TB=0.15s, TC=0.5s, TD=2s, beta=0.2 and 5% damping. Primary reduced design demand uses q=3; its plateau is 0.07g. This is an explicit educational assumption, not an authenticated Hong Kong site spectrum. A true elastic-q=1 sensitivity retains the same assumed hazard; its short-period branch is evaluated separately rather than multiplying every modal ordinate by 3.

Static V=Sd(Tx)Mtotal lambda with lambda=1, and Fi proportional to mi zi. Tx is the dominant x-effective-mass mode, addressing the brief's x-only requirement; the global first mode may instead be y dominated. This convention is explicit rather than hiding the brief's ambiguous T1 wording. Static cases use accidental y offsets 0,+0.05By,-0.05By and additional torque Tz=-ea Fx. Inherent eccentricity is already present; it is never applied a second time at CM.

The 15(24 for the eight-storey case) inertial modes come from actual FE unit-load flexibility and condensation of massless freedoms. Six direct OpenSees eigenmodes independently match. Each mode has signed equivalent force f_r=M phi_r Gamma_r Sd(Tr); its actual FE response is recovered before combination. Independent actual OpenSees responseSpectrumAnalysis commands corroborate the first six modal displacements.

For scalar response R, CQC gives sqrt(sum_i sum_j rho_ij Ri Rj), with equal 5% damping; SRSS uses the identity correlation matrix. A y/torsional-dominant mode with nonzero x participation remains included. Raw unscaled mode shapes are not an extra physical response. No time-history analysis is performed.

## 4. Modes and effective x mass

![Effective mass completeness](HW4/outputs/figures/Three_Building_Mass_Convergence.png)

### Plan 3

Modes required to reach 90% x mass: **6**. All 15 inertial modes are retained. Full cumulative x mass=1.000000000.

| Mode | T(s) | Effective x mass | Cumulative x | Effective y mass | Kinetic dominant coordinate |
|---|---:|---:|---:|---:|---|
| 1 | 0.38445 | 50.323% | 50.323% | 1.982% | x |
| 2 | 0.36168 | 4.496% | 54.820% | 71.060% | y |
| 3 | 0.31810 | 20.161% | 74.980% | 3.179% | torsion |
| 4 | 0.10463 | 6.901% | 81.882% | 2.237% | x |
| 5 | 0.09869 | 2.622% | 84.503% | 12.884% | y |
| 6 | 0.08468 | 6.715% | 91.218% | 0.482% | torsion |
| 7 | 0.04947 | 1.529% | 92.748% | 2.143% | y |
| 8 | 0.04705 | 1.668% | 94.415% | 3.217% | y |
| 9 | 0.03957 | 2.640% | 97.055% | 0.088% | torsion |
| 10 | 0.03136 | 0.240% | 97.296% | 1.602% | y |
| 11 | 0.02985 | 1.073% | 98.368% | 0.557% | x |
| 12 | 0.02503 | 1.049% | 99.417% | 0.025% | torsion |
| 13 | 0.02440 | 0.022% | 99.439% | 0.466% | y |
| 14 | 0.02305 | 0.308% | 99.747% | 0.074% | x |
| 15 | 0.01939 | 0.253% | 100.000% | 0.003% | torsion |

![Plan3 first three roof modes](HW4/outputs/figures/Plan3_Roof_Modes.png)

### Eccentric_Core_Demonstrator

Modes required to reach 90% x mass: **9**. All 24 inertial modes are retained. Full cumulative x mass=1.000000000.

| Mode | T(s) | Effective x mass | Cumulative x | Effective y mass | Kinetic dominant coordinate |
|---|---:|---:|---:|---:|---|
| 1 | 0.86819 | 0.071% | 0.071% | 44.455% | y |
| 2 | 0.68909 | 70.080% | 70.150% | 0.082% | x |
| 3 | 0.58439 | 0.702% | 70.853% | 27.248% | torsion |
| 4 | 0.25838 | 0.001% | 70.854% | 7.294% | torsion |
| 5 | 0.16877 | 18.037% | 88.891% | 0.013% | x |
| 6 | 0.13926 | 0.020% | 88.911% | 6.835% | y |
| 7 | 0.13381 | 0.000% | 88.912% | 5.620% | torsion |
| 8 | 0.08665 | 0.000% | 88.912% | 0.985% | torsion |
| 9 | 0.07711 | 6.296% | 95.207% | 0.001% | x |
| 10 | 0.06330 | 0.000% | 95.207% | 1.738% | torsion |
| 11 | 0.06251 | 0.001% | 95.209% | 2.525% | y |
| 12 | 0.05008 | 0.000% | 95.209% | 0.332% | torsion |
| 13 | 0.04851 | 2.693% | 97.902% | 0.000% | x |
| 14 | 0.04238 | 0.000% | 97.902% | 0.165% | torsion |
| 15 | 0.03928 | 0.000% | 97.902% | 1.534% | y |
| 16 | 0.03826 | 0.000% | 97.902% | 0.025% | torsion |
| 17 | 0.03583 | 1.232% | 99.133% | 0.000% | x |
| 18 | 0.02921 | 0.571% | 99.705% | 0.001% | x |
| 19 | 0.02903 | 0.001% | 99.705% | 0.683% | y |
| 20 | 0.02550 | 0.236% | 99.941% | 0.000% | x |
| 21 | 0.02371 | 0.000% | 99.941% | 0.309% | y |
| 22 | 0.02356 | 0.059% | 100.000% | 0.000% | x |
| 23 | 0.02075 | 0.000% | 100.000% | 0.123% | y |
| 24 | 0.01921 | 0.000% | 100.000% | 0.030% | y |

![Eccentric_Core_Demonstrator first three roof modes](HW4/outputs/figures/Eccentric_Core_Demonstrator_Roof_Modes.png)

### NIST_Conditional

Modes required to reach 90% x mass: **5**. All 15 inertial modes are retained. Full cumulative x mass=1.000000000.

| Mode | T(s) | Effective x mass | Cumulative x | Effective y mass | Kinetic dominant coordinate |
|---|---:|---:|---:|---:|---|
| 1 | 0.57602 | 0.084% | 0.084% | 73.556% | y |
| 2 | 0.57287 | 73.575% | 73.659% | 0.084% | x |
| 3 | 0.35728 | 0.000% | 73.659% | 0.000% | torsion |
| 4 | 0.14343 | 0.004% | 73.663% | 20.006% | y |
| 5 | 0.14279 | 20.007% | 93.670% | 0.004% | x |
| 6 | 0.08646 | 0.000% | 93.670% | 0.000% | torsion |
| 7 | 0.07145 | 0.000% | 93.670% | 4.594% | y |
| 8 | 0.07119 | 4.580% | 98.251% | 0.000% | x |
| 9 | 0.05022 | 0.000% | 98.251% | 1.425% | y |
| 10 | 0.05007 | 1.420% | 99.670% | 0.000% | x |
| 11 | 0.04298 | 0.000% | 99.670% | 0.000% | torsion |
| 12 | 0.04154 | 0.000% | 99.670% | 0.331% | y |
| 13 | 0.04144 | 0.330% | 100.000% | 0.000% | x |
| 14 | 0.03048 | 0.000% | 100.000% | 0.000% | torsion |
| 15 | 0.02548 | 0.000% | 100.000% | 0.000% | torsion |

![NIST_Conditional first three roof modes](HW4/outputs/figures/NIST_Conditional_Roof_Modes.png)

## 5. Two responses, read identically

Displacements below are raw elastic FE responses to q=3 reduced design forces. They are not unreduced elastic hazard response or a nonlinear displacement prediction. q-scaled displacement estimates and damage-reduction nu=0.5 are labelled separately in the JSON; no capacity acceptance is inferred. Torsion ratio uses nonnegative edge drift envelopes at the same storey, eta=2Dmax/(Dedge 1+Dedge 2). For spectrum cases this is an envelope diagnostic, not a simultaneous deformed shape.

### Plan 3 response comparison

| Analysis | V(kN) | Roof CM x(mm) | Maximum corner drift(%) | Governing storey | Maximum eta |
|---|---:|---:|---:|---:|---:|
| Static 0 | 565.383 | 3.9896 | 0.03945 | 3 | 1.2865 |
| Static +5% | 565.383 | 3.8995 | 0.03250 | 3 | 1.0564 |
| Static -5% | 565.383 | 4.0796 | 0.04639 | 3 | 1.5129 |
| Spectrum CQC | 355.787 | 2.6752 | 0.03674 | 3 | 1.3165 |
| Spectrum SRSS | 312.515 | 2.4047 | 0.03763 | 3 | 1.3219 |

![Plan3 response profiles](HW4/outputs/figures/Plan3_Response_Profiles.png)

| Difference relative to comparator | V | Roof CM x | Maximum drift | Maximum eta |
|---|---:|---:|---:|---:|
| CQC / static 0 -1 | **-37.07%** | **-32.95%** | -6.86% | 2.33% |
| CQC / SRSS -1 | **13.85%** | **11.25%** | -2.36% | -0.41% |
| Static+5% / static 0 -1 | -0.00% | -2.26% | **-17.61%** | **-17.89%** |
| Static-5% / static 0 -1 | 0.00% | 2.26% | **17.61%** | **17.60%** |

Bold differences exceed 10%. Static versus spectrum differences arise from a single height-force shape versus signed multi-mode responses with distinct modal ordinates; the building is unchanged. Accidental-offset differences arise from the added torque, with the same total shear. CQC versus SRSS differences reflect correlation, which can increase or reduce individual scalar combinations because signed modal components differ. They are not a material or geometry change.

### Eccentric_Core_Demonstrator response comparison

| Analysis | V(kN) | Roof CM x(mm) | Maximum corner drift(%) | Governing storey | Maximum eta |
|---|---:|---:|---:|---:|---:|
| Static 0 | 1535.946 | 11.1522 | 0.05694 | 5 | 1.0131 |
| Static +5% | 1535.946 | 11.1414 | 0.06172 | 5 | 1.1644 |
| Static -5% | 1535.946 | 11.1630 | 0.06293 | 5 | 1.1734 |
| Spectrum CQC | 1155.612 | 8.3985 | 0.04582 | 5 | 1.0973 |
| Spectrum SRSS | 1149.807 | 8.3797 | 0.04660 | 5 | 1.1259 |

![Eccentric_Core_Demonstrator response profiles](HW4/outputs/figures/Eccentric_Core_Demonstrator_Response_Profiles.png)

| Difference relative to comparator | V | Roof CM x | Maximum drift | Maximum eta |
|---|---:|---:|---:|---:|
| CQC / static 0 -1 | **-24.76%** | **-24.69%** | **-19.53%** | 8.31% |
| CQC / SRSS -1 | 0.50% | 0.22% | -1.68% | -2.54% |
| Static+5% / static 0 -1 | 0.00% | -0.10% | 8.39% | **14.93%** |
| Static-5% / static 0 -1 | 0.00% | 0.10% | **10.51%** | **15.82%** |

Bold differences exceed 10%. Static versus spectrum differences arise from a single height-force shape versus signed multi-mode responses with distinct modal ordinates; the building is unchanged. Accidental-offset differences arise from the added torque, with the same total shear. CQC versus SRSS differences reflect correlation, which can increase or reduce individual scalar combinations because signed modal components differ. They are not a material or geometry change.

### NIST_Conditional response comparison

| Analysis | V(kN) | Roof CM x(mm) | Maximum corner drift(%) | Governing storey | Maximum eta |
|---|---:|---:|---:|---:|---:|
| Static 0 | 3575.848 | 8.7258 | 0.07050 | 4 | 1.0001 |
| Static +5% | 3575.848 | 8.7257 | 0.07467 | 4 | 1.0607 |
| Static -5% | 3575.848 | 8.7259 | 0.07468 | 4 | 1.0609 |
| Spectrum CQC | 2766.057 | 6.8371 | 0.05607 | 4 | 1.0001 |
| Spectrum SRSS | 2758.943 | 6.8299 | 0.05603 | 4 | 1.0002 |

![NIST_Conditional response profiles](HW4/outputs/figures/NIST_Conditional_Response_Profiles.png)

| Difference relative to comparator | V | Roof CM x | Maximum drift | Maximum eta |
|---|---:|---:|---:|---:|
| CQC / static 0 -1 | **-22.65%** | **-21.65%** | **-20.47%** | 0.00% |
| CQC / SRSS -1 | 0.26% | 0.10% | 0.08% | -0.00% |
| Static+5% / static 0 -1 | -0.00% | -0.00% | 5.92% | 6.05% |
| Static-5% / static 0 -1 | -0.00% | 0.00% | 5.93% | 6.07% |

Bold differences exceed 10%. Static versus spectrum differences arise from a single height-force shape versus signed multi-mode responses with distinct modal ordinates; the building is unchanged. Accidental-offset differences arise from the added torque, with the same total shear. CQC versus SRSS differences reflect correlation, which can increase or reduce individual scalar combinations because signed modal components differ. They are not a material or geometry change.

### The force-first shortcut and eight quantities

| Building | Correct CQC V(kN) | Wrong force-first V(kN) | Actual overestimate |
|---|---:|---:|---:|
| Plan 3 | 355.787 | 417.385 | 17.31% |
| Eccentric_Core_Demonstrator | 1155.612 | 1616.064 | 39.84% |
| NIST_Conditional | 2766.057 | 3511.780 | 26.96% |

The lecture's29% is its own ten-storey result. The shortcut loses cancellation when higher-mode floor forces reverse sign. Correct storey shear and overturning are calculated signed per mode before combination. The same rule applies to corner drift, not a subtraction of separately combined floor-displacement envelopes.

| Critical quantity | Static readout | Spectrum readout |
|---|---|---|
| 1 Periods/modes | Full building modal setup, table above | Same modes and per-mode spectrum ordinates |
| 2 Effective mass | Modal table and total mass | 90% x criterion; all inertial modes retained |
| 3 Base shear/overturning | Reaction sum including axial lever arms; full case JSON | Signed per-mode reaction quantities then CQC/SRSS |
| 4 Storey shear/split | Each storey cut, wall/column end-force sums | Same per-mode cuts; group peaks not additive |
| 5 Interstorey drift | Actual outer-plan corners, difference before envelope | Signed corner differences per mode then combination |
| 6 Torsion ratio | Two transverse edge drift envelopes, same storey/case | Ratio formed after scalar CQC/SRSS, not combined modal ratios |
| 7 Floor acceleration | Excluded by no-time-history assignment scope | No actual floor-acceleration history claimed |
| 8 Member forces | Global wall-base actions and perimeter-column axial | Individual component peaks, nonconcurrent; linked schedules |

[Explicit representative wall-base moment, C5/perimeter-column axial and qualified stability readout](HW4/Step_07_Member_Forces_and_Stability.md) supplements the full JSON schedules. Gravity is a separate actual linear nodal-load case. Its global reactions close; this does not turn the first-order lateral model into a P-Delta analysis.

## 6. Wall/frame sharing and independent mechanical judgement

| Building | Isolated roof-compliance wall estimate | Connected static wall share | CQC wall peak / total peak | Gravity relative error |
|---|---:|---:|---:|---:|
| Plan 3 | 66.867% | 93.171% | 93.200% | 1.28e-12 |
| Eccentric_Core_Demonstrator | 48.288% | 83.032% | 83.279% | 4.49e-14 |
| NIST_Conditional | 77.410% | 85.813% | 85.897% | 7.46e-16 |

The scalar estimate (1/delta_wall)/[(1/delta_wall)+(1/delta_frame)] is reported as an explicit nonmatch, not a passed full-building prediction. Isolated CM roof compliance includes torsion and a different height force pattern; connected beams also share massless rocking/vertical freedoms with walls and columns. Condensation and addition of subsystem stiffness do not generally commute.

A controlled no-beam experiment provides a matched mechanical check: independently condensed wall and column matrices add to the compatible full model within 2.92e-12. Predicted and actual wall share both equal 98.0176%; adding the real connecting beams changes the primary static wall share to 93.1711%. The [retained calculation](HW4/outputs/Plan3/Step_07_Compatibility_Diagnostic.json) distinguishes this compatibility result from the unmatched 66.8672% isolated scalar estimate. No stiffness was tuned to repair the mismatch.

CQC group maxima need not sum to total CQC shear. Equilibrium is checked on signed individual modes; percentages of separately combined group peaks are not a force-balanced pie chart.

## 7. Deliberately broken model and repair

The deliberate fault omits the 0.5 cracking factor, doubling E and G everywhere, including artificial arms, with mass/geometry/load fixed. This predicts every period divided bysqrt(2), every fixed-load displacement halved, and unchanged normalised mechanical load split. The actual broken model is retained separately from the correct baseline.

| Hypothesis | Cheap test | Actual finding | Verdict |
|---|---|---|---|
| Wrong mass units | Compare total master mass before/after | Identical 823.333970t and same inertia | rejected |
| Wrong geometry/height | Compare fixed input and element topology | Same dimensions and node/element counts | rejected |
| Nested MP constraint | Inspect one diaphragm per slave, no rigidLink chains | Same valid Transformation topology | rejected |
| Wrong load resultant | Hand M/(VH)=11/15 and signed reactions | Unchanged correct resultant and equilibrium | rejected |
| Wrong wall/frame mechanics | Compare wall share under same fixed load | Uniform scaling preserves the repaired baseline share | not this |
| Missing cracked stiffness factor | Check actual E,G and uniform period/displacement ratios | Both stiffnesses doubled; all T divide bysqrt 2 and displacements halve | found |

Maximum period-ratio error versus 1/sqrt(2)=8.33e-15; fixed-load drift ratio=0.500000; M/(VH)=0.733333; wall share=0.931711. The fix restores the declared material factor rather than changing mass or constraints to manufacture the period.

![Broken model and predicted scaling](HW4/outputs/figures/Plan3_Broken_Model.png)

## 8. Sensitivities and what this model cannot settle

| Building | Arm 100 to 1000 drift change | Arm 10 versus 100 drift change | Direct spectrum maximum displacement error |
|---|---:|---:|---:|
| Plan 3 | -0.173% | 1.600% | 5.82e-12 |
| Eccentric_Core_Demonstrator | -0.000% | 0.000% | 1.81e-11 |
| NIST_Conditional | -0.000% | 0.000% | 3.21e-09 |

The 100-to 1000 arm refinement is below 1% for all buildings; the weaker Plan 3 arm 10 changes drift by 1.6%, so arbitrary arm factors are not interchangeable. Exact inherited polar inertia, true elastic-q=1 response, modal truncation and assumed NIST sections remain in each results.json sensitivity block. All inertial modes are used even when 90% is reached earlier.

| Assumption / limitation | What changes | What would settle it |
|---|---|---|
| Uniform 0.5 cracking | Periods, spectrum ordinates and displacement | Section/axial-load-specific cracked stiffness; full uniform-factor test retained |
| Rigid floors | Translation-torsion coupling and eta | Slab membrane stiffness or shell-floor comparison |
| Bounding-box inertia | Rotational mass and coupled modes | Exact mass integration; legacy-inertia sensitivity retained |
| No physical offsets, approximate wall returns | Frame/wall joint stiffness | Verified CAD/joint dimensions and offset sensitivity |
| Fixed base | Lower flexibility than soil/foundation system | Foundation/soil spring model and source properties |
| Elastic materials, q=3 design forces | No yielding or demonstrated ductility | Reinforcement/capacity and nonlinear study; true q=1 spectrum sensitivity does not establish capacity |
| Assumed site spectrum | Absolute demand levels | L10 Appendix A and an authorised hazard/code basis; no certified HK hazard asserted |
| First-order gravity and lateral solves | No geometric-stiffness feedback | P-Delta run and qualified stability coefficient; envelope screen is illustrative |
| x-only earthquake | No independent y-direction design demand | Separate y excitation and justified directional combination |
| No time history | No actual floor-acceleration history or record-specific simultaneous peaks | Selected/scaled records and time-history analysis |
| NIST assumed sections and 21/25 discrepancy | Periods, sharing, source credibility | Verified source model/sections; current comparative idealisation remains conditional |

## 9. Generalisation across three buildings

The second case is an original fully specified 24x18m eight-storey demonstrator with 600 mm square columns,350x650 mm beams and four 6m rectangular wall members at an eccentric core position. It is not presented as an observed building. The NIST case reuses the public [NIST Technical Note2351, Figure2](https://nvlpubs.nist.gov/nistpubs/TechnicalNotes/NIST.TN.2351.pdf), its retained source hashes and HW3 measurements. It is a five-storey course idealisation:21 visible column points, assumed 600 mm columns/350x650 mm beams,250 mm nominal walls, not a reproduction of the original building design.

![Three-building comparison](HW4/outputs/figures/Three_Building_Comparison.png)

Plan 3 is the most torsionally irregular for this x-only input: its CQC maximum eta=1.3165 exceeds 1.2. Under adverse accidental eccentricity the static maximum eta reaches 1.5129, exceeding the 1.4 extreme threshold; the classification is case-dependent. The eccentric-core demonstrator is longer-period but its core eccentricity is mainly along x; x excitation creates torsion through a y lever arm, so eccentric distance alone does not rank x torsion. The NIST plan is nominally close to symmetric, but tiny residual torsion is below the precision justified by its schematic geometry. Its column/beam and wall-section sensitivities must be read before transferring that finding to a real building.

Assembly, mass assignment, signed response recovery and numerical checks generalised unchanged. Source certainty did not: the original demonstrator is specified by definition, whereas NIST missing information remains assumptions. Changes in storey count, plan size, frame/core balance and modal separation explain the different periods, drift and CQC/SRSS behaviour; no per-building solver tuning was performed.

## 10. Workflow evidence, reproduction and pending judgement

The [independent reviewer](HW4/scripts/independent_checks.py) recomputes modal algebra, spectral ordinates, corner differences and signed equilibrium without importing production quantities or combination functions. [Actual audit](HW4/records/Step_05_Independent_Validation.json):602 Plan 3,833 demonstrator and 602 NIST checks passed. These 2037 numerical checks do not authenticate source geometry or replace student review.

The actual [.githooks/pre-commit](.githooks/pre-commit) runs English/JSON/syntax checks and independently validates staged HW4 numerical data. [Actual exercise](HW4/records/Step_05_Actual_Hook_Exercise.json) rejected malformed JSON and a valid JSON result with deliberately corrupted staged layer shear while working data stayed correct; restoring the exact index object passed. [Readable Git history](HW4/records/git_evidence/History_English.md) and source patches let a reviewer inspect process without installing Git.

Reproduction instructions and dependency versions: [HW4 README](HW4/README.md), [requirements](HW4/requirements.txt), [project verification](HW4/records/Step_08_Project_Verification.json). Run response.py, sensitivities.py, member_readout.py, compatibility_diagnostic.py, make_report.py and verify_project.py from the repository root using the documented Python environment. Every numerical figure above reads only each building results.json. All original reports, failed attempt logs, raw member responses and later revisions remain retained.

Technical command references: [OpenSees rigid diaphragm](https://opensees.github.io/OpenSeesDocumentation/user/manual/model/mp_constraint/rigidDiaphragm.html), [response-spectrum command](https://opensees.github.io/OpenSeesDocumentation/user/manual/analysis/responseSpectrumAnalysis.html), [Timoshenko beam](https://openseespydoc.readthedocs.io/en/latest/src/ElasticTimoshenkoBeam.html).

**Pending human verdict:** the student must review the briefing/connection map, provide or confirm the course spectrum basis, read the actual report and explain the numerical differences. No student signature or personal prediction has been invented. An [unrun prospective mass-revision template](HW4/records/Student_Prospective_Revision_Template.md) preserves a genuine opportunity for a student-authored prediction before a later new solve. The current computational draft is not an LMS submission, design certification or blanket rubric-compliance claim.
