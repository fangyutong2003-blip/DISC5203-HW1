"""Preserve a complete tracked review snapshot, readable history and verified ZIP."""
from datetime import datetime,timezone,timedelta
import argparse
import hashlib
import json
import re
from pathlib import Path,PurePosixPath
import shutil
import subprocess
import sys
import uuid
import zipfile
import export_history

ROOT=Path(__file__).resolve().parents[2]


def write(path,data):path.write_text(json.dumps(data,indent=2)+'\n',encoding='utf-8',newline='\n')


def sha(data):return hashlib.sha256(data).hexdigest()


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--revision',default='')
    parser.add_argument('--date',default=None,help='Explicit client delivery date, YYYY-MM-DD');args=parser.parse_args()
    delivery_date=args.date or datetime.now(timezone(timedelta(hours=8))).date().isoformat()
    datetime.strptime(delivery_date,'%Y-%m-%d')
    if args.revision and not re.fullmatch(r'[A-Za-z0-9_-]+',args.revision):raise ValueError('Invalid revision name')
    suffix='_'+args.revision if args.revision else''
    folder=Path.home()/('Desktop/DISC5203_HW4_Review_Fangyutong_21353319_'+delivery_date+suffix)
    archive=folder.with_suffix('.zip')
    if folder.exists()or archive.exists():raise FileExistsError('Previous review preserved; choose a new delivery revision')
    if subprocess.check_output(['git','status','--porcelain','--untracked-files=no'],cwd=ROOT).strip():raise ValueError('Commit tracked edits before packaging')
    head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT).decode().strip()
    names=[n for n in subprocess.check_output(['git','ls-files','-z'],cwd=ROOT).decode().split('\0')if n]
    for name in names:
        target=folder/name;target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(ROOT/name,target)
    export_history.OUT=folder/'Git_Evidence';export_history.main()
    bundle=folder/'Git_Evidence/Repository.bundle'
    subprocess.run(['git','bundle','create',str(bundle),'--all'],cwd=ROOT,check=True)
    verified=subprocess.run(['git','bundle','verify',str(bundle)],cwd=ROOT,capture_output=True,text=True,encoding='utf-8')
    if verified.returncode:raise ValueError(verified.stderr)
    write(folder/'Git_Evidence/Bundle_Check.json',{'source_commit':head,'exit_code':verified.returncode,'stdout':verified.stdout,'stderr':verified.stderr})
    (folder/'START_HERE.md').write_text(f'''# DISC5203 HW4 - Review snapshot

Student: Fangyutong,21353319. Delivery date:{delivery_date}. Source commit: `{head}`.

This is a complete English AI-assisted submission draft, not a fabricated student signature or unaided prediction. The spectrum uses an independently sourced shape and an explicitly course-normalised assumed amplitude; L10 AppendixA remains unavailable. The main third building is the source-defined public OpenSees frame. NIST is retained as a supplemental conditional study.

1. Read [the continuous English report](HW4_Final_Report.md).
   The [rendered PDF](output/pdf/HW4_Reading_Report_{args.revision or 'R3'}.pdf) and [HTML reading edition](HW4_Reading_Report_{args.revision or 'R3'}.html) provide real tables and embedded/displayed figures. The earlier [Step09 report](HW4_Step_09_Review_Report.md) and [R2 report](HW4_Review_Report_R2.md) are retained.
2. Inspect [pending student review](HW4/records/Student_Review_Pending.md) and [the actual iteration log](HW4/records/Iteration_Log.md).
3. Inspect [actual independent numerical checks](HW4/records/Step_05_Independent_Validation.json) and REVIEW_VALIDATION.json.
4. Use [reproduction instructions](HW4/README.md). No Git or API key is needed to inspect retained numerical results.
5. Read [English Git history and source-change evidence](Git_Evidence/History_English.md); the full Repository.bundle is additional original history.

All tracked HW1-HW4 dependency/process files are included. Temporary inspection folders, private sidebar screenshots, untracked rejected source candidates and virtual environments are excluded. Old steps and commits remain retained.

Repository branch: https://github.com/fangyutong2003-blip/DISC5203-HW1/tree/codex/hw4-3d-building
''',encoding='utf-8',newline='\n')
    def pack(target):
        with zipfile.ZipFile(target,'w',zipfile.ZIP_DEFLATED,compresslevel=6)as z:
            for p in sorted(folder.rglob('*')):
                if p.is_file():z.write(p,p.relative_to(folder).as_posix())
    scratch=ROOT/'tmp'/('hw4_review_'+uuid.uuid4().hex[:10]);scratch.mkdir(parents=True)
    initial=scratch/'initial.zip';pack(initial);extracted=scratch/'extracted'
    with zipfile.ZipFile(initial)as z:
        for name in z.namelist():
            q=PurePosixPath(name)
            if q.is_absolute()or'..'in q.parts or':'in name or'\\'in name:raise ValueError('Unsafe archive entry')
        z.extractall(extracted)
    verified=subprocess.run([sys.executable,str(extracted/'HW4/scripts/verify_project.py'),'--output',str(scratch/'Extracted_Validation.json')],
                            cwd=extracted,capture_output=True,text=True,encoding='utf-8',errors='replace')
    print(verified.stdout,flush=True)
    if verified.returncode:raise ValueError(verified.stderr)
    shutil.copy2(scratch/'Extracted_Validation.json',folder/'REVIEW_VALIDATION.json')
    manifest=[{'file':p.relative_to(folder).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p.read_bytes())}for p in sorted(folder.rglob('*'))if p.is_file()]
    write(folder/'REVIEW_MANIFEST.json',{'source_commit':head,'files':manifest,'scope':'All files except this manifest; exact working bytes preserved'})
    pack(archive)
    with zipfile.ZipFile(archive)as z:
        assert len(z.namelist())==len(manifest)+1
        for item in manifest:
            b=z.read(item['file']);assert len(b)==item['bytes']and sha(b)==item['sha256'],item['file']
        assert z.read('REVIEW_MANIFEST.json')==(folder/'REVIEW_MANIFEST.json').read_bytes()
    receipt={'created_utc':datetime.now(timezone.utc).isoformat(),'client_delivery_date':delivery_date,'source_commit':head,'directory':str(folder),'archive':str(archive),
             'archive_bytes':archive.stat().st_size,'sha256':sha(archive.read_bytes()),'files':len(manifest)+1,
             'extracted_numerical_and_links_passed':True,'archive_all_file_hashes_passed':True,
             'status':'Complete AI-assisted submission draft; independent student signoff pending; spectrum assumptions disclosed'}
    archive.with_suffix('.sha256.txt').write_text(receipt['sha256']+'  '+archive.name+'\n',encoding='utf-8')
    receipt_name=('Step_11_Review_'if args.revision=='R3'else'Step_10_Review_')+args.revision+'_Delivery.json'if args.revision else'Step_09_Review_Delivery.json'
    write(ROOT/'HW4/records'/receipt_name,receipt);print(json.dumps(receipt,indent=2))


if __name__=='__main__':main()
