# Architecture Decision Log — Network Analyser

**Status:** living document · **Last audited:** 5 Sep 2026 against design v0.3, `wd-probe` Phase 1-W and `wd-server` Phase 2 · **Appended:** 10 Oct 2026 (ADR-30, ADR-31) · 13 Oct 2026 (ADR-32, ADR-33; ADR-30 Amendment 1) · 16 Oct 2026 (ADR-34…36; ADR-05 Amendment 1) · 27 Nov 2026 (ADR-37…40; ADR-40 Amendment 1) · 28 Nov 2026 (ADR-41…54 — **continuation file**) · 29 Nov 2026 (ADR-55…57 — **second continuation file**) · 1 Dec 2026 (ADR-58…63 — **third continuation file**)

> **This log now spans four files. ADR-01…40 are below.**
>
> | File | Holds |
> |---|---|
> | **this file** | ADR-01…40 · the §3 rules that govern **every** file |
> | `architecture/decisions-41-onward.md` | ADR-41…54 · its own index |
> | `architecture/decisions-55-onward.md` | ADR-55…57 · its own index |
> | `architecture/decisions-58-onward.md` | ADR-58 onward · its own index |
>
> **`claude/README.md` is the map across all of them** and is the place to start
> in a new chat. Each continuation file carries its own index so that appending a
> new ADR never requires rewriting this one — see the repair note immediately
> below for what happened when it did.

> **Repair note, 28 Nov 2026 — the same rule broken a second time.**
> While appending ADR-41…51, the author rewrote this file and **silently
> shortened roughly twenty existing entries** (ADR-18 onward) to make the whole
> thing fit in one write. `Verified by:` lines, ADR-26's layout note, ADR-32's
> expected-failure table, ADR-33's audit table, ADR-34's upload-depth table and
> ADR-35's tier table were all lost.
>
> That is **precisely** the 13 Oct failure, repeated by the same author, in the
> same file, in the same session as writing ADR-47's teaching note about not
> rewriting history. The full text was restored from the same session's read, as
> it was in October. Nothing is lost.
>
> 🎓 **Two lessons, and the second is the useful one.**
>
> First: knowing a rule and following it under pressure are different things. The
> pressure here was a size limit, and the rule lost.
>
> Second, and this is the actual fix: **the rule was broken because the file had
> become too large to honour it.** When a document can only be appended to by
> rewriting all of it, and rewriting all of it no longer fits, the format itself
> has started generating violations. The answer is not more discipline. It is to
> split the file — which is what §2b now does. *Make the unsafe path impossible
> rather than remembering not to take it*, applied to the log rather than to the
> product.

> **Naming note, 27 Nov 2026.** The product was renamed. "WiFi-Diagnose" named one
> transport out of five; the working name is now **Network Analyser** and the
> command prefix is **`na-`** (`na-agent`, `na-controller`, `na-client`).
> **Entries below are not rewritten.** An ADR that said `wd-probe` in October said
> `wd-probe`; changing it would falsify the record. Read `wd-probe` as `na-agent`
> and `wd-server` as `na-controller` throughout. See ADR-47.

> **Repair note, 13 Oct 2026.** An earlier write on this date shortened ADR-01…31
> to save space and claimed the full text survived "in this file's history" —
> which was never verified. The entries were restored in full from the 10 Oct
> read in the same session. Nothing was lost, but the lesson stands: a summary
> that replaces the thing it summarises is not a summary, it is a deletion. §3
> rule 1 exists exactly to prevent this, and it was broken by the author of §3.

---

## 0. Why this file exists, and the mistake that created it

I put the ADRs inside `design-v0.2.md` §7. Then `design-v0.3.md` was written and
its header says **"Supersedes: v0.2"**.

So as of the pivot, every decision you had recorded lived inside a document
officially marked obsolete — while v0.3 itself contained no ADR section at all
and silently made five more decisions. Then Phase 1-W coding made five more.

**That is precisely the failure ADRs exist to prevent.** The question "what did
we decide, and is it still true?" became unanswerable, which is why you asked.

> 🎓 **The lesson: an ADR log is a log, not a chapter.**
>
> Design documents are *snapshots* — they get versioned, superseded, thrown
> away. Decisions are *events* — they accumulate and they never un-happen. Put
> events inside a snapshot and you lose them on the next revision.
>
> An ADR is **never edited and never deleted.** When a decision changes you
> append a new one and mark the old `Superseded by ADR-nn`. The wrong turns are
> the most valuable part of the record: they stop you relitigating a question
> you already settled, and they stop you repeating a mistake whose reasoning
> you've forgotten.
>
> You already work this way. You don't overwrite a change record when you back
> out a change — you raise a second change that reverses the first, and both
> stay in the log.

### Status values used below

| Status | Meaning |
|--------|---------|
| **Accepted** | In force. Code either matches it or hasn't reached it yet. |
| **Amended** | Still in force, but a detail changed. The amendment is stated inline. |
| **Superseded** | No longer in force. Kept for the record, with a pointer forward. |
| **Deferred** | Agreed in principle, deliberately not started. |
| **Proposed** | Written down, not yet committed to. |

---

## 1. Sync report — the answer to your question

**We were not in sync. Three separate problems:**

| Problem | Count | Detail |
|---------|-------|--------|
| 🔴 Stranded | 13 | ADR-01…13 lived only in a superseded document |
| 🟠 Stale | 4 | ADR-01, 02, 10, 11 no longer describe reality |
| 🟠 Undocumented | 9 | ADR-14…22 — decisions made in v0.3 and in code, never recorded |

*Re-audited 5 Sep after Phase 2: six further decisions recorded as ADR-24…29, and ADR-19 partially superseded by ADR-24.*

*10 Oct: the Phase 2 code recorded below as ✅ had never been pushed and was lost; it was rebuilt from ADR-26…29 and the "Built?" column now means **pushed to GitHub** (ADR-31).*

*16 Oct: ADR-05 amended after reading the code — `wd_server/db.py` uses raw `sqlite3`, not SQLAlchemy, so the Postgres move is a rewrite rather than a config change. Three new decisions recorded (ADR-34…36) covering deployment models, sensor form factor and continuous sessions.*

*27 Nov: the architecture pivoted — the analysis engine moves to the agent and the server becomes a management-plane-only controller. Four decisions that follow from it are recorded as ADR-37…40.*

*28 Nov: the pivot itself is now recorded, as **ADR-41…51 in the continuation file**. They are the parents of ADR-37…40 and were written after their children — the wrong order, noted here so nobody wonders.*

Only **one** was an actual code-versus-decision violation, and on inspection it
wasn't one (ADR-12 — see its entry). The rest is bookkeeping debt, which is the
cheap kind, but it compounds fast.

### Current state at a glance

| ADR | Decision | Status | Built? | Lives in |
|-----|----------|--------|--------|----------|
| 01 | Python + PyInstaller | **Amended** (3.11+; PyInstaller is wd-agent only) | partial | `pyproject.toml` |
| 02 | Per-OS native radio APIs | **Amended** (scope: wd-agent only) | no | — |
| 03 | Network-layer collection libs | Deferred (Phase 7) | no | — |
| 04 | FastAPI + Uvicorn | Accepted | ✅ (10 Oct) | `wd_server/app.py` |
| 05 | Postgres + Timescale, SQLite first | **Amended** 16 Oct — raw `sqlite3`, no SQLAlchemy · **agent side superseded by ADR-63** | partial | `spool.py`, `wd_server/db.py` |
| 06 | SQLite spool on the probe | Accepted | ✅ **yes** | `spool.py` |
| 07 | HTMX + Jinja2 + Alpine | Accepted — 🔵 **re-open**, see ADR-48 / ADR-51 | Jinja2 only | `wd_server/templates/` |
| 08 | HTTPS batch POST, idempotent | **Amended** — and see ADR-42 for the control channel | ✅ | `contracts.py`, `spool.py`, `upload.py` |
| 09 | Enrollment tokens + user sessions | Accepted — **completed by ADR-43** | no | — |
| 10 | Packaging | **Amended** (probe = Docker/deb) · **see ADR-62 — the appliance supersedes this for the agent** | no | — |
| 11 | Monitor mode optional, Phase 6 | 🔴 **Superseded by ADR-14/23** | — | — |
| 12 | Multi-tenancy via Postgres RLS | Accepted — **extended by ADR-51** | no *(by design)* | — |
| 13 | SSE not WebSockets | Accepted — **reaffirmed by ADR-42** | no | — |
| 14 | Two deployables: probe + agent | Accepted 🆕 | ✅ | repo layout |
| 15 | Edge reduction; pcap never leaves site | Accepted 🆕 — **extended by ADR-46**, exception proposed in **ADR-59** | ✅ | `reduce/` |
| 16 | Zeek for wired reduction | Accepted 🆕 | stub | `reduce/zeek.py` |
| 17 | Capture and reduce are separate processes | Accepted 🆕 — **also a security boundary, ADR-43/ADR-60** | ✅ | `capture/`, `reduce/` |
| 18 | tshark, not scapy, for 802.11 | Accepted 🆕 | ✅ | `reduce/wifi_tshark.py` |
| 19 | Hopping guard on rate metrics | 🟠 **Partially superseded by ADR-24** | ✅ | `contracts.py` |
| 20 | MAC hashing on by default | Accepted 🆕 — **per-tenant salt required, ADR-57** | ✅ | `reduce/wifi_tshark.py` |
| 21 | Domain-neutral envelope, dict payload | Accepted 🆕 | ✅ | `contracts.py` |
| 22 | Ubuntu 24.04 LTS for the probe | Accepted — **superseded for the shipped agent by ADR-62** | — | `ops/lab-build-guide.md` |
| 23 | Wireless before wired | Accepted | ✅ | roadmap |
| 24 | Hopping detected from data, not declaration | Accepted 🆕 | ✅ | `reduce/wifi_tshark.py` |
| 25 | Unparseable frames counted explicitly | Accepted 🆕 | ✅ | `contracts.py` |
| 26 | One repo, two deployables | Accepted 🆕 | ✅ (rebuilt 10 Oct) | repo layout |
| 27 | Minimal auth seam in Phase 2 | Accepted 🆕 | ✅ (rebuilt 10 Oct) | `wd_server/auth.py` |
| 28 | Server duplicates Envelope + parity test | Accepted 🆕 | ✅ (rebuilt 10 Oct) | `wd_server/schemas.py` |
| 29 | Verdicts live on the session | Accepted 🆕 | ✅ (rebuilt 10 Oct) | `contracts.py` |
| 30 | One writer: Mac commits, Kali pulls | **Amended** 13 Oct — chat only on the Mac | ✅ | `ops/dev-workflow.md` |
| 31 | Not done until pushed | Accepted 🆕 | ✅ | process |
| 32 | Lab `wd-server` runs in its own VM | Accepted | ✅ **done 19 Oct** | `ops/server-vm-setup.md` |
| 33 | Vendor-controller capture: accommodated, not built | **Proposed** | ⬜ by design | `contracts.py` (future) |
| 34 | One codebase, three deployment models; upload depth is the lever | Accepted 🆕 — **extended by ADR-45** | ⬜ Phase 6 | — |
| 35 | Fixed sensors are the continuous tier; mobile probe stays | Accepted 🆕 | ⬜ control plane unbuilt | — |
| 36 | Continuous sessions: rolling window per capture point | **Proposed** 🆕 | ⬜ needed by Phase 4 | `contracts.py` (future) |
| 37 | Rules are layered data; AI suggests, the customer approves | Accepted 🆕 — detail in **ADR-48** | ⬜ not started | — |
| 38 | Agent security: no listening ports, least privilege, everything signed | Accepted 🆕 — detail in **ADR-42/43/50** | ⬜ not started | — |
| 39 | Privacy is proved by observation, not asserted by certification | Accepted 🆕 | ⬜ not started | — |
| 40 | Licensing: per **onboarded** device, counted locally, softly enforced | 🔴 **Superseded by ADR-55** (licence unit is the agent, not the device) | ⬜ never built | — |
| **41…54** | the pivot and everything that follows from it | see `decisions-41-onward.md` | ⬜ | *continuation file 1* |
| **55…57** | licence metric · observation scope · endpoint privacy | see `decisions-55-onward.md` | ⬜ | *continuation file 2* |
| **58…63** | ML placement · data sharing · modular monolith · acyclic graph · the appliance · the datastore | see `decisions-58-onward.md` | ⬜ | *continuation file 3* |

> **Why this table stops at 40.** Each continuation file carries its own index,
> kept current in the same write that adds an ADR. That is what makes appending a
> new decision a one-file operation and keeps this file — which has been damaged
> twice by whole-file rewrites — out of the routine path. **`claude/README.md`
> holds the map across all four files.**

---

## 2. The decisions — ADR-01…40

### ADR-01 — Probe and agent language: Python
**Status:** Amended · 18 Aug 2026

Python for both deployables. One language across the stack halves the learning
load, and the network-tooling ecosystem is the best available.

**Amendment 1:** target is **Python ≥ 3.11**, not 3.12. Kali and Ubuntu 24.04
both ship 3.11/3.12; requiring 3.12 buys nothing and excludes hosts.

**Amendment 2:** "frozen with PyInstaller" now applies **only to `wd-agent`**.
`wd-probe` shells out to `tshark`, `dumpcap`, `iw` and (later) `zeek`, none of
which PyInstaller can bundle. See ADR-10.

**Rejected — Go:** 5 MB static binary, better cross-compilation. Genuinely the
stronger engineering choice for the agent; rejected because two new languages
while learning architecture is one variable too many. Revisit at Phase 7.

**Implemented in:** `pyproject.toml`

---

### ADR-02 — Radio collection: per-OS native APIs behind one interface
**Status:** Amended (scope narrowed) · 18 Aug 2026

Windows via WlanAPI/`ctypes`, Linux via `iw`/nl80211, macOS via CoreWLAN/PyObjC —
three thin adapters behind one `RadioCollector` Protocol.

**Amendment — this now governs `wd-agent` only.** When v0.3 made `wd-probe`
Linux-only (ADR-14/16), the three-OS matrix stopped applying to it. `wd-probe`
uses `iw` and `ethtool` on Linux and nothing else.

**Not a violation, but worth naming:** `wd-probe`'s `capabilities.py` and
`CaptureEngine` are a *different abstraction* from `RadioCollector`. One probes
and captures raw frames; the other reads your own association and scans. They
were never the same interface. The ADR was simply written before the two
deployables were separated.

> 🎓 An ADR going stale because the *world* changed is normal. This one went
> stale because its **scope** was never stated — it said "radio collection"
> when it meant "radio collection in the connected-diagnostics agent." Scope
> your decisions explicitly; an unscoped decision silently expands to cover
> things you never considered.

**Rejected — `pywifi` and similar:** they target *connecting*, not *measuring*,
and expose neither noise floor nor per-BSSID scan timestamps. A library
covering 60% of the need is worse than none when the missing 40% is what the
customer pays for.

---

### ADR-03 — Network-layer collection: standard libraries + subprocess
**Status:** Deferred to Phase 7 · unchanged

`icmplib` (raw sockets) with `ping` fallback · `dnspython` · `psutil` ·
bundled `iperf3` in JSON mode · system `traceroute`.

Belongs to `wd-agent`. Nothing built.

---

### ADR-04 — Backend: FastAPI + Uvicorn
**Status:** Accepted · built 10 Oct 2026 (`wd_server/app.py`)

Async matters when many probes upload concurrently. Pydantic validation is
built in — for a telemetry ingest endpoint that is the core feature, not a
nicety. Auto-generated OpenAPI gives the probe contract for free.

**Rejected — Django** (too much machinery for a JSON API plus fragment
renderer) and **Flask** (you'd bolt on Pydantic and async and arrive at a worse
FastAPI).

---

### ADR-05 — Database: PostgreSQL + TimescaleDB, SQLite for early phases
**Status:** **Amended** 16 Oct 2026 · originally Accepted · partially built · **agent side superseded by ADR-63**

TimescaleDB is a Postgres *extension*, so ordinary SQL, tooling and backups still
apply while you gain time-partitioning, continuous aggregates and compression.

**Hard constraint:** RLS (ADR-12) is a Postgres feature with no SQLite
equivalent. **The move to Postgres must happen before the first paying
customer**, not after.

**Rejected — InfluxDB/Prometheus:** strong on metrics, weak on the relational
side (tenants, sites, users, findings). You'd end up running two databases.

**Implemented in:** `spool.py` (SQLite, as planned for this phase); `wd_server/db.py`

#### Amendment 1 — the code uses raw `sqlite3`, not SQLAlchemy · 16 Oct 2026

The original entry claimed SQLAlchemy would make the Postgres move "a config
change", and said `wd_server/db.py` was written that way. **It is not.** Reading
the code on 16 Oct:

- `wd-server/pyproject.toml` depends on `fastapi`, `uvicorn`, `jinja2`,
  `pydantic`. **No SQLAlchemy.**
- `wd_server/db.py` imports `sqlite3` directly and writes plain SQL.

**The consequence, stated plainly: the Phase 6 Postgres migration is a rewrite
of `db.py`, not a configuration change.** Anything that planned around "swap the
URL" was planning against a premise that was never true.

**This is not being reversed.** Raw `sqlite3` is the better call as things
stand: one file, plain readable SQL, four dependencies instead of five, and
`tenant_id` is already threaded through all 27 query sites — which is the part
that actually makes the Postgres move tractable. The ADR was wrong, not the
code.

**What changes:** when Phase 6 is planned, budget `db.py` as a rewrite and
estimate it. Do not treat it as free.

> 🎓 **An ADR that describes something the code does not do is worse than no
> ADR**, because every downstream plan inherits the error with full confidence.
> This one was caught by reading `pyproject.toml` while answering an unrelated
> question — not by the audit, which had passed it twice.
>
> The habit that catches these: when an ADR claims the code does something,
> **go and look**. "Implemented in: `db.py`" is a claim, not evidence.

#### Note — superseded for the agent by ADR-63 · 1 Dec 2026

ADR-63 settles the agent's datastore: **PostgreSQL on every agent at every site
size, with Timescale deferred and SQLite not shipped.** This entry's "SQLite for
early phases" remains the true record of the Phase 1–2 choice, and `spool.py`
still uses SQLite today. Read ADR-63 for what happens next.

---

### ADR-06 — Probe local buffer: SQLite spool
**Status:** Accepted · ✅ **built and matches the decision exactly**

In-process, zero-config, ACID, survives `kill -9` and a yanked power cable.
Requirement N1 demands durability; a Python list is not durable.

Outbox pattern: insert on collect, set `sent_at` on server acknowledgement,
prune later. The upload queue is `WHERE sent_at IS NULL` — no second structure
to keep in sync.

**Implemented in:** `spool.py`
**Verified by:** `test_unsent_queue_is_just_a_null_column`, `test_survives_reopen`

---

### ADR-07 — Frontend: HTMX + Jinja2 + Alpine.js + ECharts islands
**Status:** Accepted · Jinja2 pages built (Phase 2); htmx/Alpine/ECharts arrive in Phase 3
*(Changed in v0.2 from React + TypeScript.)*

One language; no duplicated type definitions between Pydantic and TypeScript;
analysis logic cannot leak into the frontend because there is no frontend to
leak into; and the web page and the PDF report are the **same templates**.

**Cost accepted:** genuinely interactive widgets need real JavaScript, written
as islands.

**Escape hatch:** if one screen later needs SPA behaviour, add React for that
page only. Server-rendered apps degrade to islands gracefully; SPAs do not
degrade to server-rendering at all — this is the reversible choice.

---

### ADR-08 — Probe → server transport: HTTPS batch POST, not a persistent socket
**Status:** Amended · 10 Oct 2026 — ✅ **both halves built**

The network is broken — that is the premise. A persistent socket turns the
uploader into a reconnection state machine. Stateless idempotent batch POSTs
with exponential backoff have fewer failure modes.

**Idempotency:** every sample carries a **probe-generated** UUID; the server
upserts, so a retried batch is harmless. Never let the server mint IDs for data
it did not create.

**Amendment (10 Oct) — uploader details:** each batch carries the sessions its
samples belong to; the probe marks only the UUIDs the server *returned*, not
the ones it *sent*; temporary failures (network, 5xx) back off exponentially,
permanent ones (401/403/422) stop immediately; the server rejects samples whose
session it has never seen.

**Implemented in:** `contracts.py` (`Envelope.sample_uuid`), `spool.py`
(`sample_uuid` PRIMARY KEY + `INSERT OR IGNORE`), `upload.py`, `wd_server/app.py`
**Verified by:** `test_insert_is_idempotent`, `test_retried_batch_is_harmless`,
`test_bad_token_is_not_retried_and_nothing_is_marked_sent`,
`test_only_server_acknowledged_samples_are_marked_sent`

---

### ADR-09 — Auth: agent enrollment tokens + separate user sessions
**Status:** Accepted · not started · *completed in detail by ADR-43*

Probes authenticate with a revocable enrollment token exchanged for a long-lived
agent key in the OS keychain. Humans authenticate with email/password → session.

Two principals with different threat models get two schemes. Do not reuse one
for the other.

---

### ADR-10 — Packaging
**Status:** Amended · 18 Aug 2026 · **superseded for the shipped agent by ADR-62**

| Artifact | Mechanism |
|----------|-----------|
| `wd-probe` | **Docker Compose** (`--net=host --cap-add=NET_ADMIN --cap-add=NET_RAW`) or a `.deb`. **Not PyInstaller** — it cannot bundle Zeek, tshark or dumpcap. |
| `wd-agent` | PyInstaller one-file, GitHub Actions OS matrix |
| macOS agent | must be signed + notarised (Apple Developer account, $99/yr) |
| Server | Docker Compose: web + postgres + caddy |
| PDF | WeasyPrint |

**Amendment:** the original ADR assumed one deployable. ADR-14 split it in two,
and the two package completely differently.

**Note, 1 Dec 2026:** ADR-62 replaces this for the production agent — a signed
**OVA/qcow2 appliance** with systemd service isolation and A/B image updates, no
Docker in the shipped product. This entry remains the true record of the Phase 1–2
packaging plan, and the `wd-agent` and PDF rows are untouched by ADR-62.

---

### ADR-11 — Monitor mode is an optional Tier 2/3 capability, deferred to Phase 6
**Status:** 🔴 **Superseded by ADR-14 and ADR-23** · 18 Aug 2026

Kept verbatim for the record, because the reasoning that produced it is still
correct and still load-bearing.

**What survives:** the capability tier model (Tier 0 Observer → Tier 3 Full
Spectrum), and the five blockers that prove monitor mode cannot be a *baseline
requirement* — it disassociates the radio, Windows built-in NICs can't do it,
one channel at a time, needs root, and WPA3's PMF encrypts deauth frames.

**What is dead:** "optional" and "Phase 6". Once the goal became pcap-based
analysis (v0.3) and the only working hardware was a monitor-mode dongle, frame
capture became the **first thing built**, in Phase 1.

> 🎓 **Read the two halves of this entry carefully — this is the most
> instructive record in the log.**
>
> The *reasoning* was right and is still in force. The *conclusion* was wrong
> within a week, because the goal moved underneath it.
>
> That is not a failure of analysis. It is what happens when a decision is
> correct given the requirements at the time, and the requirements change. Had
> I deleted this ADR you would have lost the five blockers — which are still
> the reason monitor mode is a *tier* and not a *requirement* — along with the
> obsolete conclusion. **Supersede, never delete.**

---

### ADR-12 — Multi-tenancy: shared schema + Postgres Row-Level Security
**Status:** Accepted · not started — **and the spool deliberately does not implement it** · **extended by ADR-51**

`tenant_id` on every server-side table, isolation enforced by RLS:

```sql
CREATE POLICY tenant_isolation ON capture_session
  USING (tenant_id = current_setting('app.tenant_id')::uuid);
```

**Audit note — the probe spool has no `tenant_id`, and that is correct, not an
omission.** A probe is physically installed at one customer, so its spool is
single-tenant by construction. Tenancy is bound at *ingest*, where the server
resolves `agent_key → agent → tenant` and pins the session. Adding `tenant_id`
to the probe would mean trusting a field the probe controls — the opposite of
the guarantee RLS provides.

> 🎓 Recording *why something is absent* is as valuable as recording why
> something is present. Without this paragraph, the first person to notice the
> missing column "fixes" it and quietly turns a server-enforced invariant into
> a client-asserted claim.

**Rejected:** database-per-tenant and schema-per-tenant — both multiply
migrations by N and become unmanageable around 50 customers.

*See ADR-34 for how this survives on-prem deployment, where there is only one
tenant per instance, and ADR-51 for the move from a flat tenant to a tenant tree.*

---

### ADR-13 — Live updates: SSE, not WebSockets
**Status:** Accepted · not started · **reaffirmed and extended by ADR-42**

Live mode is one-way. WebSockets are bidirectional and cost a connection state
machine, heartbeats and reconnect logic. SSE is plain HTTP, auto-reconnects in
the browser, traverses every proxy, and htmx has a first-class extension.

Use the least capable protocol that does the job.

---

### ADR-14 — Two deployables: `wd-probe` (Linux) and `wd-agent` (cross-platform) 🆕
**Status:** Accepted · 18 Aug 2026 · *backfilled from design v0.3 §4.1*

| | `wd-probe` | `wd-agent` |
|---|---|---|
| Job | capture + reduce pcap | connected client diagnostics |
| OS | **Linux only** | Windows / macOS / Linux |
| Forced by | Zeek does not run on Windows (official support: Linux, macOS, FreeBSD) | must run on any customer laptop |
| Phase | 1–6 | 7 |

They share the server, data model, tenancy, findings engine and UI. **Two
collectors, one product** — not two products.

**Supersedes the single-agent assumption in ADR-01, 02, 10 and 11.**

---

### ADR-15 — Reduce at the edge; raw pcap never leaves the customer site 🆕
**Status:** Accepted · 18 Aug 2026 · *backfilled from design v0.3 N1* · **extended by ADR-46** · *exception proposed in ADR-59*

1 Gbps sustained is ~450 GB/hour. Uploading that is not merely expensive, it is
impossible. The probe runs the reducers locally and uploads structured logs plus
engineer-approved evidence slices — roughly **1000:1**.

> 🎓 **The constraint turned out to be the better design.** Being unable to
> upload forced edge analysis, and edge analysis is exactly what a
> security-conscious enterprise demands. "Your packet data never leaves your
> network" is a sales asset, not a compromise.
>
> When a hard constraint forces your hand, check whether the forced answer is
> also the better answer before you treat it as a loss.

**Note this partially reverses "thin agent, fat server" (v0.2 §6.3).** Findings
still live server-side; *reduction* moved to the edge. *(ADR-41 later moved the
findings to the edge as well.)* A principle you cannot state the exceptions to is
a slogan, not a design.

**Implemented in:** `reduce/` runs on the probe

**Scope clarification (16 Oct, see ADR-34):** "never leaves the site" governs
**raw pcap**. Reduced logs were always designed to leave. The genuinely
sensitive upload is not the 802.11 rollups but the Zeek `dns.log` and `ssl.log`
from wired capture, which reveal every domain and TLS SNI the business touches.

---

### ADR-16 — Zeek is the wired reducer; do not write a packet analyser 🆕
**Status:** Accepted · 18 Aug 2026 · *backfilled from design v0.3 §2.2* · stub in place

Zeek emits `conn`, `dns`, `http`, `ssl`, `dhcp`, `smb`, `weird`, `notice` logs.
Twenty years of protocol dissection, free.

> 🎓 **This is the deliberate mirror image of ADR-02.** There I said *don't* use
> the off-the-shelf WiFi library; here I say *do* use Zeek. Same rule, opposite
> answer: **buy the commodity, build the differentiator.** Protocol dissection
> is a solved commodity. Cross-domain correlation for WiFi consultants is not.
>
> The skill being exercised is telling which is which — and it is the single
> most consequential judgement an architect makes repeatedly.

**Consequence:** Zeek is Linux/macOS/FreeBSD only → forced ADR-14.

**Implemented in:** `reduce/zeek.py` (stub that raises, deliberately — it
verifies the Reducer seam is real, since a Protocol with one implementation is
a guess rather than an abstraction)

---

### ADR-17 — Capture and reduce are separate processes with a durable buffer between 🆕
**Status:** Accepted · 18 Aug 2026 · ✅ built · **also a security boundary, see ADR-43 and ADR-60**

`dumpcap` writes packets and does nothing else. Reducers run afterwards over
closed ring files.

**Why this is load-bearing:** dissecting during capture turns a CPU spike into
dropped packets, and dropped packets are silent corruption rather than a slow
dashboard. With the split, a CPU shortage produces *analysis lag* instead —
recoverable. This is the entire reason a 4-core box is viable at 1 GbE.

> 🎓 Producer/consumer with a durable buffer, converting a **correctness**
> failure into a **latency** failure. You already know it: it's why a router has
> an interface queue.

**Implemented in:** `capture/base.py` (stage 1), `reduce/base.py` (stage 2)

---

### ADR-18 — tshark, not scapy, for 802.11 reduction 🆕
**Status:** Accepted · 18 Aug 2026 · ✅ built

`tshark -T fields` with ten explicitly named fields, tab-separated, streamed.

**Rejected — scapy for reduction:** a Python loop per packet. Fine for crafting
a hundred test frames, hopeless as a reducer at scale. *(scapy is still used —
but only in `tests/fixtures/make_fixture.py`, which is the right job for it.)*

**Rejected — `tshark -T json`:** enormous and slow to parse for a million frames.

**Implemented in:** `reduce/wifi_tshark.py`

---

### ADR-19 — Rate metrics are suppressed on hopping captures 🆕
**Status:** Accepted · 18 Aug 2026 · ✅ built

A hopping radio sees roughly `dwell_ms / cycle_ms` of any channel — often ~3%.
Retry percentage computed from that has a random denominator.

`CapturePoint.rate_metrics_valid` is `False` for hopping captures; `retry_pct`
and `airtime_busy_pct` return `None` rather than a number. **Raw counts are
still recorded — the ratio is suppressed, not the evidence.**

**The flag travels inside every payload row**, not just on the parent record, so
the caveat cannot be lost when a row is read in isolation.

> 🎓 Encoding a caveat in the *data* rather than the documentation is the only
> version that survives contact with a future reader.

**Implemented in:** `contracts.py`, `reduce/wifi_tshark.py`
**Verified by:** `test_hopping_capture_suppresses_rate_metrics`

---

### ADR-20 — Station MAC addresses are hashed by default 🆕
**Status:** Accepted · 18 Aug 2026 · ✅ built · **per-tenant salt required by ADR-57**

`sha256(salt + mac)[:16]`. Monitor mode captures third parties' devices;
hashing preserves every correlation needed (same device across time and capture
points) while removing the identifier.

Default-on, opt-out. A privacy default that requires the operator to remember
something is not a default.

**Implemented in:** `reduce/wifi_tshark.py`
**Verified by:** `test_raw_macs_never_appear_in_any_payload` — asserted at the
boundary rather than trusted to code review

**Note, 1 Dec 2026 (ADR-57 Decision 2):** the salt must be **per tenant and held
at the edge**. A single global salt, or none, leaves the hash brute-forcible —
the MAC space is 48 bits and the OUI narrows it to 24 unknown bits, which falls
in seconds. The BSSID hashing path added 21 Oct needs the same change.

---

### ADR-21 — One domain-neutral `Envelope` with a dict payload 🆕
**Status:** Accepted · 18 Aug 2026 · ✅ built · **the most important code decision so far**

Every reducer, wireless or wired, emits the same `Envelope`:
`sample_uuid · session_id · capture_point_id · sample_type · ts · payload`.

- **Envelope is frozen infrastructure; payload shapes churn.** Freezing the
  envelope and leaving payload a dict lets the Zeek sample types land later
  without touching the spool, the uploader or the API.
- **`ts` must be timezone-aware.** Cross-domain correlation is timestamp
  matching; one naive datetime silently corrupts it, so the model raises.

**Implemented in:** `contracts.py`
**Verified by:** `test_both_reducers_satisfy_the_same_protocol`,
`test_envelope_rejects_naive_timestamps`

---

### ADR-22 — Probe OS: Ubuntu Server 24.04 LTS 🆕
**Status:** Accepted · 18 Aug 2026 · *backfilled from `ops/lab-build-guide.md`* · **superseded for the shipped agent by ADR-62**

Zeek ships prebuilt packages for it; out-of-tree Realtek DKMS drivers are tested
primarily against Ubuntu LTS kernels; the kernel can be pinned; tutorial
coverage matches while learning.

**Rejected:** Ubuntu 26.04 (four months old — where DKMS breakage lives),
Kali (rolling, bleeding kernel — good field laptop, bad capture box), RHEL family
(no prebuilt Zeek), FreeBSD (steep detour), **Security Onion** (would deliver
results in an afternoon but hands you a finished monolith instead of teaching
you to build one — install it on a spare VM as a reference implementation).

**Open:** the lab server won't install 24.04 — suspected old RAID controller
dropped from modern kernels. Debian 12 is the fallback.

**Note, 1 Dec 2026:** ADR-62 chooses **minimal Debian stable, shipped as an
appliance**, for the production agent. The reasoning above still governs the
*lab* build. Interesting footnote: the "Debian 12 fallback" guessed at here for a
hardware reason became the deliberate choice fifteen months later for entirely
different reasons.

---

### ADR-23 — Build wireless before wired 🆕
**Status:** Accepted · 18 Aug 2026 · ✅ Phase 1-W complete

**Forced by circumstance:** the monitor-mode dongle works; the server for
1 GbE SPAN does not yet exist. Momentum on working hardware beats waiting.

**The condition that makes it safe:** build *a pipeline with a wireless
collector*, not *a wireless pipeline*. Enforced by ADR-21 and by
`test_both_reducers_satisfy_the_same_protocol`.

**The falsification test, stated in advance:** if implementing `ZeekReducer`
later requires edits to `contracts.py`, `spool.py` or `cli.py`, this decision
was wrong and the seam was drawn in the wrong place.

> 🎓 Writing down *what would prove this decision wrong*, before you find out,
> is the difference between a decision and an opinion. Most ADRs skip it. Don't.

**Supersedes:** the Phase 1 = wired sequencing in design v0.3 §8.

---

### ADR-24 — Hopping is detected from the data, not from the declaration 🆕
**Status:** Accepted · 5 Sep 2026 · ✅ built · **partially supersedes ADR-19**

ADR-19 suppressed rate metrics on hopping captures. It fired only when a human
remembered to pass `--hopping`.

The first real capture arrived declared LOCKED and had visited **29
frequencies across two bands** — NetworkManager was still scanning in the
background and dragging the radio. The reducer trusted the declaration and
published a retry percentage computed over a random sample of time.

**Decision:** the reducer counts distinct radiotap frequencies and overrides
the declaration when it exceeds `MAX_FREQS_FOR_LOCKED` (2). It also stops
reporting a channel, because the modal frequency of a bucket during hopping is
an artefact of the hop schedule.

> 🎓 **A guard that depends on a human correctly declaring the condition is not
> a guard — it is a comment.** The evidence was in every radiotap header all
> along. Whenever you find yourself trusting an operator's assertion about
> something the data already contains, measure it instead.

**Implemented in:** `reduce/wifi_tshark.py`
**Verified by:** `test_hopping_is_detected_from_data_despite_a_locked_declaration`
and its complement `test_genuinely_locked_capture_is_not_suppressed` — because
over-suppression is also a bug.

---

### ADR-25 — Unparseable frames are counted, never silently dropped 🆕
**Status:** Accepted · 5 Sep 2026 · ✅ built

Two frames in the second real capture had radiotap headers tshark could not
dissect. They counted in `frames_total` but landed in no type bucket, so
`mgmt + ctrl + data` came to 4625 against a total of 4627.

**Decision:** an explicit `frames_unparseable` counter, making the invariant
`mgmt + ctrl + data + unparseable == frames_total` hold. A rising share is
itself a signal — bad RF, or a driver mangling headers.

Same family as `rule_skip` (§8.1) and suppressed rate metrics: **explicit
absence beats silent loss.**

**Implemented in:** `contracts.py`, `reduce/wifi_tshark.py`

---

### ADR-26 — One repository, two deployables 🆕
**Status:** Accepted · 5 Sep 2026 · rebuilt and pushed 10 Oct 2026 (see ADR-31)

`wd-probe/` and `wd-server/` live in the same git repository as separate
installable packages.

They are one product with two collectors (ADR-14), they change together, and a
solo maintainer synchronising two repos and their release cycles is pure
overhead. The seam that matters is the *wire contract*, and that is enforced by
a test (ADR-28), not by repository boundaries.

**Revisit if** either component gains an independent release cadence or a
separate team.

*Layout note (16 Oct):* as built, the probe sits at the repository **root**
(`src/wd_probe`, root `pyproject.toml`) with `wd-server/` nested inside, rather
than two sibling folders. Asymmetric but working — CI installs and tests both.
Not worth restructuring; repo churn is what caused the ADR-30 incident.

---

### ADR-27 — A minimal auth seam in Phase 2, not Phase 6 🆕
**Status:** Accepted · 5 Sep 2026 · ✅ built · rebuilt 10 Oct 2026

The roadmap puts auth and tenancy in Phase 6. Phase 2 nevertheless ships a
bearer token checked against `WD_PROBE_TOKENS`, resolved into a
`ProbeIdentity` that **already carries `tenant_id`** — always `"default"`
today.

**Why not defer it entirely:** a no-auth Phase 2 means every call site, every
table and every template gets written with no notion of *who* is calling.
Retrofitting identity into code that never had it means revisiting every query
and hoping you found them all.

The server also **fails closed**: with no tokens configured it returns 503 with
the fix in the message, rather than accepting anything. An open ingest endpoint
is a nuisance in a lab and an incident in production.

> 🎓 **Build the seam early, fill it in late.** The seam costs a few lines now;
> its absence costs a refactor across the whole codebase.
> *(See ADR-33 for the counterweight — when NOT to build a seam early.)*

**Implemented in:** `wd_server/auth.py`, `wd_server/config.py`
**Verified by:** `test_no_tokens_configured_means_ingest_is_closed`,
`test_tenant_comes_from_the_token_not_the_payload`

---

### ADR-28 — The server duplicates the Envelope schema, guarded by a parity test 🆕
**Status:** Accepted · 5 Sep 2026 · ✅ built · rebuilt 10 Oct 2026

Three options existed for sharing the wire contract:

| Option | Verdict |
|--------|---------|
| Server imports `wd_probe` | ❌ Wrong dependency direction — the trusted side must not depend on the untrusted one, nor fail to build without it |
| Extract a `wd-common` package | ⏳ Correct eventually, premature now: a third package and release cycle to share six fields |
| **Duplicate, and test for drift** | ✅ Chosen |

This is only safe because ADR-21 froze the envelope and pushed all churn into
`payload`, which is an untyped dict on both sides. **Duplicating something
stable is cheap; duplicating something that changes weekly is a bug factory** —
and duplication without a parity test is just drift with extra steps.

**Verified by:** `test_probe_and_server_envelopes_have_not_drifted`,
`test_every_probe_sample_type_is_ingestable`
**Revisit when** the parity test starts failing for legitimate reasons — that
is the signal to extract the shared package.

---

### ADR-29 — A verdict lives on the thing it judges 🆕
**Status:** Accepted · 5 Sep 2026 · ✅ built · rebuilt 10 Oct 2026

The reducer originally recorded its hopping verdict only inside the
session-quality *sample payload*. The session row still said "locked, metrics
valid", so the web page displayed a 29-frequency capture as trustworthy.

**All 76 unit tests passed.** Each layer was correct in isolation. Only an
end-to-end smoke test — real capture, real spool, real upload, real HTML —
revealed that the conclusion never reached the object that gets persisted and
uploaded.

**Decision:** capture-level conclusions (`hopping_detected`,
`effective_rate_metrics_valid`, `suppression_reason`, `distinct_freqs`,
`frames_unparseable`) are fields on `CaptureQuality`, carried by the session.

> 🎓 **Two lessons, and the second is the bigger one.**
>
> A verdict has to travel with the thing it judges, or it does not exist as far
> as the rest of the system is concerned.
>
> And: **a green unit suite is not evidence that the system works.** Unit tests
> check that each box behaves; only an end-to-end run checks that the boxes are
> wired together. Build the smoke test early and run it on every phase — it
> finds a different species of bug, and they are the ones that reach users.

**Implemented in:** `contracts.py` (`CaptureQuality`), `reduce/wifi_tshark.py`,
`wd_server/db.py` (a never-reduced session shows "not reduced", never "trustworthy")
**Verified by:** `test_verdict_reaches_the_session_not_only_the_sample`,
`test_hopping_capture_declared_locked_is_shown_as_untrustworthy` (end-to-end)

---

### ADR-30 — One writer: the MacBook commits, Kali only pulls 🆕
**Status:** **Amended** 13 Oct 2026 · originally Accepted 10 Oct 2026 · **amends `ops/dev-workflow.md` §1**

```
MacBook (write + commit + push) ──► GitHub ──► Kali (git pull + run + test)
```

**What happened:** both machines committed independently. GitHub and Kali
ended up with two histories that shared no common ancestor — same code, different
commit IDs — and Kali sat mid-rebase for ten days with nothing pushed. Fixed on
10 Oct with `git reset --hard origin/main` on Kali (the only real difference was
four lines of leftover merge-conflict markers in `README.md`).

**Decision:** exactly one machine writes to the repository. Kali never commits;
if a fix is found while testing on Kali, it is redone on the Mac and pushed.
If Kali ever reports "diverged", the rule was broken — stop and investigate
before running anything.

**Supersedes** the 1 Sep layout in `dev-workflow.md`, which made Kali the writer
and the Mac read-only. Reason for the change: Claude writes the code into the
Mac working copy (`~/Documents/Claude/Projects/Network-analyser-`) directly, so
the Mac is where code originates.

> 🎓 Two writers with no agreed rule is two STP root bridges: each believes it
> is authoritative and the network spends its time negotiating. One writer means
> there is never anything to negotiate.

#### Amendment 1 — the root cause, and the rule that removes it · 13 Oct 2026

ADR-30 as written treated the symptom. The **cause** was that the conversation
with Claude ran from *both* the MacBook and Kali. Whichever machine the session
was linked to is where Claude wrote code — so code genuinely originated in two
places, and one of them was never pushed. That is how Phase 2 was lost (ADR-31).

**The rule, from 13 Oct 2026:**

| Step | Where |
|------|-------|
| 1. Chat with Claude, and Claude writes code | **MacBook only.** Never Kali, never the VM. |
| 2. Review, then `git add` / `commit` / `push` | MacBook |
| 3. Pull **probe / agent** code and run it | Kali (dongle, capture, `pytest`) |
| 4. Pull **server** code and run it | Server VM (ADR-32) |

Kali and the VM are **pull-only, forever**. Neither ever commits. A fix found
while testing is reported back, redone on the Mac, and pushed.

> 🎓 **This is stronger than the original ADR, and the difference is the point.**
>
> ADR-30 asked you to *remember* not to commit from two machines — a discipline,
> and disciplines fail under pressure. Amendment 1 removes the possibility:
> if Claude is only ever linked to the Mac, code **cannot** be written anywhere
> else. There is nothing left to remember.
>
> This project keeps arriving at the same principle from different directions:
> RLS instead of a `WHERE` clause you must not forget (ADR-12); measuring the
> radio instead of trusting a declaration (ADR-24); failing closed when no token
> is configured (ADR-27). **Make the unsafe path impossible rather than
> remembering not to take it.**

---

### ADR-31 — Code is not "done" until it is pushed 🆕
**Status:** Accepted · 10 Oct 2026

**What happened:** Phase 2 (`wd-server`, ADR-26…29) was built, tested and
recorded here as ✅ — but was delivered as a download and never committed. On
10 Oct it existed on no machine and not on GitHub. It was rebuilt the same day
from ADR-26…29; the decisions survived because they lived in this log, outside
the code.

**Decision:** a phase is "done" only when its code is on GitHub `main` and CI is
green. The `Built?` column in §1 means *pushed*, not *written*.

> 🎓 "Built" and "safe" are different states — running-config versus
> startup-config. And the reason a rebuild took one session instead of a
> redesign is that the *decisions* were saved somewhere the code was not.

**Also recorded:** the rebuild added the `wd-probe upload` command and pinned
ruff's lint rules in both `pyproject.toml` files — ruff 0.17 enabled many new
rules by default, which would have failed CI on untouched code. A build whose
verdict changes without any code changing is not a build you can trust.

**Closed 13 Oct:** `d258b47` is pushed and CI is green (runs #2–#5). Phase 2 is
the first work in this project to meet this ADR's definition of done.

---

### ADR-32 — The lab `wd-server` runs in its own VM, not on the capture laptop 🆕
**Status:** Accepted · 13 Oct 2026 · ✅ **completed 19 Oct 2026**

```
LAB                                   PRODUCTION
┌──────────┐   LAN    ┌───────────┐   ┌──────────┐  internet ┌──────────┐
│ Kali     │ ───────▶ │ VM        │   │ probe @  │ ────────▶ │ cloud    │
│ wd-probe │  HTTPS   │ wd-server │   │ site     │   HTTPS   │wd-server │
└──────────┘          └───────────┘   └──────────┘           └──────────┘
```

Phase 2 ran both halves on one laptop. That was correct for bringing the pipe up
— `ops/dev-workflow.md` kept them as separate processes talking HTTP precisely
so this move would cost nothing — but co-location **hides a whole class of
defect**.

**Decision:** the lab server moves to its own VM (separate infrastructure, not
on the MacBook). The probe reaches it by **hostname over the LAN**, never by IP
— hardcoding an IP is a slower version of hardcoding `localhost`.

**What this is expected to break, and that is the point:**

| Expected failure | Why it matters |
|---|---|
| Plain HTTP over the LAN | The bearer token crosses the network in clear. ADR-10 specifies Caddy for TLS; unbuilt. |
| No hostname for the VM | Forces DNS or `/etc/hosts` — a real deployment concern localhost never raises |
| Clock drift between the two boxes | Phase 5 correlation needs sub-10 ms agreement (design v0.3 N4). Two machines makes chrony load-bearing. |
| Slow or hanging connections | `localhost` fails instantly; a real network fails slowly. The uploader's backoff has never met a real timeout. |

> 🎓 **"It works on one box" is a claim; "it works across a network" is a fact.**
> The probe/server split is currently backed by code review — no shared imports,
> no shared files, the address in a single flag. One LAN deployment converts
> that from an argument into evidence, and every failure it produces is a defect
> you would otherwise have met at a customer site.
>
> You already apply this: a design review is not a maintenance window.

**Not doing yet:** hosting in the cloud. No customers, no need, and it slows
iteration. Trigger to move: first paying customer, or Phase 6, whichever first.

**Runbook:** `ops/server-vm-setup.md`.

#### Completion note — 19 Oct 2026

Built as `wd-server-lab`, Ubuntu 24.04 on Proxmox/KVM, `192.168.40.102:8088`.
Kali reduced `real_wifi_locked_ch6.pcap` and uploaded across the LAN; the Mac
read the result from the web page.

**Eight defects surfaced that `localhost` had hidden**, every one of them the
kind that would otherwise have been met at a customer site:

| Found | Lesson |
|---|---|
| Installing `chrony` **removed** `systemd-timesyncd` before failing to download, leaving the VM with no time sync at all | A package manager's REMOVE line matters more than its error lines. The dangerous failure was the silent one. |
| Switching apt mirror hostnames discarded every cached index | A mirror rename is not free; on a sick link it turns a download problem into "no installation candidate". |
| Ubuntu mirrors unusable (9 B/s) while GitHub and PyPI ran at 5 MB/s | Test the path you actually need, not the one that happens to be failing. |
| `kvm-clock` means no NTP daemon is needed on this guest | Frequency accuracy ≠ phase accuracy. `kvm-clock` gives the first, not the second. |
| Port 8000 was taken; a `curl` to it answered `{"detail":"Not Found"}` from **another application** | **A response is not proof that your service answered it.** Check `ss -ltnp`. |
| The probe test suite failed 24 ways on the server — all one missing `tshark`, which §3.1 of the runbook *forbids* installing there | Count causes, not symptoms. And know which machine runs which test suite. |
| The foreground server died with its terminal | A service that is not a service is a demo. |
| Three upload failures in a row: no token, connection refused, zsh-vs-bash | Each error message named its own stage. Read it before changing anything. |

**Also recorded:** the default port 8000 is the FastAPI default and collided on
the first machine it ever met. It will collide at customer sites too. A
distinctive default port needs its own decision.

---

### ADR-33 — Vendor-controller capture is accommodated by the design, deliberately not built 🆕
**Status:** **Proposed** (design-only) · 13 Oct 2026

A third capture modality was raised: instead of carrying a probe, use the
customer's **existing APs** — one radio placed in monitor mode — and pull the
telemetry through the **vendor's controller API** (Mist, Meraki, Aruba Central,
Catalyst Center and others). Requirement stated as *"not now, but the design
must support it."*

#### The audit — what actually holds

| Layer | Verdict |
|---|---|
| `Envelope` | ✅ **Unchanged.** Six fields, `payload` a dict. A vendor sample fits as-is — ADR-21 earning its keep. |
| `Spool`, ingest API, server storage, web | ✅ **Unchanged.** None of them knows what a pcap is. |
| `CaptureKind` | ✅ Additive — add `VENDOR_API`. |
| `CapturePoint` | ✅ Additive — already `wireless \| None` + `wired \| None`; a third optional `vendor` block is the pattern working as intended. |
| `SampleType` | ✅ Additive. |
| `CaptureQuality` | ⚠️ Partial — `drops_kernel`/`drops_interface` are local-capture concepts. The *question* ("did I see everything?") still applies; the mechanism becomes poll gaps and API errors. |
| **`Reducer.reduce(pcap: Path, …)`** | ❌ **Breaks.** The signature hardcodes "the input is a file on disk". A controller client is not a file. |
| **`CaptureEngine.capture(out_dir, duration)`** | ❌ **Breaks.** Assumes writing pcap ring files to a directory. |

So the **wire contract and storage hold completely**; the **collection protocols
are over-specified**. That is a real seam defect, found before it cost anything
— which is what ADR-23's falsification test was for.

#### Three concepts that do not exist yet

1. **Provenance — measured vs asserted.** This design rests on *we measure, and
   we can detect our own miscalibration* (ADR-19, 24, 25, 29). Vendor telemetry
   is **asserted**: you cannot check their retry-rate denominator, cannot tell
   whether their radio hopped, cannot verify anything. A vendor's "40% retries"
   and a figure derived from your own radiotap headers must never render
   identically. *Good news:* derivable from `CaptureKind`, so the frozen
   `Envelope` survives. It must still reach the UI and the rules.

2. **Continuous sessions.** A probe session is bounded — start, 60 s, stop. A
   controller connector runs forever. There is no natural session boundary, so
   windowing becomes a modelling decision. *(Promoted to ADR-36 on 16 Oct —
   sensors need it sooner than vendor APIs do.)*

3. **Clock skew — the serious one.** Phase 5 correlation is timestamp matching
   to under 10 ms. Controllers stamp with their own clocks, often only to the
   nearest second, with unknown offset and no way to measure it. **This may make
   vendor data unusable for correlation**, which is the product's core value.
   Establish it experimentally before promising correlation on vendor data.

#### Decision

**Accommodate, do not build.** Specifically: do **not** generalise `Reducer`
now. Fix its signature when `ZeekReducer` is written — the next task anyway.

> 🎓 **This is the deliberate counterweight to ADR-27 ("build the seam early"),
> and the distinction is the lesson.**
>
> The test is: **does the absence of this abstraction leak into code that is not
> about it?**
>
> *Auth identity* (ADR-27) leaks everywhere — without it, every query, table and
> template gets written with no notion of a caller, and retrofitting means
> revisiting all of them. Build that seam early.
>
> *Reducer shape* does not leak. Adding a third source later touches the new
> source and one protocol file. Nothing else is written differently because the
> abstraction is absent. Generalising now would be guessing at an interface from
> a single example.
>
> **Two implementations teach you the abstraction; one implementation and a
> hypothesis teach you nothing.** Write `ZeekReducer`, then generalise from two
> real cases.

#### Positioning, when it is built

Vendor API and probe are **different fidelity tiers**, not the same measurement
by another route:

| | Probe | Vendor controller |
|---|---|---|
| Sensor owner | You | The customer |
| Coverage | One point, one channel | Every AP, whole site |
| Fidelity | Raw frames, verifiable | Whatever the vendor exposes, unverifiable |
| Duration | An engineer's visit | **Permanent** |
| Independence | Yours | The vendor's view of the vendor's own kit |

The last row matters commercially: if the AP is the fault, the AP's own
telemetry is the least likely place to show it. The combination is the strong
play — **continuous vendor telemetry flags an anomaly; a probe is dispatched for
ground truth** — turning one-off engagements into recurring revenue.

**Open, to settle before building:** which vendor first; whether the connector
runs on-site or in the cloud (cloud means *you* hold customer infrastructure
credentials, which contradicts ADR-15's "your data never leaves your network"
and is a common procurement blocker); and the clock-skew question above.

**Priority note (16 Oct):** ADR-35 makes this *less* urgent. Your own sensor
gives continuous monitoring without surrendering verifiability, which is the
one thing the vendor API can never offer.

---

### ADR-34 — One codebase, three deployment models; upload depth is the real lever 🆕
**Status:** Accepted · 16 Oct 2026 · Phase 6 · **extended by ADR-45**

**The question:** if some customers will never allow their data in a shared
cloud, and therefore need an on-prem server, does multi-tenancy (ADR-12) stop
being useful?

**No — and the reasoning matters more than the answer.**

#### Decision: one codebase, three deployment models

| Model | Who | Tenants in that database |
|-------|-----|--------------------------|
| **SaaS**, you host | most consulting clients | many |
| **Dedicated instance**, you host | needs data residency, not on-prem | one |
| **On-prem appliance**, customer hosts | regulated, government, defence | one |

The code is identical in all three. `tenant_id` is simply always `1` in the
latter two. That costs nothing — it is one value in a column that already
exists. **Removing it would be work; keeping it is free optionality.**

#### Why "on-prem ⇒ drop multi-tenancy" is wrong

Two reasons, and the second is decisive:

1. **Deployment topology and data model are independent choices.** This is the
   third time this conflation has appeared: *"why is the server on a laptop if
   we designed multi-tenancy"* (ADR-32), *"why pull server code to a VM"*, and
   now this. Each time the answer is the same — where software runs says nothing
   about how it models its data.

2. **Put a server in your own office and survey twenty clients from it.** That
   instance is on-prem **and** multi-tenant, and the isolation matters *more*
   than in SaaS, because one mistake exposes twenty of your clients to each
   other. "On-prem" does not imply "one customer's data".

Also practical: on-prem **per site** is operationally brutal for one person — N
deployments means N upgrade paths, N backup regimes, N support contexts, N
credential sets. That is exactly why ADR-12 rejected database-per-tenant; doing
it per site is strictly worse.

#### The real lever: per-tenant upload depth

The thing customers actually object to is not *where the server is* — it is
*what leaves their network*. Make that a setting, not an architecture:

| Level | What leaves the site | For |
|-------|---------------------|-----|
| 1 | Findings only — *"high retry rate, 14:02–14:09"* | the paranoid customer |
| 2 | + aggregate metrics, hashed MACs | **default** |
| 3 | + full Zeek logs (`conn`, `dns`, `ssl`) | customers who don't mind |
| 4 | + evidence pcap slices, engineer-approved | deep troubleshooting |

**And know which data is actually sensitive.** Hashed 802.11 rollups — retry %,
airtime, channel — are close to inert. The exposure is Zeek's `dns.log` and
`ssl.log` from **wired** capture: every domain the business resolves and every
TLS SNI, which reveals who they bank with, which vendors they use, what software
they run. That arrives in Phase 1-wired, the next thing being built.

With upload depth as a setting, the paranoid customer gets level 1 **in your
SaaS** and never needs an on-prem quote. On-prem remains available for those who
genuinely require it — but it becomes a *sales option*, not an architectural
necessity.

> 🎓 **Turn a deployment demand into a configuration setting wherever you can.**
> Every deployment model you support is a permanent operational tax. Every
> setting is a row in a table. When a customer objection can be met by either,
> the setting wins — and usually it meets the objection better, because what
> they actually wanted was control over the data, not custody of the server.

**Not legal advice.** Passive capture of third-party traffic has
jurisdiction-specific implications; design v0.3 §9 still lists legal review as
an open item, and it must happen before any customer site.

---

### ADR-35 — Fixed sensors are the continuous tier; the mobile probe is retained 🆕
**Status:** Accepted · 16 Oct 2026 · *answers design v0.3 §9 open decision #1 (probe form factor)*

**The plan:** deploy small permanent sensors in the customer network for
continuous monitoring, instead of carrying a laptop to every engagement.

#### Architecturally this costs nothing

**A sensor *is* `wd-probe`**, running on a permanent box instead of a carried
laptop. Same code, same envelope, same spool, same upload. Not one line changes.
ADR-15 (reduce at the edge) becomes *more* important, not less.

#### What it actually costs: a control plane that does not exist

One laptop you configure by hand. Fifty sensors you do not.

| Required | Status |
|----------|--------|
| Remote config — channel, capture plan, schedule | ❌ `GET /api/v1/agent/config` designed in v0.3 §9, never built |
| Heartbeat — alive? capturing? disk full? | ❌ nothing |
| Remote upgrade | ❌ ADR-10 packaging becomes load-bearing |
| Enrollment at scale | ❌ ADR-09, Phase 6 |
| Per-site retention policy | ❌ design v0.3 §9 #5, open |

**That is the real work in "sensors"** — not the capture, which already works.

#### Why the mobile probe is kept, not replaced

**RF is intensely local.** Three metres and a human body can be 15 dB. A
ceiling-mounted sensor characterises the ceiling; the complaint is at the desk.

So the sensor does not replace the mobile probe — it changes its job. **The
sensor notices; the engineer verifies at the point of pain.** Same structure as
ADR-33's vendor-API argument, which means there are now three tiers:

| | Mobile probe | **Your sensor** | Vendor API |
|---|---|---|---|
| Fidelity | full, verifiable | **full, verifiable** | asserted, unverifiable |
| Coverage | where you stand | where you mounted it | every AP |
| Duration | one visit | **permanent** | permanent |
| Runs your code | ✅ | ✅ | ❌ |
| Cost | amortised | **capital per site** | none |

The sensor beats the vendor API on everything except coverage and cost — and it
keeps verifiability, which is the property the entire design rests on.

#### One tension to resolve before choosing hardware

A permanent wireless sensor must pick: **lock one channel** (real retry rates,
blind elsewhere) or **hop** (broad discovery, but ADR-24 suppresses every rate
metric, so no retry rate at all). Neither is sufficient alone.

That is the strongest argument for a **multi-radio sensor** — one radio locked
per band, optionally one hopping. Price a 2–3 radio mini-PC before committing to
a form factor.

#### Commercial consequence

This converts one-off engagements into **recurring monitoring revenue**, which
is a different business model from consulting hours. It also means capital cost
per site rather than a laptop amortised across all customers.

> 🎓 **The form factor changed; the architecture did not.** That is the walking
> skeleton and the domain-neutral envelope (ADR-21) paying a dividend you did
> not plan for: a product decision this large landing as *zero* code change is
> the return on having drawn the boundaries carefully in August.

---

### ADR-36 — Continuous sessions: a rolling window per capture point 🆕
**Status:** **Proposed** (design-only) · 16 Oct 2026 · *promoted from ADR-33's open concepts; needed by Phase 4*

#### The problem

A session today is a **probe visit**: start, capture 60 s, stop. That assumption
is baked into `CaptureSession` and into `CaptureQuality`, which hangs off it.

A permanent sensor (ADR-35) runs forever. There is no natural boundary, and a
vendor connector (ADR-33) has the same problem. Sensors arrive first.

#### What actually determines the answer

Not storage, not convenience — **`CaptureQuality`**.

Quality counters (`drops_kernel`, `loss_pct`, `hopping_detected`,
`frames_unparseable`) are *per session*. If a session runs forever, those become
lifetime cumulative totals, and you can never say *"between 14:00 and 15:00 this
sensor lost 30% of frames, so distrust that hour."* The whole ADR-29 discipline
— a verdict travels with the thing it judges — collapses, because the thing it
judges has become unbounded.

> **The session is the unit over which "did I see everything?" is answered.**
> That question has to have a bounded answer, so the session has to be bounded.

#### Proposed decision

**A rolling session per capture point per fixed wall-clock window, default one
hour**, aligned to the hour in UTC.

- Each window gets its own `CaptureSession` and its own `CaptureQuality`.
- The sensor opens the next session automatically at the boundary; no operator
  action, no gap.
- `capture_point_id` is what ties a sensor's hours together into a continuous
  record — that relationship already exists in the model.

**Why one hour:** long enough that session rows stay cheap (24/day/sensor), short
enough that a quality verdict is actionable and a bad hour can be quarantined
without discarding a day.

#### Rejected alternatives

| Option | Why not |
|--------|---------|
| One eternal session per capture point | Quality counters become meaningless lifetime totals; no hour can ever be individually distrusted |
| One session per `dumpcap` ring file | Couples the data model to a capture-tool implementation detail; file size varies with traffic, so sessions would have random durations |
| Session per detected "event" | Requires analysis to define the boundary — but analysis runs *after* the session exists. Circular. |

#### Consequences to handle when built

- **Findings may span a boundary.** A retry storm from 13:58 to 14:03 lands in
  two sessions. Findings must therefore be able to reference a *time range
  across sessions at one capture point*, not a single session id.
- **The UI changes shape.** "A list of sessions" works for visits; a sensor
  needs a timeline with sessions as a substrate, not the primary object.
- **Retention operates on sessions**, which makes a per-site policy natural.

**Not building now.** Recorded so that Phase 3's findings model is designed with
"a finding may span sessions" in mind rather than assuming one session per
finding — the cheap moment to get that right is before the findings engine
exists, which is now.

---

### ADR-37 — Rules are layered data; AI suggests, the customer approves 🆕
**Status:** Accepted · 27 Nov 2026 · *follows from the move of the analysis engine to the agent* · **detail in ADR-48**

#### The requirement

Three sources of rules, stated together:

1. **Common rules** shipped by us, available to every agent
2. **Operator rules** written by an engineer for one site's particular needs
3. **AI-suggested rules**, which must be **approved by the customer** before they
   become active

#### Decision 1 — a rule is data, not code

A rule is a declarative document in a fixed vocabulary, validated against a
schema. It names the inputs it needs, a condition, a severity and a message. It
cannot contain an expression that executes arbitrary code, shells out, or reads
a file.

```yaml
id: beacon_overhead
needs: [airtime_us_beacon, airtime_us]
when:  beacon_airtime_pct > threshold
for:   5m
threshold: 60
severity: warn
```

**This is load-bearing for three separate reasons, and any one of them alone
would justify it:**

| Reason | Consequence if rules were code |
|---|---|
| Two update channels | Every threshold change becomes a firmware upgrade. Customers refuse upgrades, the fleet fragments. |
| Customers author rules | A customer-authored rule becomes customer-authored code running with the agent's privileges on their own network. |
| AI suggests rules | A model-generated rule becomes model-generated code executing at a customer site. Unacceptable at any level of model quality. |

**Rejected — Python plugin rules.** Expressive, familiar, and it collapses all
three reasons above at once. The expressiveness is not needed: every finding
designed so far is a threshold over an aggregate across a window.

**Rejected — a general expression language (Lua, CEL, Starlark).** Tempting
middle ground. Rejected for now because "general" is exactly the property that
makes the security argument hard. Revisit only when a real finding cannot be
expressed in the schema — and then extend the schema first.

#### Decision 2 — rules layer, and the layers are ordered

```
  built-in        shipped by us, versioned        ← baseline
    └ tenant      customer-wide overrides
        └ site    this location's particulars
            └ agent   rare, for one box
```

A lower layer may override a threshold or disable a rule. It may **not** weaken
the agent's refusal floor (ADR-38) — those are not rules and are not in the
rule file.

Precedence is explicit and the merged result is visible: the UI must be able to
show, for any active rule, which layer set each value. A merged config nobody
can explain is a config nobody can debug.

#### Decision 3 — every finding carries its rule's provenance

A finding records the rule id, the rule *version*, which layer it came from, who
authored or approved it, and when. Plus the data provenance already required by
ADR-33 — measured or asserted.

Without this, "why did this fire?" is unanswerable, and that question gets asked
every single time a customer disagrees with a finding.

#### Decision 4 — AI-suggested rules are backtested, then approved by a named human

A suggested rule is **never** active on arrival. Its lifecycle:

```
  draft  →  backtested  →  proposed  →  approved  →  active  →  deprecated
            │                           │
            │                           └─ by a named user, recorded with a timestamp
            └─ replayed against the last 30 days of stored data at that site
```

**Backtesting is the part that matters most, and it is not optional.** Before
anyone is asked to approve a rule, the agent replays it over data it already
holds and reports what it *would have* fired on: 3 times, or 3,000.

> 🎓 **A rule you cannot test before enabling is a rule you will disable in
> anger.** Every monitoring product in history has been ruined by alert floods,
> and every alert flood started with a reasonable-looking threshold that nobody
> replayed against real data first. You are uniquely well placed to avoid this:
> the agent *already holds* the history, locally, at the exact site the rule
> would run on. Backtesting costs you a replay loop and buys you the single
> biggest cause of monitoring products being switched off.

And the suggestion must arrive with its evidence — *"this pattern occurred 14
times across 3 sites; here is the proposed rule and what it would have matched"*
— not as a bare assertion.

#### Decision 5 — validated at the controller, canaried before the fleet

A rule set is schema-validated and statically checked at the controller, pushed
to **one** agent, confirmed healthy, then rolled out. A malformed rule set that
reaches fifty agents is a fleet outage, and the control channel is the thing
that would deliver it.

#### Intent versus rule

"Intent" is the user-facing way of saying it — *"this VLAN should never exceed
70% utilisation"* — and it compiles down to one or more rules. Treat intent as a
**front end to the same rule documents**, not a second engine. One evaluator, or
the two will disagree and nobody will know which is right.

#### Consequences

- The rule schema is now a **wire contract** between controller and agent, with
  the same drift risk as the Envelope. It needs a version number and a parity
  test, exactly as ADR-28 did for the Envelope.
- `rule_schema` becomes part of the agent's capability report: the controller
  must not send a rule set an older agent cannot parse.
- The findings model must already support a finding spanning sessions (ADR-36).

**Note on ADR-07 (frontend).** Rule authoring, backtest review, merged-layer
inspection and an approval workflow are a far heavier UI than the session pages
ADR-07 was chosen for. That decision should be re-opened before UI work starts;
it is marked 🔵 in §1.

---

### ADR-38 — Agent security: no listening ports, least privilege, everything signed 🆕
**Status:** Accepted · 27 Nov 2026 · *channel detail in ADR-42/43, support access in ADR-50*

#### Why this is the most security-sensitive component in the product

The agent sits inside the customer's network, sees their traffic, and — the part
that is easy to miss — **holds their device credentials.** To poll SNMP and gNMI
it must store community strings, usernames and client certificates for every
device it monitors.

That makes the agent one of the highest-value targets on the customer's network.
Compromise it and you have read access to every device it watches, plus a
foothold inside the perimeter.

Any security conversation that starts at "we use TLS" has not understood what is
actually at stake.

#### Threat model

| # | Threat | Primary control |
|---|---|---|
| T1 | Attacker on the customer LAN attacks the agent | **No listening ports.** Nothing to attack. |
| T2 | Compromised controller sends malicious instructions | Refusal floor enforced locally; fixed instruction vocabulary; separately signed payloads |
| T3 | Attacker impersonates the controller | mutual TLS + signed instructions (see ADR-39 on pinning) |
| T4 | Agent hardware or disk is stolen | Credentials in an OS keystore or TPM; data encrypted at rest; short retention |
| T5 | Tampered firmware bundle | Signed bundles; the agent verifies the signature itself |
| T6 | Insider at our company abuses the controller | Audit log, customer-visible; approval required for capture |
| T7 | Agent used as a pivot into the customer network | Least privilege, no inbound, egress restricted to the controller only |

#### Decision 1 — the agent never listens

No HTTP admin interface. No SSH daemon of ours. No debug port. No local web UI,
not even on `127.0.0.1` "just for support". The admin CLI is a local process,
not a service.

> 🎓 **The cheapest security control available to you is the feature you do not
> build.** An agent with no listening sockets has almost no remote attack
> surface: there is no parser to fuzz, no authentication to bypass, no TLS stack
> exposed to the LAN. Every competitor with an admin web UI on their collector
> is shipping an attack surface you simply do not have.
>
> This is also the one rule most likely to be relaxed "just once" during a
> painful support call. Write it down now, while it costs nothing to keep.

#### Decision 2 — privilege separation, copying the dumpcap model

```
  na-capture-helper   tiny · privileged · CAP_NET_RAW + CAP_NET_ADMIN only
       │              writes packets, does nothing else, parses nothing
       ▼  files
  na-agent            large · UNPRIVILEGED · parses, analyses, uploads
```

The large, complex, attacker-facing code — parsers, the rule evaluator, the
uploader — runs with no special privileges. The privileged component is small
enough to audit by reading it and never parses untrusted input.

This is exactly why Wireshark ships `dumpcap` as a separate binary, and the
reasoning is identical: **the thing that touches hostile bytes must not be the
thing that holds the capability.**

Full root is rejected. Linux capabilities give precisely what capture needs.
ADR-17 already separated capture from reduction as *processes* for a performance
reason; this makes the same split a security boundary too.

#### Decision 3 — sign the payload, not just the channel

Every instruction, rule set, licence and firmware bundle is signed independently
of the transport that carried it. TLS protects the conversation; the signature
protects the content.

**This is what makes ADR-39 possible.** A customer who wants to inspect the
agent's traffic can terminate TLS with their own CA, and still cannot forge an
instruction — because the instruction's signature does not depend on the TLS
session. Transport security and content integrity are separate problems and
solving them separately buys the ability to let the customer watch.

*(Developed in full in ADR-43.)*

#### Decision 4 — the rest of the hardening list

| Control | Note |
|---|---|
| Egress to the controller FQDN only | Documented so the **customer** can enforce it in their own firewall — see ADR-39 |
| Read-only root filesystem; systemd hardening | `ProtectSystem=strict`, `NoNewPrivileges`, `PrivateTmp`, explicit `ReadWritePaths` |
| Device credentials in an OS keystore, never a config file | TPM-sealed where the hardware offers it |
| Spooled data and stored raw encrypted at rest | Short retention limits the blast radius more than any cipher does |
| Local audit log, also shipped | Survives the agent being isolated |
| Fail closed before registration | A fresh agent runs no collectors and captures nothing (ADR-27's principle, applied to the agent) |

#### What this does not cover

Physical security of the box, and the customer's own network segmentation. Both
belong in the deployment guide as customer responsibilities, stated plainly
rather than left implied.

---

### ADR-39 — Privacy is proved by observation, not asserted by certification 🆕
**Status:** Accepted · 27 Nov 2026

#### The question

*"How can a customer trust that the agent does not send their data to the
controller? Do we need certifications?"*

#### The answer, stated first

**Certification proves that we have controls. The customer's own firewall proves
what we actually send.** Build for the second, and treat the first as commercial
paperwork that opens procurement doors.

A SOC 2 report says an auditor checked our processes last year. It does not tell
a network engineer what left their building this morning. They can find that out
themselves in ten minutes, and the design should make that easy rather than
merely permitted.

#### Decision 1 — four layers of proof, strongest last

| Layer | What it is | Strength |
|---|---|---|
| **Contractual** | The sentence below, in writing | Necessary, not proof |
| **Observable** | One TLS connection to one FQDN, with a published egress profile | Strong — they measure it |
| **Inspectable** | The customer MITMs our traffic with their own CA and reads it | **Strongest** — they see it |
| **Audited** | Third-party pen test; SOC 2 / ISO 27001; CERT-In empanelled audit | Opens doors, proves process |

#### Decision 2 — publish an egress profile the customer can alarm on

We state, in the deployment guide, what the agent sends: one outbound TLS
connection, to one hostname, averaging *X* KB per minute, never exceeding *Y* MB
per hour under normal operation.

The customer's own monitoring then enforces it. If our agent ever exceeded that,
their NMS would alarm before we noticed.

> 🎓 **The strongest privacy guarantee is one the customer can verify without
> asking you.** Anything that depends on them believing a document is a
> relationship; anything they can measure themselves is a fact. You are selling
> to network engineers — people who own the firewall, read the flow records and
> trust `tcpdump` over any brochure. Hand them a number they can check instead
> of a promise they have to accept.

#### Decision 3 — support customer-controlled TLS inspection

Many enterprises already intercept outbound TLS. The agent must support the
customer installing **their own CA** so they can read everything it sends.

Certificate pinning against our CA alone would block this, and would therefore
block the single most convincing demonstration available: *"inspect our traffic
yourself."*

This is safe only because of **ADR-38 Decision 3** — instructions, rules,
licences and firmware are signed independently of the transport. An inspected
channel cannot be used to inject a forged instruction. Pinning is offered as an
option for customers who want it, not as the only mode.

**Rejected — pinning-only.** More secure against one threat, far weaker against
the thing we are actually trying to prove.

#### Decision 4 — publish the schema and the egress path

The set of fields that can ever leave a site is published, and the uploader and
schema are candidates for open-sourcing, while the analysis engine stays closed.
An auditor can then read exactly what is capable of being transmitted, rather
than taking our word for the field list.

#### On certifications — what they are for, and what to verify

These open procurement doors; they do not answer the question above. Treat them
as sales infrastructure with a cost and a timeline, and **verify current
requirements with a compliance advisor** — this list is a starting point, not
advice.

| Credential | Typically asked for by |
|---|---|
| **Penetration test report** from a reputable firm | Almost everyone, earliest, and by far the cheapest first step |
| **SOC 2 Type II** | Global and US enterprise buyers |
| **ISO/IEC 27001** (with 27017/27018 for cloud and PII) | European and Indian enterprise procurement |
| **CERT-In empanelled auditor** | Indian government, BFSI, and regulated sectors |
| **STQC / Common Criteria** | Indian government and defence; slow and expensive |
| **DPDP Act 2023 compliance** | Indian market generally — a legal obligation, not a certificate |

**Do the pen test first.** It is the cheapest, fastest and most persuasive
artefact available early, and the findings improve the product rather than only
documenting it.

#### The sentence this protects

> **"No packet capture, flow record, or raw counter is ever transmitted from
> your premises. Only aggregated metrics and diagnostic conclusions leave, and
> only to the tenant you control."**

Precise enough to survive a customer packet-capturing our own agent. The shorter
"no data ever leaves" is **untrue** under this design, and the day someone
disproves it, nothing else we say is believed.

**Make it a review question for every feature:** *does this keep the sentence
true?* That is a sharper test than "is this a privacy risk?", because it has a
yes-or-no answer.

**Not legal advice.** ADR-34's note still stands: legal review before any
customer site.

> **Note, 1 Dec 2026 — ADR-59 would change this sentence.** The proposed opt-in
> learning-data exception means the wording becomes *"nothing raw leaves unless
> you choose, and personal data never leaves at all."* Still stronger than any
> competitor's, but longer. **If ADR-59 is accepted, this sentence must be
> rewritten here in the same act**, or the product will be making two
> incompatible promises.

---

### ADR-40 — Licensing: per monitored device, counted locally, softly enforced 🆕
**Status:** 🔴 **Superseded by ADR-55** (1 Dec 2026) · previously **Amended** 27 Nov 2026 (Amendment 1 — onboarded, not observed) · originally Accepted 27 Nov 2026

> **Superseded by ADR-55 — the licence unit is the agent, not the device.**
> Kept in full, because the reasoning below is still load-bearing in three places:
> soft enforcement survives unchanged, *meter an act not a behaviour* survives as
> a principle, and the 🔵 gap flagged at the end of Amendment 1 is **exactly what
> ADR-55 resolved** — the value turned out not to sit in the device count. Read
> this entry for the reasoning and ADR-55 for the decision in force.

#### Decision

**One licence unit per monitored device, regardless of device type.** A switch,
an access point, a router and a firewall each count as one. Not per agent, not
per site, not per Gbps.

#### What "monitored" means — the definition that stops this going wrong

**A device is monitored when the agent actively collects from it** — polls it,
receives its telemetry, or ingests its flow export.

A device merely *appearing in* collected data is **not** monitored. An sFlow
exporter can describe traffic involving ten thousand endpoints; counting those
would produce a licence bill unrelated to any value delivered, and the customer
would be right to be furious.

This definition has to be written into the product and the price list in the
same words, because it is the single thing that will be argued about.

*→ Sharpened by Amendment 1 below. Read them together.*

#### Device identity must be stable

A device is counted once. That requires a key that survives a reboot and a DHCP
lease change, in order of preference:

1. Serial number or chassis ID where the device reports one
2. MAC address of the management interface
3. Hostname plus management IP, as a last resort — and flagged as weak

A stack counts as one device. A virtual context or VDOM counts as one. Both need
stating explicitly before the first invoice, not after.

#### Issued centrally, enforced locally, with a grace period

Follows the same shape as ADR-38's signed artefacts:

- The controller **issues** a signed, time-limited licence
- The agent **enforces** it locally, so an offline or air-gapped site keeps working
- Expiry is checked against the agent's own clock, with a grace period
- Renewal is a new signed file — which is also how air-gapped licensing works,
  so there is one mechanism, not two

#### Soft enforcement — the agent never stops monitoring to make a billing point

If the device count exceeds the licence, the agent **reports the overage and
keeps working.** It does not stop collecting, does not stop analysing, and does
not stop alerting.

> 🎓 **A licence check that stops monitoring during an outage converts a billing
> problem into an outage you caused.** Picture it: the customer's network is
> down, their engineer opens your console to find out why, and your product says
> *"device limit exceeded."* You will not get a second chance, and no amount of
> being contractually in the right will help.
>
> Overage is a conversation for your sales team, reported honestly and promptly.
> It is never an event the product resolves by withholding its function.

#### Rejected alternatives

| Unit | Why not |
|---|---|
| Per agent | A site with one agent watching 200 devices pays the same as one watching 3. Punishes the customer for consolidating, which is what you want them to do. |
| Per site | Same problem at a different scale; "site" is also harder to define than "device". |
| Per Gbps or per flow | Truest to our cost, impossible for a customer to predict at purchase time. Unpredictable pricing loses deals. |
| Hard enforcement at the limit | See the teaching note above. |

> **Note, 1 Dec 2026:** ADR-55 **reverses the "per agent" rejection above**, and
> the reason is worth understanding rather than glossing. The objection here was
> that per-agent pricing lets a site watching 200 devices pay the same as one
> watching 3. That is true — and it turned out to be the *point*, not the flaw.
> A model that charges more for wider coverage discourages coverage, and coverage
> is what makes the baselines, the predictions and the whole product work. The
> fairness objection was real; it was simply outweighed. **Site-size bands recover
> most of the fairness without reintroducing the disincentive.**

#### Consequences

- The agent needs an accurate, de-duplicated device inventory — which is useful
  on its own and should be surfaced as a product feature, not only as a meter.
- Device count becomes part of the agent's regular health report (ADR-38's audit
  path), so the controller can show current and licensed counts side by side.
- Discovery that adds devices automatically must make the licence impact visible
  **before** it is applied. A product that silently increases the bill is a
  product that gets uninstalled.

#### Amendment 1 — the unit is **onboarded** devices, not observed ones · 27 Nov 2026

The original entry said a device counts when the agent "actively collects from
it". That is close, but it is **inferential** — it depends on what the software
observed itself doing. Inference is a poor basis for an invoice.

**Sharpened: a device counts when it has been explicitly onboarded** —
registered into the system by a deliberate administrative act, with a record of
who did it and when. Visibility never counts. Discovery never counts. Receiving
a device's flow export never counts, by itself.

| | Observed (original) | **Onboarded (this amendment)** |
|---|---|---|
| What triggers the count | software behaviour | **a human action, logged** |
| Who controls the bill | ambiguous | **the customer** |
| Auditable | by reconstructing what the agent did | **by reading the registration record** |
| Disputable at renewal | yes, and painfully | **no — there is a list with timestamps** |

**Why this is better, and it is not a small difference:**

1. **Discovery becomes a feature instead of a liability.** The agent can find 500
   devices and display them — *"47 discovered, 20 onboarded, 27 available to
   add"* — without charging for a single one. Under the original wording,
   discovery was something to be careful with. Now it is something to advertise.

2. **The customer controls their own bill.** They decide what to onboard. Nothing
   ever surprises them. That is the same property that made per-Gbps pricing
   unacceptable, applied consistently.

3. **The count becomes a query, not an inference.** `SELECT count(*) FROM device
   WHERE onboarded_at IS NOT NULL`. Reproducible, explainable in a meeting, and
   identical whether you ask the agent, the controller or the invoice.

> 🎓 **Meter an act, not a behaviour.** An act has a timestamp, an actor and a
> record; a behaviour has to be reconstructed from logs by someone who was not
> there. Every billing dispute you will ever have is really an argument about
> which of those two the number came from.

**Consequences:**

- **Onboarding is an explicit flow**, and it must show the licence impact
  *before* it commits: *"this will take you from 20 to 21 of 25."* Bulk onboard
  from discovery names the count and asks once.
- **An onboarded but unreachable device still counts** — the customer asked for
  it to be monitored. But the UI must show it as unreachable and make removal
  easy, or you will be billing for decommissioned kit at renewal time, which is
  how good relationships end.
- **De-onboarding must be as easy as onboarding.** A unit you cannot give back
  is a trap, and customers notice.

🔵 **A gap this opens, named deliberately rather than discovered at renewal:**
a customer could onboard zero devices, still receive sFlow and still run SPAN
capture through the agent, and pay nothing. Whether that is a loophole or a
deliberate free tier depends on where the product's value actually sits. If
packet capture and flow analysis turn out to carry the value, per-onboarded-
device alone will not meter it, and a second unit — per agent, or per capture
point — will be needed alongside. **Settle this before the first price list,
not after.**

> **Closed 1 Dec 2026 by ADR-55.** The gap was real and it was settled the way
> the second sentence anticipated: **per agent.** Worth noting that this 🔵 flag,
> written on 27 Nov, predicted both the problem and the answer four days before
> the problem was raised independently from the onboarding-friction direction.
> Flagging a gap you cannot yet resolve is not an admission of incompleteness —
> it is the cheapest form of design work available.

---

## 2b. ADR-41 onward — the continuation files

**This is one log in four files**, not four logs. Numbering continues without a
reset, and the rules in §3 apply to every file.

| File | Holds | Index |
|---|---|---|
| `architecture/decisions-41-onward.md` | ADR-41…54 — the pivot, the control channel, keys, update channels, the empty quadrant, the rename, rule format, offline behaviour, support access, tenancy, remote-first operations, recommendations, the autonomy ladder | in that file |
| `architecture/decisions-55-onward.md` | ADR-55…57 — the licence metric, observation scope, endpoint privacy · plus Amendment 1 to ADR-49 | in that file |
| `architecture/decisions-58-onward.md` | ADR-58 onward — ML placement, opt-in data sharing, modular monolith, acyclic module graph, the appliance, the datastore | in that file |

**Each continuation file carries its own index**, updated in the same write that
adds an ADR. That is deliberate: it means adding a decision touches exactly one
file, and this one — which has been damaged twice by whole-file rewrites — stays
out of the routine path.

**`claude/README.md` is the map across all four**, and the right place to start a
new chat.

---

## 3. What to do with this file

1. **Never edit an existing entry** except to change `Status` or append an
   `Amendment`. New decision → new number. *(Broken twice — 13 Oct and 28 Nov
   2026, both times by shortening entries to make a write fit. See the repair
   notes at the top. Summarising an entry in place is editing it.)*
2. **Add an ADR when you make a choice that is expensive to reverse** — a
   framework, a protocol, a schema shape, a boundary. Not for "which variable
   name". The test: *would a competent person six months from now wonder why?*
3. **Re-audit at the end of every phase.** Walk the table in §1 and ask of each
   row: still true? built as described? The audit is twenty minutes and it is
   the only thing that keeps this file honest.
4. **When a design doc is superseded, ADRs stay here.** That is the whole point.
5. **When an entry says "Implemented in: X", open X.** ADR-05 claimed SQLAlchemy
   for two months and two audits; the code never used it. *"Implemented in"* is
   a claim, not evidence.
6. **A rename does not rewrite history.** Old entries keep the names that were
   true when they were written; a note at the top maps old names to new.
   *(Added 27 Nov 2026 with the `wd-` → `na-` rename; see ADR-47.)*
7. **Split the file before it forces you to break rule 1.** *(Added 28 Nov 2026.)*
   When appending means rewriting everything, and everything no longer fits in
   one safe write, the format has begun generating violations. Start a
   continuation file and **give it its own index**, so appending never reaches
   back into an earlier file. **Make the unsafe path impossible rather than
   remembering not to take it** — the same principle this project keeps arriving
   at, applied to the log itself.
8. **Write the parent before the children where you can.** ADR-41…47 were written
   after ADR-37…40, which depend on them. It worked, but only because the gap was
   one day. *(Added 28 Nov 2026.)*
9. **A decision drafted inside a requirements document is not in the log.**
   *(Added 1 Dec 2026.)* Working out detail in a requirements document is correct;
   leaving the decision there is not. ADR-58…62 sat in `ml-engine-requirements.md`
   and `agent-service-architecture.md` before being brought across. Move it to the
   log and leave the detail behind, linked.

Next audit due: **end of Phase 3** (wired findings + UI).
