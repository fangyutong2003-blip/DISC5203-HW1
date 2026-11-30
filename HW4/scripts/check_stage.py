"""Apply the existing language/syntax gate and independently audit staged HW4 results."""
import json
from pathlib import Path
import subprocess
import sys
from independent_checks import check_results

ROOT=Path(__file__).resolve().parents[2]


def main():
    generic=subprocess.run([sys.executable,str(ROOT/'HW3/scripts/check_stage.py')],cwd=ROOT)
    if generic.returncode:return generic.returncode
    changes=subprocess.check_output(['git','diff','--cached','--name-only','-z'],cwd=ROOT).decode().split('\0')
    if not any(s.startswith('HW4/')for s in changes):return 0
    names=subprocess.check_output(['git','ls-files','-z','HW4/outputs'],cwd=ROOT).decode().split('\0')
    results=[s for s in names if s.endswith('/results.json')]
    for name in results:
        payload=subprocess.check_output(['git','show',':'+name],cwd=ROOT)
        report=check_results(json.loads(payload))
        if report['summary']['status']!='pass':
            failures=[r['name']+':'+r['status']for r in report['checks']if r['status']!='pass']
            print('FAIL: staged HW4 numerical gate',name,'; '.join(failures[:12]))
            return 1
        print('PASS: staged HW4 numerical gate',name,report['summary']['counts']['pass'],'independent checks')
    return 0


if __name__=='__main__':raise SystemExit(main())
