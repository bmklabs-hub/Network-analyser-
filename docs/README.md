# docs/

**These files are a one-way snapshot of the Claude Project. Do not edit them here.**

The Claude Project at `architecture/…`, `ops/…`, `team/…` is the working copy and
the only place documents are edited. This folder is a generated copy, refreshed
before a docs commit, and it exists for three reasons:

1. **History and diffs.** `git log docs/architecture/decisions.md` is the history
   of *why*, beside `git log src/` as the history of *what*.
2. **Backup with an undo.** The Project has no revision history you can roll back.
   The decision log has been damaged twice by whole-file rewrites and recovered
   only because the text happened to still be in the session.
3. **A clone gives a new developer everything** without needing Project access.

## The rule that keeps this from rotting

```
   Claude Project  ──────────▶  docs/   ──────────▶  git
      (source)        refresh    (copy)     commit
                   ◀──── NEVER ────
```

Edits made in this folder are lost at the next refresh. **One direction, always.**

This replaces the arrangement recorded on 13 Oct 2026, where a stale in-repo copy
read as authoritative — the exact failure ADRs exist to prevent. The copy rotted
because both homes were editable and neither declared itself the source. See
**ADR-64**.

## Layout

| Path | Mirrors the Project's |
|---|---|
| `docs/README.md` | *(this file — repo-only, not a mirror)* |
| `docs/start-here.md` | `claude/README.md` — **the map; read this first** |
| `docs/architecture/` | `architecture/` — ADR log, design snapshots, requirements |
| `docs/ops/` | `ops/` — status, runbooks, deployment guides |
| `docs/team/` | `team/` — onboarding |
| `docs/rules/` | `rules/` — rule catalog, one file per rule; start at `rules/rule_index.md` |
| `docs/code/` | `code/` — frozen phase readmes |

## How to refresh

Ask Claude: *"refresh docs/ from the Project."* Claude reads each Project
document and writes it here with the snapshot header, then you review the diff and
commit. There is no automatic sync, deliberately — a diff you read is a diff you
notice.

## What lives where

| In this repo | In the Project |
|---|---|
| Anything a machine executes | Anything a human reads to decide |
| `src/`, `wd-server/`, `tests/`, `scripts/`, CI | the editable originals of everything under `docs/` |

See `ops/dev-workflow.md` for the working rules, including which machine may
commit (ADR-30 Amendment 1: the MacBook, only).
