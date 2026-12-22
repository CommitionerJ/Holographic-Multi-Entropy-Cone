# Publishing Plan

The compact Git repository contains facets, certified extreme rays, and their
certificates. It excludes unclassified candidates, solver caches,
old environments, repeated graphs, and the multi-gigabyte historical archive.
Shared graphs plus gzip JSONL shards keep the release small and readable without
Git LFS. Actual sizes are recorded in `audit/RELEASE_INVENTORY.json`.

See the [v0.2.0 release notes](release-v0.2.0.md) and
[licensing scope](../LICENSE_STATUS.md). Before each public GitHub release:

1. Confirm the intended GitHub owner/repository name. Preserve the author-approved
   MIT License and the scope described in `LICENSE_STATUS.md`.
2. Retain the contributor credit for Xin-Xiang Ju and Eli Root. Confirm the
   redistribution terms for any new contributions and review the
   exact scope of completeness.
3. Require the full replay and negative tests to pass on the release tree.
   Check all 275 repaired records by their portable rank-50 certificates,
   plus the bounded classification and every extreme-ray proof. Rebuild
   `audit/RELEASE_INVENTORY.json` with `python3 scripts/finalize_local_release.py`.
4. Add the forthcoming paper reference only when its metadata is finalized.
5. Publish the historical full completeness proof archive separately if desired,
   with stable download links and hashes. Do not describe the compact receipt
   summaries as a full independent replay of that archive.
6. Add a tagged release and, optionally, an archival DOI; update `CITATION.cff`.

The database remains separate from all source research projects. Compare
the proposed Git tree to the inventory (plus the inventory itself). Never include
the ignored `audit/additional_import` working directory or compiled local executables.

The layout follows the separation of facets, graphs, and proof objects used by
the [HEC database](https://github.com/SergioHC95/Holographic-Entropy-Cone).
The chosen 16 MiB shard ceiling stays well below GitHub's 100 MiB ordinary-Git
file limit; see [GitHub's large-file guidance](https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-large-files-on-github).
