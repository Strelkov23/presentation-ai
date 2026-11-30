"""Prepare a verified public cloud configuration without deploying or spending quota.

The output is a single static file. Replace the published hosted-config.js only
after review. A rollback file can be generated without any network access.
"""
import argparse
import json
import re
from pathlib import Path
from verify_external import verify_external

def prepare(origin, public_daily_calls, output, rollback=False, verifier=verify_external):
    path=Path(output)
    if path.name!='hosted-config.js':
        raise ValueError('Output must be named hosted-config.js.')
    if type(public_daily_calls) is not int or not 0<=public_daily_calls<=20:
        raise ValueError('Public beta calls must be between 0 and 20.')
    if rollback:
        if origin or public_daily_calls:
            raise ValueError('Rollback does not accept an origin or public allowance.')
        config='{enabled:false}'
    else:
        if not isinstance(origin,str) or not re.fullmatch(r'https://presentation-ai-pilot\.[a-z0-9-]+\.workers\.dev',origin):
            raise ValueError('Use the exact configured pilot origin.')
        if public_daily_calls==0:
            raise ValueError('Explicit positive public allowance is required.')
        if verifier(origin,False,'',public_daily_calls) is not True:
            raise RuntimeError('External public readiness was not confirmed.')
        config='{enabled:true,apiOrigin:'+json.dumps(origin,ensure_ascii=True)+'}'
    # Never overwrite a deployment or an existing local config accidentally.
    # The caller selects a new output directory; credentials are not accepted.
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('x',encoding='utf-8') as file:
        file.write('window.PRESENTATION_HOSTED_CONFIG=Object.freeze('+config+');\n')
    return path

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--origin',default='')
    parser.add_argument('--public-daily-calls',type=int,default=0)
    parser.add_argument('--output',required=True)
    parser.add_argument('--rollback',action='store_true')
    args=parser.parse_args()
    try:
        prepare(args.origin,args.public_daily_calls,args.output,args.rollback)
    except Exception as error:
        # Never echo HTTP response bodies or potentially sensitive URLs.
        raise SystemExit('Configuration preparation failed: '+type(error).__name__) from None
    print('Prepared static configuration; no deployment or inference performed.')
