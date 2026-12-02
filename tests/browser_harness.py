"""Assemble the current editor HTML for offline browser tests."""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = re.compile(r'<script src="([^"?]+)(?:\?v=[A-Za-z0-9_-]+)?"></script>')

def editor_html(overrides=None):
    """Inline every declared local asset in document order; optional test-only transforms."""
    # Tests default to an offline, disabled hosted configuration even after a
    # public deployment. Cloud tests opt in explicitly via overrides.
    overrides = dict(overrides or {})
    html = (ROOT / 'index.html').read_text(encoding='utf-8')
    paths = SCRIPT.findall(html)
    if not paths or len(paths) != len(set(paths)):
        raise ValueError('Missing or repeated local scripts')
    if set(overrides) - set(paths):
        raise ValueError('Unknown script override')
    if 'hosted-config.js' in paths:
        overrides.setdefault('hosted-config.js', lambda _: 'window.PRESENTATION_HOSTED_CONFIG=Object.freeze({enabled:false});')
    def inline(match):
        name = match[1]
        path = (ROOT / name).resolve()
        if ROOT not in path.parents or not path.is_file():
            raise ValueError('Invalid local script: ' + name)
        js = path.read_text(encoding='utf-8')
        if name in overrides:
            js = overrides[name](js)
        return '<script>' + re.sub(r'</script', lambda _: r'<\/script', js, flags=re.I) + '</script>'
    return SCRIPT.sub(inline, html)
