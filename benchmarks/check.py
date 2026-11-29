"""Deterministic preliminary checks of actual slide text, not factual verification."""
import argparse
import json
import re
from pathlib import Path


def visible_text(slide, *, include_source=False):
    """Text model of the current renderer, including its lossless fallback.
    Exclude the source object rather than every object with an identical string.
    """
    source=str(slide.get('source',''))
    if slide.get('layout') == 'free':
        objects=[e for e in slide.get('elements', [])
                 if isinstance(e, dict) and e.get('kind') == 'text'
                 and not e.get('hidden') and e.get('opacity',100) > 0]
        if not include_source and source:
            matches=[i for i,e in enumerate(objects)
                     if str(e.get('text','')) == source]
            # Generated layouts put the source at the bottom. For old projects
            # without geometry, exclude only the last exact matching object.
            if matches:
                index=max(matches,key=lambda i:(objects[i].get('y',0) or 0,i))
                objects.pop(index)
        return '\n'.join(str(e.get('text','')) for e in objects)
    body = str(slide.get('body',''))
    fields=[str(slide.get('kicker','')),str(slide.get('heading','')),body]
    if include_source:fields.append(source)
    return '\n'.join(fields)


# Normalize grouping only within a plausible decimal token, not arbitrary spaces
# or line breaks between unrelated rows. Preserve signs and decimal fractions.
NUMBER_TOKEN=re.compile(r'(?<![\d.,])([+−-]?\d{1,3}(?:[ \u00a0\u202f]\d{3}(?!\d))+|[+−-]?\d+)([.,]\d+)?(?!\d)')


def normalized_match_text(value):
    value=str(value).casefold().replace('−','-')
    value=NUMBER_TOKEN.sub(lambda m: re.sub(r'[ \u00a0\u202f]','',m[1])+(m[2] or '').replace(',','.'),value)
    value=re.sub(r'\s+',' ',value).strip()
    return re.sub(r'\s*([<>≤≥=])\s*',r'\1',value)


def contains(text, fragment):
    text=normalized_match_text(text)
    fragment=normalized_match_text(fragment)
    if not fragment:return False
    # Numeric fragments and expressions starting with numbers must not match
    # substrings of larger or signed values (e.g. 2 млн in 12 млн).
    if re.match(r'^[+-]?\d',fragment):
        prefix=r'(?<![\d.,-])' if not fragment.startswith(('-','+')) else r'(?<![\d.,])'
        end=r'(?!\d|[.,]\d)' if fragment[-1].isdigit() else ''
        return bool(re.search(prefix+re.escape(fragment)+end,text))
    return fragment in text


def check(case, project):
    slides = project.get('slides')
    if not isinstance(slides, list) or not all(isinstance(s, dict) for s in slides):
        raise ValueError('Expected slides array of objects')
    visible = [visible_text(s) for s in slides]
    all_visible = [visible_text(s,include_source=True) for s in slides]
    notes = [str(s.get('notes','')) for s in slides]
    # Do not let a phrase or a number with a unit span two different slides.
    # Record actual slide indices so reviewers can locate each requirement.
    def locations(texts, fragment):
        return [i+1 for i,value in enumerate(texts) if contains(value,fragment)]
    coverage = {x:locations(visible,x) for x in case['required']}
    missing = [x for x in case['required'] if not coverage[x]]
    return {
        'expected_count': case['count'], 'actual_count': len(slides),
        'count_ok': len(slides) == case['count'],
        'empty_headings': [i+1 for i,s in enumerate(slides) if not str(s.get('heading','')).strip()],
        'missing_fragments': missing,
        'visible_fragment_locations': coverage,
        'notes_only_fragments': [x for x in missing if locations(notes,x)],
        'source_only_fragments': [x for x in missing if locations(all_visible,x)],
        'forbidden_fragments': [x for x in case['forbidden'] if locations(all_visible,x)],
        'forbidden_in_notes': [x for x in case['forbidden'] if locations(notes,x)],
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
