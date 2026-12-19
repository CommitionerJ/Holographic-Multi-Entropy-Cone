#!/usr/bin/env python3
"""Resolve portable historical references, without running new facet searches."""
import collections
import gzip
import json
from pathlib import Path
import sys

from import_additional import Importer, ROOT, orbit_key, file_hash


def records(base, name):
    index = json.loads((base / (name + '.json')).read_text())
    for shard in index['shards']:
        with gzip.open(base / shard['path'], 'rt') as stream:
            yield from map(json.loads, stream)


def map_objects(value):
    if isinstance(value, dict):
        if 'maps' in value and isinstance(value['maps'], list):
            yield value
        else:
            for key in ('validity', 'record', 'target', 'certificate'):
                if key in value:
                    yield from map_objects(value[key])


def main():
    imp = Importer(Path(sys.argv[1]))
    prior = json.loads((imp.audit / 'PROGRESS.json').read_text())
    imp.hashes.update(prior['source_files_sha256'])
    imp.duplicates.extend(prior['duplicate_records'])
    for e in records(imp.audit / 'checkpoint', 'entries'):
        imp.entries[e['facet']['id']] = e
        imp.seen[orbit_key(e['facet']['normal'])] = e['facet']['id']
    imp.graphs.update((g['id'], g) for g in records(imp.audit / 'checkpoint', 'graphs'))
    ledger = imp.load(imp.cont / 'EFFECTIVE_LEDGER.json')
    imp.want = {k: ledger['classification_overrides'][k] for k in prior['unresolved_maps']}
    for error in prior['errors']:
        c = imp.load(imp.source / error['source'])
        for m in map_objects(c):
            imp.register(error['source_id'], c['h'], m, provenance={'file': error['source'], 'sha256': file_hash(imp.source / error['source'])})
            break
        else:
            imp.errors.append(error)

    def try_map(key, path, expected=None):
        if key not in imp.want or not path.exists() or path.stat().st_flags & 0x40000000:
            return
        value = imp.load(path, expected)
        for raw in map_objects(value):
            try:
                imp.register(key, imp.want[key]['h'], raw, provenance={'file': str(path.relative_to(imp.source)), 'sha256': file_hash(path)})
                del imp.want[key]
                return
            except (ValueError, KeyError, TypeError, AssertionError):
                continue

    for key, rec in list(imp.want.items()):
        if 'graph' in rec:
            bindings = Path(rec['graph']['path']).parent / 'SOURCE_BINDINGS.json'
            if bindings.exists() and not bindings.stat().st_flags & 0x40000000:
                b = imp.load(bindings)
                if 'target_path' in b:
                    try_map(key, Path(b['target_path']), b.get('target_sha256'))
        if 'full_map_binding' in rec:
            parent = Path(rec['full_map_binding']['path']).parent
            try_map(key, parent / 'CANONICAL_FULL20_POSITIVE_MAP.json')
            try_map(key, parent / 'canonical' / key / 'CANONICAL_FULL20_POSITIVE_MAP.json')
    for folder in sorted((imp.cont / 'coordinator').iterdir()):
        path = folder / 'CANDIDATES.json'
        if not path.exists() or path.stat().st_flags & 0x40000000:
            continue
        for row in imp.load(path):
            key = row.get('key')
            if key in imp.want:
                for raw in map_objects(row):
                    imp.register(key, imp.want[key]['h'], raw, provenance={'file': str(path.relative_to(imp.source)), 'sha256': file_hash(path)})
                    del imp.want[key]
                    break
        if not imp.want:
            break
    extra = imp.cont / 'C/reform_20261014/gap57e_facet_canonical/FULL20_CANONICAL_MAP.json'
    raw = imp.load(extra)
    imp.register('gap57e', raw['h'], raw, provenance={'file': str(extra.relative_to(imp.source)), 'sha256': file_hash(extra)})
    print('Remaining maps:', list(imp.want), flush=True)

    retained = imp.old / 'reports/GPT_PRO_1112_H978_REVIEW_20261004/data/RETAINED_GRAPHS.jsonl'
    imp.hashes[str(retained.relative_to(imp.source))] = file_hash(retained)
    with retained.open() as stream:
        for line in stream:
            row = json.loads(line)
            imp.images(row['graph'], row['vector'], full=False)
    path = imp.old / 'audit/postpilot_20261005/vendor/HMEC5_1112_POSTPILOT_PLAN_20261005/proofs/RECOVERED_GRAPH.json'
    row = imp.load(path)
    imp.images(row['graph'], row['vector'])
    for path in sorted((imp.old / 'reports/GPT_PRO_H1002_POSTPILOT_20261004/graphs').glob('*.json')):
        row = imp.load(path)
        imp.images(row['graph'], row['vector'])
    print('Expanded retained pool:', len(imp.graphs), flush=True)
    imp.select_bases()
    imp.save_progress()


if __name__ == '__main__':
    main()
