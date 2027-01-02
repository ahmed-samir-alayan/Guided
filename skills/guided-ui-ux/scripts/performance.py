"""Evaluate paired local measurements. No browser, network or third-party dependencies."""
import argparse
import json
import math
import statistics
import sys
from pathlib import Path


def require(ok, detail):
    if not ok:
        raise ValueError(detail)


def number(x):
    return type(x) in (float, int) and math.isfinite(x) and x >= 0


def compare(data):
    """For costs where lower is better. 'ok' means the entire matched outcome passed."""
    require(type(data) is dict and set(data) == {'metric', 'profile', 'threshold_pct', 'samples'}, 'invalid schema')
    for k in ('metric', 'profile'):
        require(type(data[k]) is str and data[k].strip(), 'missing identity')
    threshold = data['threshold_pct']
    require(number(threshold) and 0 < threshold < 100, 'invalid threshold')
    samples = data['samples']
    require(type(samples) is list and len(samples) >= 5, 'at least five matched blocks')
    blocks, before, after = set(), [], []
    for pair in samples:
        require(type(pair) is dict and set(pair) == {'block', 'before', 'after'}, 'invalid block')
        block = pair['block']
        require(type(block) is str and block.strip() and block not in blocks, 'missing or repeated block')
        blocks.add(block)
        for phase, values in [('before', before), ('after', after)]:
            obs = pair[phase]
            require(type(obs) is dict and set(obs) == {'value', 'ok'}, 'invalid observation')
            require(number(obs['value']), 'invalid measurement')
            require(type(obs['ok']) is bool, 'invalid outcome')
            values.append(obs['value'])
    invalid = [p['block'] for p in samples if not p['before']['ok'] or not p['after']['ok']]
    if invalid:
        return {'status': 'unverified', 'reason': 'failed or incomplete matched outcome',
                'invalid_blocks': len(invalid),
                'baseline_failed_blocks': [p['block'] for p in samples if not p['before']['ok']],
                'candidate_failed_blocks': [p['block'] for p in samples if not p['after']['ok']],
                'candidate_only_failures': [p['block'] for p in samples if p['before']['ok'] and not p['after']['ok']],
                'requires_review': True}
    base, new = statistics.median(before), statistics.median(after)
    require(math.isfinite(base) and math.isfinite(new), "nonfinite median")
    down = sum(n < b for b, n in zip(before, after))
    up = sum(n > b for b, n in zip(before, after))
    needed = math.ceil(len(samples) * 0.75)
    delta = (new - base) / base * 100 if base else None
    require(delta is None or math.isfinite(delta), 'nonfinite comparison')
    def reaches(value):
        return value >= threshold or math.isclose(value, threshold, rel_tol=1e-12, abs_tol=0.0)
    if delta is None:
        status = 'regression' if new > 0 and up >= needed else 'no_clear_change'
    elif reaches(-delta) and down >= needed:
        status = 'improvement'
    elif reaches(delta) and up >= needed:
        status = 'regression'
    else:
        status = 'no_clear_change'
    absolute_changes = [n - b for b, n in zip(before, after)]
    paired_pct = [(n-b)/b*100 if b else None for b, n in zip(before, after)]
    paired_median_pct = (statistics.median(paired_pct)
                         if all(x is not None and math.isfinite(x) for x in paired_pct) else None)
    absolute_median = statistics.median(absolute_changes)
    require(math.isfinite(absolute_median), 'nonfinite paired median')
    if paired_median_pct is not None and not math.isfinite(paired_median_pct):
        paired_median_pct = None
    adverse = [p['block'] for p, b, n in zip(samples, before, after)
               if n > b and (not b or reaches((n-b)/b*100))]
    def band(value):
        if value is None:
            return None
        return 1 if reaches(value) else -1 if reaches(-value) else 0

    disagreement = (delta is not None and paired_median_pct is not None
                    and band(delta) != band(paired_median_pct))
    return {'status': status, 'metric': data['metric'], 'profile': data['profile'],
            'blocks': len(samples), 'baseline_median': base, 'candidate_median': new,
            'change_pct': round(delta, 2) if delta is not None else None,
            'decreased': down, 'increased': up, 'tied': len(samples)-down-up,
            'threshold_pct': threshold,
            'baseline_range': [min(before), max(before)], 'candidate_range': [min(after), max(after)],
            'paired_median_absolute_change': absolute_median,
            'paired_median_change_pct': round(paired_median_pct, 2) if paired_median_pct is not None else None,
            'largest_paired_increase': max(0, max(absolute_changes)),
            'adverse_blocks': adverse, 'median_disagreement': disagreement,
            'consistent_increases': up >= needed,
            'requires_review': bool(adverse) or disagreement or paired_median_pct is None or up >= needed,
            'note': 'Evidence for this metric in this profile only. Check other metrics and user outcomes.'}


def unique(items):
    mapped = dict(items)
    require(len(mapped) == len(items), 'repeated JSON key')
    return mapped


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('file', help='JSON file or - for strict UTF-8 stdin')
    args = p.parse_args()
    try:
        raw = sys.stdin.buffer.read().decode('utf-8') if args.file == '-' else Path(args.file).read_text(encoding='utf-8')
        report = compare(json.loads(raw, object_pairs_hook=unique))
    except (ValueError, OverflowError, OSError, RecursionError, TypeError, KeyError):
        report = {'status': 'unverified', 'reason': 'invalid or insufficient paired observations'}
    print(json.dumps(report, ensure_ascii=True, allow_nan=False))
    return 2 if report['status'] == 'unverified' else int(report['status'] == 'regression')


if __name__ == '__main__':
    sys.exit(main())
