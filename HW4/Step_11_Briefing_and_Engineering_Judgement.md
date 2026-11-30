# AI-assisted structural briefing and engineering judgement

Prepared at the student's explicit request on 2026-11-30. These are complete draft paragraphs, not a fabricated student signature or claim of unaided authorship. The baseline had already been solved when these paragraphs were requested. The genuinely prospective extra mass experiment is identified separately below.

## Structural briefing

Model the original assigned Plan 3 as a continuous five-storey reinforced-concrete frame-and-wall building, with 3m storeys and a fixed base. Reuse the retained column and wall coordinates, printed sections and floor-mass domain from HW 1-HW 3. Keep O1/O2 void and S1 separately accounted for. Use the inherited beam sections and the documented connection mapping. Represent frames with elastic beam-column elements and walls with shear-flexible Timoshenko elements, connected by stiff elastic arms. Declare rigid diaphragms at the floor mass centres with Transformation constraints. Retain frame rocking and vertical freedoms and assign each master mass only once. Use E=30 GPa, Poisson ratio 0.2 and 0.5 factors on both E and G.

Adopt the documented uniform 8.75 kN/m2/g mass convention for the baseline and the assignment bounding-box rotational inertia, retaining the exact-inertia sensitivity. Apply x-only equivalent-static and response-spectrum earthquake demand using the independently referenced Type 1 B shape and an illustrative 7%-weight plateau, q=3 and 5% damping. State that the amplitude is a course-normalised assumption rather than an authenticated Hong Kong site hazard. Include zero and both signs of 5% accidental eccentricity. Recover signed corner drifts and member demands per mode before CQC/SRSS, and compare mass, directional Rayleigh period, equilibrium, mode completeness and wall/frame mechanisms.

## Prospective mass experiment - prediction and outcome

The agent committed the prediction before the new calculation: mass and rotational inertia scale by r=9.81/8.75=1.121142857; periods scale by sqrt(r)=1.058840336; physical mode shapes and modal participation fractions remain unchanged. Because the first x period stays on the plateau, static shear and displacement scale by r. Spectrum results can differ slightly from that simple factor because high modes move along the short-period branch. These were agent-authored predictions, not relabelled student predictions.

The actual period changed from 0.384449 s to 0.407070 s. Floor mass changed from 164.666794 t to 184.615000 t. Static base shear changed from 565.383 kN to 633.876 kN, and roof displacement from 3.989550 mm to 4.472856 mm. The modal assurance comparison is at least 1.0000000000. All seven declared comparison checks pass. The original baseline was not overwritten.

## Engineering judgement for the stated idealisation

The numerical model is internally consistent with its declared assumptions: mass closes, signed reactions balance, the directional Rayleigh estimate agrees with the participating x mode, and the retained one-storey hand stiffness is recovered under matching constitutive conventions. The main Plan 3 CQC result has base shear 355.79 kN, roof CM displacement 2.675 mm and maximum corner drift 0.0367%. Its maximum CQC torsion ratio 1.317 exceeds the assignment's1.2 irregularity threshold. The adverse accidental static case reaches 1.513, above 1.4. The modelling judgement therefore concerns torsion and case dependence, not merely a small roof displacement.

CQC is preferred over SRSS because close coupled periods produce significant cross correlation: modes 1 and 2 have rho approximately 0.728. This raises base-shear variance and changes each response quantity differently. The resulting 13.85% shear difference is meaningful; a single global multiplier would not reproduce corner drifts. Corner interstorey differences must be calculated before envelopes because rigid floors both translate and rotate. Reading only the CM would conceal edge amplification.

The deliberately broken model omitted the 0.5 cracking factor. Its periods divide by sqrt 2 and fixed-load displacements halve while mass, geometry, equilibrium resultant and normalised force share remain unchanged. Restoring the declared E/G factor repairs the identified cause. Altering mass or constraints merely to recover a target period would not establish the right mechanism.

The model supports a comparison of elastic demand and load paths under the stated educational earthquake. It does not establish a verified site hazard, reinforcement capacity, foundation response or nonlinear performance. The isolated scalar wall/frame compliance split is an acknowledged nonmatch to the connected frame; the controlled no-beam matrix experiment explains compatibility rather than hiding the discrepancy. No acceptance of site-specific structural safety is asserted.

## Public comparator and retained earlier study

The self-sourced main comparator now uses the complete published OpenSees RigidFrame 3D geometry and effective section parameters. Its original nonlinear beams and loading are explicitly adapted to common course elastic material/mass and x-only analyses. It has no core, so wall demand is not applicable. Its repeated symmetric modes are treated as subspaces, with all 9 inertial modes retained. The earlier uncertain NIST case remains supplemental evidence and is not promoted as a fully specified source building.

## Review status

The student authorised preparation of these texts and the additional work. An independent personal student signoff has not been recorded. The report discloses AI assistance, original prediction authorship, source adaptations and assumptions rather than inventing a review event. No LMS upload or teacher message is implied by this draft.
