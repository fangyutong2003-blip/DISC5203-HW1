"""Exercise the real installed hook on malformed JSON and corrupt staged numeric data."""
from datetime import datetime,timezone
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[2]


def git(*args,data=None):return subprocess.check_output(['git',*args],cwd=ROOT,input=data)


def main():
    fixture=ROOT/'HW4/records/Hook_Fixture.json';path='HW4/outputs/Plan3/results.json'
    env=dict(os.environ,HW4_PYTHON=sys.executable,HW3_PYTHON=sys.executable)
    def hook():
        r=subprocess.run(['git','hook','run','pre-commit'],cwd=ROOT,env=env,capture_output=True,text=True,encoding='utf-8',errors='replace')
        return {'exit_code':r.returncode,'stdout':r.stdout,'stderr':r.stderr}
    original=git('rev-parse',':'+path).decode().strip();attempts=[]
    try:
        fixture.write_text('{\n',encoding='utf-8',newline='\n');git('add','--',str(fixture))
        attempts.append({'case':'Malformed actual staged JSON','result':hook()})
        fixture.write_text('{"purpose":"Actual HW4 hook rejection and repair exercise","valid":true}\n',encoding='utf-8',newline='\n')
        git('add','--',str(fixture))
        payload=json.loads(git('show',':'+path));payload['static']['zero']['quantities']['storey_shear_x_kN'][0]+=10.
        bad=git('hash-object','-w','--stdin',data=(json.dumps(payload)+'\n').encode()).decode().strip()
        git('update-index','--cacheinfo','100644,'+bad+','+path)
        attempts.append({'case':'Valid JSON with deliberately wrong staged base-storey shear; working data unchanged','result':hook()})
    finally:
        git('update-index','--cacheinfo','100644,'+original+','+path)
        fixture.write_text('{"purpose":"Actual HW4 hook rejection and repair exercise","valid":true}\n',encoding='utf-8',newline='\n')
        git('add','--',str(fixture))
    attempts.append({'case':'Both fixtures repaired; original exact result index object restored','result':hook()})
    passed=attempts[0]['result']['exit_code']!=0 and attempts[1]['result']['exit_code']!=0 and attempts[2]['result']['exit_code']==0
    record={'prepared_utc':datetime.now(timezone.utc).isoformat(),'hook':'.githooks/pre-commit','passed':passed,
            'restored_index_object':original,'working_result_modified':False,'attempts':attempts}
    (ROOT/'HW4/records/Step_05_Actual_Hook_Exercise.json').write_text(json.dumps(record,indent=2)+'\n',encoding='utf-8',newline='\n')
    print(json.dumps(record,indent=2));raise SystemExit(0 if passed else 1)


if __name__=='__main__':main()
