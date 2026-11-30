# Agent-authored structural briefing proposal, before solving

Date: 2026-11-30. Status: executable agent proposal; not a student-signed briefing or prediction.

Build the original, unmodified Plan 3 from the retained HW3 element record, repeated at 3, 6, 9, 12 and 15 m above a fixed base. Retain the nine columns and twelve labelled rectangular walls, their image-derived coordinates and sections. Connect the retained HW2 beam census to the inherited structural axes using an explicit endpoint reconciliation record; split a beam where an actual column lies along it. Keep original source coordinates in the audit. The short unlabeled wall returns remain excluded. Do not replace the separate rectangular walls with an invented closed box core.

Use kN, m, s and tonnes. Concrete uncracked E=30e6 kN/m2, Poisson ratio 0.2; scale both E and G by 0.5 for every real member. Use elasticBeamColumn for frames and one ElasticTimoshenkoBeam per wall per storey. Keep actual vertical continuity and free massless joint rocking/vertical freedoms. Give every wall stiff elastic arms from its centroid to its four section corners. Avoid rigidLink chains. Apply an explicit rigidDiaphragm with Transformation constraints on each floor. Place each floor master at the retained HW3 CM and assign its mass exactly once.

Retain the inherited 8.75 kN/m2 uniform equivalent floor weight as the single primary mass definition: 164.666794 t per floor. O1/O2 are voids; S1 remains a separate equivalent-horizontal zone. Retain the HW3 exact polar inertia for comparison, but use the HW4 bounding-rectangle inertia formula for the primary model and run an exact-inertia sensitivity. Do not add a second copy of vertical-element mass to this prescribed floor mass. Gravity accounting and lateral inertial mass are distinct stated conventions.

Apply seismic demand only in x. Run modal analysis, equivalent static height-proportional loading with accidental eccentricity 0 and +/-0.05 By, and response-spectrum analysis with signed per-mode response recovery followed by CQC and SRSS. Inherent eccentricity already exists in the model; do not add it again at a CM master. Adopt a clearly labelled illustrative Eurocode-8-shaped 5%-damped design spectrum with ag=0.07g, S=1.2, TB=0.15s, TC=0.5s, TD=2s, beta=0.2, q=3. Its plateau is 0.07g. These assumed site parameters are not a verified Hong Kong hazard spectrum or the unavailable L10 Appendix A. Keep reduced-demand displacements separate from q-scaled displacement estimates and an elastic-q=1 sensitivity. No nonlinear capacity is established.

Save every response through one quantities() function and results.json. Compare individual signed modal quantities before statistical envelopes. Check mass, periods, effective mass, loads/reactions, corner drift, torsion and member forces. Preserve a deliberately broken no-cracking run and diagnose it by hypothesis elimination. Repeat the same builder on a fully specified eccentric-core demonstrator and a source-backed conditional public-plan model; never invent missing source sections as observed facts.

## Predictions frozen before the first HW4 solve

- Five masses total 823.333970 t; 15 inertial coordinates are expected. The full FE model also has massless vertical and rotational DOFs and more than 15 equations.
- For equal floors, height-proportional forces are V times [1,2,3,4,5]/15; storey shears are V times [15,14,12,9,5]/15.
- Static M/(VH) is 11/15=0.733333 for five equal-height floors. Five equal floor forces give 0.6, not the continuous-height approximation 0.5. A roof force gives 1.
- Empirical 15 m period screens are approximately 0.381 s (walls) and 0.572 s (RC frames). They are screens, not calibration targets. The model must explain deviations rather than tune itself to these values.
- Removing the uniform 0.5 stiffness factor should divide periods by sqrt(2), preserve eigenvectors, and halve fixed-load displacements if arms scale consistently.
- The first x-participating mode need not be mode 1; include all nonzero x-participating coupled modes until at least 90%, and retain all 15 where feasible.
- Gravity and force equilibrium should close within 1e-6 relative; matched independent matrix/eigen checks within 1e-5. Arm-factor sensitivity and modal truncation aim at less than 1% for key responses; failures remain visible.
- A CQC core peak plus a CQC frame peak need not equal total CQC shear. Signed per-mode shares must satisfy equilibrium. The example shortcut error of 29% is not a target for this building.
- The full-frame multi-storey CR response can differ from the preserved HW3 single-floor wall-only CR. Do not replace or silently reinterpret the old benchmark.
