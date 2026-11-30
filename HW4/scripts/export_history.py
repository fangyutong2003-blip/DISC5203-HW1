"""Export reviewable English history and HW4 source changes without requiring Git to read them."""
from datetime import datetime,timezone
import json
from pathlib import Path
import subprocess

ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'HW4/records/git_evidence'


def git(*args):return subprocess.check_output(['git',*args],cwd=ROOT).decode('utf-8',errors='replace')


def escaped(value):return ''.join('\\u'+format(ord(c),'04x')if '\u3400'<=c<='\u9fff'else c for c in value)


def main():
    OUT.mkdir(parents=True,exist_ok=True);head=git('rev-parse','HEAD').strip()
    rows=[]
    for row in git('log','--reverse','--format=%H%x09%aI%x09%s').splitlines():
        commit,date,subject=row.split('\t',2)
        if any('\u3400'<=c<='\u9fff'for c in subject):subject='Created using Colab [English rendering of preserved historical subject]'
        rows.append((commit,date,subject))
    lines=['# Readable English Git history','',f'Captured source HEAD: `{head}`. Exported UTC: {datetime.now(timezone.utc).isoformat()}.','',
        'The actual Git history remains unchanged. One old non-English commit subject is rendered in English here. Historical CJK patch characters, if present, are represented by literal Unicode escapes. The final export commit necessarily follows the captured source snapshot; no backdating is implied.','',
        '| Commit | Date | Message |','|---|---|---|']
    lines.extend(f'| `{c}` | {d} | {s.replace("|","/")} |'for c,d,s in rows)
    lines+=['','## HW4 stage changes','',
        'The following plain-text files show actual changed paths and source/documentation patches. Large numerical JSON payloads and images are already retained as original output files; they are listed rather than duplicated into text patches.','']
    commits=git('rev-list','--reverse','HEAD','--','HW4').splitlines()
    for i,commit in enumerate(commits,1):
        name=f'{i:02d}_{commit[:12]}_Changes.txt'
        status=git('show','--format=fuller','--name-status',commit,'--','HW4','AGENTS.md','skills.md','.githooks','README.md')
        patch=git('show','--format=','--no-ext-diff','--no-textconv',commit,'--','HW4/scripts','HW4/records/*.md','HW4/README.md','HW4_Final_Report.md','AGENTS.md','skills.md','.githooks')
        (OUT/name).write_text(escaped(status+'\nSOURCE AND DOCUMENTATION PATCH\n'+patch),encoding='utf-8',newline='\n')
        lines.append(f'- `{commit}`: [changed paths and source patch]({name})')
    (OUT/'History_English.md').write_text('\n'.join(lines)+'\n',encoding='utf-8',newline='\n')
    (OUT/'Snapshot.json').write_text(json.dumps({'source_commit':head,'history_commits':len(rows),'HW4_stage_commits':commits,
        'scope':'Readable export, not rewritten Git objects; later export/receipt commits remain in the live repository'},indent=2)+'\n',encoding='utf-8',newline='\n')
    print('Exported',len(rows),'history rows and',len(commits),'HW4 source-change files')


if __name__=='__main__':main()
