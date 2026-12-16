# Contributing

Use [uv](https://docs.astral.sh/uv/), Python 3.11 or newer, and Make:

```sh
make setup
make browser
make check
make serve
```

On Linux, if Chromium system libraries are missing, use
`uv run --locked playwright install --with-deps chromium`. `make check` verifies
release metadata, builds the strict example and both distributions, and tests
the installed wheel in Chromium. The example is a CI artifact, not a live
site. PEARL docs-hub deployment will be configured separately.

Follow [`.development.yaml`](.development.yaml) and the pinned
[Development skill](https://github.com/GaretJax/agent-skills/tree/881e1e258a6ca0f5e7ceaef1314a5f8915b37cf6/skills/development).
Use topic branches, Conventional Commits and PRs. Give the PR a conventional
title, such as `feat(nav): add section links` or `docs: update the guide`.
GitHub uses it as the default merge commit subject; keep that subject when
merging. CI checks the title, including when it is edited. The bot titles
release PRs `chore(release): vX.Y.Z`.

A contribution that changes assets must retain the applicable notices and
respect the MIT marks' terms.

### Merge queue setup

Once the `merge_group` CI trigger is on `main`, a repository administrator can
require a merge queue in the branch protection rule for `main`. Keep **CI passed**
as the required check and use **Merge** as the queue's merge method. Start with a
maximum of one PR per merge group so each `main` update has a single PR merge
commit. Before relying on the queue for releases, verify that queued release PRs
are still recognized by the release workflow. Enabling the queue does not itself
approve a release PR for merging.

## Release review

Python Semantic Release proposes versions from Conventional Commits. The first
release is `0.1.0`; reviewed notes come from [CHANGELOG.md](CHANGELOG.md).
A breaking change before `1.0` bumps the minor version and includes migration
instructions. Hatch VCS derives the distribution version from tags. Fetch tags
and full history when building from Git. A clean `vX.Y.Z` checkout builds
`X.Y.Z`, and the source distribution preserves that version without Git.

The preparation workflow refreshes `release/next` on pushes to `main` when
an app is configured. To prepare locally, run this from a clean `main`:

```sh
uv run --locked --only-group release python ci/release.py prepare
```

That PR changes only `.release.json` and `CHANGELOG.md`. Review the changelog
and edit it if needed. The bot refuses to overwrite edited notes when `main`
advances; save the edits, regenerate against the new base and reapply them.
Do not edit `.release.json` by hand.

Merging the release PR is the release decision. The resulting `main` push
changes `.release.json`; CI verifies the exact commit was merged from this
repository's `release/next` and that the reviewed plan matches its first
parent. If publishing is enabled, the workflow tags the tested commit,
publishes the same wheel and sdist to PyPI, then creates the GitHub Release
with the reviewed notes. Ordinary PRs and manual rehearsals do not publish.

## Repository setup

1. Register a private **PEARL Release Bot** GitHub App under `pearlauv`, not a
   personal account. Select **Only on this account**, disable webhooks and
   user authorization, and grant **Contents: read/write** and
   **Pull requests: read/write**, plus GitHub's required read-only Metadata.
   Under the organization's installed apps, select only the repositories
   the bot should manage, including `pearl-zensical-theme`. Do not give it
   Workflows, Administration, secrets, or environment permissions.
2. Restrict the Actions environment `release-pr` to `main`. Set the
   repository variable `RELEASE_APP_CLIENT_ID` to the app's Client ID and
   the environment secret `RELEASE_APP_PRIVATE_KEY` to its private key.
   Upload the key directly; never commit it or paste it into chat:

   ```sh
   gh secret set RELEASE_APP_PRIVATE_KEY -R pearlauv/pearl-zensical-theme \
     --env release-pr < /path/to/pearl-release-bot.private-key.pem
   gh variable set RELEASE_APP_CLIENT_ID -R pearlauv/pearl-zensical-theme \
     --body 'YOUR_CLIENT_ID'
   ```

   The PR job uses a repository-scoped installation token. The underlying
   key can mint tokens for all the app's installations, so do not copy it
   to repositories in a different trust boundary. The workflow does not
   auto-merge. App Contents permission can merge PRs that satisfy branch
   protection; the app is not the PyPI publisher.
3. Restrict the `pypi` environment to `main`. Set up a
   [pending PyPI Trusted Publisher](https://docs.pypi.org/trusted-publishers/creating-a-project-through-oidc/)
   for project `pearl-zensical-theme`, owner `pearlauv`, repository
   `pearl-zensical-theme`, workflow `release.yml`, and environment `pypi`. The
   PyPI job uses OIDC; do not store a PyPI token.
4. Rehearse before enabling publication:

   ```sh
   gh workflow run release.yml --ref main -f version=0.1.0
   ```

   The rehearsal builds and checks artifacts; its tag is local to the runner.
   Once the Trusted Publisher and rehearsal are verified, set the repository
   variable `PYPI_PUBLISH_ENABLED` to `true` to enable publishing. Leave it
   unset to keep release PRs blocked by CI.

If a release partially fails, inspect the tag, PyPI and GitHub Releases,
then retry only the unfinished jobs. Do not move the tag or re-upload an
existing version. No deployment to the docs hub is triggered by a release.
