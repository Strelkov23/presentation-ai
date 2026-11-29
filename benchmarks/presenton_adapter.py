"""Opt-in local Presenton integration; use its own generator, not a replica.

API contract inspected at presenton/presenton commit
ac708abeb2ef9ffaad8aaae6d57589a1db2b192d. No public endpoint, no remote URLs,
no automatic model installation, no account bypass and no automatic retries.
"""
import argparse
import hashlib
import http.client
import io
import json
import re
import time
import uuid
import zipfile
from pathlib import Path, PurePosixPath
from urllib.parse import quote
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parent
UPSTREAM = 'ac708abeb2ef9ffaad8aaae6d57589a1db2b192d'
GENERATION_PATH = '/api/v1/ppt/presentation/generate'
TEMPLATES = frozenset(('civic','dynamic','editorial','executive','general','horizon',
    'landmark','modern','momentum','mosaic','nova','pulse','signal','standard','swift','verdant'))
MAX_JSON = 1024 * 1024
MAX_PPTX = 64 * 1024 * 1024
MAX_XML = 4 * 1024 * 1024
MAX_UNPACKED = 256 * 1024 * 1024


def text(value, limit, required=False):
    if not isinstance(value, str) or len(value) > limit or required and not value.strip():
        raise ValueError('Invalid case text')
    return value.strip()


def payload(case, template='general'):
    if template not in TEMPLATES:
        raise ValueError('Unknown reviewed built-in template')
    count=case.get('count')
    if type(count) is not int or not 1<=count<=20:
        raise ValueError('Choose 1–20 slides')
    topic=text(case.get('topic'),180,True)
    material=text(case.get('material',''),20000)
    task=text(case.get('task',''),1200)
    audience=text(case.get('audience',''),160)
    content=topic+('\n\nИсходный материал:\n'+material if material else '')
    instructions='Сохраняй исходные числа, единицы, смысл и ограничения. Не выдумывай источники.'
    if task:instructions+='\n'+task
    if audience:instructions+='\nАудитория: '+audience
    return {'content':content,'instructions':instructions,'n_slides':count,
            'language':'Russian','template':template,'web_search':False,
            'export_as':'pptx','include_title_slide':True,
            'include_table_of_contents':False,'trigger_webhook':False}


def export_path(value):
    # The reviewed Docker deployment exports under /app_data/exports/.
    # No arbitrary local filesystem reads, absolute HTTP URLs or redirects.
    if not isinstance(value,str) or len(value)>1000 or not value.startswith('/app_data/exports/'):
        raise ValueError('Export is not under the approved Docker export root')
    parts=value.split('/')[1:]
    if any(p in ('','.','..') or any(c in p for c in ('\\','%','?','#','\x00','\r','\n')) for p in parts):
        raise ValueError('Invalid export path')
    if PurePosixPath(value).suffix.lower()!='.pptx':
        raise ValueError('Expected PowerPoint export')
    return '/'+ '/'.join(quote(p,safe='') for p in parts)


class LocalPresenton:
    def __init__(self, port=5001, timeout=600):
        if type(port) is not int or not 1<=port<=65535 or not 1<=timeout<=900:
            raise ValueError('Invalid local connection limits')
        self.port=port
        self.timeout=timeout

    def request(self, method, path, body=None, limit=MAX_JSON):
        connection=http.client.HTTPConnection('127.0.0.1',self.port,timeout=self.timeout)
        try:
            headers={'Accept':'application/json' if body is not None else 'application/octet-stream'}
            data=None
            if body is not None:
                headers['Content-Type']='application/json'
                data=json.dumps(body,ensure_ascii=False).encode('utf-8')
            connection.request(method,path,body=data,headers=headers)
            response=connection.getresponse()
            # Do not follow redirects or print arbitrary response bodies.
            if response.status!=200:
                raise ValueError('Presenton returned HTTP '+str(response.status))
            declared=response.getheader('Content-Length')
            if declared is not None and not 0<=int(declared)<=limit:
                raise ValueError('Response too large')
            raw=response.read(limit+1)
            if len(raw)>limit:raise ValueError('Response too large')
            return raw
        finally:connection.close()

    def generate(self, case, template='general'):
        request=payload(case,template)
        result=json.loads(self.request('POST',GENERATION_PATH,request))
        if not isinstance(result,dict):raise ValueError('Invalid generation response')
        ident=str(uuid.UUID(result['presentation_id']))
        if result.get('edit_path')!='/presentation?id='+ident:
            raise ValueError('Invalid editor path')
        path=export_path(result.get('path'))
        raw=self.request('GET',path,limit=MAX_PPTX)
        return ident,raw


def inspect_pptx(raw,case):
    """Bounded read-only inspection; no extraction or execution of embedded data."""
    if len(raw)>MAX_PPTX:raise ValueError('PPTX too large')
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        entries=archive.infolist()
        if len(entries)>5000 or sum(e.file_size for e in entries)>MAX_UNPACKED:
            raise ValueError('PPTX archive exceeds inspection limits')
        names={e.filename for e in entries}
        if len(names)!=len(entries) or not {'[Content_Types].xml','ppt/presentation.xml'}<=names:
            raise ValueError('Invalid PPTX package')
        # Count actual slide XML entries, not thumbnail/notes files.
        slides=sorted((n for n in names if re.fullmatch(r'ppt/slides/slide[1-9]\d*\.xml',n)),
                      key=lambda n:int(re.search(r'\d+',n).group()))
        if not 1<=len(slides)<=100:raise ValueError('Invalid PPTX slide count')
        strings=[];nonempty=0;native_text_boxes=0
        for name in slides:
            if archive.getinfo(name).file_size>MAX_XML:raise ValueError('Slide XML too large')
            xml=archive.read(name)
            if b'<!DOCTYPE' in xml.upper() or b'<!ENTITY' in xml.upper():
                raise ValueError('Unsupported XML declarations')
            root=ET.fromstring(xml)
            text_nodes=[v.text or '' for v in root.iter('{http://schemas.openxmlformats.org/drawingml/2006/main}t')]
            text_value='\n'.join(text_nodes).strip()
            strings.append(text_value)
            nonempty+=bool(text_value)
            native_text_boxes+=sum(1 for sp in root.iter('{http://schemas.openxmlformats.org/presentationml/2006/main}sp')
                if any((v.text or '').strip() for v in sp.iter('{http://schemas.openxmlformats.org/drawingml/2006/main}t')))
    all_text='\n'.join(strings).casefold()
    return {'slides':len(slides),'expected_slides':case['count'],
            'count_matches':len(slides)==case['count'],'slides_with_text':nonempty,
            'native_text_shapes':native_text_boxes,
            'missing_required':[v for v in case.get('required',[]) if v.casefold() not in all_text],
            'forbidden_found':[v for v in case.get('forbidden',[]) if v.casefold() in all_text],
            'limitations':'Lexical checks only. Requires human factual, layout and PowerPoint compatibility review.'}


def run_case(client,case,output,template='general'):
    output=Path(output)
    if output.exists():raise ValueError('Output directory already exists')
    start=time.monotonic()
    ident,raw=client.generate(case,template)
    elapsed=round(time.monotonic()-start,3)
    report=inspect_pptx(raw,case)
    report.update(engine='Presenton',reference_commit=UPSTREAM,template=template,
                  case=case.get('id','custom'),presentation_id=ident,seconds=elapsed,
                  sha256=hashlib.sha256(raw).hexdigest(),
                  artifact='presentation.pptx',status='generated_not_human_reviewed')
    output.mkdir(parents=True,exist_ok=False)
    (output/'presentation.pptx').write_bytes(raw)
    (output/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    return report


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--case',required=True)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--port',type=int,default=5001)
    parser.add_argument('--timeout',type=int,default=600)
    parser.add_argument('--template',choices=sorted(TEMPLATES),default='general')
    args=parser.parse_args()
    suite=[c for name in ('cases.json','universal_cases.json')
           for c in json.loads((ROOT/name).read_text(encoding='utf-8'))]
    case=next((c for c in suite if c['id']==args.case),None)
    if case is None:parser.error('Unknown benchmark case')
    report=run_case(LocalPresenton(args.port,args.timeout),case,args.output,args.template)
    print(json.dumps(report,ensure_ascii=False,indent=2))
    return 0 if report['count_matches'] and not report['missing_required'] and not report['forbidden_found'] else 1


if __name__=='__main__':
    raise SystemExit(main())
