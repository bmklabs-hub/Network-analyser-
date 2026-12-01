# Architecture Decision Log — Network Analyser — ADR-58 onward

**Fourth file in one log.** `architecture/decisions.md` holds ADR-01…40, the
master index and the §3 rules that govern every file.
`decisions-41-onward.md` holds ADR-41…54. `decisions-55-onward.md` holds
ADR-55…57. This file holds ADR-58 onward.

**Why a fourth file, 1 Dec 2026:** six decisions arrived at once (ADR-58…63).
Appending them to the previous file would have meant rewriting it whole — the
shape of the 13 Oct and 28 Nov violations. §3 rule 7 says split **before** the
append gets uncomfortable, so it was split.

**ADR-58 to ADR-62 were drafted inside requirements documents.** That is the right
place to work out detail, but a decision that lives only in a requirements
document is not in the log. These entries are the decisions; the requirements
documents keep the detail and are linked from each one.

> **Naming:** `na-agent` (was `wd-probe`), `na-controller` (was `wd-server`),
> `na-client` (was the old `wd-agent`). See ADR-47.

## Index — ADR-58 onward

| ADR | Decision | Status | Built? |
|-----|----------|--------|--------|
| 58 | ML inference runs in the agent; ML produces evidence, rules decide | **Proposed** | ⬜ |
| 59 | Opt-in learning data sharing — **would amend ADR-46** | **Proposed** | ⬜ |
| 60 | A modular monolith, not microservices; collectors versus consumers | **Proposed** | ⬜ |
| 61 | The module graph is acyclic, and CI enforces it | **Proposed** | ⬜ |
| 62 | The appliance: minimal Debian, systemd isolation, OS-as-firmware | **Proposed** | ⬜ |
| 63 | **PostgreSQL is the agent's datastore** — one backend, Timescale deferred | Accepted 🆕 | ⬜ |

---

### ADR-58 — ML inference runs in the agent; ML produces evidence, rules decide
**Status:** Proposed · 30 Nov 2026 · detail in `architecture/ml-engine-requirements.md` §2, §3, §11

1. ML **inference** always runs in `na-agent`, so the agent keeps working offline
   (ADR-41).
2. Site baselines are trained in the agent. Tenant and fleet models may be trained
   in a separate **learning service**, never inside the controller's management
   code (ADR-59).
3. **ML produces evidence only** — expected value, anomaly score, ranked causes.
   The rules engine makes every decision (ADR-48, ADR-53).
4. **Statistics first.** A model is adopted only when it beats the statistics on
   the same validation data.
5. A baseline still learning reports **`unavailable`**, never `clear` (ADR-48).
6. Every model reaching an agent is **signed config** (ADR-43, ADR-44).
7. Neither the LLM nor the ML module can change a model, baseline or rule without
   the approval workflow (ADR-37, ADR-54).

Supporting evidence: a 2026 benchmark found general LLMs flagged almost everything
as an anomaly on observability data (recall ≈ 1.0, precision ≈ 0.2), while
purpose-built time-series models did far better. **The LLM explains; it does not
detect.**

---

### ADR-59 — Opt-in learning data sharing
**Status:** Proposed · 30 Nov 2026 · **would amend ADR-46** · detail in `ml-engine-requirements.md` §12

With contractual opt-in, **counters and derived learning data may leave a site.**
The default stays "nothing raw leaves."

| Class | Examples | Default | With opt-in |
|---|---|---|---|
| 1 Infrastructure telemetry | interface counters, errors, CPU, sFlow aggregates **without endpoint identifiers** | stays | ✅ may share |
| 2 Derived learning data | baselines, model parameters, anomaly scores, outcomes, feedback labels | stays | ✅ may share |
| 3 Endpoint data | MAC, hostname, per-endpoint traffic, OS guess | stays | ❌ **never** (ADR-57) |
| 4 Raw capture | pcap, payload | stays | ❌ **never** |

Opt-in is explicit, per tenant, per class and per destination; set only by a tenant
Owner (ADR-51); shown to the customer as a list of exactly what is sent (ADR-39);
revocable, with shared data deleted on request; and **enforced by the agent**, so a
controller mistake cannot widen it.

**This is the decision with the largest commercial consequence in the log.** The
sales sentence changes from *"data never leaves"* to *"data never leaves unless you
choose, and personal data never leaves at all."* The second is still stronger than
any competitor's, but it is longer — and a longer promise is weaker in a
procurement meeting. **Decide it deliberately, and keep the wording exact.** Legal
review required before the first opted-in customer.

---

### ADR-60 — A modular monolith, not microservices
**Status:** Proposed · 1 Dec 2026 · detail in `architecture/agent-service-architecture.md` §2

The agent is **one modular Python application**, plus a small number of separate
processes each justified by privilege or lifecycle — never by decomposition for
its own sake.

> 🎓 **Modularity is a property of code. Process isolation is a deployment
> decision.** Interfaces and module boundaries give modularity; containers do not.

Microservices let separate teams deploy separately and let pieces scale across
many machines. **The agent is one VM at one site.** None of those benefits apply.
The costs do: function calls become network calls; twelve Python processes with
numpy loaded is 2–3 GB at idle; twelve log streams make ADR-50's "fix it without
logging in" unreachable; and **version skew between services at a customer site is
a fault that cannot be diagnosed remotely**, which breaks ADR-44's rollback.

**Separate processes, with the reason for each:**

| Process | Reason | Privileges |
|---|---|---|
| `na-capture` | the only thing needing `CAP_NET_RAW`; keeping it tiny means the big codebase never has it — **mandatory** | NET_RAW, NET_ADMIN |
| `na-engine` | everything else; one release, one rollback | **none, no network** |
| `na-store` | different lifecycle; data survives upgrades | none |
| `na-channel` | the only process with egress | one FQDN |

**Rejected — one service per capability** (Discovery, Monitoring, Topology, Rules,
Diagnostics). Discovery needs ARP, LLDP and MAC tables, which come from SNMP,
which Monitoring also needs. Two services means two pollers on the same switch
with the same credentials: double device load, two credential stores, races on the
same MIB walk.

**The right boundary is collectors versus consumers.** Collectors own the
conversation with the device, one per transport, and write Envelopes to the store.
Discovery, topology, monitoring, rules, ML and diagnostics are **views over that
stored data** and never touch a device. One SNMP walk feeds all of them.

---

### ADR-61 — The module graph is acyclic, and CI enforces it
**Status:** Proposed · 1 Dec 2026 · detail in `architecture/agent-service-architecture.md` §3

```
  L5  io              channel · uploader · admin CLI   → may import L0–L4
  L4  orchestration   task manager · scheduler         → may import L0–L3
  L3  analysis        discovery · topology · rules
                      · ml · diagnostics               → may import L0–L1 ONLY
  L2  collectors      snmp · gnmi · sflow · syslog
                      · capture · wifi                 → may import L0–L1 ONLY
  L1  store           normalised data                  → may import L0
  L0  contracts       Envelope, types                  → imports NOTHING
```

**L2 and L3 cannot see each other.** Collectors know nothing about analysis;
analysis knows nothing about collectors.

**Anything gated is a request, never a call.** A rule that wants a capture writes a
`CaptureRequest` to a queue; the task manager reads it, checks the signed
authorisation (ADR-52), and runs the collector it owns. The rules module never
learns that capture exists. Same for traceroute, MTR, ICMP and port probing
(ADR-56 Decision 2).

> 🎓 **The acyclic structure is itself a security control.** If a rule could call
> capture directly, a rule could capture without authorisation. Because only the
> orchestrator owns the collectors, **the approval gate is the only door.**

**Enforcement:** `import-linter` in CI with these layers declared. A forbidden
import fails the build. *A CI rule that fails on a bad import gives more real
modularity than twelve containers do.*

**The test:** if the module graph is acyclic, any node can be lifted into its own
process later, mechanically. If it has cycles, no deployment technology saves you.

---

### ADR-62 — The appliance: minimal Debian, systemd isolation, OS-as-firmware
**Status:** Proposed · 1 Dec 2026 · detail in `architecture/agent-service-architecture.md` §4–6

**Decision 1 — minimal Debian stable, shipped as an OVA/qcow2 appliance.** The
customer imports one VM and never manages an OS. Ubuntu Server LTS minimal is an
acceptable alternative. **Alpine is rejected** — musl instead of glibc breaks or
complicates numpy, pandas and scipy wheels. CoreOS, Flatcar and Talos have the
right *idea* (immutable, A/B) but are container-first, which pushes back toward the
decomposition ADR-60 rejected: **borrow the pattern, not the distro.**

**Decision 2 — privilege separation by systemd, not containers.** Docker is not
used in the shipped appliance. `PrivateNetwork=yes` on `na-engine` means the module
holding every parser and all the ML **cannot reach the network at all** — stronger
than a Docker bridge, for one line. `AmbientCapabilities=CAP_NET_RAW CAP_NET_ADMIN`
on `na-capture` only. `IPAddressAllow=` limits `na-channel` to one destination.
Each service runs as its own unix user. (Docker remains fine as a *developer* tool.)

**Decision 3 — no sshd on the appliance.** A running sshd puts port 22 in
`ss -ltn` and destroys ADR-42's ten-second proof. First-boot setup is cloud-init or
a console wizard; the admin CLI is a unix socket; support uses ADR-50 L0–L3;
emergency access is the hypervisor console, which the customer controls.

**Decision 4 — the OS is part of the firmware, from version 1.** The original
requirement said "no OS updates". That is not a sentence to give a security team —
an unpatched Linux box on a management VLAN for three years is exactly what they
ask about. The accurate statement is **"no OS updates the customer has to
perform."** The OS, Python, the tools and the agent ship as one signed image, and
patching happens on our release cadence.

Mechanism: **A/B slots** — ADR-44's commit-confirmed pattern one level lower. Two
root filesystems, a persistent `/data`, read-only root, no package manager at
runtime. Verify the signature with the **firmware** key (ADR-43), write to the
inactive slot, reboot, and **revert locally if it does not check in within N
minutes.** Canary before fleet, always. A critical CVE uses the same channel with a
shortened canary stage — the answer is never *"please SSH in and run apt."*

> 🎓 A switch holds two IOS images and boots the other if the new one fails.
> `commit confirmed`, `reload in`. Same mechanism — the image just includes the OS.

**Decision 5 — the tools manifest is defined before ship**, since nothing installs
at runtime. Required: Python (one pinned minor version), dumpcap, tshark, libpcap,
iproute2, ethtool, iw, time sync, ca-certificates, the datastore (ADR-63).
**Excluded: sshd, compilers, a usable package manager, nmap and scanner tooling
(ADR-49 rule 7), any GUI.**

---

### ADR-63 — PostgreSQL is the agent's datastore; one backend, Timescale deferred 🆕
**Status:** Accepted · 1 Dec 2026 · *supersedes the raw-`sqlite3` choice of the Phase 1 probe*

#### Decision

**PostgreSQL, on every agent, at every site size.** Start with **plain PostgreSQL
and native declarative partitioning** by time. **TimescaleDB is deferred**, not
adopted. **SQLite is not shipped** alongside it.

This also means one database technology across the product, since ADR-12 already
chose Postgres with row-level security for the controller.

#### Decision 1 — one backend, not one per site size

The tempting split is SQLite for small sites and Postgres for large ones. Rejected:

> 🎓 **Two database backends cost far more than twice the work.** Every query
> twice, every migration twice, two sets of performance behaviour — and worst,
> **bugs that appear at only one kind of site.** Developing on SQLite and
> deploying on Postgres produces faults that cannot be reproduced in the lab,
> which is the most expensive class of bug there is.

And the small case was never the problem:

| Site | devices × interfaces × counters, 60 s poll | writes/sec |
|---|---|---|
| Small | 20 × 1,000 × 10 | ~170 — trivial for Postgres |
| Large | 700 × 30,000 × 10 | ~5,000 |

**The seam stays, though.** The store interface (ADR-61, L1) is the only way
anything touches the database. If the agent-only shape (ADR-45) later wants
SQLite, that is a second implementation behind an interface that already exists.
*Build the seam, defer the filling.*

**Postgres is used in development and CI too**, so the lab matches production. A
container is fine for that — rejecting Docker for the shipped appliance (ADR-62)
does not mean rejecting it as a developer tool.

#### Decision 2 — Timescale deferred, and the licence must be checked first

TimescaleDB's **Apache-2 edition does not include compression or continuous
aggregates** — the two features it would be adopted for. Those sit in the
Community edition under the **Timescale License (TSL)**, which is source-available
but **not open source**. That conflicts with the project's MIT/BSD/Apache-2 rule
and with the open-source requirement for the appliance.

Plain Postgres partitioning already gives fast time-range queries and **retention
by dropping a partition** rather than deleting rows, which is what ADR-57's
enforced retention needs. Adopt Timescale only if measurement shows partitioning
plus hand-written rollups are insufficient — and only after a licence review.

#### Decision 3 — pin the Postgres major version for the life of an agent major version

**This one can brick an agent if it is missed.**

```
  image v2.3 ships Postgres 16            ← running in slot A
  image v2.4 ships Postgres 17            → slot B, reboot, pg_upgrade runs
  agent fails to check in                 → bootloader reverts to slot A
  Postgres 16 binaries, v17 data directory → WILL NOT START
```

The agent is then dead, at a customer site, with no SSH (ADR-62) and no DBA.
**ADR-62's rollback guarantee and a database major upgrade are in direct
conflict.** Therefore:

- One Postgres major version for the lifetime of an agent major version
- A major database upgrade is a **separate, explicitly approved migration** with a
  verified backup first — never part of a routine image update
- Schema migrations within a major version are **backward compatible**, so the
  previous image can still read the data

> 🎓 Note what is being given up. SQLite's file format is stable for decades, so
> rollback with SQLite simply works. **That stability is the strongest argument
> SQLite has in this design** — which is exactly why this rule has to be written
> down rather than remembered.

#### Decision 4 — the data model matters more than the engine

At a large site, ~5,000 writes/sec is roughly **430 million rows and ~17 GB of raw
counters per day**. Three days of that is 50 GB before indexes. No engine makes
that comfortable.

So **do not store raw counters for three days.** Store the **computed rate per
interface per minute** — which is what every rule and baseline actually reads — and
roll up from there. ADR-41's "raw 3 days" referred to pcap and flow data, not SNMP
counters. Reducing cardinality at collection time does more than any engine choice.

#### Decision 5 — Postgres on an appliance with no SSH

ADR-50 requires support to fix things without logging in, so the database must
report on itself:

1. A **tuned configuration generated from the site-size band** at first boot — not
   one config for every site
2. Autovacuum tuned for an append-heavy workload
3. Database health in the ADR-50 **L1** stream: size, bloat, longest transaction,
   checkpoint statistics
4. Database statistics in the **L2** diagnostic bundle
5. A **fixed menu** of maintenance actions at **L3** — `vacuum_analyze`, `reindex`,
   `show_slow_queries` — and **never raw SQL**, the same rule as rules, queries,
   instructions and diagnostics

---

*New ADRs go here, and in the index above, until this file approaches the size of
its predecessors — then start `decisions-64-onward.md` **before** the append gets
uncomfortable. See main file §3 rule 7.*
