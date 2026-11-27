"""Prepare and run the local Presentation AI studio; no model downloads."""
import argparse
import os
from pathlib import Path
import subprocess
import sys
import venv

ROOT = Path(__file__).resolve().parent
ENV = ROOT / '.venv'


def interpreter():
    return ENV / ('Scripts/python.exe' if os.name == 'nt' else 'bin/python')


def main():
    parser = argparse.ArgumentParser(description='Presentation AI: local setup and launch')
    parser.add_argument('--setup', action='store_true', help='Create .venv and install requirements (may use internet)')
    parser.add_argument('--check', action='store_true', help='Check environment without starting the server')
    args = parser.parse_args()
    if sys.version_info < (3, 10):
        print('Python 3.10+ is required.', file=sys.stderr)
        return 2
    if args.setup and args.check:
        parser.error('--setup and --check cannot be combined')
    py = interpreter()
    try:
        if args.setup:
            if not py.is_file():
                venv.EnvBuilder(with_pip=True).create(ENV)
            subprocess.run([str(py), '-m', 'pip', 'install', '-r', str(ROOT / 'requirements.txt')], cwd=ROOT, check=True)
        if not py.is_file():
            print('Environment not ready. Run: python start.py --setup', file=sys.stderr)
            return 2
        result = subprocess.run([str(py), '-c', 'import pypdf, openpyxl'], cwd=ROOT)
        if result.returncode:
            print('Missing dependencies. Run: python start.py --setup', file=sys.stderr)
            return 2
        if args.check:
            print('Document dependencies available. AI models are separate and have not been checked.')
            return 0
        env = os.environ.copy()
        env['OLLAMA_NO_CLOUD'] = '1'
        print('Starting local studio. Open the address printed by server.py. Press Ctrl+C to stop.', flush=True)
        return subprocess.run([str(py), str(ROOT / 'server.py')], cwd=ROOT, env=env).returncode
    except KeyboardInterrupt:
        return 130
    except (OSError, subprocess.CalledProcessError) as exc:
        print(f'Setup/start failed: {exc}', file=sys.stderr)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
