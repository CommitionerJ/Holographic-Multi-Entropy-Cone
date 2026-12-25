# Maintainer Review and Branch Protection

## Required Repository Settings

Protect `main` with the following settings in GitHub:

- Require a pull request and at least one approving review.
- Require review from code owners; `.github/CODEOWNERS` assigns every path to
  `@CommitionerJ` (Xin-Xiang Ju).
- Dismiss stale approvals when new commits are pushed.
- Require the branch to be up to date and both checks to pass:
  `HMEC / exact certificates` (commit status) and `HMEC tests` (Actions job).
- Require all review conversations to be resolved.
- Enforce the rule for administrators, with no bypass actors.
- Do not allow force pushes or branch deletion.

These are server-side settings: committing this document does not enable them.
Verify the live rule after applying it. Bind required checks to GitHub Actions
when the source selector is available. Do not give outside contributors direct
write access merely to let them submit a PR. Public forks are sufficient.

GitHub does not let a PR author approve their own PR. With a sole required code
owner and no administrator bypass, a maintainer-authored PR can therefore be
blocked. Do not silently disable protection: agree an explicit second trusted
code owner or a separately reviewed maintenance procedure when that is needed.
This is a deliberate consequence of strict review, not an automatic exemption.

## Trust Model

`certificates.yml` runs on `pull_request_target` using base-branch workflow and
verifier code. The validation job has only read permission, no repository
secrets, no persisted checkout credentials, and never checks out submitted code.
It fetches the same repository's PR ref, verifies its SHA against the event, and
reads only Git blobs with bounded JSON parsing. Released evidence is immutable
in community PRs; accepted bundle files cannot be overwritten.

Two small isolated jobs can write commit statuses. Neither checks out files or
executes contributor code. They place a pending result and then a fail-closed
result on the exact PR head SHA, using the fixed context
`HMEC / exact certificates`. Failure, cancellation, timeout, or a skipped
validation does not produce a successful status. If a status cannot be posted,
the required check remains unsatisfied.

`tests.yml` runs proposed code only in a separate read-only PR runner with no
secrets. Its results supplement, but cannot replace, the trusted data check.
All Actions are pinned to full commits. Do not introduce PR-controlled commands,
package installs, imports, or artifacts into privileged workflow jobs.

## Review Checklist

1. Confirm checks refer to the latest head SHA and examine the JSON certificate
   receipt, not just a screenshot or a contributor's local PASS message.
2. Check mathematical conventions, sign-family classification, and the scope
   of claims. Full-space rank 50 is essential; balanced-normal dimension 41 is
   not a substitute.
3. Confirm genuine new S5 orbits versus evidence updates and repeated discoveries.
4. Review provenance, contributors' consent, source attribution, and MIT rights.
5. Treat completeness, changed verification code, and new proof formats as
   separate scientific/security reviews. Never accept a budget timeout as a
   proof or change a verifier to hide a failed certificate.
6. Approve only when satisfied; then use the GitHub merge action. Never auto-merge
   merely because numerical checks pass.

## Release Integration

Community intake leaves the current released catalogue and historical receipts
unchanged. A new release requires a reviewed importer, shared-graph deduplication,
new census/offset tests, updated provenance and contributor acknowledgments, and
the complete release replay. The existing `verify_database.py` intentionally
contains version-specific census checks; do not remove them to admit arbitrary
changes. Plan that release migration as a separate reviewed change rather than
rewriting data inside a community certificate PR.

CI artifacts expire after 30 days. Before release, retain the accepted receipts
and their base/head/verifier hashes in the release provenance. No GitHub workflow
alone creates a new completeness theorem or a formal proof-assistant result.

## References

- [GitHub protected branches](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches)
- [Code owners](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-code-owners)
- [Secure use of pull_request_target](https://docs.github.com/en/actions/reference/security/securely-using-pull_request_target)
- [Required status checks](https://docs.github.com/en/pull-requests/how-tos/merge-and-close-pull-requests/troubleshooting-required-status-checks)
