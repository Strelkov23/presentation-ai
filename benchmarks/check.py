"""Deterministic preliminary checks of actual slide text, not factual verification."""
import argparse
import json
import re
from pathlib import Path


def visible_text(slide):
    if slide.get('layout') == 'free':
        return '\n'.join(str(e.get('text','')) for e in slide.get('elements', [])
                         if isinstance(e, dict) and e.get('kind') == 'text'
                         and not e.get('hidden') and e.get('opacity',100) > 0)
    body = str(slide.get('body',''))
    rows = [r.strip() for r in body.splitlines() if r.strip()]
    layout = slide.get('layout')
    if layout == 'body':
        body = '\n'.join(rows[:8])
    elif layout in ('process','metrics'):
        body = '\n'.join(rows[:4])
    elif layout == 'comparison':
        body = '\n'.join(re.split(r'\n\s*---\s*\n',body)[:2])
    elif layout == 'chart':
        # Mirror the seven-row chart restriction; reject non-decimal values conservatively.
        valid = []
        for row in rows:
            label, sep, value = row.partition('|')
            value = value.strip().replace('−','-').replace(',','.')
            if sep and label.strip() and re.fullmatch(r'[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?',value):
                try:
                    import math
                    if math.isfinite(float(value)):
                        valid.append(row)
                except (ValueError, OverflowError):
                    pass
        body = '\n'.join(valid[:7])
    return '\n'.join([str(slide.get('kicker','')),str(slide.get('heading','')),body,str(slide.get('source',''))])


def contains(text, fragment):
    # A required integer must not match part of a larger number.
    fragment = fragment.casefold()
    if fragment.isdecimal():
        return bool(re.search(r'(?<![\d.,])'+re.escape(fragment)+r'(?!\d|[.,]\d)',text))
    return fragment in text


def check(case, project):
    slides = project.get('slides')
    if not isinstance(slides, list) or not all(isinstance(s, dict) for s in slides):
        raise ValueError('Expected slides array of objects')
    combined = '\n'.join(visible_text(s) for s in slides).casefold()
    notes = '\n'.join(str(s.get('notes','')) for s in slides).casefold()
    missing = [x for x in case['required'] if not contains(combined,x)]
    return {
        'expected_count': case['count'], 'actual_count': len(slides),
        'count_ok': len(slides) == case['count'],
        'empty_headings': [i+1 for i,s in enumerate(slides) if not str(s.get('heading','')).strip()],
        'missing_fragments': missing,
        'notes_only_fragments': [x for x in missing if contains(notes,x)],
        'forbidden_fragments': [x for x in case['forbidden'] if contains(combined,x)],
        'forbidden_in_notes': [x for x in case['forbidden'] if contains(notes,x)],
        'limitations': 'Text model only; actual rendering, factual context and visual quality require separate checks.',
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
    return int(not result['count_ok'] or any(result[k] for k in ('empty_headings','missing_fragments','forbidden_fragments','forbidden_in_notes')))


if __name__ == '__main__':
    raise SystemExit(main())
