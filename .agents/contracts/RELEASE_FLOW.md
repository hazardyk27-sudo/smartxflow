# SmartXFlow Release Flow

REFERENCE_VERSION: 3
Owner-approved 2026-12-04: mandatory Replit synchronization and Preview approval are removed for Hetzner releases. User production approval remains mandatory.

Open for GitHub/Hetzner release or explicitly requested optional Replit synchronization.

## Canonical roles

- GitHub tracked source/history is canonical.
- `preview` is the development and testing branch.
- `main` is the exact latest user-approved production SHA.
- Hetzner runs production; never edit production source files in place.
- Replit is optional and outside the default release path. Do not invoke Replit tools, shell, sync or publication unless the owner explicitly requests Replit work.

## Required GitHub-to-Hetzner flow

1. Start from current `main`; make/test changes on `preview`.
2. Read the exact GitHub `preview` and `main` HEADs; abort on ordinary divergence. Prove the candidate is a fast-forward from main, inspect the diff and require relevant GitHub CI and targeted tests to pass. Replit sync or Preview approval is not a prerequisite.
3. Verify database/schema/version migrations and signal contracts before any release changing the engine. Never relabel immutable historical events.
4. Obtain explicit user production approval for the release. Before approval never promote to main or deploy.
5. Fast-forward the exact approved CI-validated preview SHA to main without force. Deploy exact main SHA through the canonical GitHub Actions Hetzner workflow.
6. Verify the deployment job, exact server HEAD and clean tracked tree, service health, live web/API, durable queues and relevant signal rules. Report unknown/unverified checks and CI failures plainly.
7. Stop on safety failures; never force-push, reset, rebase, cherry-pick, discard uncommitted work, bypass guards or modify Hetzner tracked source in place. Preserve backups; existing emergency hotfixes may only be reconciled through a verified exact-tree approved release without losing content. Replit access failure does not block the default Hetzner release.

This policy supersedes v2's required Replit synchronization and its one-release-exception requirement. It does not waive user production approval or any testing, integrity, or safety requirement.

## Optional Replit Preview synchronization (only on explicit request)

Never use Replit Agent for source transfer/edit/sync. Use only the canonical helper from Replit Shell against an exact 40-character `preview` SHA:

```bash
cd ~/workspace || exit 1
set -euo pipefail
EXPECTED="<EXACT_PREVIEW_SHA>"
curl -fsSL "https://raw.githubusercontent.com/hazardyk27-sudo/smartxflow/$EXPECTED/scripts/replit-sync-preview.sh" \
  | bash -s -- "$EXPECTED"
```

The helper must preserve untracked runtime data and must not perform migrations, cleanup, delete/truncate or other destructive data operations.

A completed sync must verify repo/branch, requested SHA, clean tracked tree, final HEAD, ahead/behind `0/0`, tracked-file count and deterministic tracked-tree fingerprint.

### Replit-generated empty publish commit recovery

Replit publishing can create a local `Published your App` metadata commit whose tracked tree is identical to its parent. This can make Replit appear diverged even though no source changed.

Only for that exact case, and only with explicit sync/recovery intent from the user, the same canonical helper may be run with `SMARTXFLOW_ALLOW_EMPTY_PUBLISH_RECOVERY=1`. Recovery must fail closed unless every local-only commit:

- is single-parent,
- changes no tracked tree content compared with its parent, and
- is recognizably Replit-generated publish metadata.

The helper then creates a history-preserving two-parent commit whose tree is exactly the requested GitHub `preview` tree, rechecks that GitHub `preview` has not moved, pushes the recovery commit as a normal fast-forward, and fast-forwards the Replit workspace to it. No force-push, reset, rebase or cherry-pick is permitted. The resulting recovery SHA becomes the new canonical `preview` SHA and must finish at ahead/behind `0/0`.

Recovery invocation:

```bash
cd ~/workspace || exit 1
set -euo pipefail
EXPECTED="<EXACT_PREVIEW_SHA>"
curl -fsSL "https://raw.githubusercontent.com/hazardyk27-sudo/smartxflow/$EXPECTED/scripts/replit-sync-preview.sh" \
  | SMARTXFLOW_ALLOW_EMPTY_PUBLISH_RECOVERY=1 bash -s -- "$EXPECTED"
```

## Safety

Never operate on the user's personal computer. Remote desktop tooling may only bridge to explicitly authorized remote targets; all substantive work stays remote.
