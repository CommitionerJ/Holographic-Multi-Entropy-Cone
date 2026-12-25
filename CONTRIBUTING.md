# Contributing to the HMEC Database

Contributions are welcome through pull requests to
[the existing repository](https://github.com/CommitionerJ/Holographic-Multi-Entropy-Cone).
You do not need write access: fork the repository, create a branch, and open a PR.
**Passing automatic checks does not merge a PR. Xin-Xiang Ju
(`@CommitionerJ`) must review and approve it.**

## What to Submit

For each new HMEC5 facet orbit, provide:

1. A primitive integer normal in the published 51-coordinate order and its exact expression.
2. A terminal-pinned, rational weighted multicontraction map on the entire input product.
3. Exactly 50 independent graph vectors that saturate the inequality.
4. One graph with strictly positive slack, establishing ambient dimension 51.
5. Discovery and proof provenance, named contributors, and their specific roles.

Use nonnegative rational graph weights and exact integer/rational certificates.
Reuse graph IDs across facets and from the published graph pool. A finite graph
test, floating-point rank, solver success message, or failed search is not a proof.
Non-Bell-balanced examples are allowed, but must be marked accurately and pass
the same validity and full-space rank checks.

The automatic intake currently handles **facet certificates and improved facet
evidence**, not new extreme-ray collections or completeness theorems. Open an
issue first for those contributions so that an appropriate independent exact
verifier can be agreed. Documentation and software improvements also use PRs.

## Submission Workflow

1. Fork the repository and branch from the current `main`.
2. Create `contributions/<short-lowercase-slug>/bundle.json`. Follow the
   [submission format](docs/submission-format.md). Add an English `README.md`
   beside it if the search or mathematics needs explanation.
3. Do not edit released `data/`, `audit/`, or `provenance/` files. They are frozen
   evidence. Accepted bundles are append-only; submit a new `evidence-update`
   bundle to improve an existing certificate without erasing its history.
4. Install the verifier dependencies and run:

   ```bash
   python3 -m venv .venv
   . .venv/bin/activate
   python -m pip install -e '.[verify]'
   python -B -m unittest discover -s tests -v
   python -B scripts/verify_submissions.py \
     --bundle contributions/<short-lowercase-slug>/bundle.json \
     --output /tmp/hmec-submission-receipt.json
   ```

5. Open a PR, complete its checklist, and link any related discussion or paper.
6. Wait for `HMEC / exact certificates`, `HMEC tests`, and the maintainer review.
   A first-time fork may need a maintainer to authorize the unprivileged test run.
7. Address review comments. A new push reruns verification and invalidates stale
   approvals. Keep the branch up to date with `main`.

The standard budget is 100 facets per bundle and 20 MiB of bundle JSON per PR.
Use multiple small PRs for large discoveries. Resource-limit failures are
**not mathematical rejections**: discuss a smaller certificate, batch, or
reviewed budget increase. Do not weaken the verifier merely to obtain a pass.

## What CI Proves

The trusted certificate gate reads candidate Git blobs as JSON, using verification
code from the base branch. It does not check out or execute submitted programs.
It recomputes every referenced graph's 51 exact minimum multiway cuts, checks
the entire multicontraction domain and all pairs, exact saturation, a rank-50
modular lower bound, an outside witness, and S5/positive-scale duplicates.
Shared graphs are recomputed once per run.

The separate, read-only `HMEC tests` job tests proposed code in an unprivileged
runner without repository secrets or saved Git credentials. Changes to the
verifier, workflows, proof scope, and attribution still need careful human review.
See [maintainer operations](docs/maintainer-workflow.md) for the trust boundaries.

## Acceptance, Releases, and Completeness

A merged bundle is retained as reviewed contribution evidence. It does not
silently change a released census, historical completeness claim, or version.
The maintainer integrates accepted new orbits into a subsequent curated release,
deduplicates shared graphs, updates the catalogue and release tests, and replays
the release verifier. Evidence updates do not count as new orbits.

Completeness requires a separately reviewed exhaustive enumeration or theorem
with a precisely stated class. No number of sampled graphs or facets alone
establishes completeness. A new facet in a purportedly complete class requires
explicit reconciliation of conventions and the previous proof before publication.

## Attribution, Licensing, and Conduct

Read the [credit and authorship policy](docs/credit-policy.md). Explain material
AI or computational assistance and retain independently checkable certificates.
Do not submit private correspondence, credentials, or personal information
without consent. By submitting, you represent that you can contribute the files
under the repository's existing MIT license. There is no copyright assignment
and no additional citation obligation imposed as a license condition.

For questions, open an issue or contact Xin-Xiang Ju at
<juxinxiang21@mails.ucas.ac.cn>.
