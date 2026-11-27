"""Deterministic preliminary checks. No external dependencies or network."""
import argparse
import json
from pathlib import Path


def check(case, project):
    slides = project.get('slides')
    if not isinstance(slides, list) or not all(isinstance(s, dict) for s in slides):
        raise ValueError('Expected slides array of objects')
    texts = []
    for s in slides:
        texts.extend(str(s.get(k, '')) for k in ('heading', 'body', 'source'))
        texts.extend(str(e.get('text', '')) for e in s.get('elements', []) if isinstance(e, dict))
    combined = '\n'.join(texts).casefold()
    return {
        'expected_count': case['count'], 'actual_count': len(slides),
        'count_ok': len(slides) == case['count'],
        'empty_headings': [i+1 for i,s in enumerate(slides) if not str(s.get('heading','')).strip()],
        'missing_fragments': [x for x in case['required'] if x.casefold() not in combined],
        'forbidden_fragments': [x for x in case['forbidden'] if x.casefold() in combined],
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('cases', type=Path); p.add_argument('case_id'); p.add_argument('project', type=Path)
    a = p.parse_args()
    cases = json.loads(a.cases.read_text(encoding='utf-8'))
    case = next((c for c in cases if c['id'] == a.case_id), None)
    if case is None: p.error('Unknown case ID')
    result = check(case, json.loads(a.project.read_text(encoding='utf-8')))
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return int(not result['count_ok'] or any(result[k] for k in ('empty_headings','missing_fragments','forbidden_fragments')))


if __name__ == '__main__':
    raise SystemExit(main())
