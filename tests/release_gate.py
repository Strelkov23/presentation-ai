"""Fail-closed editor acceptance summary; does not certify the live service."""
import argparse
import json
import re
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
def assess(workflow, reports):
    expected=set(re.findall(r'(?m)^\s+--pattern (test_[A-Za-z0-9_]+\.py)(?:\s+\\)?\s*$',workflow))
    if not expected:
        raise ValueError('No expected test files in acceptance workflow.')
    seen={}
    problems=[]
    for rows in reports:
        if not isinstance(rows,list):
            problems.append('Invalid test report')
            continue
        for row in rows:
            if not isinstance(row,dict) or not isinstance(row.get('file'),str):
                problems.append('Invalid test row')
                continue
            name=row['file']
            if name in seen:
                problems.append('Duplicate: '+name)
                continue
            seen[name]=row
            if name not in expected:
                problems.append('Unexpected: '+name)
            if row.get('status')!='pass' or type(row.get('returncode')) is not int or row['returncode']!=0:
                problems.append('Not passed: '+name)
            elif row.get('kind') in ('pytest','unittest'):
                total,skipped=row.get('tests'),row.get('skipped')
                if type(total) is not int or type(skipped) is not int or not 0<=skipped<total:
                    problems.append('No executed tests: '+name)
            elif row.get('kind')!='script':
                problems.append('Unknown runner: '+name)
    problems.extend('Missing: '+name for name in sorted(expected-set(seen)))
    return {'editor_acceptance':'pass' if not problems else 'blocked',
            'expected_files':len(expected),'reported_files':len(seen),
            'problems':problems,
            'live_cloud_verified':False,'visual_powerpoint_verified':False,
            'semantic_quality_verified':False,'public_release_certified':False}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('reports',nargs='+',type=Path)
    parser.add_argument('--output',required=True,type=Path)
    args=parser.parse_args()
    reports=[]
    for path in args.reports:
        try:
            reports.append(json.loads(path.read_text(encoding='utf-8')))
        except (OSError,ValueError):
            reports.append(None)
    result=assess((ROOT/'.github/workflows/editor-smoke.yml').read_text(encoding='utf-8'),reports)
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    print(json.dumps(result,ensure_ascii=False))
    return int(result['editor_acceptance']!='pass')

if __name__=='__main__':
    raise SystemExit(main())
