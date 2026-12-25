#!/usr/bin/env python3
"""Verify new Git blobs as data; never check out or import PR-controlled code."""
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from hmec.core import file_hash, require, write_json
from hmec.submissions import (Catalogue, MAX_BYTES, accepted_bundles, parse_bundle,
                              verify_bundle)

PATTERN = re.compile(r"contributions/[a-z0-9][a-z0-9-]{0,79}/bundle\.json")
FROZEN = ("data/", "audit/", "provenance/")


def git(*args):
    return subprocess.check_output(["git", "-C", str(ROOT), *args])


def changed_blobs(base, head):
    for ref in (base, head):
        require(bool(re.fullmatch(r"[0-9a-f]{40}", ref)), "full commit SHA required")
    entries = git("diff", "--no-renames", "--name-status", "-z", base, head).split(b"\0")
    bundles, changes = [], []
    total = 0
    for i in range(0, len(entries) - 1, 2):
        status, path = entries[i].decode("ascii"), entries[i+1].decode("utf-8")
        changes.append({"status": status, "path": path})
        require(not path.startswith(FROZEN), "released evidence is immutable in community PRs: " + path)
        if status != "D":
            tree = git("ls-tree", head, "--", path)
            require(tree.startswith(b"100644 blob ") or tree.startswith(b"100755 blob "), "regular file required: " + path)
        if PATTERN.fullmatch(path):
            require(status == "A", "accepted bundles are append-only; submit a new evidence-update bundle")
            spec = head + ":" + path
            size = int(git("cat-file", "-s", spec))
            total += size
            require(size <= MAX_BYTES and total <= MAX_BYTES, "20 MiB submission budget per PR")
            bundles.append((path, parse_bundle(git("show", spec))))
        elif path.startswith("contributions/"):
            require(path.endswith(".md") and status != "D", "only new bundle.json and Markdown contribution notes are supported")
    return bundles, changes


def run(args):
    catalogue = Catalogue(ROOT)
    prior = accepted_bundles(ROOT)
    if args.head:
        require(args.base is not None, "--base required with --head")
        require(git("rev-parse", "HEAD").decode().strip() == args.base, "trusted checkout must equal base SHA")
        for path in prior:
            catalogue.register(parse_bundle(path.read_bytes()), str(path.relative_to(ROOT).parent))
        pending, changes = changed_blobs(args.base, args.head)
    elif args.bundle:
        for path in prior:
            if path.resolve() != args.bundle.resolve():
                catalogue.register(parse_bundle(path.read_bytes()), str(path.relative_to(ROOT).parent))
        pending, changes = [(str(args.bundle), parse_bundle(args.bundle.read_bytes()))], []
    else:
        pending = [(str(p.relative_to(ROOT)), parse_bundle(p.read_bytes())) for p in prior]
        changes = []
    reports = []
    for path, bundle in pending:
        receipt = verify_bundle(bundle, catalogue)
        reports.append({"path": path, **receipt})
        catalogue.register(bundle, path.removesuffix("/bundle.json"))
    return {"status": "PASS", "base": args.base, "head": args.head,
            "python": sys.version, "validator_sha256": file_hash(__file__),
            "core_sha256": file_hash(ROOT / "src/hmec/core.py"),
            "submission_validator_sha256": file_hash(ROOT / "src/hmec/submissions.py"),
            "changed_files": changes, "bundles": reports,
            "new_facet_orbits": sum(r["new_facet_orbits"] for r in reports),
            "scope": "Exact submitted facet certificates; not a completeness proof or code review"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base")
    parser.add_argument("--head")
    parser.add_argument("--bundle", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    require(not (args.bundle and args.head), "choose a local bundle or a PR head")
    try:
        result = run(args)
        code = 0
    except Exception as exc:
        result = {"status": "FAIL", "error_type": type(exc).__name__, "error": str(exc),
                  "meaning": "Not accepted; a resource limit or missing certificate is not a mathematical disproof."}
        code = 1
    if args.output:
        write_json(args.output, result)
    print(json.dumps(result, indent=2))
    return code


if __name__ == "__main__":
    raise SystemExit(main())
