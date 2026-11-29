"""Build a minimal, public-only site directory for a new HTTPS domain.

Does not deploy, register a domain, obtain certificates or start a service.
"""
import argparse
import re
import shutil
import tempfile
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
CURRENT = 'https://strelkov23.github.io/presentation-ai/'
PUBLIC = (
    'index.html', 'about.html', 'favicon.svg', 'sitemap.xml',
    'app.js', 'free.js', 'library.js', 'ai.js', 'hostedai.js',
    'hosted-config.js', 'browserai.js', 'browserai-worker.js',
    'browserai-cpu.js', 'opensources.js', 'documents.js', 'browserdocs.js',
    'design.js', 'visuals.js', 'datacharts.js', 'knowledge.js', 'photos.js',
    'presenter.js', 'autovisual.js', 'imagelibrary.js', 'imagegen.js',
    'diagrams.js', 'creationimages.js', 'numbercheck.js', 'vendor/pptxgen.bundle.js', 'vendor/dagre.min.js', 'vendor/dagre.min.js.LEGAL.txt', 'vendor/graphlib-LICENSE.txt',
)
def checked_origin(origin):
    u = urlsplit(origin)
    host = u.hostname or ''
    if (u.scheme != 'https' or u.netloc != host or not re.fullmatch(
            r'(?=.{1,253}$)(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?',host)
            or u.path not in ('','/') or u.query or u.fragment):
        raise ValueError('Specify a dedicated HTTPS domain (ASCII or punycode, without path or port).')
    return 'https://'+host

def build(destination, origin, enable_ai=False, root=ROOT):
    origin = checked_origin(origin)
    target = Path(destination).resolve()
    root = Path(root).resolve()
    if target.exists() or target == root or target in root.parents:
        raise ValueError('Destination must be a new directory, not the repository or its parent.')
    target.parent.mkdir(parents=True,exist_ok=True)
    stage = Path(tempfile.mkdtemp(prefix='.presentation-build-',dir=target.parent))
    try:
        for name in PUBLIC:
            source = root/name
            if not source.is_file() or source.is_symlink() or root not in source.resolve().parents:
                raise ValueError('Missing or unsafe public file: '+name)
            dest = stage/name
            dest.parent.mkdir(parents=True,exist_ok=True)
            if name in ('index.html','about.html','sitemap.xml'):
                dest.write_text(source.read_text(encoding='utf-8').replace(CURRENT,origin+'/'),encoding='utf-8')
            elif name == 'hosted-config.js':
                dest.write_text('window.PRESENTATION_HOSTED_CONFIG=Object.freeze({enabled:'+str(bool(enable_ai)).lower()+'});\n',encoding='utf-8')
            else:
                shutil.copyfile(source,dest)
        (stage/'robots.txt').write_text('User-agent: *\nAllow: /\nDisallow: /api/\nSitemap: '+origin+'/sitemap.xml\n',encoding='utf-8')
        stage.chmod(0o755)
        for item in stage.rglob('*'):
            item.chmod(0o755 if item.is_dir() else 0o644)
        if target.exists():
            raise ValueError('Destination already exists.')
        stage.rename(target)
    finally:
        if stage.exists():
            shutil.rmtree(stage)
    return target

if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--origin',required=True)
    parser.add_argument('--output',required=True)
    parser.add_argument('--enable-ai',action='store_true',help='Only after the same-origin hosted gateway passes deployment checks.')
    args=parser.parse_args()
    print(build(args.output,args.origin,args.enable_ai))
