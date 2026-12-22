"""Bind the independent short-support enumeration to the current facet records."""
import csv
from pathlib import Path
import subprocess
import sys
import tempfile

from hmec.core import ROOT, file_hash, read_json, require, write_json
from hmec.rays import APPLY, PULLBACK

SOURCE = ROOT / "scripts/through10"
PROOF = ROOT / "data/n=5/type1112/through-10"


def short_records(facets):
    fixed = [op for op, t in zip(APPLY, PULLBACK) if t[13] == 13]
    short = {f["id"]: f for f in facets if f["family"] == "type1112" and sum(x < 0 for x in f["normal"]) <= 10}
    with (PROOF / "list-371.csv").open() as stream:
        rows = list(csv.DictReader(stream))
    require(len(rows) == len(short) == 371 and {r["id"] for r in rows} == set(short), "short list coverage")
    keys = {}
    for i, row in enumerate(rows, 1):
        f = short[row["id"]]
        h = f["normal"]
        new = f["number"] >= 61343
        plain = f["latex"].replace("\\ge", ">=").replace("{", "").replace("}", "")
        require([j for j, v in enumerate(h) if v > 0] == [13, 50] and
                f["evidence_status"] == "PORTABLE_RANK50_CERTIFICATE" and
                int(row["number"]) == i and int(row["rhs_terms"]) == sum(x < 0 for x in h) and
                int(row["merged_terms"]) == sum(x < 0 for x in h[:13]) and
                int(row["separating_terms"]) == sum(x < 0 for x in h[14:50]) and
                int(row["S5_orbit_size"]) == f["S5_orbit_size"] and row["formula"] == plain and
                row["in_supplied_list"] == ("no" if new else "yes") and
                row["proof_in"] == ("new-facets" if new else "supplied database"), "short record " + f["id"])
        keys[f["id"]] = min(op(h) for op in fixed)
    require(len(set(keys.values())) == 371 and sum(r["in_supplied_list"] == "no" for r in rows) == 212,
            "short orbit census")
    return keys


def verify_through10(facets, compiler, catalogue):
    keys = short_records(facets)
    submitted = read_json(ROOT / "audit/TYPE1112_IMPORT.json")["input_sha256"]
    inputs = [p for p in PROOF.rglob("*") if p.suffix in (".json", ".jsonl", ".csv", ".xz", ".md")]
    for path in inputs:
        if path.suffix != ".md":
            require(file_hash(path) == submitted["HMEC5-type1112/complete-through-10/" +
                                               path.relative_to(PROOF).as_posix()], "proof data " + path.name)
    with tempfile.TemporaryDirectory() as work:
        tmp = Path(work)
        write_json(tmp / "verified_short.json", keys)
        subprocess.run([compiler, "-std=c++17", "-O3", "-UNDEBUG", SOURCE / "cones.cpp", "-o", tmp / "cones"],
                       check=True)
        for name in ("structural", "sparse"):
            subprocess.run([sys.executable, "-B", SOURCE / (name + ".py")], cwd=tmp, check=True)
        structure = read_json(tmp / "structural.json")
        result = read_json(tmp / "sparse.json")
    scope = catalogue["type1112_complete_subclass"]
    require(structure["triple_splits"] == 571 and structure["tables"] == 57 and
            result["supports"] == 1947792 and result["sections"] == 22680 and
            result["strict_orbits"] == 99223 and result["nontrivial_splits"] == 98852 and
            result["surviving_facets"] == scope["orbits"] == 371 and
            result["survivors_by_rhs"] == scope["by_rhs"] == {"7":1,"8":8,"9":52,"10":310} and
            scope["max_distinct_rhs_terms"] == 10, "type1112 coverage")
    files = inputs + [Path(__file__), *SOURCE.glob("*.py"), SOURCE / "cones.cpp"]
    return {"structure":structure, "enumeration":result, "original":159, "additional":212,
            "unrestricted_type1112_complete":False,
            "sha256":{str(p.relative_to(ROOT)):file_hash(p) for p in sorted(files)}}
