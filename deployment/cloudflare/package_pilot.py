"""Build a private Workers AI pilot package without deploying or using credentials."""
import argparse
import hashlib
import json
import re
import shutil
import sys
import tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'deployment'))
from build_public import build,checked_origin

def package(output,origin,daily_calls=10,editor_pilot=False,public_daily_calls=0):
    origin=checked_origin(origin)
    if not re.fullmatch(r'https://presentation-ai-pilot\.[a-z0-9-]+\.workers\.dev',origin):
        raise ValueError('Use the exact presentation-ai-pilot workers.dev address')
    if type(daily_calls) is not int or not 1<=daily_calls<=100:
        raise ValueError('Daily calls must be between 1 and 100')
    if type(public_daily_calls) is not int or not 0<=public_daily_calls<=min(20,daily_calls-1):
        raise ValueError('Public beta calls must be 0–20 and leave at least one private call.')
    target=Path(output).resolve()
    if target.exists() or target==ROOT or target in ROOT.parents:
        raise ValueError('Choose a new directory')
    target.parent.mkdir(parents=True,exist_ok=True)
    stage=Path(tempfile.mkdtemp(prefix='.cloud-pilot-',dir=target.parent))
    try:
        build(stage/'public',origin,enable_ai=True,root=ROOT)
        (stage/'public'/'robots.txt').write_text('User-agent: *\nDisallow: /\n',encoding='utf-8')
        # Defence in depth: even the packaged HTML declares the private
        # indexing policy; the worker also enforces authentication/noindex.
        for name in ('index.html','about.html'):
            page=stage/'public'/name
            html=page.read_text(encoding='utf-8')
            marker='name="robots" content="index, follow"'
            if html.count(marker)!=1:
                raise ValueError('Missing unique robots metadata: '+name)
            html=html.replace(marker,'name="robots" content="noindex, nofollow"')
            page.write_text(html,encoding='utf-8')
        shutil.copyfile(Path(__file__).with_name('worker.mjs'),stage/'worker.mjs')
        config={'name':'presentation-ai-pilot','main':'worker.mjs','compatibility_date':'2026-06-01',
            'workers_dev':True,'preview_urls':False,
            'assets':{'directory':'./public','binding':'ASSETS','run_worker_first':True},
            'ai':{'binding':'AI'},
            'durable_objects':{'bindings':[{'name':'QUOTA','class_name':'DailyQuota'}]},
            'migrations':[{'tag':'v1','new_sqlite_classes':['DailyQuota']}],
            'vars':{'PUBLIC_ORIGIN':origin,'DAILY_CALLS':str(daily_calls)},
            'observability':{'enabled':False}}
        config['vars']['WORKER_REVISION']=hashlib.sha256((stage/'worker.mjs').read_bytes()).hexdigest()
        # Explicit off values also replace previously deployed beta settings.
        config['vars']['PUBLIC_EDITOR_BETA']='true' if public_daily_calls else 'false'
        config['vars']['PUBLIC_DAILY_CALLS']=str(public_daily_calls)
        config['vars']['EDITOR_ORIGIN']='https://strelkov23.github.io' if editor_pilot or public_daily_calls else ''
        config['vars']['EDITOR_PILOT_ENABLED']='true' if editor_pilot else 'false'
        # EDITOR_API_TOKEN must be supplied separately as a Worker secret.
        # The package intentionally never includes credentials.
        (stage/'wrangler.json').write_text(json.dumps(config,indent=2)+'\n',encoding='utf-8')
        if target.exists():raise ValueError('Destination already exists')
        stage.rename(target)
    finally:
        if stage.exists():shutil.rmtree(stage)
    return target
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--origin',required=True)
    p.add_argument('--output',required=True)
    p.add_argument('--daily-calls',type=int,default=10)
    p.add_argument('--editor-pilot',action='store_true',help='Opt in to the protected GitHub Pages API test; requires separate EDITOR_API_TOKEN secret.')
    p.add_argument('--public-daily-calls',type=int,default=0,help='Explicit public beta allowance; 0 disables anonymous inference.')
    a=p.parse_args()
    print(package(a.output,a.origin,a.daily_calls,a.editor_pilot,a.public_daily_calls))
