"""Read the committed, allowlisted public endpoint and check its actual readiness.
No secrets, deployment, POST requests, model calls or retry loops.
This job deliberately fails if the public endpoint is unavailable.
"""
import json
import hashlib
import re
import urllib.error
from pathlib import Path
from verify_external import verify_external

ROOT = Path(__file__).resolve().parents[2]

def configured_origin(raw):
    match = re.fullmatch(r'\s*window\.PRESENTATION_HOSTED_CONFIG=Object\.freeze\((\{[^\n]*\})\);\s*', raw)
    if not match:
        raise ValueError('Unrecognized public configuration.')
    # The generated file uses unquoted JavaScript keys, but string values
    # are JSON. Parse only the exact supported public configuration.
    value = re.fullmatch(r'\{enabled:true,apiOrigin:("(?:https://presentation-ai-pilot\.[a-z0-9-]+\.workers\.dev)")\}', match.group(1))
    if value:
        return json.loads(value.group(1))
    if match.group(1) == '{enabled:false}':
        return None
    raise ValueError('Unsupported public configuration.')

def check(raw, verifier=verify_external):
    origin = configured_origin(raw)
    if origin is None:
        print('SKIP: public cloud is disabled in this build.')
        return False
    # Any positive allowance uses the same public readiness contract.
    # This is not a request to change the deployed daily allowance.
    revision=hashlib.sha256(Path(__file__).with_name('worker.mjs').read_bytes()).hexdigest()
    verifier(origin, public_daily_calls=1, expected_revision=revision, allow_stale_revision=True)
    print('PASS: deployed anonymous API and CORS are ready; no inference calls.')
    return True

if __name__ == '__main__':
    try:
        check((ROOT/'hosted-config.js').read_text(encoding='utf-8'))
    except (ValueError,RuntimeError,urllib.error.URLError,TimeoutError) as error:
        detail = str(error) if isinstance(error,(ValueError,RuntimeError)) else type(error).__name__
        raise SystemExit('Public cloud readiness failed: '+detail) from None
