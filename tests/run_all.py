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

def test_command(path, junit_path=None):
    """Select a runner that actually executes the test functions in the file."""
    tree = ast.parse(path.read_text(encoding='utf-8'), filename=str(path))
    classes = [n for n in tree.body if isinstance(n, ast.ClassDef)]
    def is_case(base):
        return (isinstance(base, ast.Name) and base.id == 'TestCase') or (
            isinstance(base, ast.Attribute) and base.attr == 'TestCase')
    if any(is_case(base) for cls in classes for base in cls.bases):
        return [sys.executable, '-m', 'unittest', 'discover', '-v', '-s', str(path.parent), '-p', path.name], 'unittest'
    def test_function(node):
        return isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name.startswith('test_')
    if any(test_function(n) for n in tree.body) or any(
        cls.name.startswith('Test') and any(test_function(n) for n in cls.body) for cls in classes
    ):
        command = [sys.executable, '-m', 'pytest', '-q', str(path)]
        if junit_path is not None:
            command.extend(['--junitxml', str(junit_path)])
        return command, 'pytest'
    return [sys.executable, str(path)], 'script'


def check_executed(kind, log, junit_path):
    """A discovered suite that executes no non-skipped tests cannot pass."""
    if kind == 'unittest':
        match = re.search(rb'Ran ([0-9]+) tests? in ', log)
        if not match:
            return False, None, None
        total = int(match[1])
        summary = re.search(rb'(?m)^OK(?: \(([^)]*)\))?\s*$', log)
        skipped = re.search(rb'skipped=(\d+)', summary[1] or b'') if summary else None
        skipped = int(skipped[1]) if skipped else 0
        return total > skipped, total, skipped
    if kind == 'pytest':
        import xml.etree.ElementTree as ET
        try:
            root = ET.parse(junit_path).getroot()
            suites = [root] if root.tag == 'testsuite' else list(root.iter('testsuite'))
            total = sum(int(s.get('tests', '0')) for s in suites)
            skipped = sum(int(s.get('skipped', '0')) for s in suites)
            return total > skipped, total, skipped
        except (OSError, ET.ParseError, ValueError):
            return False, None, None
    # Script-based browser scenarios use their own assertions and exit status.
    return True, None, None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--pattern', action='append', help='Repeat to run the union of matching test files; defaults to test_*.py')
    parser.add_argument('--timeout', type=int, default=240)
    parser.add_argument('--output', type=Path, default=ROOT/'test-results')
    args = parser.parse_args()
    if args.timeout <= 0:
        parser.error('timeout must be positive')
    patterns = args.pattern or ['test_*.py']
    groups = [sorted((ROOT/'tests').glob(pattern)) for pattern in patterns]
    for pattern, matches in zip(patterns, groups):
        if not matches:
            parser.error('no tests matched: ' + pattern)
    files = sorted({path for matches in groups for path in matches})
    if not files:
        parser.error('no tests matched')
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    results = []
    for path in files:
        start = time.monotonic()
        kind = 'unknown'
        total = skipped = None
        junit_path = output/(path.stem+'.xml')
        try:
            if junit_path.exists():
                junit_path.unlink()
            command, kind = test_command(path, junit_path)
            completed = subprocess.run(command, cwd=ROOT, stdout=subprocess.PIPE,
                                       stderr=subprocess.STDOUT, timeout=args.timeout)
            log = completed.stdout
            status = 'pass' if completed.returncode == 0 else 'fail'
            code = completed.returncode
            executed, total, skipped = check_executed(kind, log, junit_path)
            if status == 'pass' and not executed:
                status, code = 'fail', 1
                log += b'\nERROR: no non-skipped discovered tests detected.\n'
        except (SyntaxError, UnicodeError) as exc:
            log = str(exc).encode('utf-8')
            status, code = 'fail', 1
        except subprocess.TimeoutExpired as exc:
            log = exc.stdout or b''
            status, code = 'timeout', None
        (output/(path.stem+'.log')).write_bytes(log)
        row = dict(file=path.name, kind=kind, status=status, returncode=code,
                   seconds=round(time.monotonic()-start, 2), tests=total, skipped=skipped)
        results.append(row)
        print(f"{status.upper():7} {path.name} ({row['seconds']} s)", flush=True)
        if status != 'pass':
            detail = log.decode('utf-8', errors='replace')
            # Keep the actual assertion or syntax error when a long embedded
            # JS command in CalledProcessError would otherwise bury it.
            if len(detail) > 5000:
                detail = detail[:2500] + '\n… middle omitted; full log in artifacts …\n' + detail[-2500:]
            print(detail, flush=True)
        (output/'summary.json').write_text(json.dumps(results, indent=2), encoding='utf-8')
    passed = sum(r['status']=='pass' for r in results)
    print(f'{passed}/{len(results)} test files passed. Real model quality is not certified.')
    return int(passed != len(results))

if __name__ == '__main__':
    raise SystemExit(main())
