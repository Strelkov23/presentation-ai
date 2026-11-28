"""Prepare and run the local Presentation AI studio; no model downloads."""
import argparse
import json
import os
from pathlib import Path
import re
import socket
import subprocess
import sys
import urllib.error
import urllib.request
import venv

ROOT = Path(__file__).resolve().parent
ENV = ROOT / '.venv'


def interpreter():
    return ENV / ('Scripts/python.exe' if os.name == 'nt' else 'bin/python')


def configured_port(value):
    if not isinstance(value, str) or not re.fullmatch(r'[0-9]{1,5}', value):
        raise ValueError('PRESENTATION_PORT must be an integer from 1 to 65535.')
    port = int(value)
    if not 1 <= port <= 65535:
        raise ValueError('PRESENTATION_PORT must be an integer from 1 to 65535.')
    return port


def port_available(port):
    # Advisory only: the server itself is responsible for binding atomically.
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        try:
            sock.bind(('127.0.0.1', port))
        except OSError:
            return False
        return True


def probe_models(opener=None):
    """Use the same loopback endpoint and cloud-name filter as server.py."""
    if opener is None:
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        with opener.open('http://127.0.0.1:11434/api/tags', timeout=4) as response:
            raw = response.read(2_000_001)
        if len(raw) > 2_000_000:
            raise ValueError('Oversized model list')
        data = json.loads(raw)
        if not isinstance(data, dict) or not isinstance(data.get('models'), list):
            raise ValueError('Invalid model list')
        names = list(dict.fromkeys(m['name'] for m in data['models']
                     if isinstance(m, dict) and isinstance(m.get('name'), str)
                     and m['name'].strip() and not re.search(r'cloud', m['name'], re.I)))[:100]
        return {'status': 'listed' if names else 'empty', 'models': names}
    except (OSError, ValueError):
        return {'status': 'unavailable', 'models': []}


def show_model_status(result):
    if result['status'] == 'listed':
        print('Ollama lists local model candidates: '+', '.join(result['models']))
        print('Listing does not verify inference or offline-only execution.')
    elif result['status'] == 'empty':
        print('Ollama is reachable, but no permitted model is listed. Install a local model separately.')
    else:
        print('Ollama is unavailable at 127.0.0.1:11434 or returned an invalid list. Start Ollama separately.')
    print('The browser editor works without Ollama; neural generation requires a working local model.')


def main(argv=None):
    parser = argparse.ArgumentParser(description='Presentation AI: local setup and launch')
    action = parser.add_mutually_exclusive_group()
    action.add_argument('--setup', action='store_true', help='Create .venv and install requirements (may use internet)')
    action.add_argument('--check', action='store_true', help='Check environment without starting the server')
    action.add_argument('--check-ai', action='store_true', help='List local model candidates without downloading or generating')
    args = parser.parse_args(argv)
    if sys.version_info < (3, 10):
        print('Python 3.10+ is required.', file=sys.stderr)
        return 2
    if args.check_ai:
        result = probe_models()
        show_model_status(result)
        return 0 if result['status'] == 'listed' else 2
    py = interpreter()
    try:
        port = configured_port(os.environ.get('PRESENTATION_PORT', '8765'))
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
            print('Document dependencies available. AI models: python start.py --check-ai')
            print(f'Configured loopback address: http://127.0.0.1:{port}')
            print('Port check: '+('available' if port_available(port) else 'in use or unavailable'))
            return 0
        if not port_available(port):
            print(f'Port {port} is already in use or unavailable. Stop the other server or choose PRESENTATION_PORT.', file=sys.stderr)
            return 2
        env = os.environ.copy()
        env['OLLAMA_NO_CLOUD'] = '1'
        print('Starting local studio. Open the address printed by server.py. Press Ctrl+C to stop.', flush=True)
        return subprocess.run([str(py), str(ROOT / 'server.py')], cwd=ROOT, env=env).returncode
    except KeyboardInterrupt:
        return 130
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    except (OSError, subprocess.CalledProcessError) as exc:
        print(f'Setup/start failed: {exc}', file=sys.stderr)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
