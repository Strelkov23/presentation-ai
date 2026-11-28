"""Reproducible local browser benchmark. No competitor access or visual-quality claims."""
import argparse
import base64
import hashlib
import json
import platform
import re
import time
from datetime import datetime, timezone
from pathlib import Path
from PIL import Image, ImageOps, ImageDraw
from playwright.sync_api import sync_playwright
from check import check
from export_check import check_pptx

ROOT = Path(__file__).resolve().parent

def write_json(path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding='utf-8')

def make_contact_sheet(paths, output, columns=3):
    """Fixed-size review thumbnails; original screenshots remain untouched."""
    if not paths:return
    if not isinstance(columns,int) or columns<1:raise ValueError('columns must be a positive integer')
    columns=min(columns,len(paths))
    tile_w,tile_h=320,180
    margin,caption=12,24
    rows=(len(paths)+columns-1)//columns
    canvas=Image.new('RGB',(margin+columns*(tile_w+margin),margin+rows*(tile_h+caption+margin)),'#e6e9ef')
    draw=ImageDraw.Draw(canvas)
    for index,path in enumerate(paths):
        x=margin+(index%columns)*(tile_w+margin)
        y=margin+(index//columns)*(tile_h+caption+margin)
        with Image.open(path) as image:
            preview=ImageOps.contain(image.convert('RGB'),(tile_w,tile_h))
        canvas.paste(preview,(x+(tile_w-preview.width)//2,y+(tile_h-preview.height)//2))
        draw.text((x,y+tile_h+4),f'Slide {index+1:02}',fill='#202637')
    canvas.save(output)


def evaluate_status(content, layout, errors, blocked, export=None, generation=None):
    """Separate the measurable gates; an overall pass requires both."""
    content_ok=bool(content['count_ok'] and not any(content[k] for k in (
        'empty_headings','missing_fragments','forbidden_fragments','forbidden_in_notes')))
    layout_ok=layout['flagged']==0
    export_ok=export is None or export['pass']
    generation_ok=None
    if isinstance(generation,dict):
        if generation.get('count_complete') is False or generation.get('response_status')=='incomplete':
            generation_ok=False
        elif generation.get('count_complete') is True and generation.get('response_status')=='reported_complete':
            generation_ok=True
    return {'content_pass':content_ok,'layout_pass':layout_ok,'export_pass':export_ok if export is not None else None,
            'generation_pass':generation_ok,
            'status':'pass' if content_ok and layout_ok and export_ok and generation_ok is not False and not errors and not blocked else 'fail'}


def render_run(browser, case, directory, *, port=8765, mode='offline', model='', theme='science', art='editorial', rhythm='balanced'):
    """One isolated browser run; retain failures and evidence rather than silently retry."""
    directory.mkdir(parents=True, exist_ok=False)
    base = f'http://127.0.0.1:{port}'
    context = browser.new_context(viewport={'width': 1440, 'height': 1000}, device_scale_factor=1,
                                  service_workers='block')
    blocked, errors = [], []
    def route(request_route):
        url = request_route.request.url
        if url.startswith(base+'/') or url.startswith(('data:', 'blob:')):
            request_route.continue_()
        else:
            blocked.append(url)
            request_route.abort()
    context.route('**/*', route)
    page = context.new_page()
    page.on('pageerror', lambda e: errors.append(str(e)))
    task=case.get('task','')
    # Requirements are not source evidence. Pass them separately to the local model.
    request = dict(topic=case['topic'], material=case['material'], count=case['count'],
                   audience=case.get('audience','Научная и аналитическая аудитория'), task=task, genre=case.get('genre','auto'), mode=mode, model=model)
    write_json(directory/'task.json', {'task':task})
    write_json(directory/'request.json', request)
    result = dict(case=case['id'], mode=mode, model=model, theme=theme, art=art, rhythm=rhythm, status='error')
    started = time.monotonic()
    try:
        page.goto(base+'/', wait_until='load', timeout=30000)
        page.wait_for_function("typeof finishNewDeck==='function' && typeof makePptx==='function'")
        gen_start = time.monotonic()
        raw = None
        if mode != 'offline':
            # API is same-origin on the user-owned loopback server, not a cloud provider.
            response = context.request.post(base+'/api/generate', data=request, timeout=600000, max_redirects=0)
            raw = response.json()
            write_json(directory/'model-response.json', raw)
            if not response.ok:
                raise RuntimeError(f'Local generation HTTP {response.status}: {raw.get("error","")}')
        prepared = page.evaluate("""({raw,request,theme,art,rhythm})=>{
            const t=theme==='auto'?recommendGenTheme(request.topic,request.genre):themes.find(x=>x.id===theme);if(!t)throw Error('Unknown theme');
            const selectedArt=art==='auto'?(request.genre==='research'||request.genre==='report'?'minimal':request.genre==='creative'||request.genre==='product'?'bold':'editorial'):art;
            $('genIcons').checked=true;
            const extracted=raw?null:extractiveDeck(request.topic,request.material,request.count,{distribute:true});
            const source=raw?raw.slides:extracted.deck;
            const result=finishNewDeck({theme:validTheme({...t,art:selectedArt}),slides:source},request.count,true,{rhythm});
            return {...result,extraction:extracted?{total:extracted.total,used:extracted.used,shortfall:extracted.shortfall??0,actual:extracted.deck.length,outline_only:!!extracted.outlineOnly,document_coverage:extracted.documentCoverage||[],omitted:extracted.omitted||[]}:null};
        }""", dict(raw=raw, request=request, theme=theme, art=art, rhythm=rhythm))
        result['generation_seconds'] = round(time.monotonic()-gen_start, 3)
        deck = prepared['deck']
        result['actual_theme']={k:deck['theme'].get(k) for k in ('id','name','art','bg','fg','ac','font')}
        write_json(directory/'project.json', deck)
        result['design_report'] = prepared.get('report','')
        result['generation_metrics'] = raw.get('report',{}).get('generation_metrics',[]) if raw else []
        result['model_audit'] = {k:raw.get('report',{}).get(k) for k in ('warnings','numeric_coverage','missing_numeric_evidence','coverage','stage_warning','content_defects','outline_content','term_coverage','generation_result')} if raw else None
        result['extraction'] = prepared.get('extraction')
        result['content_check'] = check(case, deck)
        result['layout_check'] = page.evaluate('deck=>presentationQualityReport(deck)',deck)
        write_json(directory/'layout-check.json',result['layout_check'])
        page.evaluate("""deck=>{project=validate(deck);selected=0;changed();
            const p=document.createElement('div');p.id='benchmark-preview';
            p.style.cssText='position:fixed;left:0;top:0;width:960px;height:540px;container-type:inline-size;overflow:hidden;z-index:2147483647;background:white';
            document.body.append(p);
        }""", deck)
        screenshots=[]
        for i in range(len(deck['slides'])):
            page.evaluate("""i=>{const p=$('benchmark-preview');const slide=renderSlide(project.slides[i],-1);
                const number=slide.querySelector('.foot span:last-child');if(number)number.textContent=String(i+1).padStart(2,'0');
                slide.style.width='960px';slide.style.height='540px';slide.style.boxShadow='none';slide.style.margin='0';p.replaceChildren(slide);
            }""", i)
            page.evaluate("""async()=>{await document.fonts.ready;
                await Promise.all([...$('benchmark-preview').querySelectorAll('img')].map(img=>img.decode()));
            }""")
            screenshot=directory/f'slide-{i+1:02}.png'
            page.locator('#benchmark-preview .slide').screenshot(path=str(screenshot),timeout=30000,animations='disabled')
            with Image.open(screenshot) as image:
                if image.size!=(960,540):
                    raise RuntimeError(f'Unexpected screenshot size: {image.size}')
            screenshots.append(screenshot)
        make_contact_sheet(screenshots,directory/'contact-sheet.png')
        page.evaluate("()=>$('benchmark-preview').remove()")
        pptx = page.evaluate("""async()=>{const diagnostics=[];const data=await makePptx(diagnostics).write({outputType:'base64'});return {data,diagnostics}}""")
        payload=base64.b64decode(pptx['data'], validate=True)
        (directory/'presentation.pptx').write_bytes(payload)
        result['export_check']=check_pptx(payload,deck)
        result['export_check']['preflight']=pptx['diagnostics']
        write_json(directory/'export-check.json',result['export_check'])
        result.update(evaluate_status(result['content_check'],result['layout_check'],errors,blocked,result['export_check'],(result['model_audit'] or {}).get('generation_result')))
    except Exception as exc:
        result['error'] = f'{type(exc).__name__}: {exc}'
    finally:
        result['elapsed_seconds'] = round(time.monotonic()-started, 3)
        result['browser_errors'] = errors
        result['blocked_browser_requests'] = blocked
        write_json(directory/'result.json', result)
        context.close()
    return result

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mode', choices=['offline','draft','refine','pipeline'], default='offline')
    parser.add_argument('--model', default='')
    parser.add_argument('--port', type=int, default=8765)
    parser.add_argument('--repeat', type=int, default=3)
    parser.add_argument('--theme', default='science', help='Theme ID or auto for topic-based selection')
    parser.add_argument('--art', choices=['auto','editorial','minimal','bold'], default='editorial')
    parser.add_argument('--rhythm', choices=['calm','balanced','varied'], default='balanced')
    parser.add_argument('--case', action='append', dest='ids')
    parser.add_argument('--cases', type=Path, action='append', help='Repeat to combine case suites; default: core cases.json')
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--chromium', help='Optional installed Chromium executable')
    args = parser.parse_args()
    if args.mode != 'offline' and not args.model.strip():
        parser.error('--model required for local model generation')
    if not 1<=args.repeat<=10 or not 1<=args.port<=65535:
        parser.error('Invalid repeat count or port')
    case_paths=args.cases or [ROOT/'cases.json']
    sources=[(p,p.read_bytes()) for p in case_paths]
    cases=[case for _,raw in sources for case in json.loads(raw)]
    raw_cases=sources[0][1] if len(sources)==1 else json.dumps(cases,ensure_ascii=False,sort_keys=True).encode('utf-8')
    if not cases or len({c['id'] for c in cases})!=len(cases) or any(
        not re.fullmatch(r'[a-zA-Z0-9_-]+',c['id']) for c in cases):
        parser.error('Invalid or duplicate case IDs')
    if args.ids:
        if set(args.ids)-{c['id'] for c in cases}:
            parser.error('Unknown case ID')
        cases=[c for c in cases if c['id'] in args.ids]
    args.output.mkdir(parents=True, exist_ok=False)
    metadata = dict(started=datetime.now(timezone.utc).isoformat(), system=platform.platform(),
                    python=platform.python_version(), cases_sha256=hashlib.sha256(raw_cases).hexdigest(),
                    mode=args.mode, model=args.model, theme=args.theme, art=args.art, rhythm=args.rhythm, repeat=args.repeat,
                    case_sources=[{'file':p.name,'sha256':hashlib.sha256(raw).hexdigest()} for p,raw in sources],
                    selected_case_ids=[c['id'] for c in cases],
                    limitations='Preliminary text checks and browser render only; no human or competitor assessment. Offline mode is extractive, not a neural model.')
    write_json(args.output/'metadata.json', metadata)
    results=[]
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=args.chromium, args=['--no-sandbox'])
        metadata['browser_version']=browser.version
        write_json(args.output/'metadata.json',metadata)
        try:
            for case in cases:
                for repeat in range(1,args.repeat+1):
                    r=render_run(browser,case,args.output/f"{case['id']}-{repeat:02}",port=args.port,
                                 mode=args.mode,model=args.model,theme=args.theme,art=args.art,rhythm=args.rhythm)
                    results.append(dict(r, repeat=repeat))
                    write_json(args.output/'summary.json',results)
                    print(case['id'],repeat,r['status'],r['elapsed_seconds'],flush=True)
                    print(json.dumps({k:r.get(k) for k in ('case','status','content_pass','layout_pass','export_pass','generation_pass','export_check','extraction','generation_metrics','model_audit','content_check','layout_check','error')},ensure_ascii=False),flush=True)
        finally:
            browser.close()
    totals={'runs':len(results),'overall_pass':sum(r['status']=='pass' for r in results),
            'content_pass':sum(r.get('content_pass',False) for r in results),
            'layout_pass':sum(r.get('layout_pass',False) for r in results),
            'export_pass':sum(r.get('export_pass') is True for r in results),
            'generation_pass':sum(r.get('generation_pass') is True for r in results),
            'generation_incomplete':sum(r.get('generation_pass') is False for r in results),
            'generation_unknown_or_offline':sum(r.get('generation_pass') is None for r in results),
            'errors':sum(r['status']=='error' for r in results)}
    write_json(args.output/'totals.json',totals)
    print(json.dumps(totals,ensure_ascii=False),flush=True)
    if any(r['status']=='error' or r['browser_errors'] or r['blocked_browser_requests'] for r in results):
        return 2
    return int(any(r['status']!='pass' or r['layout_check']['flagged'] for r in results))

if __name__ == '__main__':
    raise SystemExit(main())
