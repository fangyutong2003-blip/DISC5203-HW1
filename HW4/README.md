# HW4 - Continuous 3D building and earthquake response

Student: Fangyutong,21353319. Course: DISC5203. Date started:2026-11-30. Final due:2026-12-03.

The English report is at the repository root as HW4_Final_Report.md. This is a review draft until the student confirms the briefing, spectrum and engineering verdict. No LMS submission is implied.

The R2 reading edition is [the rendered PDF](../output/pdf/HW4_Reading_Report_R2.pdf), with [a browser-readable HTML edition](../HW4_Reading_Report_R2.html). The first two pages give the main model, results, judgements and open decisions. The [Step09 report](../HW4_Step_09_Review_Report.md) remains unchanged as earlier evidence. The current body describes only the adopted version; history and process links are collected in the appendices.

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
python HW4/scripts/response.py --building all
python HW4/scripts/sensitivities.py
python HW4/scripts/member_readout.py
python HW4/scripts/compatibility_diagnostic.py
python HW4/scripts/independent_checks.py HW4/outputs/Plan3/results.json HW4/outputs/Eccentric_Core_Demonstrator/results.json HW4/outputs/NIST_Conditional/results.json --report HW4/records/Step_05_Independent_Validation.json
python HW4/scripts/make_report.py
python HW4/scripts/render_report.py
python HW4/scripts/verify_project.py
```

A replay may change timestamps, floating-point roundoff and arbitrary eigenvector signs. It does not constitute a new student prediction, approval, source reading or independently verified spectrum.

Rendering uses reportlab and pypdf. The delivered PDF used the bundled Python document runtime, separately from the numerical interpreter. The renderer locates fonts through platform candidates and embeds available TrueType fonts; it does not require a single Windows-only font path. It embeds real images and tables, and writes a rendering audit. HTML preserves relative image paths; PDF evidence links target the public HW4 branch. Inspect the output pages before delivery.

Run `python HW4/scripts/audit_reading_pdf.py --render-pages` with pypdfium2 available to audit the actual PDF and save page images. The `--visual-review-complete` flag must only be used after inspecting those pages; it records agent visual inspection, not student engineering approval. The R2 review package uses `python HW4/scripts/package_review.py --revision R2` and preserves the older review folder/ZIP.

## Git and actual staged-data hooks

Continue the existing HW3 repository. Current development branch: codex/hw4-3d-building. The public repository is https://github.com/fangyutong2003-blip/DISC5203-HW1/tree/codex/hw4-3d-building .

```powershell
git config core.hooksPath .githooks
$env:HW4_PYTHON=(Resolve-Path '.venv_hw4/Scripts/python.exe').Path
python HW4/scripts/exercise_hook.py
```

The hook validates actual staged JSON, including a corrupted numerical value staged independently of unchanged working data. The source receipts retain original and canonical-LF hashes to distinguish line-ending conversion from a real inherited-input change. All old reports and Git history remain in place.

## Scope and source limits

Plan3 uses the inherited original, unmodified geometry and mass. The second building is an explicitly analyst-specified eight-storey eccentric four-wall/frame demonstrator. The third is a five-storey comparative idealisation of the retained public NIST figure, with assumed column/beam sections and unresolved21/25-column source discrepancy. L10 and Appendix A have not been supplied; the earthquake spectrum is an assumed EC8-shaped design demand, not a verified Hong Kong hazard or capacity design. See the report and pending review before acceptance.
