"""Local launcher tests: no model downloads and no external network."""
import contextlib
import io
import json
import socket
import sys
import unittest
from pathlib import Path
from unittest.mock import Mock, patch
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import start


class LauncherTests(unittest.TestCase):
    def probe(self, data=None, raw=None):
        opener = Mock()
        response = io.BytesIO(raw if raw is not None else json.dumps(data).encode())
        opener.open.return_value = response
        result = start.probe_models(opener)
        opener.open.assert_called_once_with('http://127.0.0.1:11434/api/tags', timeout=4)
        return result

    def test_port_validation(self):
        for value in ('1', '8765', '65535'):
            self.assertEqual(start.configured_port(value), int(value))
        for value in ('0', '65536', '', ' 8765', '-1', '1e3', 'abc', None):
            with self.subTest(value=value), self.assertRaises(ValueError):
                start.configured_port(value)

    def test_occupied_port(self):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.bind(('127.0.0.1', 0))
            sock.listen(1)
            self.assertFalse(start.port_available(sock.getsockname()[1]))

    def test_model_candidates(self):
        result = self.probe({'models': [{'name': 'qwen2.5:3b'}, {'name': 'qwen2.5:3b'},
                             {'name': 'cloud-model'}, {'name': ' '}, {'name': 7}, None]})
        self.assertEqual(result, {'status': 'listed', 'models': ['qwen2.5:3b']})
        self.assertEqual(self.probe({'models': [{'name': 'cloud-model'}]})['status'], 'empty')

    def test_invalid_model_response(self):
        for data in (None, [], {}, {'models': 'invalid'}):
            self.assertEqual(self.probe(data)['status'], 'unavailable')
        for raw in (b'{invalid', b'x'*2_000_001):
            self.assertEqual(self.probe(raw=raw)['status'], 'unavailable')
        opener = Mock()
        opener.open.side_effect = OSError('offline')
        self.assertEqual(start.probe_models(opener)['status'], 'unavailable')

    def test_ai_check_is_independent(self):
        with patch.object(start, 'interpreter', side_effect=AssertionError('unexpected venv access')):
            for status, expected in (('listed', 0), ('empty', 2), ('unavailable', 2)):
                with patch.object(start, 'probe_models', return_value={'status':status,'models':['local'] if status=='listed' else []}), contextlib.redirect_stdout(io.StringIO()):
                    self.assertEqual(start.main(['--check-ai']), expected)

    def test_launch_without_model(self):
        py = Mock(); py.is_file.return_value = True
        with patch.object(start, 'interpreter', return_value=py), patch.object(start, 'port_available', return_value=True), patch.object(start, 'probe_models', side_effect=AssertionError('must not require a model')), patch.object(start.subprocess, 'run', return_value=Mock(returncode=0)) as run, patch.dict(start.os.environ, {'PRESENTATION_PORT':'8765'}), contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(start.main([]), 0)
            self.assertEqual(run.call_count, 2)
            self.assertEqual(run.call_args.kwargs['env']['OLLAMA_NO_CLOUD'], '1')
            self.assertTrue(run.call_args.args[0][-1].endswith('server.py'))

    def test_launch_blocked_port(self):
        py = Mock(); py.is_file.return_value = True
        with patch.object(start, 'interpreter', return_value=py), patch.object(start, 'port_available', return_value=False), patch.object(start.subprocess, 'run', return_value=Mock(returncode=0)) as run, patch.dict(start.os.environ, {'PRESENTATION_PORT':'8765'}), contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(start.main([]), 2)
            self.assertEqual(run.call_count, 1)


if __name__ == '__main__':
    unittest.main()
