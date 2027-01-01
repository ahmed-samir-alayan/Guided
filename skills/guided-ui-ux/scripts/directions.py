"""Screen two or more rendered alternatives for manual review on a matched task."""
from pathlib import Path
import json
import sys
from performance import compare, require, unique


def named(x):
    return type(x) is str and x and x.strip() == x


def keys(obj, expected):
    require(type(obj) is dict and set(obj) == set(expected), 'missing or extra evidence')


def screen(data):
    keys(data, ('profile', 'threshold_pct', 'control', 'choices'))
    profile, control, choices = data['profile'], data['control'], data['choices']
    require(named(profile) and type(choices) is dict and len(choices) >= 2, 'need matched alternatives')
    require(type(control) is dict and len(control) >= 3 and all(map(named, control)), 'need three or more frames')
    require(all(map(named, control.values())), 'missing control frame')
    refs = set(control.values())
    require(len(refs) == len(control), 'reused control')
    layouts, result, baseline = set(), {}, {}
    for name, row in choices.items():
        require(named(name), 'name')
        keys(row, ('structure', 'frames', 'timing'))
        layout = row['structure']
        require(named(layout) and layout.casefold() not in layouts, 'identify distinct structures')
        layouts.add(layout.casefold())
        keys(row['frames'], control)
        losses, missing, benefits = [], [], []
        for state, frame in row['frames'].items():
            keys(frame, ('capture', 'outcome', 'review', 'reason'))
            path, ok, finding = frame['capture'], frame['outcome'], frame['review']
            require(named(path) and path not in refs and named(frame['reason']), 'need separate captures and reasons')
            refs.add(path)
            require(type(ok) is bool or ok is None, 'outcome')
            require(finding in ('gain', 'same', 'loss', 'unknown'), 'review')
            if ok is False or finding == 'loss':
                losses.append(state)
            if ok is None or finding == 'unknown':
                missing.append(state)
            if finding == 'gain' and ok is True:
                benefits.append(state)
        timing = {}
        keys(row['timing'], ('ready', 'action'))
        for metric in ('ready', 'action'):
            samples = row['timing'][metric]
            res = compare(dict(metric=metric, profile=profile, threshold_pct=data['threshold_pct'], samples=samples))
            origin = {s['block']: s['before'] for s in samples}
            require(origin == baseline.setdefault(metric, origin), 'control drift')
            require(origin.keys() == baseline['ready'].keys(), 'different blocks')
            timing[metric] = res
            if res['status'] == 'regression' or res.get('candidate_only_failures'):
                losses.append(metric)
            if res['status'] == 'unverified':
                missing.append(metric)
        flag = any(t.get('requires_review') for t in timing.values())
        status = ('hold' if losses else 'unverified' if missing else 'keep_control' if not benefits
                  else 'check_timing' if flag else 'inspect')
        result[name] = dict(status=status, losses=losses, missing=missing, benefits=benefits, timing=timing)
    return result


if __name__ == '__main__':
    try:
        require(len(sys.argv) == 2, 'one JSON path')
        report = screen(json.loads(Path(sys.argv[1]).read_text(encoding='utf-8'), object_pairs_hook=unique))
    except (ValueError, OverflowError, OSError, RecursionError, TypeError, KeyError):
        print('{"status":"unverified","reason":"invalid or incomplete evidence"}')
        sys.exit(2)
    print(json.dumps(report, allow_nan=False, indent=2))
    sys.exit(int(not any(v['status'] == 'inspect' for v in report.values())))
