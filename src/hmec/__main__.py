import argparse
import json
from .core import ROOT, find_facet, get_record, iter_records, read_json


def main():
    parser = argparse.ArgumentParser(description="HMEC facet database (no extreme-ray catalogue)")
    parser.add_argument("--root", default=ROOT)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("stats")
    show = sub.add_parser("show")
    show.add_argument("id", help="database ID or historical source ID")
    show.add_argument("--certificates", action="store_true")
    listing = sub.add_parser("list")
    listing.add_argument("--family", choices=("single_Q_702", "type32", "type221", "type1112", "others"))
    listing.add_argument("--limit", type=int, default=20)
    args = parser.parse_args()
    if args.command == "stats":
        from pathlib import Path
        print(json.dumps(read_json(Path(args.root) / "data/n=5/catalogue.json"), indent=2))
    elif args.command == "show":
        facet = find_facet(args.root, args.id)
        if args.certificates:
            facet["contraction_certificate"] = get_record(args.root, "maps", facet["map_record"])
            rank = get_record(args.root, "rank-certificates", facet["rank_record"])
            facet["rank_certificate"] = rank
            wanted = set(rank.get("saturated_graph_ids", [])) | {rank.get("outside_graph_id")}
            facet["graphs"] = [g for g in iter_records(args.root, "graphs") if g["id"] in wanted]
            if 'historical_certificate_record' in rank:
                from pathlib import Path
                import gzip
                base = Path(args.root) / 'data/n=5/type1112'
                n = rank['historical_certificate_record']
                for shard in read_json(base / 'historical-certificates.json')['shards']:
                    if shard['first_record'] <= n < shard['first_record'] + shard['records']:
                        with gzip.open(base / shard['path'], 'rt') as stream:
                            rows = [json.loads(line) for line in stream]
                        facet['historical_theorem_record'] = rows[n - shard['first_record']]
                        break
        print(json.dumps(facet, indent=2))
    else:
        count = 0
        for facet in iter_records(args.root, "facets"):
            if args.family and facet["family"] != args.family:
                continue
            print(facet["id"] + "  " + facet["latex"] + "  [" + facet.get("evidence_status", "UNSPECIFIED") + "]")
            count += 1
            if count >= args.limit:
                break


if __name__ == "__main__":
    main()
