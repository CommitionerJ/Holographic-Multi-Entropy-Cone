#!/usr/bin/env python3
"""Record a local release inventory only after a content-bound complete replay."""
import collections
from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from hmec.core import file_hash, iter_records, read_json, require, write_json


def main():
    verification = read_json(ROOT / "audit/VERIFY_ALL.json")
    require(verification["status"] == "PASS", "complete verification has not passed")
    catalogue = read_json(ROOT / "data/n=5/catalogue.json")
    require(file_hash(ROOT / "data/n=5/catalogue.json") == verification["catalogue_sha256"], "catalogue changed")
    require(verification["maps"]["passed"] == catalogue["total_source_accepted_orbits"], "map count")
    require(verification["ranks"]["passed"] == sum(catalogue["portable_rank50_certificates"].values()), "portable rank count")
    require(verification["ranks"]["partial_bases_checked_not_facet_proofs"] == sum(catalogue["historical_theorems_not_replayed"].values()), "partial rank count")
    for name, sha in verification["input_index_sha256"].items():
        path = ROOT / "data/n=5" / (name + ".json")
        require(file_hash(path) == sha, "data changed since verification")
        for shard in read_json(path)["shards"]:
            require(file_hash(path.parent / shard["path"]) == shard["sha256"], "shard changed since verification")
    for family, filename in (("type32", "type32_five.json"), ("type221", "type221_ninety_one.json")):
        require(file_hash(ROOT / "data/n=5/constraints" / filename) ==
                verification["coefficient_constraints"][family]["sha256"], "constraints changed since verification")
    require(file_hash(ROOT / "scripts/verify_database.py") == verification["verifier_sha256"], "verifier changed")
    require(file_hash(ROOT / "src/hmec/core.py") == verification["core_sha256"], "core changed")
    require(file_hash(ROOT / "scripts/rank_check.cpp") == verification["ranks"]["source_sha256"], "rank checker changed")
    require(file_hash(ROOT / "audit/rank_minors.csv") == verification["ranks"]["minors_sha256"], "rank residues changed")
    started = time.monotonic()
    test = subprocess.run([sys.executable, "-B", "-m", "unittest", "discover", "-s", "tests", "-v"],
                          cwd=ROOT, text=True, capture_output=True)
    (ROOT / "audit/TESTS.log").write_text(test.stdout + test.stderr)
    write_json(ROOT / "audit/TESTS.json", {"exit_code": test.returncode,
               "status": "PASS" if test.returncode == 0 else "FAIL", "seconds": time.monotonic() - started,
               "test_code_sha256": file_hash(ROOT / "tests/test_certificates.py"),
               "log_sha256": file_hash(ROOT / "audit/TESTS.log")})
    require(test.returncode == 0, "unit/negative tests failed")
    records = list(iter_records(ROOT, "facets"))
    family_counts = collections.Counter(r["family"] for r in records)
    labeled_counts = collections.Counter()
    for record in records:
        labeled_counts[record["family"]] += record["S5_orbit_size"]
    inventory = []
    for path in sorted(ROOT.rglob("*")):
        if not path.is_file() or ".git" in path.parts or "__pycache__" in path.parts:
            continue
        relative = path.relative_to(ROOT).as_posix()
        if relative.startswith("audit/additional_import/"):
            continue
        if relative in ("audit/native_rank", "audit/RELEASE_INVENTORY.json") or relative.endswith((".pyc", ".tmp")):
            continue
        require(path.stat().st_size < 50 * 1024 * 1024, "oversized Git file: " + relative)
        inventory.append({"path": relative, "bytes": path.stat().st_size, "sha256": file_hash(path)})
    by_section = collections.Counter()
    for item in inventory:
        by_section[item["path"].split("/")[0]] += item["bytes"]
    result = {"status": "LOCAL_RELEASE_WITH_EXPLICIT_HISTORICAL_THEOREM_QUALIFICATIONS",
              "generated_utc": datetime.now(timezone.utc).isoformat(),
              "author": "Xin-Xiang Ju", "facet_orbits": dict(family_counts),
              "labeled_facets": dict(labeled_counts), "total_orbits": len(records),
              "unique_graphs": verification["graphs"]["passed"],
              "certificate_replay": "PASS", "completeness_reenumerated_in_this_export": False,
              "facethood_scope": verification["facethood_scope"],
              "extreme_ray_catalogue_included": False, "github_uploaded": False,
              "license": "MIT",
              "publication_pending": ["GitHub owner and repository name"],
              "total_payload_bytes_excluding_this_inventory_and_local_native_binary": sum(x["bytes"] for x in inventory),
              "largest_file": max(inventory, key=lambda x: x["bytes"]),
              "bytes_by_section": dict(by_section), "files": inventory}
    write_json(ROOT / "audit/RELEASE_INVENTORY.json", result)
    print(json.dumps({k: v for k, v in result.items() if k != "files"}, indent=2))


if __name__ == "__main__":
    main()
