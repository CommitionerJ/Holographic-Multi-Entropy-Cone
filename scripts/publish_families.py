#!/usr/bin/env python3
"""Build parallel family directories from checked imports and explicit evidence states."""
import collections
import gzip
import json
from pathlib import Path
import shutil
import sys

from import_additional import ROOT, FAMILIES, file_hash, iter_records, read_json, require, write_json
from complete_additional_import import records
from import_recovery import Shards


def main():
    source = Path(sys.argv[1]).resolve()
    base = ROOT / 'data/n=5'
    require(not (base / 'catalogue.json').exists(), 'family publication already exists')
    audit = ROOT / 'audit/additional_import'
    status = read_json(audit / 'PROGRESS.json')
    require(not status['errors'] and not status['unresolved_maps'], 'unresolved import errors')
    entries = []
    for f, m, r in zip(iter_records(ROOT, 'facets'), iter_records(ROOT, 'maps'), iter_records(ROOT, 'rank-certificates')):
        require(f['id'] == m['id'] == r['id'], 'baseline record binding')
        f['evidence_status'] = 'PORTABLE_RANK50_CERTIFICATE'
        entries.append({'facet': f, 'map': m, 'rank': r})
    new = list(records(audit / 'checkpoint', 'entries'))
    new.sort(key=lambda e: (FAMILIES.index(e['facet']['family']), e['facet']['id']))
    historical = []
    for e in new:
        f = e['facet']
        f['evidence_status'] = 'PORTABLE_RANK50_CERTIFICATE' if e['rank'] else 'SOURCE_ACCEPTED_THEOREM_NOT_REPLAYED'
        if not e['rank']:
            partial = status['unresolved_rank'][f['id']]
            e['rank'] = {'id': f['id'], 'required_rank': 50, 'rank_prime': 1000003,
                         **partial, 'outside_graph_id': None,
                         'evidence_status': f['evidence_status'],
                         'historical_certificate_record': len(historical)}
            path = source / e['provenance']['file']
            require(file_hash(path) == e['provenance']['sha256'], 'historical source changed')
            raw = json.loads(path.read_text())
            historical.append({'id': f['id'], 'source': e['provenance'],
                'source_classification': 'FACET', 'theorem_replayed_in_export': False,
                'transformation': 'Research-workspace prefix replaced by $SOURCE_ROOT; original SHA-256 retained',
                'certificate': json.loads(json.dumps(raw).replace(str(source), '$SOURCE_ROOT'))})
        entries.append(e)
    all_graphs = {g['id']: g for g in records(audit / 'checkpoint', 'graphs')}
    used = set()
    global_indices = {name: {'format': 'hmec-jsonl-gzip-v1', 'records': len(entries), 'shards': []}
                      for name in ('facets', 'maps', 'rank-certificates')}
    counts, verified, pending = collections.Counter(), collections.Counter(), collections.Counter()
    for number, e in enumerate(entries):
        f = e['facet']
        f.update(number=number, map_record=number, rank_record=number)
    for family in FAMILIES:
        selected = [e for e in entries if e['facet']['family'] == family]
        folder = base / family
        folder.mkdir(exist_ok=True)
        first = selected[0]['facet']['number']
        for collection, key in (('facets', 'facet'), ('maps', 'map'), ('rank-certificates', 'rank')):
            writer = Shards(collection, folder, first_record=first)
            for e in selected:
                writer.add(e[key])
            writer.close()
            index = read_json(folder / (collection + '.json'))
            for shard in index['shards']:
                global_indices[collection]['shards'].append(dict(shard, path=family + '/' + shard['path']))
        with (folder / 'expressions.tex').open('w') as out:
            out.write('% One source-accepted orbit representative per line; evidence status is explicit.\n')
            for e in selected:
                out.write(e['facet']['latex'] + ' % ' + e['facet']['id'] + ' ' + e['facet']['evidence_status'] + '\n')
        graph_ids = set()
        for e in selected:
            graph_ids.update(e['rank']['saturated_graph_ids'])
            if e['rank'].get('outside_graph_id'):
                graph_ids.add(e['rank']['outside_graph_id'])
        used.update(graph_ids)
        counts[family] = len(selected)
        verified[family] = sum(e['facet']['evidence_status'] == 'PORTABLE_RANK50_CERTIFICATE' for e in selected)
        pending[family] = len(selected) - verified[family]
        write_json(folder / 'graph-realizations.json', {'shared_graph_index': '../graphs.json',
                   'rank_bindings': 'rank-certificates.json', 'graph_ids': sorted(graph_ids),
                   'note': 'Explicit models are stored once in the shared graph pool. Use show --certificates to resolve them.'})
        write_json(folder / 'summary.json', {'family': family, 'source_accepted_orbits': counts[family],
                   'portable_rank50_certificates': verified[family], 'historical_theorems_not_replayed': pending[family],
                   'completeness_claimed': family in FAMILIES[:3], 'first_global_record': first})
        (folder / 'README.md').write_text(
            f'# {family}\n\n{counts[family]:,} source-accepted orbit representatives. '
            f'{verified[family]:,} have portable rank-50 graph certificates; '
            f'{pending[family]:,} retain historical theorem proofs not independently replayed in this export.\n\n'
            'Files: `facets.json` (normals and LaTeX), `maps.json` (full-product multicontraction maps), '
            '`rank-certificates.json` (graph bindings), `graph-realizations.json` (shared explicit graph models), '
            'and `expressions.tex`. Index offsets use global record numbers.\n\n'
            + ('Completeness is claimed only within the specified Bell-balanced family.\n' if family in FAMILIES[:3]
               else 'This is a growing collection; no completeness claim is made for this family.\n')
            + '\nSee [evidence qualifications](../../../docs/additional-families.md).\n')
    writer = Shards('historical-certificates', base / 'type1112')
    for h in historical:
        writer.add(h)
    writer.close()
    writer = Shards('graphs')
    for ident in sorted(used):
        writer.add(all_graphs[ident])
    writer.close()
    for collection, index in global_indices.items():
        write_json(base / (collection + '.json'), index)
    catalogue = {'total_source_accepted_orbits': len(entries), 'family_counts': dict(counts),
                 'portable_rank50_certificates': dict(verified), 'historical_theorems_not_replayed': dict(pending),
                 'new_source_accepted_orbits': len(new), 'unique_graphs': len(used),
                 'new_families_complete': False, 'extreme_ray_catalogue_included': False}
    write_json(base / 'catalogue.json', catalogue)
    write_json(ROOT / 'audit/ADDITIONAL_IMPORT.json', {**catalogue,
        'source_files_sha256': status['source_files_sha256'], 'duplicate_records': status['duplicate_records'],
        'source_mutation': False, 'import_progress_sha256': file_hash(audit / 'PROGRESS.json')})
    # Remove only superseded generated shards in this new database, never source projects.
    for collection in ('facets', 'maps', 'rank-certificates'):
        shutil.rmtree(base / (collection + '-shards'))
    for family in FAMILIES:
        old = base / 'expressions' / (family + '.tex')
        if old.exists():
            old.unlink()
    (base / 'expressions/README.md').write_text('# Explicit Inequalities\n\n' + '\n'.join(
        '- [' + family + '](../' + family + '/expressions.tex)' for family in FAMILIES) + '\n')
    print(json.dumps(catalogue, indent=2))


if __name__ == '__main__':
    main()
