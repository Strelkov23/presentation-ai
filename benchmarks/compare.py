"""Prepare and audit a blind four-product comparison; never generate competitor scores."""
import argparse
import csv
import json
import random
from collections import Counter
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).resolve().parent
PRODUCTS = ('Presentation AI', 'Gamma', 'Canva', 'Сократик')
DIMENSIONS = ('content', 'composition', 'readability', 'variety', 'image_relevance', 'editability')
RUN_FIELDS = ('blind_id', 'product', 'case', 'repeat', 'status', 'version_or_tier', 'environment',
              'evidence', 'seconds', 'manual_edits', 'fact_errors', 'invented_sources', 'pptx_opened', 'status_reason')
RATING_FIELDS = ('blind_id', 'reviewer', *DIMENSIONS)


def read_csv(path):
    with path.open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def write_csv(path, fields, rows):
    with path.open('w', encoding='utf-8-sig', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def cases():
    return [c for name in ('cases.json', 'universal_cases.json')
            for c in json.loads((ROOT / name).read_text(encoding='utf-8'))]


def validate_design(suite, repeats, reviewers):
    if not suite or len({c['id'] for c in suite}) != len(suite):
        raise ValueError('Unique case IDs required')
    if not 1 <= repeats <= 10 or not 1 <= reviewers <= 10:
        raise ValueError('Invalid repeat/reviewer count')
    if type(repeats) is not int or type(reviewers) is not int:
        raise ValueError('Integer repeat/reviewer counts required')


def prepare(suite, repeats=3, reviewers=3, seed=None):
    validate_design(suite, repeats, reviewers)
    slots = [(p, c['id'], i+1) for p in PRODUCTS for c in suite for i in range(repeats)]
    (random.SystemRandom() if seed is None else random.Random(seed)).shuffle(slots)
    runs = [dict(blind_id=f'D{i+1:04}', product=p, case=c, repeat=j, status='pending')
            for i, (p, c, j) in enumerate(slots)]
    tasks = [{k: c.get(k, '') for k in ('id', 'topic', 'material', 'task', 'audience', 'genre', 'count')}
             for c in suite]
    ratings = [dict(blind_id=r['blind_id'], reviewer=f'R{i+1:02}')
               for r in runs for i in range(reviewers)]
    return tasks, runs, ratings


def nonnegative_int(value):
    if not str(value).strip().isdigit():
        raise ValueError('Expected nonnegative integer')
    return int(value)


def summarize(suite, runs, ratings, repeats=3, reviewers=3):
    validate_design(suite, repeats, reviewers)
    expected = {(p, c['id'], str(i+1)) for p in PRODUCTS for c in suite for i in range(repeats)}
    keys = [(r['product'], r['case'], str(r['repeat'])) for r in runs]
    ids = {r['blind_id'] for r in runs}
    if set(keys) != expected or len(keys) != len(expected) or len(ids) != len(runs) or '' in ids:
        raise ValueError('Run manifest does not match the complete experiment')
    grades = {}
    allowed_reviewers = {f'R{i+1:02}' for i in range(reviewers)}
    for r in ratings:
        key = (r['blind_id'], r['reviewer'])
        if key[0] not in ids or key[1] not in allowed_reviewers or key in grades:
            raise ValueError('Unknown or duplicate rating')
        values = [str(r.get(d, '')).strip() for d in DIMENSIONS]
        if not any(values):
            grades[key] = None
        elif any(v not in ('1', '2', '3', '4', '5') for v in values):
            raise ValueError('Every submitted rating must contain six integer scores 1–5')
        else:
            grades[key] = list(map(int, values))
    reports = {}
    for product in PRODUCTS:
        subset = [r for r in runs if r['product'] == product]
        counts = Counter()
        complete = []
        for r in subset:
            status = r['status']
            if status not in ('pending', 'available', 'unavailable'):
                raise ValueError('Unknown run status')
            if status == 'unavailable' and not str(r.get('status_reason', '')).strip():
                raise ValueError('Unavailable run needs a reason')
            counts[status] += 1
            g = [grades.get((r['blind_id'], reviewer)) for reviewer in sorted(allowed_reviewers)]
            if status != 'available':
                if any(v is not None for v in g):
                    raise ValueError('Cannot rate a missing presentation')
                continue
            if not all(str(r.get(k, '')).strip() for k in ('version_or_tier', 'environment', 'evidence')):
                raise ValueError('Available run lacks version, environment or evidence')
            seconds = float(r['seconds'])
            if not 0 < seconds < float('inf') or r['pptx_opened'] not in ('yes', 'no', 'not_tested'):
                raise ValueError('Invalid elapsed time or PPTX status')
            edits, facts, sources = [nonnegative_int(r[k]) for k in ('manual_edits','fact_errors','invented_sources')]
            if any(v is None for v in g) or r['pptx_opened'] == 'not_tested':
                continue
            complete.append(dict(scores=[mean(v[i] for v in g) for i in range(len(DIMENSIONS))],
                                 seconds=seconds, edits=edits, facts=facts, sources=sources,
                                 pptx=r['pptx_opened']=='yes'))
        # Partial scores are useful for diagnosis but must not be used to rank products.
        reports[product] = dict(expected=len(subset), statuses=dict(counts), audited=len(complete),
            means={d:round(mean(r['scores'][i] for r in complete),3) for i,d in enumerate(DIMENSIONS)} if complete else None,
            mean_seconds=round(mean(r['seconds'] for r in complete),2) if complete else None,
            mean_manual_edits=round(mean(r['edits'] for r in complete),2) if complete else None,
            fact_errors=sum(r['facts'] for r in complete) if complete else None,
            invented_sources=sum(r['sources'] for r in complete) if complete else None,
            pptx_opened=sum(r['pptx'] for r in complete) if complete else None)
    ready = all(r['audited']==r['expected'] for r in reports.values())
    return dict(expected_presentations=len(expected), fully_audited=sum(r['audited'] for r in reports.values()),
                complete=ready, products=reports,
                limitations='Manual evidence and ratings are not independently authenticated. No winner is inferred from incomplete or complete averages.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['prepare', 'report'])
    parser.add_argument('directory', type=Path)
    parser.add_argument('--repeats', type=int, default=3)
    parser.add_argument('--reviewers', type=int, default=3)
    args = parser.parse_args()
    suite = cases()
    d = args.directory
    if args.action == 'prepare':
        tasks, runs, ratings = prepare(suite, args.repeats, args.reviewers)
        d.mkdir(parents=True, exist_ok=False)
        (d/'tasks.json').write_text(json.dumps(tasks, ensure_ascii=False, indent=2), encoding='utf-8')
        write_csv(d/'PRIVATE-runs.csv', RUN_FIELDS, runs)
        write_csv(d/'blind-ratings.csv', RATING_FIELDS, ratings)
        write_csv(d/'blind-tasks.csv', ('blind_id', 'case'),
                  [{k:r[k] for k in ('blind_id','case')} for r in runs])
        print(f'{len(runs)} presentation slots; {len(ratings)} reviewer forms. No results yet.')
        return 0
    report = summarize(suite, read_csv(d/'PRIVATE-runs.csv'), read_csv(d/'blind-ratings.csv'), args.repeats, args.reviewers)
    (d/'comparison.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report['complete'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
