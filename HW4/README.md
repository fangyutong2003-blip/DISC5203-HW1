# HW4 - Continuous 3D building and earthquake response

Student: Fangyutong,21353319. Course: DISC5203. Date started:2026-11-30. Final due:2026-12-03.

The English report is at the repository root as HW4_Final_Report.md. This is a review draft until the student confirms the briefing, spectrum and engineering verdict. No LMS submission is implied.

The current R3 edition is [the rendered PDF](../output/pdf/HW4_Reading_Report_R3.pdf), with [HTML](../HW4_Reading_Report_R3.html). It includes complete AI-assisted briefing/judgement text, a source-defined public comparator and a prospective mass experiment. The [R2 PDF](../output/pdf/HW4_Reading_Report_R2.pdf), [R2 report](../HW4_Review_Report_R2.md), [Step09 report](../HW4_Step_09_Review_Report.md) and original figure directory remain preserved.

## Start with the review record

- [Actual student instruction](records/Step_00_Student_Instructions.md)
- [Agent-authored pre-solve briefing and predictions](records/Step_00_PreSolve_Briefing_Proposal.md)
- [Interpretation register](records/Step_00_Requirements_and_Ambiguities.md)
- [Task status](records/Task_Status.md)
- [Pending student review](records/Student_Review_Pending.md)
- [Actual iteration log](records/Iteration_Log.md)
- [Independent numerical audit](records/Step_05_Independent_Validation.json)
- [Real damaged/repaired staged-hook exercise](records/Step_05_Actual_Hook_Exercise.json)
- [Member forces and qualified stability screen](Step_07_Member_Forces_and_Stability.md)

## Reproduce in an isolated Python environment

The tested interpreter is Python3.12 on Windows. Observed versions and validation scope appear in records/Step_08_Project_Verification.json. No clean installation on another operating system is claimed. No API key or Git is needed to inspect retained results or run the numerical verification; Git is needed for hooks/history.

```powershell
py -3.12 -m venv .venv_hw4
.venv_hw4/Scripts/python.exe -m pip install -r HW4/requirements.txt
.venv_hw4/Scripts/python.exe HW4/scripts/verify_project.py
```

To replay calculations, use a separate copy and retain the original snapshot. Starting at the repository root:

```text
python HW4/scripts/prepare_inputs.py
python HW4/scripts/prepare_completion.py
python HW4/scripts/response.py --building all
python HW4/scripts/sensitivities.py
python HW4/scripts/response.py --building Plan3_Mass_1t_R3
python HW4/scripts/sensitivities.py --building Plan3_Mass_1t_R3
python HW4/scripts/complete_narratives.py
python HW4/scripts/member_readout.py
python HW4/scripts/compatibility_diagnostic.py
python HW4/scripts/independent_checks.py HW4/outputs/Plan3/results.json HW4/outputs/Eccentric_Core_Demonstrator/results.json HW4/outputs/NIST_Conditional/results.json --report HW4/records/Step_05_Independent_Validation.json
python HW4/scripts/independent_checks.py HW4/outputs/OpenSees_Public_Frame/results.json HW4/outputs/Plan3_Mass_1t_R3/results.json --report HW4/records/Step_11_New_Cases_Independent_Validation.json
python HW4/scripts/make_report.py
python HW4/scripts/render_report.py --revision R3
python HW4/scripts/verify_project.py
```

A replay may change timestamps, floating-point roundoff and arbitrary eigenvector signs. It does not constitute a new student prediction, approval, source reading or independently verified spectrum.

Rendering uses reportlab and pypdf. The delivered PDF used the bundled Python document runtime, separately from the numerical interpreter. The renderer locates fonts through platform candidates and embeds available TrueType fonts; it does not require a single Windows-only font path. It embeds real images and tables, and writes a rendering audit. HTML preserves relative image paths; PDF evidence links target the public HW4 branch. Inspect the output pages before delivery.

Run `python HW4/scripts/audit_reading_pdf.py --revision R3 --render-pages` with pypdfium2 available. Use `--visual-review-complete` only after inspecting pages; it records agent visual inspection, not student approval. The latest delivery uses `python HW4/scripts/package_review.py --revision R3 --date 2026-12-01` and preserves older folders/ZIPs.

The optional `--require-preserved-baselines` PDF-audit flag verifies original baseline bytes for an editorial-only revision. Omit it after intentionally replaying numerical analyses, which can change timestamps and eigenvector signs. Exact symmetry is retained in the public frame: all9 condensed modes form its primary response, while three direct OpenSees spectrum modes independently corroborate its complete first repeated pair without the dense solver's nonorthogonal repeated basis.

## Git and actual staged-data hooks

Continue the existing HW3 repository. Current development branch: codex/hw4-3d-building. The public repository is https://github.com/fangyutong2003-blip/DISC5203-HW1/tree/codex/hw4-3d-building .

```powershell
git config core.hooksPath .githooks
$env:HW4_PYTHON=(Resolve-Path '.venv_hw4/Scripts/python.exe').Path
python HW4/scripts/exercise_hook.py
```

The hook validates actual staged JSON, including a corrupted numerical value staged independently of unchanged working data. The source receipts retain original and canonical-LF hashes to distinguish line-ending conversion from a real inherited-input change. All old reports and Git history remain in place.

## Scope and source limits

Plan3 uses inherited original geometry and mass. The second building is the specified eight-storey eccentric-core demonstrator. The third uses the fully specified public OpenSees frame source with explicit course elastic normalisation. NIST remains supplemental with its known source gaps. The new1t/m2 Plan3 variation was predicted by the agent in Git before its solve. AppendixA remains unavailable; Type1 B shape is independently referenced and amplitude explicitly calibrated to the assignment's illustrative demand, not a verified site hazard. Complete requested writing is in Step_11_Briefing_and_Engineering_Judgement.md. Independent student signoff is not invented.
