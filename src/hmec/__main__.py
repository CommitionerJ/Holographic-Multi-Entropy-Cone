import argparse
import json
from .core import ROOT, find_facet, get_record, iter_records, read_json
from .rays import expand_ray, find_ray
from .witnesses import WitnessIndex


def main():
    parser = argparse.ArgumentParser(description="HMEC facet and extreme-ray database")
    parser.add_argument("--root", default=ROOT)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("stats")
    show = sub.add_parser("show")
    show.add_argument("id", help="database ID or historical source ID")
    show.add_argument("--certificates", action="store_true")
    modes = show.add_mutually_exclusive_group()
    modes.add_argument("--prefer-rays", action="store_true", help="alias for --certificates (the default graph mode)")
    modes.add_argument("--original-graphs", action="store_true", help="expand the exact archived models instead")
    rays = sub.add_parser("rays")
    rays.add_argument("--limit", type=int, default=20)
    rays.add_argument("--model", choices=("simple_tree", "non_simple_tree", "bell", "bulk_cycle", "forest", "general"))
    ray = sub.add_parser("ray")
    ray.add_argument("id", help="ray content ID or historical alias, e.g. ER001")
    ray.add_argument("--certificates", action="store_true", help="expand the graph, 50 HMEIs and their maps")
    listing = sub.add_parser("list")
    listing.add_argument("--family", choices=("single_Q_702", "type32", "type221", "type1112", "others"))
    listing.add_argument("--limit", type=int, default=20)
    listing.add_argument("--bell-balance", choices=("balanced", "unbalanced"),
                         help="filter by zero or nonzero response to the ten Bell pairs")
    rhs = listing.add_mutually_exclusive_group()
    rhs.add_argument("--rhs-max", type=int, help="maximum number of distinct negative coordinates")
    rhs.add_argument("--rhs-exact", type=int, help="exact number of distinct negative coordinates")
    args = parser.parse_args()
    if args.command == "stats":
        from pathlib import Path
        print(json.dumps(read_json(Path(args.root) / "data/n=5/catalogue.json"), indent=2))
    elif args.command == "rays":
        matches = (r for r in iter_records(args.root, "rays") if not args.model or r["model"] == args.model)
        for i, row in enumerate(matches):
            if i >= args.limit:
                break
            print(row["id"], row["source"], row["model"], row["orbit_size"], row["vector"])
    elif args.command == "ray":
        row = find_ray(args.root, args.id)
        print(json.dumps(expand_ray(args.root, row) if args.certificates else row, indent=2))
    elif args.command == "show":
        facet = find_facet(args.root, args.id)
        if args.certificates or args.prefer_rays or args.original_graphs:
            facet["contraction_certificate"] = get_record(args.root, "maps", facet["map_record"])
            rank = get_record(args.root, "rank-certificates", facet["rank_record"])
            facet.update(WitnessIndex(args.root).expand(rank, original=args.original_graphs))
        print(json.dumps(facet, indent=2))
    else:
        count = 0
        for facet in iter_records(args.root, "facets"):
            if args.family and facet["family"] != args.family:
                continue
            if args.bell_balance and facet.get("bell_balanced", True) != (args.bell_balance == "balanced"):
                continue
            terms = sum(x < 0 for x in facet["normal"])
            if args.rhs_max is not None and terms > args.rhs_max:
                continue
            if args.rhs_exact is not None and terms != args.rhs_exact:
                continue
            print(facet["id"] + "  " + facet["latex"] + "  [" + facet.get("evidence_status", "UNSPECIFIED") + "]")
            count += 1
            if count >= args.limit:
                break


if __name__ == "__main__":
    main()
