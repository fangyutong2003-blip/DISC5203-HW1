"""Git-free numerical, source and report-link verification for the retained HW4 files."""
import argparse
import ast
from datetime import datetime,timezone
import hashlib
from importlib.metadata import version
import json
from pathlib import Path
import re
import sys
from urllib.parse import unquote
from independent_checks import check_results

ROOT=Path(__file__).resolve().parents[2];HW=ROOT/'HW4'


def sha(b):return hashlib.sha256(b).hexdigest()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--freeze-source-eol-pairs',action='store_true')
    parser.add_argument('--output',type=Path,default=HW/'records/Step_08_Project_Verification.json');args=parser.parse_args()
    if args.freeze_source_eol_pairs:
        original=json.loads((HW/'records/Step_01_Inherited_Source_Hashes.json').read_text())
        record={'scope':'Supplementary paired EOL hashes for portability; original Step01 raw-byte receipt retained unchanged','files':[]}
        for item in original['files']:
            b=(ROOT/item['file']).read_bytes()
            if sha(b)!=item['sha256']:raise ValueError('Original source changed before portability supplement')
            record['files'].append(item|{'canonical_lf_sha256':sha(b.replace(b'\r\n',b'\n'))if Path(item['file']).suffix!='.pdf'else None})
        (HW/'records/Step_01_Inherited_Source_Hashes_R2.json').write_text(json.dumps(record,indent=2)+'\n',encoding='utf-8',newline='\n')
    source=json.loads((HW/'records/Step_01_Inherited_Source_Hashes_R2.json').read_text());source_checks=[]
    for item in source['files']:
        b=(ROOT/item['file']).read_bytes();exact=sha(b)==item['sha256'];canonical=item['canonical_lf_sha256']
        source_checks.append({'file':item['file'],'exact_original_bytes':exact,
            'passed':exact or canonical is not None and sha(b.replace(b'\r\n',b'\n'))==canonical})
    reports=[]
    for path in sorted((HW/'outputs').glob('*/results.json')):
        r=check_results(json.loads(path.read_text()));reports.append({'file':path.relative_to(ROOT).as_posix(),'sha256':sha(path.read_bytes()),'summary':r['summary']})
    errors=[];links=0;texts=0
    candidates=[p for p in HW.rglob('*')if p.is_file()and '__pycache__'not in p.parts]
    candidates.extend(p for p in[ROOT/'HW4_Final_Report.md',ROOT/'.githooks/pre-commit']if p.exists())
    for p in candidates:
        if p.suffix not in{'.py','.md','.json','.txt','.csv','.geojson'}and p.name!='pre-commit':continue
        try:
            s=p.read_text(encoding='utf-8-sig');texts+=1
            if re.search(r'[\u3400-\u9fff]',s):errors.append(str(p)+': non-English CJK text')
            if p.suffix=='.py':ast.parse(s)
            if p.suffix in{'.json','.geojson'}:json.loads(s)
            if p.suffix=='.md':
                for target in re.findall(r'!?\[[^\]\n]*\]\(([^)\n]+)\)',s):
                    target=target.strip('<>').split(' "',1)[0]
                    if re.match(r'^[A-Za-z][A-Za-z0-9+.-]*:',target)or target.startswith('#'):continue
                    local=unquote(target.split('#')[0]);links+=1
                    if local and not(p.parent/local).exists():errors.append(str(p)+': missing link '+local)
        except(ValueError,UnicodeError,SyntaxError)as exc:errors.append(str(p)+': '+str(exc))
    hook=json.loads((HW/'records/Step_05_Actual_Hook_Exercise.json').read_text())
    mechanics=json.loads((HW/'outputs/Plan3/Step_07_Compatibility_Diagnostic.json').read_text())
    sensitivity=[]
    for path in (HW/'outputs').glob('*/results.json'):
        r=json.loads(path.read_text());s=r['sensitivities'];direct=s['actual_OpenSees_responseSpectrumAnalysis']
        sensitivity.append({'building':r['building'],'direct_spectrum_passed':direct['status']=='ok'and direct['max_relative_displacement_error_vs_equivalent_mode_loads']<1e-6 and all(x['mixed_tolerance_pass']for x in direct.get('group_comparison_checks',[])),
           'arm_100_to_1000_below_one_percent':abs(s['arms_1000']['max_static_corner_drift_relative_to_primary'])<.01})
    passed=all(c['passed']for c in source_checks)and all(r['summary']['status']=='pass'for r in reports)and not errors and hook['passed']and mechanics['passed']and all(all(v for k,v in row.items()if k!='building')for row in sensitivity)
    report={'prepared_utc':datetime.now(timezone.utc).isoformat(),'passed':passed,
        'scope':'Retained numerical consistency, source bytes/EOL, English authored text and local-link audit; not student signoff, fresh dependency install or verified hazard',
        'source_checks':source_checks,'numerical_reports':reports,'independent_numerical_checks':sum(r['summary']['counts']['pass']for r in reports),
        'text_files_checked':texts,'local_links_checked':links,'errors':errors,'actual_hook_exercise_passed':hook['passed'],
        'retained_HW3_hand_and_compatibility_check_passed':mechanics['passed'],'sensitivity_checks':sensitivity,
        'runtime':{'python':sys.version,'platform':sys.platform,'packages':{p:version(p)for p in('numpy','scipy','openseespy','matplotlib','shapely')}}}
    args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8',newline='\n')
    print(json.dumps({k:v for k,v in report.items()if k in('passed','independent_numerical_checks','text_files_checked','local_links_checked','errors')},indent=2))
    if not passed:raise SystemExit('Project verification failed')


if __name__=='__main__':main()
