"""Build a minimal, public-only site directory for a new HTTPS domain.

Does not deploy, register a domain, obtain certificates or start a service.
"""
import argparse
import hashlib
import json
import tarfile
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
    'diagrams.js', 'creationimages.js', 'numbercheck.js', 'templategeometry.js', 'assistantchat.js', 'vendor/pptxgen.bundle.js', 'vendor/dagre.min.js', 'vendor/dagre.min.js.LEGAL.txt', 'vendor/graphlib-LICENSE.txt',
)
def checked_origin(origin):
    u = urlsplit(origin)
    host = u.hostname or ''
    if (u.scheme != 'https' or u.netloc != host or not re.fullmatch(
            r'(?=.{1,253}$)(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?',host)
            or u.path not in ('','/') or u.query or u.fragment):
        raise ValueError('Specify a dedicated HTTPS domain (ASCII or punycode, without path or port).')
    return 'https://'+host

KONVA_ARCHIVE_SHA1 = '8fccd7941aa1a380be4380add06718a62dda7543'

def stage_konva(stage, archive, root):
    # The archive is the exact npm package inspected by the successful CI run.
    # npm verifies registry integrity before supplying the archive; this pin
    # additionally detects a different release artifact. Never extract paths.
    archive=Path(archive)
    if not archive.is_file() or archive.stat().st_size>8*1024*1024:
        raise ValueError('Missing or oversized Konva archive')
    if hashlib.sha1(archive.read_bytes()).hexdigest()!=KONVA_ARCHIVE_SHA1:
        raise ValueError('Unexpected Konva archive checksum')
    with tarfile.open(archive,'r:gz') as package:
        member=package.getmember('package/konva.min.js')
        if not member.isfile() or not 1<=member.size<=2*1024*1024:
            raise ValueError('Invalid Konva browser bundle')
        data=package.extractfile(member).read()
    (stage/'vendor/konva.min.js').write_bytes(data)
    for name in ('konva-prototype.js','konva-editor-ui.js','KONVA-LICENSE.txt'):
        shutil.copyfile(root/'benchmarks'/name,stage/'vendor'/name)
    index=stage/'index.html'
    html=index.read_text(encoding='utf-8')
    anchor='<script src="numbercheck.js"></script>'
    if html.count(anchor)!=1:raise ValueError('Editor script anchor not found')
    scripts=''.join('<script src="vendor/'+name+'"></script>' for name in
                    ('konva.min.js','konva-prototype.js','konva-editor-ui.js'))
    index.write_text(html.replace(anchor,anchor+scripts),encoding='utf-8')

def checked_api_origin(origin):
    # Match the strict browser transport contract. Do not silently normalize
    # a path, trailing slash, user information, IP literal or port.
    validated = checked_origin(origin)
    if origin != validated or not re.match(r'[a-z]', validated.rsplit('.',1)[-1]):
        raise ValueError('Specify an exact HTTPS API origin with a DNS hostname.')
    return validated

def build(destination, origin, enable_ai=False, root=ROOT, konva_archive=None, api_origin=None, editor_pilot=False):
    origin = checked_origin(origin)
    # This GitHub Pages project is served under a repository path, not /.
    # Preserve its canonical address for both activation and rollback builds.
    canonical = CURRENT if origin == 'https://strelkov23.github.io' else origin+'/'
    if api_origin is not None:
        if not enable_ai:
            raise ValueError('An external API origin requires explicit --enable-ai.')
        api_origin = checked_api_origin(api_origin)
    if editor_pilot and (origin != 'https://strelkov23.github.io' or not api_origin
                         or api_origin == origin or not enable_ai):
        raise ValueError('Editor pilot requires the existing GitHub Pages origin and a separate enabled HTTPS API.')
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
                dest.write_text(source.read_text(encoding='utf-8').replace(CURRENT,canonical),encoding='utf-8')
            elif name == 'hosted-config.js':
                config = '{enabled:'+str(bool(enable_ai)).lower()
                if api_origin is not None:
                    config += ',apiOrigin:'+json.dumps(api_origin,ensure_ascii=True)
                if editor_pilot:
                    config += ',editorPilot:true'
                dest.write_text('window.PRESENTATION_HOSTED_CONFIG=Object.freeze('+config+'});\n',encoding='utf-8')
            else:
                shutil.copyfile(source,dest)
        if konva_archive is not None:stage_konva(stage,konva_archive,root)
        (stage/'robots.txt').write_text('User-agent: *\nAllow: /\nDisallow: /api/\nSitemap: '+canonical+'sitemap.xml\n',encoding='utf-8')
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
    parser.add_argument('--enable-ai',action='store_true',help='Only after the hosted gateway passes deployment and access checks.')
    parser.add_argument('--konva-archive',type=Path,help='Optional exact npm tarball konva@10.11.0 for a separate advanced-editor build.')
    parser.add_argument('--api-origin',help='Optional verified HTTPS inference origin; no credentials or paths.')
    parser.add_argument('--editor-pilot',action='store_true',help='Opt-in closed external editor testing; no access token is embedded.')
    args=parser.parse_args()
    print(build(args.output,args.origin,args.enable_ai,konva_archive=args.konva_archive,api_origin=args.api_origin,editor_pilot=args.editor_pilot))
