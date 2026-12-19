# Publishing Plan

The compact Git repository contains only the requested facets and their
certificates. It excludes extreme rays, unclassified candidates, solver caches,
old environments, repeated graphs, and the multi-gigabyte historical archive.
Shared graphs plus gzip JSONL shards keep the release small and readable without
Git LFS. Actual sizes are recorded in `audit/RELEASE_INVENTORY.json`.

Before a public GitHub release:

1. Confirm the intended GitHub owner/repository name. Preserve the author-approved
   MIT License and the scope described in `LICENSE_STATUS.md`.
2. Review the author/contact information and the exact scope of completeness.
3. Require the portable certificate replay and negative tests to pass. Keep the
   275 historical type1112 theorem records explicitly qualified unless a separate
   theorem audit or complete graph-rank certificate is supplied.
4. Add the forthcoming paper reference only when its metadata is finalized.
5. Publish the historical full completeness proof archive separately if desired,
   with stable download links and hashes. Do not describe the compact receipt
   summaries as a full independent replay of that archive.
6. Add a tagged release and, optionally, an archival DOI; update `CITATION.cff`.

The database remains separate from all source research projects. Publishing
does not add another person as a database author or change the scope of the
mathematical claims. Upload only tracked release files, never the ignored
`audit/additional_import` working directory or compiled local executables.

The layout follows the separation of facets, graphs, and proof objects used by
the [HEC database](https://github.com/SergioHC95/Holographic-Entropy-Cone).
The chosen 16 MiB shard ceiling stays well below GitHub's 100 MiB ordinary-Git
file limit; see [GitHub's large-file guidance](https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-large-files-on-github).
