"""Run test files in isolated processes, reporting failures without stopping early."""
import argparse
import ast
import re
import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def test_command(path):
    """Use unittest discovery for TestCase modules, including those without a main guard."""
    tree = ast.parse(path.read_text(encoding='utf-8'), filename=str(path))
    classes = [n for n in tree.body if isinstance(n, ast.ClassDef)]
    def is_case(base):
        return (isinstance(base, ast.Name) and base.id == 'TestCase') or (
            isinstance(base, ast.Attribute) and base.attr == 'TestCase')
    if any(is_case(base) for cls in classes for base in cls.bases):
        return [sys.executable, '-m', 'unittest', 'discover', '-v', '-s', str(path.parent), '-p', path.name], 'unittest'
    return [sys.executable, str(path)], 'script'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--pattern', default='test_*.py')
    parser.add_argument('--timeout', type=int, default=240)
    parser.add_argument('--output', type=Path, default=ROOT/'test-results')
    args = parser.parse_args()
    if args.timeout <= 0:
        parser.error('timeout must be positive')
    files = sorted((ROOT/'tests').glob(args.pattern))
    if not files:
        parser.error('no tests matched')
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    results = []
    for path in files:
        start = time.monotonic()
        kind = 'unknown'
        try:
            command, kind = test_command(path)
            completed = subprocess.run(command, cwd=ROOT, stdout=subprocess.PIPE,
                                       stderr=subprocess.STDOUT, timeout=args.timeout)
            log = completed.stdout
            status = 'pass' if completed.returncode == 0 else 'fail'
            code = completed.returncode
            if kind == 'unittest' and not re.search(rb'Ran [1-9][0-9]* tests? in ', log):
                status, code = 'fail', 1
                log += b'\nERROR: no executed unittest cases detected.\n'
        except (SyntaxError, UnicodeError) as exc:
            log = str(exc).encode('utf-8')
            status, code = 'fail', 1
        except subprocess.TimeoutExpired as exc:
            log = exc.stdout or b''
            status, code = 'timeout', None
        (output/(path.stem+'.log')).write_bytes(log)
        row = dict(file=path.name, kind=kind, status=status, returncode=code,
                   seconds=round(time.monotonic()-start, 2))
        results.append(row)
        print(f"{status.upper():7} {path.name} ({row['seconds']} s)", flush=True)
        if status != 'pass':
            print(log.decode('utf-8', errors='replace')[-2500:], flush=True)
        (output/'summary.json').write_text(json.dumps(results, indent=2), encoding='utf-8')
    passed = sum(r['status']=='pass' for r in results)
    print(f'{passed}/{len(results)} test files passed. Real model quality is not certified.')
    return int(passed != len(results))

if __name__ == '__main__':
    raise SystemExit(main())
