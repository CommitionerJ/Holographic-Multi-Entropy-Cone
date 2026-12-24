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
    require(verification["facethood_scope"]["all_catalogued_facethood_replayed"] and
            verification["ranks"]["historical_repairs_recertified"] == 275 and
            verification["ranks"]["ray_slots"] == 6326052 and verification["ranks"]["ray_outside"] == 126549,
            "rank replay incomplete")
    short = verification["type1112_through10"]
    require(short["enumeration"]["surviving_facets"] == 371, "short-support proof incomplete")
    eleven = verification["type1112_through11"]
    require(eleven["exact_facets_through11"] == 1922 and eleven["pending_11"] == 0 and
            eleven["nonfacets_11"] == 505360 and eleven["facets_11"] == 1551, "eleven-term proof incomplete")
    for name, sha in {**verification["family_sha256"], **short["sha256"], **eleven["sha256"]}.items():
        require(file_hash(ROOT / name) == sha, "verified dependency changed: " + name)
    require(file_hash(ROOT / "audit/TYPE1112_IMPORT.json") == verification["type1112_import_sha256"],
            "migration receipt changed")
    submission = read_json(ROOT / "audit/TYPE1112_IMPORT.json")
    require(file_hash(ROOT / "scripts/integrate_type1112.py") == submission["importer_sha256"],
            "submission importer changed")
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
    rays = verification["rays"]
    require(rays["passed"] == catalogue["extreme_rays"]["orbits"] and
            rays["integer_saturations"] == 50*rays["passed"], "ray coverage")
    require(file_hash(ROOT / "audit/ray_minors.csv.gz") == rays["minors_sha256"], "ray residues changed")
    for path, sha in rays["code_sha256"].items():
        require(file_hash(ROOT / path) == sha, "ray replay dependency changed: " + path)
    provenance = read_json(ROOT / "audit/RAY_IMPORT.json")
    previous = read_json(ROOT / "audit/V03_IMPORT.json")
    require(file_hash(ROOT / "audit/V03_IMPORT.json") == verification["v03_import_sha256"] and
            file_hash(ROOT / "scripts/integrate_v03.py") == previous["importer_sha256"] and
            provenance["certified"]["orbits"] + previous["added_rays"] == 27892, "v0.3 import")
    delta = read_json(ROOT / "audit/V04_IMPORT.json")
    require(file_hash(ROOT / "audit/V04_IMPORT.json") == verification["v04_import_sha256"] and
            file_hash(ROOT / "scripts/integrate_v04.py") == delta["importer_sha256"] and
            27892 + delta["added_rays"] == rays["passed"] and
            73668 + delta["added_facets"] == verification["ranks"]["passed"] and
            delta["ray_instances"] == rays["facet_graph_links"] and
            delta["saturated_ray_counts"] == verification["ranks"]["saturated_ray_counts"], "v0.4 import")
    reuse = read_json(ROOT / "audit/V04_CROSSCHECK.json")
    require(reuse["status"] == "PASS" and reuse["compared_facets"] == verification["ranks"]["passed"] and
            reuse["ray_slots"] == verification["ranks"]["ray_slots"] and
            reuse["checker_sha256"] == file_hash(ROOT / "scripts/check_v04_reuse.py") and
            reuse["ray_orbits"] == rays["passed"] and reuse["permutations"] == 120 and
            reuse["input_index_sha256"] == {name:verification["input_index_sha256"][name]
                for name in ("facets","rays","graphs","graph-ray-links","rank-certificates")},
            "ray reuse cross-check")
    require(provenance["importer_sha256"] == file_hash(ROOT / "scripts/import_rays.py") and
            provenance["selector_sha256"] == file_hash(ROOT / "scripts/select_bases.cpp"), "ray importer changed")
    started = time.monotonic()
    test = subprocess.run([sys.executable, "-B", "-m", "unittest", "discover", "-s", "tests", "-v"],
                          cwd=ROOT, text=True, capture_output=True)
    (ROOT / "audit/TESTS.log").write_text(test.stdout + test.stderr)
    write_json(ROOT / "audit/TESTS.json", {"exit_code": test.returncode,
               "status": "PASS" if test.returncode == 0 else "FAIL", "seconds": time.monotonic() - started,
               "test_code_sha256": file_hash(ROOT / "tests/test_certificates.py"),
               "ray_test_code_sha256": file_hash(ROOT / "tests/test_rays.py"),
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
    result = {"status": "VERIFIED_RELEASE_INVENTORY", "version": "0.4.0",
              "generated_utc": datetime.now(timezone.utc).isoformat(),
              "author": "Xin-Xiang Ju", "contributors": ["Xin-Xiang Ju", "Eli Root"],
              "facet_orbits": dict(family_counts),
              "bell_balanced_orbits": verification["maps"]["bell_balanced"],
              "labeled_facets": dict(labeled_counts), "total_orbits": len(records),
              "unique_graphs": verification["graphs"]["passed"],
              "certificate_replay": "PASS", "completeness_reenumerated_in_this_export": False,
              "type1112_through_10_reenumerated": True,
              "type1112_through_11_reenumerated": True,
              "saturated_ray_counts": delta["saturated_ray_counts"],
              "type1112_complete_subclass": catalogue["type1112_complete_subclass"],
              "facethood_scope": verification["facethood_scope"],
              "extreme_ray_catalogue_included": True, "extreme_rays": catalogue["extreme_rays"],
              "license": "See LICENSE_STATUS.md for external submission scope",
              "total_payload_bytes_excluding_this_inventory_and_local_native_binary": sum(x["bytes"] for x in inventory),
              "largest_file": max(inventory, key=lambda x: x["bytes"]),
              "bytes_by_section": dict(by_section), "files": inventory}
    write_json(ROOT / "audit/RELEASE_INVENTORY.json", result)
    print(json.dumps({k: v for k, v in result.items() if k != "files"}, indent=2))


if __name__ == "__main__":
    main()
