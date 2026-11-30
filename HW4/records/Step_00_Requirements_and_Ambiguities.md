# HW4 requirement and interpretation register

Source: ../sources/HW4_Assignment.md. Main building: original Plan 3, five storeys, H=3 m. Final due date: 2026-12-03. Checkpoint date: 2026-11-26, already past at intake.

1. Reuse HW1-HW3 geometry, sizes, CM, CR and original matrix. Do not repeat image extraction. A continuous full FE frame is new; repeating isolated cantilever springs is not an equivalent substitute.
2. Keep the 15 inertial-coordinate description separate from total FE equation count. Preserve massless frame DOFs needed for bending/axial overturning.
3. The main scope consistently specifies modal setup plus two responses, static and spectrum. Section 3c inconsistently describes raw modal envelopes as a third response. Mode shapes have arbitrary amplitude; they will be plotted and participation reported, not assigned invented physical displacement amplitudes.
4. The brief mixes q approximately 3 and an elastic q=1 assumptions table. Primary results use the explicitly assumed q=3 design-demand spectrum in an elastic FE model; an elastic-q=1 sensitivity is separate. This does not model ductile capacity. Poisson ratio and damage-reduction nu are unrelated.
5. Missing L10 and Appendix A: site spectrum parameters are assumptions pending review, not claimed course-provided input. Beam and wall connectivity needs an auditable reconciliation of inherited records.
6. Accidental eccentricity means only an extra offset. The baseline model already contains source-plan inherent torsion. Positive y offset of positive Fx adds negative master Tz.
7. Compute a signed scalar per corner/storey/member per mode, then CQC/SRSS. Never combine response ingredients first; do not combine modal torsion ratios or subtract peak displacement envelopes.
8. The 90% rule is x-directional, but a y/torsional-dominant coupled mode can have nonzero x participation and must not be discarded by its visual label.
9. Use a coupled Rayleigh quotient with translations and rotations. Compare with the materially participating modes; an x-force Rayleigh estimate is not guaranteed to approximate a y-dominated first eigenmode.
10. The default m(Bx^2+By^2)/12 inertia is approximate for Plan 3's irregular domain. Preserve exact HW3 inertia in a named sensitivity. Keep S1 separate and O1/O2 void.
11. Record floor acceleration as excluded by assignment scope. Do not make the broader claim that all spectrum-based acceleration estimates are impossible.
12. The five-floor static resultant height is 11 m, giving M/(VH)=11/15. The brief's 0.70 and 29% examples belong to its ten-floor reference, not this model.
13. A second fully specified building may be an original eccentric-core demonstrator. The public NIST plan already retained in HW3 has uncertain columns and wall dimensions; any new 3D sections must remain assumptions with sensitivities, never source facts.

## Official technical references checked at intake

- OpenSees response-spectrum command and per-mode combination: https://opensees.github.io/OpenSeesDocumentation/user/manual/analysis/responseSpectrumAnalysis.html
- OpenSees rigid diaphragm: https://opensees.github.io/OpenSeesDocumentation/user/manual/model/mp_constraint/rigidDiaphragm.html
- OpenSeesPy Timoshenko beam arguments: https://openseespydoc.readthedocs.io/en/latest/src/ElasticTimoshenkoBeam.html
- European Commission JRC worked examples, spectrum shape/background (not a Hong Kong site certification): https://eurocodes.jrc.ec.europa.eu/sites/default/files/2022-06/Bridge_Design-Eurocodes-Worked_examples.pdf
