> **Snapshot of the Claude Project — do not edit here.** Edits in this folder are lost at the next refresh. See [`docs/README.md`](README.md).

# Network Analyser (NA) — Start Here

**Read this first in any new chat.** It is the map. Last updated 1 Dec 2026.

A multi-vendor network analysis and predictive troubleshooting platform. A
permanent agent at each customer site collects and analyses everything locally; a
cloud controller does management and the UI. **No raw data leaves the site.**

---

## 1. How to work across chats

Chats are deliberately kept short and separate. That works, but only with one
rule:

> **The project docs are the memory. The chat is scratch paper.**
> Anything decided in a chat and not written to a doc is gone when that chat ends.

| | Shared between chats? | Survives the chat ending? |
|---|---|---|
| **Project docs** (this folder) | yes, instantly | yes |
| **What was said in a chat** | never | no |

So: a new chat does not know the discussion, but it does see every document. Point
it here, and it is current in two reads.

**Before ending a chat, ask: is every decision from it written down?**

---

## 2. Reading order for a new chat, or a new person

1. **This file** - the map
2. `ops/status.md` - where the build actually is right now
3. `architecture/architecture-record.md` - the current architecture in one document
4. The decision log, newest file first (section 4) - *why* things are the way they are
5. Whatever document covers the area you are about to work on (section 3)

---

## 3. Document map

**Living** documents are updated in place. **Archived** documents are historical
snapshots and must never be edited - they record what was true at the time.

| Document | What it is | State |
|---|---|---|
| `start-here.md` | this map | living |
| `ops/status.md` | current build state, defects, what is next | living |
| `architecture/architecture-record.md` | the architecture of record | living |
| `architecture/decisions.md` | ADR-01 to 40 **and the rules that govern every log file** | living (rarely touched) |
| `architecture/decisions-41-onward.md` | ADR-41 to 54 | living (append) |
| `architecture/decisions-55-onward.md` | ADR-55 to 57 | living (append) |
| `architecture/decisions-58-onward.md` | ADR-58 onward - **append new ADRs here** | living (append) |
| `architecture/agent-service-architecture.md` | module layering, privilege model, the appliance, the tools manifest | living |
| `architecture/ml-engine-requirements.md` | ML engine requirements and architecture fit | living |
| `ops/agent-deployment-tiers.md` | the three deployment tiers, SPAN and switch requirements, capture fidelity | living |
| `ops/lab-build-guide.md` | building the lab | living |
| `ops/server-vm-setup.md` | deploying the controller VM | living |
| `ops/dev-workflow.md` | day-to-day development process | living |
| `ops/git-ssh-setup.md` | git and SSH setup | living |
| `team/developer-onboarding.md` | onboarding a new developer | living |
| `archive/design-v0.1.md` `v0.2` `v0.3` | early design snapshots, pre-pivot | **archived** |
| `archive/wd-probe-phase1w-readme.md` | Phase 1-W probe readme | **archived** |

---

## 4. Where decisions live - the master index

One log, four files. It was split because a single file grew past the point where
it could be rewritten safely in order to append to it.

| File | Holds |
|---|---|
| `decisions.md` | ADR-01 to 40 - **and the rules for all files** |
| `decisions-41-onward.md` | ADR-41 to 54 |
| `decisions-55-onward.md` | ADR-55 to 57 - plus Amendment 1 to ADR-49 |
| `decisions-58-onward.md` | **ADR-58 to 63 - add new ADRs here** |

### What is in each range

| ADRs | Subject |
|---|---|
| 01-13 | Language, frameworks, transport, auth, tenancy - the original stack |
| 14-29 | The two deployables, edge reduction, the Envelope, capture honesty |
| 30-36 | Process discipline, the lab VM, deployment models, sensors |
| 37-40 | Rules as data, agent security, privacy proof, licensing *(40 superseded)* |
| **41-47** | **The pivot** - edge analysis, the control channel, keys, update channels, the empty quadrant, the rename |
| 48-54 | Rule format, offline licence states, support access, tenancy tree, remote-first ops, recommendations, the autonomy ladder |
| 55-57 | Licence metric, observation scope, endpoint privacy |
| 58-63 | ML placement, opt-in data sharing, modular monolith, acyclic graph, the appliance, the datastore |

**To add an ADR:** append to the newest file and add a row to **that file's own
index**. Each file indexes itself, so adding a decision touches exactly one file.
Start `decisions-64-onward.md` **before** the current file gets uncomfortable to
rewrite - not at the moment it breaks. That is rule 7.

**Never shorten or reword an existing ADR to make a new one fit.** An ADR records
what was decided and what was true at the time. Corrections are added as a dated
**Amendment**, never as an edit. Two repair notes in `decisions.md` record what
happens when this is ignored.

**A decision drafted inside a requirements document is not in the log** (rule 9).
Work out detail there, then move the decision across and leave the detail behind,
linked.

---

## 5. Precedence rules - when documents disagree

1. **The ADR log wins over everything else.** If `ops/status.md` or a design
   document contradicts an ADR, the ADR is right and the other document is stale.
2. **A later ADR wins over an earlier one**, and says so explicitly
   ("supersedes ADR-NN").
3. **An archived document never wins.** It describes the past on purpose.

---

## 6. Where the design stands

**The pivot (ADR-41, 28 Nov 2026) is the thing to understand first.** Before it,
an engineer visited a site with a laptop and work happened in *sessions*. After
it, a **permanent agent** lives at every site, all analysis runs in that agent,
and the controller holds no business logic at all.

Anything written before 28 Nov that describes sessions or server-side analysis is
pre-pivot.

```
 CUSTOMER SITE - na-agent - ALL THE CODE        |  na-controller - MANAGEMENT ONLY
 collect  SNMP - gNMI - sFlow - capture         |  registration - licensing
 analyse  rules are DATA - ML inference         |  firmware - health - tenants
 store    nothing raw ever leaves               |  THE UI - MCP / LLM
        ---- findings - rollups - health ---->  |
        <--- rules - config - queries ----      |
        --X  raw data: NEVER                    |
```

**How it is built (ADR-60 to 63):** one modular Python application, not
microservices. Four processes - `na-capture` (privileged, tiny), `na-engine` (all
the code, no network), `na-store` (PostgreSQL), `na-channel` (the only egress).
Shipped as a **minimal Debian OVA appliance** with systemd isolation, no sshd, and
A/B image updates where **the OS is part of the firmware**.

**Naming (ADR-47):** `na-agent` (was `wd-probe`), `na-controller` (was
`wd-server`), `na-client` (was the old `wd-agent`). Docs are renamed; **the code
is not yet.**

---

## 7. Open and owed - check this before starting work

### Decisions awaiting a call

| Item | Where |
|---|---|
| **ADR-59 - opt-in learning data sharing.** The one with the largest commercial consequence: it changes the sentence said to a customer's security team, and ADR-39 must be rewritten in the same act. **Decide deliberately.** | `decisions-58-onward.md` |
| ADR-58, 60, 61, 62 - all **Proposed**, all ready to accept | `decisions-58-onward.md` |
| ADR-54 - the autonomy ladder. Decide **before** any write capability is built | `decisions-41-onward.md` |
| ADR-55 - licence metric is **parked** for commercial review; review before the first contract or before any licence schema is frozen | `decisions-55-onward.md` |
| ADR-51 Decision 4 - who approves a capture in an MSP-managed site | `decisions-41-onward.md` |
| ADR-36, ADR-33 - still Proposed from October | `decisions.md` |
| Re-open **ADR-07** (htmx vs React) before any UI work | `decisions.md` section 1 |

### Work owed

| Item | Where |
|---|---|
| **Retention ladder** - ADR-41 says "rollups 30 days", but ADR-53 requires seasonality, which needs about 13 months of hourly data. Needs an ADR. | - |
| **Baselines must live in `/data`** or every A/B image update wipes months of learning | ADR-62, ADR-58 |
| Rename the code `wd-` to `na-` **before the control channel is built** | ADR-47 |
| `_hash_mac` needs a **per-tenant salt** - an unsalted MAC hash is not anonymisation | ADR-57 D2, ADR-20 |
| Decide: **Zeek in or out** of Phase 1 (image size, resource floor) | `agent-service-architecture.md` section 7 |
| Measure and replace the **70% Tier A estimate** | `agent-deployment-tiers.md` section 10 |
| A/B slot implementation - bootloader scheme, slot sizes, `/data` layout | ADR-62 |
| `ops/dev-workflow.md` and `ops/lab-build-guide.md` are stale - Kali is gone, and lab-build-guide section 6 gives SPAN config without `encapsulation replicate` | ADR-30 Amendment 1 |

---

## 8. Principles this project keeps returning to

Short list, because they settle most arguments faster than re-deriving them:

- **Make the unsafe path impossible, not merely discouraged.**
- **Make the safe path the fast path** - a control that is annoying gets bypassed.
- **Deployment topology and the data model are independent.**
- **Build the seam early, fill it in late** - but only when the seam is nearly free.
- **Explicit absence beats silent loss** - "could not look" and "found nothing"
  are different answers.
- **Measure, do not declare.**
- **Wherever something outside the agent wants it to do work, it asks from a
  fixed menu** - never a command string.
- **A verdict travels with the thing it judges.**
- **Modularity is a property of code; process isolation is a deployment decision.**
- **The controller has no business logic.** Treat any proposal to compute
  something there as a design defect, not a shortcut.
