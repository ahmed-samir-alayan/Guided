"""Compare synthetic record IDs. Read a JSON object from a file or stdin.
No database, network or UI access. See references/record-scope.md.
"""
import argparse
import json
import sys
from pathlib import Path


def require(condition):
    if not condition:
        raise ValueError("incomplete or inconsistent input")


def unique_pairs(items):
    require(len(dict(items)) == len(items))
    return dict(items)


def ids(values):
    require(type(values) is list)
    for item in values:
        require(type(item) is int or (type(item) is str and item.strip() == item and item.encode('utf-8')))
    return values


def distinct(values):
    require(len(ids(values)) == len(set(values)))
    return set(values)


def check(data):
    """A match covers only the supplied snapshots. Omit private IDs from diagnostics."""
    require(type(data) is dict)
    mode = data['mode']
    problems = {}
    if mode == 'read':
        require(set(data) == {'mode','expected','pages','complete','ordered'})
        require(data['complete'] is True and type(data['ordered']) is bool)
        require(type(data['pages']) is list and data['pages'])
        expected = distinct(data['expected'])
        rows = [item for page in data['pages'] for item in ids(page)]
        actual = set(rows)
        if expected or len(data['pages']) > 1:
            problems['empty_pages'] = sum(not page for page in data['pages'])
        problems.update(missing=len(expected - actual), extra=len(actual - expected),
                        repeated=len(rows) - len(actual))
        if data['ordered'] and not any(problems.values()):
            problems['wrong_order'] = int(rows != data['expected'])
    elif mode in ('add','remove','cancel'):
        common = {'mode','before','after','complete','writes'}
        require(data['complete'] is True and type(data['writes']) is int and data['writes'] >= 0)
        before, after = distinct(data['before']), distinct(data['after'])
        if mode == 'cancel':
            require(set(data) == common)
            problems.update(writes=data['writes'], changed=len(before ^ after))
        else:
            require(set(data) == common | {'expected','review','sent','action','scope','display_count'})
            expected = distinct(data['expected'])
            require(expected)
            require(type(data['display_count']) is int and data['display_count'] >= 0)
            problems['count_mismatch'] = int(data['display_count'] != len(expected))
            require(expected.isdisjoint(before) if mode == 'add' else expected <= before)
            require(type(data['review']) is dict and type(data['sent']) is dict)
            for key in ('review','sent'):
                part = data[key]
                require(set(part) == {'action','scope','ids'})
                for label in ('action','scope'):
                    require(type(part[label]) is str and part[label].strip().encode('utf-8'))
                problems[key + '_mismatch'] = len(distinct(part['ids']) ^ expected)
            for label in ('action','scope'):
                require(type(data[label]) is str and data[label].strip().encode('utf-8'))
                problems[label + '_drift'] = int(not (data[label] == data['review'][label] == data['sent'][label]))
            changed = after - before if mode == 'add' else before - after
            reverse = before - after if mode == 'add' else after - before
            problems.update(missing=len(expected - changed), extra=len(changed - expected),
                            reversed=len(reverse), unexpected_write_count=int(data['writes'] != 1))
    else:
        raise ValueError("unknown mode")
    return {key:value for key,value in problems.items() if value}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('file', help="JSON path or - for stdin")
    args = parser.parse_args()
    try:
        raw = sys.stdin.buffer.read().decode('utf-8') if args.file == '-' else Path(args.file).read_text(encoding='utf-8')
        problems = check(json.loads(raw, object_pairs_hook=unique_pairs))
    except (ValueError, KeyError, TypeError, OSError, RecursionError):
        print('{"status":"unverified","reason":"check schema and completeness"}')
        return 2
    print(json.dumps({'status':'mismatch' if problems else 'match', 'differences':problems}))
    return int(bool(problems))


if __name__ == '__main__':
    sys.exit(main())
