"""Public package excludes private files and rewrites discovery metadata."""
from pathlib import Path
import sys
import tempfile
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'deployment'))
import build_public as b
original_config=(ROOT/'hosted-config.js').read_bytes()
with tempfile.TemporaryDirectory() as tmp:
    path=Path(tmp)/'public'
    b.build(path,'https://slides.example.org')
    assert set(p.relative_to(path).as_posix() for p in path.rglob('*') if p.is_file())==set(b.PUBLIC)|{'robots.txt'}
    assert 'enabled:false' in (path/'hosted-config.js').read_text()
    for name in ['index.html','about.html','sitemap.xml','robots.txt']:
        text=(path/name).read_text(encoding='utf-8')
        assert 'https://slides.example.org/' in text,name
        assert b.CURRENT not in text,name
    assert not (path/'hosted_gateway.py').exists()
    assert not (path/'server.py').exists()
    assert 'Disallow: /api/' in (path/'robots.txt').read_text()
    b.build(Path(tmp)/'enabled','https://slides.example.org',True)
    assert 'enabled:true' in (Path(tmp)/'enabled'/'hosted-config.js').read_text()
    assert (ROOT/'hosted-config.js').read_bytes()==original_config
    try: b.build(path,'https://slides.example.org')
    except ValueError: pass
    else: raise AssertionError('overwrote existing build')
for bad in ['http://slides.example.org','https://slides.example.org/path','https://user@slides.example.org','https://slides.example.org:443','https://slides.example.org?x=1','https://localhost']:
    try: b.checked_origin(bad)
    except ValueError: pass
    else: raise AssertionError(bad)
print('PASS: public-only staging, canonical/sitemap/robots, opt-in hosted configuration')
