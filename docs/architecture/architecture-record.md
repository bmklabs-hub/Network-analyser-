# Network Analyser — Architecture of Record

**Record v0.5 · 27 Nov 2026 · supersedes v0.4**
**Status:** design agreed, not yet built
**Visual version:** Artifact "Network Analyser Architecture"

> **Two things changed since v0.4.**
> 1. The analysis engine moved from the server to the agent. The server became a
>    **Controller** holding the management plane and no business logic.
> 2. The product was renamed. "WiFi-Diagnose" named one transport out of five.
>    Working prefix is now **`na-`**.
>
> Nothing was deployed against the old shape, so this costs no rework.

> ⚠️ **Historical documents keep the old names.** `decisions.md` is append-only, and
> `design-v0.1` … `v0.3` are snapshots. An ADR that said `wd-probe` in October said
> `wd-probe`; rewriting it would falsify the record. A **new** ADR records the rename.
> Only living documents — this one, `status.md` and the runbooks — are updated in place.

---

## 1. The split

Every feature lives in the agent. The controller tells it what to do, tracks who owns
what, and shows a human the results. **It computes nothing.**

```
 CUSTOMER SITE — na-agent · ALL THE CODE         ║   na-controller — MANAGEMENT ONLY
                                                 ║
 ┌─────────────────────────────────────────┐    ║   ┌────────────────────────────┐
 │ collect                                 │    ║   │ registration & identity    │
 │ SNMP · gNMI · sFlow · tcpdump · vendor  │    ║   ├────────────────────────────┤
 └──────────────────┬──────────────────────┘    ║   │ licensing                  │
 ┌──────────────────▼──────────────────────┐    ║   ├────────────────────────────┤
 │ normalise — every vendor → one Envelope │    ║   │ firmware management        │
 └──────────────────┬──────────────────────┘    ║   ├────────────────────────────┤
 ┌──────────────────▼──────────────────────┐    ║   │ agent health & capability  │
 │ ANALYSE — the whole engine              │    ║   ├────────────────────────────┤
 │ rules are DATA, pushed as config        │    ║   │ tenants · users · THE UI   │
 └──────────────────┬──────────────────────┘    ║   ├────────────────────────────┤
 ┌──────────────────▼──────────────────────┐    ║   │ MCP server · LLM           │
 │ store  pcap hrs · raw 3 d · rollups 30d │    ║   │ asks questions, holds no   │
 │ NOTHING RAW EVER LEAVES                 │    ║   │ raw data                   │
 └─────────────────────────────────────────┘    ║   └────────────────────────────┘

         ──── findings · rollups · logs · health ────▶
         ◀──── rules · config · firmware · queries ────
         ──X   raw data: NEVER
```

**The agent always opens the connection outward. The controller never dials in.**
That one rule is what makes the product installable at a customer who will not punch a
hole in their firewall — which is most of them.

| Agent owns | Controller owns |
|---|---|
| Collection from every transport | Agent registration and identity |
| Vendor normalisation | Licensing — issued here, enforced there |
| **The whole analysis engine** | Firmware versions and rollout |
| All raw storage and retention | Agent health, capability matrix |
| Local enforcement of its own limits | Tenants, users, the only UI |
| Answering queries about its own data | MCP tool surface, LLM integration |
| Spooling when the controller is gone | Audit log of every instruction |

---

## 2. Four interfaces, so standalone is a setting

A defence or BFSI customer gets the **same binary** with different things plugged into
the same four sockets.

| The agent needs | Connected mode | Standalone mode |
|---|---|---|
| config source | controller pushes rules | local rules file |
| result sink | upload to controller | local database |
| identity + licence | controller issues, signed | signed licence file |
| instruction source | control channel | CLI / local API |

> If the code says `controller.get_rules()`, standalone mode is a rewrite.
> If it says `config_source.get_rules()` with two implementations, standalone mode is
> one line in a config file.

**Cost of the interface today: about a day. Cost of retrofitting it: weeks** — spent
while a customer waits.

### Three deployment shapes, one codebase

| Shape | Controller runs | Tenants | Internet | Who buys it |
|---|---|---|---|---|
| **Cloud** | your cloud, multi-tenant | many | yes | most customers |
| **On-prem controller** | customer's data centre | one | none needed | defence, BFSI, government |
| **Agent only** | nothing — CLI and a file | — | none | short engagements, your own lab |

"Standalone" almost always means **on-prem controller**, not *no* controller. Those
customers still need registration, licensing, firmware and health — just not in your
cloud. The controller is software, so ship it on-premises too. Same as FortiAnalyzer
and ManageEngine.

> 🎓 **Fourth time, same principle.** Row-level security over hand-written `WHERE`.
> On-prem versus cloud. Multi-tenancy as a column. Now standalone as a setting.
> **Deployment topology and the data model are independent.** Build the shape early,
> fill it in when it is paid for.

---

## 3. Two update channels, two speeds

The most important thing to get right in the controller. Fortinet separates policy from
firmware for exactly this reason.

| Channel | Carries | How often | Risk |
|---|---|---|---|
| **Config** | rules, thresholds, what to collect, poll intervals, capture authorisations | daily | low — no restart, reversible, validated |
| **Firmware** | the engine, collectors, parsers | quarterly | real — staged, canary, rollback |

**One channel means every threshold change becomes a firmware upgrade.** Customers then
refuse upgrades, the fleet fragments, and you can no longer reason about what any site
is running.

Which forces the rule above all others: **rules must be data, not code.** If a new
finding always needs new Python, the channels are only named differently.

### Firmware must be able to undo itself

The failure to design against is bricking an agent remotely, at night, with nobody on
site. Use the pattern you already know — Juniper `commit confirmed`, Cisco `reload in`:

1. Install the new version alongside the old
2. Switch to it
3. **If it has not checked in within N minutes, the agent reverts itself**

The agent decides locally, without help — because the likeliest reason it did not check
in is that the controller is unreachable. Never push to the whole fleet: canary one,
then 5%, then the rest, with a stop button.

### Capability negotiation

All features live in the agent, so the fleet is always at mixed versions. Every agent
reports its own capabilities at check-in:

```json
{ "agent_version": "2.3.1", "rule_schema": 4,
  "collectors": ["snmp","sflow","tcpdump"], "max_capture_mbps": 400 }
```

The controller sends **only what that agent declares it supports**. This is BGP
capability exchange, LLDP TLVs, 802.11 rate negotiation. Systems that skip it fail
silently rather than loudly.

**Desired vs actual.** The controller holds *desired* state; the agent reports *actual*.
Never assume they match. "Three agents have not applied the current rule set" is one of
the most useful screens you will build.

---

## 4. How the AI sees data that never leaves

A model can only reason about what it can see, and nothing raw reaches the cloud. The
resolution: **the model does not need the data — it needs to ask questions of it.**

```
 engineer ──question──▶ na-controller ──ask_site()──▶ na-agent (Mumbai)
                        LLM + MCP                     runs the query against
          ◀──answer───                ◀──12 rows───   its OWN raw data

                THE QUESTION TRAVELS. THE ANSWER TRAVELS. THE DATA DOES NOT.
```

Three costs, all manageable:

- Each question is a **round trip to a site** — seconds. The UI must show that honestly.
- An **offline site** falls back to cached findings and rollups, and must say so.
- Queries come from a **fixed, parameterised vocabulary**, never arbitrary code. This is
  a request executing on a customer's premises.

### MCP sits in two roles — do not conflate them

| Role | Direction | What it gets you |
|---|---|---|
| **MCP client** | controller → vendor clouds (Meraki, Mist…) | Asserted data, zero hardware. Already outside the customer's building, so the assurance does not restrict it. |
| **MCP server** | LLM → your tools → agents | "Why was Mumbai slow on Tuesday?" answered from data that never moved. |

For air-gapped customers the second role becomes a selling point: **you expose the
tools, they bring their own model.** You never host it and never touch their data.

Findings now mix **verified** data (your agent measured it) with **asserted** data (a
vendor's API said so). Every finding records which it used. An SNMP counter is the
device's claim; a capture is your measurement.

---

## 5. What the agent refuses, whoever asks

The controller can tell any agent to capture packets on any customer's network. One day
someone will try to take that from you. These are enforced **locally**, by the agent,
and no instruction overrides them.

1. **Never accept an inbound connection.** Not for debugging, not for support, not once.
2. **Never capture without a signed, time-boxed authorisation** — and expiry is enforced
   locally, not by waiting to be told to stop.
3. **Never transmit raw traffic.** Bounded, hashed evidence slices attached to a
   specific finding are the only exception.
4. **Never exceed configured capture limits.** An instruction asking for more is
   refused, not silently clamped.
5. **Report degradation rather than hiding it.** If the box cannot keep up and starts
   sampling, every finding built on that data carries the caveat.
6. **Do nothing at all before registration.** A fresh agent runs no collectors and
   captures nothing. It only tries to register.

**Write the floor before the control channel exists.** Adding a refusal to a system that
already does whatever it is told is far harder than building one that refuses from the
start.

### The sentence this all protects

> **"No packet capture, flow record, or raw counter is ever transmitted from your
> premises. Only aggregated metrics and diagnostic conclusions leave, and only to the
> tenant you control."**

Precise enough to survive a customer running a packet capture on your own agent. The
shorter version — "no data ever leaves" — is untrue under this design, and the day
someone disproves it, nothing else you say is believed.

Make it a review question for every new feature: *does this keep the sentence true?*

---

## 6. Why nobody else is doing this

| Product | Central box owned by | Raw data shipped centrally? |
|---|---|---|
| ManageEngine NetFlow Analyzer | the customer | yes — compressed |
| FortiAnalyzer | the customer | yes — logs |
| SolarWinds, PRTG, Zabbix | the customer | yes |
| Meraki, Mist | the vendor | yes — telemetry |
| Datadog, ThousandEyes | the vendor | yes |
| **Network Analyser** | **the vendor** | **no — conclusions only** |

Every established product ships data centrally. The real split is not "ship or don't" —
it is **who owns the box it ships to.** Fortinet and ManageEngine move data freely
because the destination is still inside the customer's building.

**You are in the empty quadrant:** vendor-hosted console, nothing raw leaving. Empty
because it is harder — edge compute, a fleet to upgrade, rules as data, drill-down by
round trip. Worth occupying because data-residency rules have tightened and mixed-vendor
estates are the normal case.

**The cost accepted:** ManageEngine's console is fast because the data is in its own
database. Yours is fast for findings and rollups, slower for drill-down. Design for it
honestly — a "fetching from Mumbai…" state, cached answers, a clear offline message.
Do not hide it.

---

## 7. Names

| New | Was | What it is |
|---|---|---|
| `na-agent` | `wd-probe` | Site collector and analyser. All features live here. |
| `na-controller` | `wd-server` | Management plane and the only UI. No business logic. |
| `na-client` | `wd-agent` (old) | Light client on a customer's own laptop. Phase 7, unbuilt. |

Two renames happened at once. The `wd-` prefix is gone because "WiFi-Diagnose" named one
transport out of five. And the old `wd-agent` name had to move anyway: the Local Agent is
the site collector, while the old `wd-agent` was a laptop client — two different things
with nearly the same name.

`na-` is a working prefix. It is honest about what the thing is and commits to no brand.
Choosing a brand later is a second rename — cheap while there are no published packages,
no installers, no signed firmware bundles and no customer installs. It stops being cheap
the moment any of those exist.

### Rename status across the docs

| Document | Action |
|---|---|
| `architecture/architecture-record.md` | ✅ renamed (this file) |
| `ops/status.md` | ⬜ to do |
| `ops/server-vm-setup.md` | ⬜ to do |
| `ops/dev-workflow.md` | ⬜ to do |
| `ops/lab-build-guide.md` | ⬜ to do |
| `architecture/decisions.md` | **never** — append-only; add a rename ADR instead |
| `architecture/design-v0.1…v0.3` | **never** — historical snapshots |
| `code/wd-probe-phase1w-readme.md` | **never** — a Phase 1 artifact, named for what existed then |
| The repository and source tree | ⬜ to do, on the Mac |

---

## 8. What survives from the code already written

| Part | Under this design |
|---|---|
| `Envelope` — six fields, free payload | ✅ unchanged — built for exactly this |
| Spool / outbox | ✅ unchanged, better fit than before |
| Uploader + idempotent ingest | ✅ unchanged |
| Token → tenant seam | ✅ unchanged |
| Hashing, UTC, honesty disciplines | ✅ unchanged |
| Wireless reducer (tshark) | ✅ keeps — becomes one collector among several |
| `Reducer.reduce(pcap: Path)` | ⚠️ breaks — SNMP/gNMI have no file (ADR-33 predicted it) |
| `CaptureSession` | ⚠️ strains — continuous polling has no session |
| Findings engine location | ❌ moves to the agent — costs nothing, never built |
| Control channel, licensing, firmware, health | 🆕 none of this exists |

**Roughly 80% survives**, and the reason is ADR-23: the envelope was frozen and the
payload left free, before there was anything to protect.

---

## 9. Still open

| Question | Why it matters | When |
|---|---|---|
| Control channel: held connection or periodic poll? | Both outbound-only. Held = instant; polling = far simpler to build and debug. | before coding it |
| Rule format | The whole two-channel split depends on how much of a finding can be expressed without new code. | **first** |
| Licensing unit (agent / device / site / Gbps) | Shapes the data model; painful to change later. Issue centrally, enforce locally, allow a grace period. | early |
| Offline behaviour, written down | What an agent does after an hour, a day, a week without the controller. "It should be fine" is not an answer. | early |
| Firmware signing key + key management | Air-gapped updates are secured by the signature alone. | before air-gap |
| Diagnostic bundle export | You cannot log in to an air-gapped agent. Without this every support call is a guessing game. | before air-gap |
| Query vocabulary for the LLM | Fixed and parameterised. These run on a customer's premises. | with MCP |
| Frontend: htmx (ADR-07) or React? | The project brief now names a Senior React Developer. ADR-07 chose htmx for a much smaller UI than this. | before UI work |
| ADR-05 says SQLAlchemy; code uses raw `sqlite3` | Still unamended. | amend |
| Default listening port | 8000 collided on the first machine it met. | needs ADR |

---

## 10. ADRs owed

`decisions.md` is now well behind. These decisions were made but are not recorded:

1. Analysis engine moves from the server to the agent
2. The controller holds no business logic
3. The agent never accepts an inbound connection
4. Rules are data, not code — two update channels
5. Four interfaces, so standalone is a setting rather than an edition
6. The agent's refusal floor
7. Vendor-hosted controller with no raw data shipped — the empty quadrant
8. Rename to `na-`

The architecture record says *what* the shape is. The ADRs say *why*, and they are what
let Phase 2 be rebuilt from scratch in one session when the code was lost. Write them
before the control channel is coded.

---

## 11. The rule to protect

Every feature is built in the agent. **The controller will constantly tempt you to break
this** — it will always look easier to do "just this one small calculation" where the
data is already assembled and you can deploy in a minute.

Each time you give in you create a feature that only works online, and you split one
engine across two codebases with two release cycles.

**The controller has no business logic.** It moves instructions down and results up, and
it knows who owns what.

---

## 12. How to read this document

It states **shape**, not intent. `design-v0.3.md` says what the product is for;
`decisions.md` says why each choice was made and is never edited in place; `status.md`
says how far the build has got on a given date. This document says how the pieces fit
together, and is updated in place when they change.

If a drawing here and the code disagree, the code wins and this document needs fixing.
