"""Run script-style browser regressions and unittest modules in isolation."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--pattern', default='test_*.py', help='Glob inside tests/')
    parser.add_argument('--timeout', type=int, default=180, help='Seconds per test file')
    parser.add_argument('--report', type=Path, help='Optional JSON result path')
    args = parser.parse_args()
    if args.timeout <= 0:
        parser.error('timeout must be positive')
    tests = sorted(p for p in (ROOT / 'tests').glob(args.pattern) if p.is_file())
    if not tests:
        parser.error('No tests matched')
    results = []
    for path in tests:
        start = time.monotonic()
        try:
            proc = subprocess.run([sys.executable, str(path)], cwd=ROOT, timeout=args.timeout,
                                  stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                  encoding='utf-8', errors='replace', env={**os.environ, 'PYTHONUNBUFFERED':'1'})
            output = proc.stdout
            status = 'pass' if proc.returncode == 0 else 'fail'
            returncode = proc.returncode
        except subprocess.TimeoutExpired as exc:
            status, returncode = 'timeout', None
            output = exc.stdout or ''
            if isinstance(output, bytes):
                output = output.decode('utf-8', errors='replace')
        result = {'test':path.name, 'status':status, 'returncode':returncode,
                  'seconds':round(time.monotonic()-start, 2), 'output':output[-10000:]}
        results.append(result)
        print(f"{status.upper():7} {path.name} ({result['seconds']} s)", flush=True)
        if status != 'pass':
            print(result['output'], flush=True)
    summary = {k:sum(r['status']==k for r in results) for k in ('pass','fail','timeout')}
    print(json.dumps(summary, ensure_ascii=False))
    if args.report:
        args.report.write_text(json.dumps({'summary':summary, 'results':results}, ensure_ascii=False, indent=2), encoding='utf-8')
    return int(summary['fail'] + summary['timeout'] > 0)

if __name__ == '__main__':
    raise SystemExit(main())
