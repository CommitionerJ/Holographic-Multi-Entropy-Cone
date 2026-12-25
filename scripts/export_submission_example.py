#!/usr/bin/env python3
"""Export a known facet as a non-novel, graph-sharing intake example."""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from hmec.core import get_record, require, write_json
from hmec.submissions import SCHEMA, family
from hmec.witnesses import WitnessIndex


def example(record=0):
    f = get_record(ROOT, "facets", record)
    rank = get_record(ROOT, "rank-certificates", f["rank_record"])
    index = WitnessIndex(ROOT)
    balanced = f.get("bell_balanced", True)
    return {
        "schema": SCHEMA, "labels": list("ABCDE"), "license": "MIT",
        "title": "Known-facet format example, not a new discovery",
        "provenance": "Exported unchanged from the released HMEC database for format testing. "
                      "The placeholder contributor is not claiming discovery or an evidence improvement.",
        "completeness_claimed": False,
        "contributors": [{"name": "Example Contributor", "github": "example-contributor", "roles": ["documentation"]}],
        "graphs": [],
        "facets": [{"local_id": "example", "kind": "evidence-update", "existing_facet_id": f["id"],
                    "normal": f["normal"], "latex": f["latex"], "bell_balanced": balanced,
                    "family": family(f["normal"], balanced), "contributors": ["example-contributor"],
                    "validity_map": get_record(ROOT, "maps", f["map_record"]),
                    "tight_graphs": [index.graph(r)["id"] for r in rank["saturated_refs"]],
                    "outside_graph": index.graph(rank["outside_ref"])["id"]}]
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--record", type=int, default=0)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    require(not args.output.exists(), "refusing to overwrite an existing file")
    write_json(args.output, example(args.record))
    print(args.output)
