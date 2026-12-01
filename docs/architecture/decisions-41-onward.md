# Architecture Decision Log — Network Analyser — ADR-41 onward

**Continuation of `architecture/decisions.md`.** That file holds ADR-01…40 and the
rules in §3 that govern both files. This is **one log in two files**, not two logs.

**Why the split, 28 Nov 2026:** appending to the single file meant rewriting all
of it, and all of it no longer fitted in one safe write. The attempt silently
shortened twenty existing entries — the same violation as 13 Oct. The text was
restored and the file split instead. *A format that forces you to break your own
rule is the thing to change, not your discipline.* See §3 rule 7 in the main file.

> **This file carries its own index below.** New ADRs are added here only — the
> main file's §2b points at this table rather than duplicating it, so appending
> no longer requires rewriting the main file.

> **Naming:** `na-agent` (was `wd-probe`), `na-controller` (was `wd-server`),
> `na-client` (was the old `wd-agent`). See ADR-47.

## Index — ADR-41 onward

| ADR | Decision | Status | Built? |
|-----|----------|--------|--------|
| 41 | **The pivot** — analysis at the edge, controller is management only | Accepted | ⬜ |
| 42 | The agent never accepts an inbound connection; no VPN, no tunnel | Accepted | ⬜ |
| 43 | Three key pairs; signatures carry trust, not the transport | Accepted | ⬜ |
| 44 | Two update channels: config daily, firmware quarterly | Accepted | ⬜ |
| 45 | Four interfaces, so standalone is a setting | Accepted | ⬜ |
| 46 | Vendor-hosted controller, no raw data shipped — the empty quadrant | Accepted | ⬜ |
| 47 | Rename: `wd-` becomes `na-` | Accepted | docs done, code pending |
| 48 | Rule format: declarative, three-state, versioned | Accepted | ⬜ |
| 49 | Offline behaviour and the licence state machine | Accepted | ⬜ |
| 50 | Support access: five layers; diagnostics is a menu, not a shell | Accepted | ⬜ |
| 51 | Hierarchical tenancy: an MSP tree with licence pools | Accepted (capture approval **Proposed**) | ⬜ |
| 52 | Remote-first operations: advanced capture is pre-plumbed, approval-gated | Accepted 🆕 | ⬜ |
| 53 | Findings carry recommendations, and recommendations are verified | Accepted 🆕 | ⬜ |
| 54 | The autonomy ladder: the agent recommends, it does not change config | **Proposed** 🆕 | ⬜ |

---

### ADR-41 — The pivot: analysis runs at the edge; the controller holds no business logic 🆕
**Status:** Accepted · 28 Nov 2026 · **the parent of ADR-37…40 and of ADR-42…51**

#### What changed

Until 27 Nov, reduction ran on the probe (ADR-15) and *findings* were to run on
the server. Then the requirement changed: the agent became a permanent,
multi-vendor, multi-transport collector — SNMP, gNMI, sFlow, tcpdump — and **the
volume of counters and flows makes shipping them to a cloud impossible**, for
exactly the reason pcap was impossible in ADR-15.

#### Decision

**Every feature is built in the agent.** Collection, vendor normalisation, the
whole analysis engine, all storage and retention, and answering queries about its
own data.

**The controller holds the management plane and nothing else:** registration and
identity, licensing, firmware, agent health and capabilities, tenants, users, the
only UI, and the MCP/LLM surface.

```
 CUSTOMER SITE — na-agent · ALL THE CODE        ║  na-controller — MANAGEMENT ONLY
                                                 ║
 collect   SNMP · gNMI · sFlow · tcpdump        ║  registration & identity
    ↓                                            ║  licensing
 normalise every vendor → one Envelope          ║  firmware management
    ↓                                            ║  agent health & capabilities
 ANALYSE   the whole engine                     ║  tenants · users · THE UI
    ↓      rules are DATA (ADR-48)              ║  MCP server · LLM
 store     pcap hrs · raw 3 d · rollups 30 d    ║
           NOTHING RAW EVER LEAVES              ║

        ──── findings · rollups · logs · health ────▶
        ◀──── rules · config · firmware · queries ────
        ──X   raw data: NEVER
```

#### Why the UI is still in the cloud

One interface, not two. The customer navigates options in the cloud, and the
controller instructs the agent what to do with the data. **The compute is at the
edge; the face is in the cloud.**

#### What this costs, and the rule that pays for it

Edge analysis means improvements must reach fifty agents at fifty sites. That is
manageable **only if rules are data** (ADR-37, ADR-48), pushed on a channel
separate from firmware (ADR-44). Without that, every threshold change becomes a
fleet upgrade, customers stop accepting upgrades, and the fleet fragments.

#### What it cost in code: nothing

The findings engine had not been written. `Envelope`, spool, uploader, ingest,
auth and the tenant seam are unchanged — roughly 80% of the code survives a
redesign this large, because ADR-21 froze the envelope and left the payload free
*before there was anything to protect*.

> 🎓 **The controller will constantly tempt you to break this.** It will always
> look easier to do "just this one small calculation" in the cloud, where the
> data is already assembled and you can deploy in a minute. Each time you give
> in, you create a feature that only works online, and you split one engine
> across two codebases with two release cycles.
>
> **The controller has no business logic.** It moves instructions down and
> results up, and it knows who owns what. Treat any proposal to compute
> something there as a design defect, not a shortcut.

**Rejected — cloud analytics with the agent as a dumb forwarder.** Simpler
agent, one place to change analysis logic, faster drill-down. Rejected because it
ships the customer's own traffic volume over their own uplink, destroys ADR-15's
guarantee, and makes storage cost scale with their traffic rather than with their
problems.

---

### ADR-42 — The agent never accepts an inbound connection; no VPN, no tunnel 🆕
**Status:** Accepted · 28 Nov 2026 · *the architectural decision behind ADR-38 Decision 1*

#### Decision

The agent opens **one outbound TLS connection to one FQDN on port 443** and
accepts nothing inbound, ever. Instructions travel back down that connection.

**Shape: Server-Sent Events down, ordinary POSTs up.** A long-lived HTTP response
carries instructions; the agent replies on normal requests. This reaffirms
ADR-13's reasoning and avoids the reconnect state machine ADR-08 rejected.

Two practical cautions: heartbeat every ~30 s or corporate proxies kill the idle
connection, and set `X-Accel-Buffering: no` or a buffering proxy holds your
instructions until the response ends.

#### Two channels, two shapes

| | Carries | Properties |
|---|---|---|
| **Data** (ADR-08) | findings, rollups, logs | stateless, idempotent, spooled, arrives eventually |
| **Control** (this ADR) | instructions, queries | stateful, prompt, reconnects |

**Never carry findings on the control channel.** The moment you do, a flapping
socket starts losing data and you have discarded the spool's guarantee to save
one connection.

#### Why a held connection at all — the reason is not alerting

Alerts travel agent → controller. That direction needs **event-driven upload**
rather than timer-driven upload: the agent detects the event itself and POSTs
immediately. No new protocol required.

The held connection earns its place on the **controller → agent** direction:

| Need | Why polling hurts |
|---|---|
| "Start a capture now" | An engineer waiting 30 s to begin gives up on the product |
| "Apply this rule set now" | Backtest-then-approve (ADR-37) is interactive |
| **`ask_site()` for the LLM** | **The strongest case.** A model asking a question of a site must answer in seconds, or the AI feels broken. |

#### Rejected — a VPN or reverse tunnel (WireGuard, IPsec, OpenVPN, SSH -R)

> **A tunnel gives network reachability. An application channel gives message
> passing.**

With a tunnel the controller can reach every port on the agent and, with sloppy
routing, past it into the customer's LAN. The refusal floor then becomes a matter
of configuration rather than of what is *possible*. And you would have to explain
to a bank's security team why your cloud holds a VPN into their network.

Two practical arguments on top: WireGuard needs UDP 51820, IPsec needs IKE and
ESP, and plenty of enterprises block both — **443 goes everywhere**, including
the guest VLAN and hotel wifi. And a VPN is a second thing to operate, monitor,
renew and debug.

This is the judgement any network consultant would make at work: giving a vendor
an API endpoint is not the same as giving them a VPN into your data centre, and
nobody sensible grants the second when the first will do.

#### "Listening ports on outbound" — there are none, and that is verifiable

An outbound connection uses an **ephemeral source port**, not a listening port.
Nothing can connect *to* it; the kernel accepts packets only on that 4-tuple,
from that peer, on that established flow.

```bash
$ ss -ltn     # on the agent — must return NOTHING
$ ss -tn
ESTAB   192.168.40.50:54312   203.0.113.10:443    ← ephemeral, not listening
```

> 🎓 **`ss -ltn` returning nothing is a one-command proof of the whole claim.**
> Put it in the deployment guide. This is ADR-39's principle made concrete: a
> thing the customer verifies in ten seconds, rather than a sentence they have to
> believe.

**Consequence for the admin CLI:** it must use a **unix domain socket**
(`/run/na-agent.sock`, mode 0660, owned by a group), not `127.0.0.1:port`. A
loopback TCP socket is not reachable from the LAN, but it *is* reachable by every
local user — and, the part that matters, **it appears in `ss -ltn` and destroys
the proof.**

#### Egress requirements that bite at real customer sites

| Requirement | Why |
|---|---|
| **Authenticated HTTP CONNECT proxy support** | Many enterprises force all egress through one. Without it you are uninstallable, and you will find out on day one at the customer. |
| One destination FQDN, port 443 | So the firewall rule is one line you can print |
| **Hostname, never a hardcoded IP** | ADR-32's lesson; your cloud will change addresses |
| System CA store **plus** an optional extra CA | For on-prem controllers and inspection mode (ADR-43) |
| Clean behaviour when DNS fails | Retry with backoff, say plainly what is wrong, never silently stop |

Give the customer this verbatim:

> *Allow outbound TCP 443 from the agent to `controller.example.com`. Nothing
> else. No inbound rule is required.*

---

### ADR-43 — Three key pairs; signatures carry trust, not the transport 🆕
**Status:** Accepted · 28 Nov 2026 · *completes ADR-09, develops ADR-38 Decision 3*

#### Decision: three distinct key pairs — and the signing key splits in two

| Purpose | Private key lives | Trust anchor | Rotation |
|---|---|---|---|
| Controller server cert | controller | public CA (cloud) / customer CA (on-prem) | 90 days, ACME |
| Agent client cert (mTLS) | **the agent — generated there** | our enrollment CA | 1 year, auto-renewed |
| **Firmware signing** | **offline — HSM or air-gapped box** | pinned in the agent build | years, planned rollover |
| **Config signing** | online, on the controller | pinned in the agent build | annual |

The agent enforces **scope**: the config key authorises config and nothing else;
the firmware key authorises firmware and nothing else.

> 🎓 **The key split is the whole supply-chain control.** If one key signed
> everything and it sat on the controller, then compromising the controller means
> the attacker can sign malicious firmware and push it to every agent at every
> customer. That is the worst day your company ever has.
>
> With the split, a compromised controller yields bad *config* — bounded by the
> refusal floor, reversible, and visible in the audit log. Firmware still needs a
> key that is on no internet-connected machine.
>
> **This cannot be added later.** Agents trust the keys that were pinned when
> they were built.

#### Enrollment — the agent's private key never leaves the agent

```
 1. Operator in the controller UI: "Add agent" → tenant, site
 2. Controller shows a short code:  NA-4K7M-92XR   (15 minutes, single use)
 3. On the agent:  na-agent enroll --controller https://… --code NA-4K7M-92XR
 4. THE AGENT GENERATES ITS OWN KEYPAIR LOCALLY.
    Private key → OS keystore. Never transmitted. Not to the controller,
    not to us, not ever.
 5. Agent sends a CSR + the code over server-auth TLS
 6. Controller validates the code, signs the CSR, returns the certificate,
    and BURNS the code
 7. Every connection thereafter is mTLS
```

The thing a human handles is short, expiring and single-use. The thing that does
the work is generated on the box and never travels.

Renewal happens over the existing mTLS connection, well before expiry. A fully
lapsed certificate requires re-enrollment — **deliberate friction**, because a
long-dead agent coming back is exactly when a human should look.

#### Signatures over transport — and why that is what lets the customer watch

**mTLS and customer TLS inspection cannot coexist on one connection.** A MITM
proxy terminates TLS and cannot forward the agent's client certificate, because
it does not hold the agent's private key. Inspection breaks mTLS by construction.

The resolution is to stop asking TLS to carry the trust:

```
  TLS         →  confidentiality + "am I talking to the right host"
  SIGNATURES  →  authentication + integrity, end to end
```

Every request the agent sends and every instruction the controller sends is
signed independently of the transport, with a timestamp and nonce against replay.
An inspecting proxy can read everything and forge nothing.

| Mode | TLS | Trust carried by |
|---|---|---|
| **Default** | mTLS | signatures (TLS is defence in depth) |
| **Inspection** | server-auth only, customer CA installed | signatures |

Same security either way. **The customer chooses whether they want to watch** —
which is what makes ADR-39's strongest proof layer available at all.

HTTP Message Signatures (RFC 9421) is the obvious candidate mechanism. Evaluate
it and confirm Python library support before committing; **do not invent your
own.**

---

### ADR-44 — Two update channels: config daily, firmware quarterly 🆕
**Status:** Accepted · 28 Nov 2026

#### Decision

| Channel | Carries | How often | Risk |
|---|---|---|---|
| **Config** | rules, thresholds, what to collect, poll intervals, capture authorisations | daily | low — no restart, reversible, validated |
| **Firmware** | the engine, collectors, parsers | quarterly | real — staged, canary, rollback |

Fortinet separates policy from firmware for exactly this reason. A FortiGate
admin changes a rule a hundred times a year and upgrades firmware four times,
with a change request each time.

> 🎓 **If the agent has one update channel, every threshold change becomes a
> firmware upgrade.** That is what kills edge-analytics products — not the
> engineering, the operational friction. Customers stop accepting upgrades, the
> fleet fragments across versions, and you can no longer reason about what any
> given site is running.

**This forces ADR-48:** rules must be expressible as data. If a new finding
always needs new Python, the channels are only *named* differently.

#### Firmware must be able to undo itself

The failure to design against is bricking an agent remotely, at night, with
nobody on site.

1. Install the new version alongside the old
2. Switch to it
3. **If it has not checked in within N minutes, the agent reverts itself**

The agent decides locally, without help — because the likeliest reason it did not
check in is that the controller is unreachable. You already use this pattern:
Juniper `commit confirmed`, Cisco `reload in`.

**Never push to the whole fleet.** Canary one, then 5%, then the rest, with a
stop button.

#### Capability negotiation

All features live in the agent (ADR-41), so the fleet is **always** at mixed
versions. Every agent reports its own capabilities at check-in:

```json
{ "agent_version": "2.3.1", "rule_schema": 4,
  "collectors": ["snmp","sflow","tcpdump"], "max_capture_mbps": 400 }
```

The controller sends **only what that agent declares it supports**.

> 🎓 This is capability negotiation, and you know it already: BGP capability
> exchange, LLDP TLVs, 802.11 rate negotiation. Two peers agree on a common
> subset before they talk. Systems that skip it fail in the worst way — not with
> an error, but with one side silently misinterpreting the other.

**Desired versus actual.** The controller holds *desired* state; the agent
reports *actual* state. Never let the controller's database be the truth about
what an agent is doing, or drift becomes invisible. *"Three agents have not
applied the current rule set"* is one of the most useful screens you will build.

---

### ADR-45 — Four interfaces, so standalone is a setting rather than an edition 🆕
**Status:** Accepted · 28 Nov 2026 · *extends ADR-34*

#### The requirement

Defence and BFSI customers need the agent to work with no cloud at all.

#### Decision — the agent is built against four interfaces, never against "the controller"

| The agent needs | Connected mode | Standalone mode |
|---|---|---|
| config source | controller pushes rules | local rules file |
| result sink | upload to controller | local database |
| identity + licence | controller issues, signed | signed licence file |
| instruction source | control channel | CLI / local API |

> If the code says `controller.get_rules()`, standalone mode is a **rewrite**.
> If it says `config_source.get_rules()` with two implementations behind it,
> standalone mode is **one line in a config file**.

**Cost of the interface today: about a day. Cost of retrofitting it: weeks** —
and weeks spent while a customer waits.

#### "Standalone" usually means "on-prem controller", not "no controller"

Those customers still need registration, licensing, firmware and health — just
not in our cloud. **The controller is software, so ship it on-premises too**,
exactly as Fortinet ships FortiAnalyzer and ManageEngine ships its central
server. That also avoids putting a GUI on the agent, which ADR-38 forbids.

| Shape | Controller runs | Tenants | Internet | Who buys it |
|---|---|---|---|---|
| **Cloud** | our cloud, multi-tenant | many | yes | most customers |
| **On-prem controller** | customer's data centre | one | none needed | defence, BFSI, government |
| **Agent only** | nothing — CLI and a file | — | none | short engagements, our own lab |

#### Air-gap specifics

- **Offline licensing** — a signed file, installed by hand, time-limited (ADR-49)
- **Offline firmware, verified by signature on the agent** (ADR-43). There is no
  TLS session to trust; the signature *is* the security. This means a signing key
  and a key-management plan are needed **before** the first air-gapped customer.
- **A diagnostic bundle export** (ADR-50) — you cannot log in to look
- **Honest about the cloud LLM being unavailable.** But the MCP tool surface
  still works locally, so **the customer can point their own model at it** — a
  limitation turned into a selling point.

> 🎓 **Fourth time, same principle.** Row-level security over a hand-written
> `WHERE` (ADR-12). On-prem versus cloud (ADR-34). Multi-tenancy as a column.
> Now standalone as a setting. **Deployment topology and the data model are
> independent.** Build the shape early, fill it in when it is paid for.

**Build the seam now; build the standalone filling when a customer pays for it.**
The interfaces cost almost nothing today. Offline licensing, signed bundles,
diagnostic export and single-tenant install docs are real work that should wait
for a real customer.

---

### ADR-46 — Vendor-hosted controller with no raw data shipped — the empty quadrant 🆕
**Status:** Accepted · 28 Nov 2026 · *extends ADR-15*

#### The decision

Nothing raw leaves a customer site — not pcap, not flow records, not counters.
Only findings, rollups and logs. **And the controller is ours, in our cloud**,
not a box the customer owns.

#### Why that combination is unusual

| Product | Central box owned by | Raw data shipped centrally? |
|---|---|---|
| ManageEngine NetFlow Analyzer | the customer | yes — "compressed data" |
| FortiAnalyzer | the customer | yes — logs |
| SolarWinds, PRTG, Zabbix | the customer | yes |
| Meraki, Mist | the vendor | yes — telemetry |
| Datadog, ThousandEyes | the vendor | yes |
| **Network Analyser** | **the vendor** | **no — conclusions only** |

**Every established product ships data centrally.** The real split is not "ship
or don't" — it is **who owns the box it ships to**. Fortinet and ManageEngine
move data freely because the destination is still inside the customer's building;
the privacy problem never arises. Meraki and Datadog ship to the vendor and tell
the customer that is the deal.

#### Why occupy the empty quadrant

**The bad reason it is empty: it is harder.** Edge compute, a fleet to upgrade,
rules as data, drill-down by round trip. The cloud vendors chose to ship data
because it is enormously simpler.

**The good reason to be there:** data-residency rules have tightened and
multi-vendor estates are the normal case. A customer who will not send traffic
data to a vendor's cloud currently has to buy and run a box themselves. We offer
the cloud console *without* the data leaving.

**And we cannot copy Meraki anyway**, because Meraki owns every device and every
data model. Multi-vendor forces a normalisation layer — Cisco MIBs, Juniper gNMI
paths, Aruba, Fortinet, all naming the same thing differently. That layer is
permanent work that never finishes, and it is **the moat**: Meraki will never
build it because it would help their competitors, and the incumbents build it
only for themselves.

#### The costs, accepted explicitly

- **Drill-down is slower.** ManageEngine's console is fast because the data is
  already in its own database. Ours is fast for findings and rollups and slower
  for detail. Design for it honestly — a *"fetching from Mumbai…"* state, cached
  recent answers, a clear message when a site is offline. **Do not try to hide
  it.**
- **The LLM cannot see raw data.** Resolved by tool calls: the question travels
  down, the answer comes back, the data does not move (ADR-42).

> 🎓 **An empty quadrant is either an opportunity or a warning.** This one is
> both. Occupy it deliberately, knowing which of the two you are betting on.

---

### ADR-47 — Rename: `wd-` becomes `na-` 🆕
**Status:** Accepted · 28 Nov 2026 · docs renamed, **code pending**

"WiFi-Diagnose" named one transport out of five. The product examines traffic,
logs and performance metrics across any vendor, and uses telemetry and models to
spot early warning signs before users feel an outage.

| New | Was | What it is |
|---|---|---|
| `na-agent` | `wd-probe` | Site collector and analyser. All features live here. |
| `na-controller` | `wd-server` | Management plane and the only UI. No business logic. |
| `na-client` | `wd-agent` (old) | Light client on a customer's own laptop. Phase 7, unbuilt. |

**Two renames happened at once.** The prefix changed because it named the wrong
thing — and the old `wd-agent` name had to move regardless, because the site
collector and the laptop client had nearly the same name, which would have cost
somebody a confused afternoon within a month.

`na-` is a **working** prefix in the style of a short product code. It is honest
about what the thing is and commits to no brand. Choosing a brand later is a
second rename — cheap while there are no published packages, no installers, no
signed firmware bundles and no customer installs. **It stops being cheap the
moment any of those exist, so rename the code before the control channel is
built.**

> 🎓 **A rename does not rewrite history.** Entries in the main file keep the
> names that were true when they were written; a note at its top maps old to new.
> Historical snapshots — `design-v0.1…v0.3`, the Phase 1 readme — keep their names
> too. Only *living* documents are updated in place.
>
> Rewriting an October ADR to say `na-agent` would make it assert something that
> was not true in October. That is the same failure as the 13 Oct repair note,
> arriving by a friendlier-looking route.

---

### ADR-48 — Rule format: declarative, three-state, versioned 🆕
**Status:** Accepted · 28 Nov 2026 · *the detail behind ADR-37* · *extended by ADR-53 (baselines)*

#### A rule answers seven questions

```yaml
id: beacon_overhead
version: 3
severity: warn

requires:                                  # 1. WHAT DATA
  sample_type: wifi_frame_stat
  fields: [airtime_us_beacon, airtime_us, distinct_bssids]
  rate_metrics_valid: true                 #    ← the honesty gate

window: 5m                                 # 2. OVER WHAT WINDOW
compute:                                   # 3. WHAT AGGREGATION
  beacon_share: sum(airtime_us_beacon) / sum(airtime_us) * 100
  bss_count:    max(distinct_bssids)
when: beacon_share > threshold             # 4. THE CONDITION
for:  5m                                   # 5. SUSTAINED, not a spike
params:                                    # 6. the ONLY part an override touches
  threshold: 60
message: >                                 # 7. WHAT IT SAYS
  Beacons used {beacon_share:.0f}% of airtime on channel {channel}
  between {window_start} and {window_end}. {bss_count} BSSs share it.
evidence:
  chart: [airtime_us_beacon, airtime_us]
```

On the committed `real_wifi_locked_ch6.pcap` fixture this fires at **80%**
against a threshold of 60.

#### Decision 1 — three states, never two: fired · clear · **unavailable**

`requires:` is an honesty gate. When unmet, the rule does **not** quietly skip.
It emits a finding with status `unavailable` and the reason attached.

| Rule | Requires | When unmet, reports |
|---|---|---|
| `beacon_overhead` | `rate_metrics_valid` | *"capture was hopping — airtime ratios have a random denominator"* |
| `legacy_rate_drag` | `mcs_info_available` | *"no 802.11n+ frames in this capture"* |
| `deauth_flood` | `pmf_absent` | *"802.11w PMF in use — deauth frames are encrypted"* |
| any wired protocol rule | capture scope covers the VLAN | *"this capture point sees VLAN 10 only"* |

> 🎓 This is ADR-19, ADR-24, ADR-25 and ADR-29 expressed in the rule **schema**
> rather than in prose, and it is the most distinctive thing in the product.
>
> **Build it into the format on day one.** It cannot be bolted on later, because
> by then every rule will have been written assuming two states, and retrofitting
> a third means revisiting all of them — the ADR-27 argument again.

#### Decision 2 — fixed aggregates, plus arithmetic over their results

Vocabulary: `sum`, `mean`, `max`, `min`, `count`, `p95`, `rate`, `slope`,
`forecast`. The expression may reference **only** values the engine already
computed; it cannot call a function, open a file, or loop. A parser you can read
in an afternoon.

| Approach | Expressiveness | Risk |
|---|---|---|
| Fixed aggregates only | Covers everything designed so far | None |
| **Fixed aggregates + arithmetic** | + ratios and projections | **Low — chosen** |
| General expression language (CEL, Lua, Starlark) | Anything | Hard to sandbox and reason about |
| Python | Everything | Customer-authored code on their network |

**Rejected — Python plugins:** collapses all three of ADR-37's reasons at once.
**Rejected — a general expression language:** "general" is exactly the property
that makes the security argument hard. Revisit only when a real finding cannot be
expressed — and extend the schema first.

#### Decision 3 — prediction uses the same format

```yaml
id: disk_will_fill
window: 24h
compute:
  slope:      slope(disk_free_pct)        # % per hour, negative
  hours_left: disk_free_pct / -slope
when: slope < 0 and hours_left < 72
message: "Disk will fill in about {hours_left:.0f} hours at the current rate."
```

**Predictive troubleshooting does not need a second engine.** It needs `slope`,
`forecast` and `p95` in the aggregate vocabulary from the start. Add them early —
the project's stated objective is spotting early warning signs, and that must not
arrive as a bolt-on.

#### Decision 4 — the rule schema is a wire contract

It needs a version number and a **parity test**, exactly as ADR-28 required for
the Envelope. `rule_schema` is part of the agent's capability report (ADR-44), so
the controller never sends a rule set an older agent cannot parse.

#### Prior art — study it, do not reinvent a query language

| Worth studying | Why |
|---|---|
| **Prometheus alerting rules** | Closest in shape: expression + `for:` + labels + annotations. Steal the structure. |
| **Sigma** | Vendor-neutral detections in YAML compiled to many backends — the same multi-vendor problem |
| **Zabbix triggers** | Instructive as a *warning*: what happens when an expression language grows without a plan |

---

### ADR-49 — Offline behaviour and the licence state machine 🆕
**Status:** Accepted · 28 Nov 2026 · *resolves a tension in the stated requirement*

#### The tension, stated plainly

The requirement was *"must work when the controller is not reachable"* **and**
*"on reboot must sync with the controller for licence and authentication"*.

Taken literally, a cloud outage plus a power blip leaves a dead agent at a
customer site — exactly when they most need it working.

#### The mechanism that dissolves it: short-lived signed licences

The agent never asks *"am I still licensed?"* It holds a **signed artefact with
an expiry** and checks it locally.

```
  every check-in         →  controller issues a fresh licence, valid 7 days
                            (automatic; the agent never notices)

  controller down 2 days →  cached licence still valid  →  everything works
  reboot during outage   →  cached licence still valid  →  starts normally
  licence revoked        →  renewal simply stops  →  expires within 7 days
```

> 🎓 **Revocation happens by not renewing, not by pushing a revocation message.**
> Far more robust: a revocation message has to *reach* the agent, and the agent
> you most want to revoke is exactly the one that might not be listening.
>
> You know the pattern — a Kerberos ticket lifetime, or a short-lived
> certificate. Same reasoning, same reason it works.

So **reboot does not require the controller.** It requires a licence that has not
expired — which is what the requirement actually meant.

#### The state machine

| State | Trigger | Collecting | Analysing | Uploading |
|---|---|---|---|---|
| **Normal** | licence valid, controller reachable | ✅ | ✅ | ✅ |
| **Disconnected** | controller unreachable, licence valid | ✅ | ✅ | spools |
| **Expiring** | past expiry, within grace (30 days) | ✅ | ✅ | spools, **loud warning** |
| **Parked** | grace exhausted, or revoked | ❌ | ❌ | ❌ |
| **Unregistered** | fresh install | ❌ | ❌ | ❌ |

Two properties of **Parked** that matter commercially:

- It **never deletes the customer's data.** Licensing is not a reason to destroy
  something they own.
- It **reactivates instantly** when the controller is reached — no re-onboarding,
  no re-enrollment, no site visit.

**The grace period is 30 days, not 24 hours.** An expired card plus a holiday
weekend must not take a customer's monitoring down.

#### Refusal floor, rule 7 — the agent initiates only to onboarded devices

> **The agent never initiates communication with a device that has not been
> onboarded.** It does not scan, does not probe, and does not discover by
> touching anything it was not told to touch.

Three things this buys:

1. **A security property the customer can verify.** They approved a device list
   (ADR-40 Amendment 1); the agent's internal traffic matches it exactly, and
   their own IDS can confirm it.
2. **It cannot be turned into a scanner** — not even by a compromised controller,
   because the refusal is enforced locally (ADR-38).
3. **Discovery must therefore be passive**, or an explicitly authorised,
   time-boxed action of its own. A real design constraint, and a good one.

**Receiving is not initiating.** sFlow arriving at the agent, and traffic on a
SPAN port, cannot be refused — packets simply arrive. This rule governs what the
agent *reaches out to*.

---

### ADR-50 — Support access: five layers, and diagnostics is a menu, not a shell 🆕
**Status:** Accepted · 28 Nov 2026 · *protects ADR-38 and ADR-42*

#### The trap this exists to prevent

> **Every "no inbound access" policy in history has died during a support call.**
> Someone is on the phone, a customer is angry, the fix is twenty seconds away if
> you could just SSH in, and a temporary exception gets made. The exception never
> gets removed.

So the answer cannot be "support manages". It has to be a design in which support
genuinely does not need to log in.

#### The five layers

```
  L4  interactive shell       break-glass · rare · recorded · time-boxed
  L3  diagnostic commands     a fixed menu, not a shell
  L2  diagnostic bundle       one artefact, on request or by hand
  L1  health + shipped logs   the agent tells you before you ask
  L0  the customer's own CLI  always available, needs nothing new
```

**The design goal is that L1 and L2 resolve nineteen cases out of twenty.**

**L0 — the customer runs the CLI and sends the output.** Always available, works
air-gapped. This puts a real requirement on the admin CLI: its output must be
written **for a stranger to read and forward**, not for a developer who already
knows the codebase.

**L1 — the agent tells you before you ask.** Continuous health and structured
logs: versions, uptime, collector states, queue depth, disk, CPU, last successful
poll per device, capture drop counters, rule evaluation errors. Plus **debug
logging as a time-boxed config push** — *"set the SNMP collector to debug for 60
minutes"* — so it cannot quietly fill a disk for a month.

**L2 — the diagnostic bundle.** One instruction; the agent builds a single file
and uploads it: versions, effective config, merged rule set, health history,
recent logs, counters, self-test results, **with customer data scrubbed**. Every
serious network vendor ships one. The *same command* writes a file for an
air-gapped site to email — **one mechanism, two delivery paths**, which is also
how ADR-45's air-gap requirement gets met without a second code path.

**L3 — diagnostic commands from a fixed menu:**

```
  ✅ get_collector_status · test_device_reachability(device_id)
  ✅ tail_log(component, lines, since) · run_capture_selftest(iface, secs)
  ✅ explain_rule(rule_id) · resolve_hostname(fqdn) · show_effective_config

  ❌ exec(command) · read_file(path) · anything taking a shell string
```

> 🎓 **This is the fourth place the same answer has appeared.** Rules are a fixed
> vocabulary, not code (ADR-48). LLM queries are a fixed vocabulary, not code
> (ADR-42). Controller instructions are a fixed vocabulary, not code (ADR-41).
> Now diagnostics are a menu, not a shell.
>
> One principle, applied consistently: **wherever something outside the agent
> wants it to do work, it asks from a menu.** The menu is auditable, testable,
> and cannot be turned into something you did not intend. Every one of those four
> would have been easier to build as "just run this string", and every one would
> have been a hole.

#### Decision: do not build L4 yet

Build L0–L3 properly. Then **count the support cases they cannot resolve.**

That count tells you something precise. Near zero means you never build L4 and
keep a security property competitors cannot claim. A recurring pattern tells you
which **L3 command** to add — a better fix than a shell, because it then works
for every future case of the same kind.

**Building L4 first guarantees it is used for everything, and L1–L3 never get
built properly.**

If it is ever built, it must be: customer-approved per incident, time-boxed and
enforced locally, fully recorded with the recording available to them, visible
while it happens, agent-initiated, one PTY and never IP routing, torn down after.

#### Two notes that prevent predictable arguments

**This rule governs production agents at customer sites, not the lab.** A
developer has root on their own Kali box and needs no mechanism and no exception.
State that explicitly, or someone will reason from the lab to production.

**L1 is where the effort belongs.** Treat *"we had to log in"* as a product
defect with a ticket, not as a normal Tuesday. That feedback loop is the only
thing that keeps the no-inbound rule holdable over years.

#### And it is a sales line, not just a constraint

> *"Our support staff cannot access your network. The agent accepts no inbound
> connections, and every diagnostic action we can take is on a published list,
> requires your approval, and is recorded in a log you can read."*

Very few competitors can say that sentence. It converts the hardest engineering
constraint in the design into the easiest answer you will ever give a security
review.

---

### ADR-51 — Hierarchical tenancy: an MSP tree with licence pools 🆕
**Status:** Accepted (structure) · capture-approval default **Proposed** · 28 Nov 2026 · *extends ADR-12*

#### The requirement

A tenant manages their own agents and their own licences, MSP-style — so an MSP
manages several end customers beneath it.

#### Decision 1 — tenancy is a tree, not a list

```
  vendor
   ├── MSP "Acme Networks"              500 device licences
   │     ├── Mumbai Bank                200 allocated
   │     ├── Delhi Hospital             250 allocated
   │     └── unallocated                 50
   └── Pune Factory                     direct customer, no MSP
```

ADR-12's flat `tenant_id` cannot express *"Acme sees both customers; Mumbai Bank
sees only itself."*

| | Flat (ADR-12) | **Tree (this ADR)** |
|---|---|---|
| Column | `tenant_id` | `tenant_path` — e.g. `acme.mumbai_bank` |
| RLS test | `tenant_id = current` | `tenant_path <@ current` (Postgres `ltree`) |
| An MSP sees | one tenant | **its own node and everything below** |
| Moving a customer | — | one row update |

**Build a general tree; expose two levels in the UI.** A general tree is barely
harder once the path column exists, and large enterprises will eventually want
divisions.

> 🎓 This is ADR-27's argument again, in a new place: the cost today is the
> *thought*, not the code — one column instead of one column. Retrofitting a
> hierarchy later means revisiting **every RLS policy and every query**, and
> hoping you found them all.

#### Decision 2 — licence pools allocate downward; enforcement is unchanged

```
  we issue      →  Acme: 500 devices
  Acme splits   →  Mumbai 200 · Delhi 250 · unallocated 50
  controller    →  signs a 200-device licence for Mumbai's agents
  agent         →  enforces 200 locally, exactly as ADR-40/49 already say
```

**Nothing about agent-side enforcement changes.** The hierarchy decides *who
chose the number*, nothing more. A whole new commercial model absorbed without a
line of change — the same dividend the Envelope paid in ADR-35.

Two guards that stop the obvious failures: a parent can never allocate more than
it holds, and **reducing a child's allocation below current usage must warn, not
silently create overage.**

#### Decision 3 — roles, as a seam

| Role | Can |
|---|---|
| **Owner** | manage users, agents, licence allocation, sub-tenants |
| **Engineer** | onboard devices, author rules, run diagnostics, request capture |
| **Viewer** | read findings and reports |
| **Vendor staff** | separate role, always audited, never silent |

Not the full matrix — just enough that identity has somewhere to live, per
ADR-27's "build the seam early".

#### Decision 4 (**Proposed**) — who approves a capture in an MSP-managed site

**Configurable per tenant, defaulting to the site owner** — the end customer, not
the MSP.

An MSP engineer wants to capture packets at Mumbai Bank. ADR-38 requires a
signed, time-boxed authorisation. *Whose?* A bank that outsources its network
operations may still be contractually unable to delegate consent to packet
capture on its own network.

Making it a setting costs little and turns a procurement blocker into a checkbox
— ADR-34's move again. Marked **Proposed** because it is a commercial and legal
question that should be tested against a real MSP customer before being fixed.

#### Consequence — our own staff are a tenancy question too

ADR-50's discipline applies to the controller, not only the agent. **An engineer
of ours opening Mumbai Bank's findings is an access event**: logged, scoped,
time-boxed and visible to them.

Built from the start it is a feature to point at in a security review. Bolted on
later it looks like an admission.

#### Consequence — isolation matters more, not less

An MSP instance holds twenty customers. One mistake exposes twenty. That is
ADR-34's observation restated, and it is the argument for RLS over a hand-written
`WHERE` clause at its strongest.

#### Note on ADR-07 (frontend)

A tenant tree, role management, licence allocation, rule authoring with backtest
review and an approval workflow is a **far** heavier UI than the session pages
htmx was chosen for in ADR-07. Combined with ADR-48's authoring surface, that
decision should be re-opened before any UI work starts. It is marked 🔵 in the
main file's §1.

---

### ADR-52 — Remote-first operations: advanced capture is pre-plumbed and approval-gated 🆕
**Status:** Accepted · 28 Nov 2026

#### The operating model

**The goal is to reduce on-site visits over time, not to eliminate them.** The
agent and controller deliver the analysis and the recommendation remotely; the
customer's own IT team makes the changes. Over time, as rules improve and the
agent learns the site, the proportion of problems needing someone physically
present should fall.

That is a trajectory, not a binary claim — and it should be stated that way, both
internally and to customers.

> 🎓 **A field engineer is a service; a remote answer is a product.**
> Hours-for-money does not scale. Everything else in this architecture — edge
> analysis, permanent agents, recommendations, the verification loop — exists to
> make the remote answer good enough that the visit becomes unnecessary.

#### Decision 1 — separate the plumbing from the permission

Advanced troubleshooting has two tiers, and each has a one-time setup and a
per-incident action. **These are different events with different approvers and
different speeds.**

| | One-time — needs change control | Per-incident — needs only consent |
|---|---|---|
| **Wired** | SPAN port wired and configured | *"capture VLAN 20 for 5 minutes?"* |
| **Wireless** | tri-band monitor radios mounted and tuned | *"watch channel 44 for 10 minutes?"* |

**If a packet capture needs a change request, troubleshooting takes a week and
the product is useless during an incident.** If the SPAN is already wired and
only the *capture* needs approval, troubleshooting takes ten minutes — with
exactly the same security posture, because no new access was created, only an
existing capability used once.

That distinction is the difference between a tool IT tolerates and one they reach
for.

#### Decision 2 — the approval must be the fast path, or it becomes theatre

> **A control that is annoying gets bypassed.** If approval means a form and a
> ticket, the customer will eventually pre-approve everything standing, and the
> control stops meaning anything.

So approval is designed like a payment confirmation, not a change request:

```
  📱  NA wants to capture VLAN 20 for 5 minutes.
      Reason: investigating DHCP failures reported 14:02 by helpdesk #4821
      Requested by: a.sharma@acme (MSP engineer)
                                             [ Approve ]   [ Deny ]
```

One tap. Auto-expires. Recorded. Visible afterwards.

**Make the safe path the fast path** — the same principle as ADR-30 Amendment 1,
ADR-27 and ADR-12, applied to a human workflow rather than to code.

#### Decision 3 — what an authorisation carries

A capture authorisation is a signed artefact (ADR-43) with, at minimum: scope
(which interfaces, VLANs, channels, or devices), duration, a volume ceiling,
the reason, the requester, the approver, and an expiry **enforced locally by the
agent** (ADR-49 refusal floor).

An expired authorisation stops the capture whether or not the controller is
reachable. The agent does not wait to be told to stop.

#### Decision 4 — state the limits of "remote-first" precisely

It is **no engineer per incident**, not no engineer ever:

- Someone installs the agent once
- Someone configures the SPAN once
- Someone physically **places** the wireless sensor — and RF is local, so
  placement decides what can ever be seen. A ceiling sensor characterises the
  ceiling; the complaint is at the desk (ADR-35).

Say it precisely, because the first customer whose problem is three metres from
the sensor will test the claim.

#### Decision 5 — make the trajectory measurable

If the promise is "fewer site visits over time", that must be a number the
product reports, not a slogan: **site visits per customer per year, trending.**
Alongside it, the proportion of findings that produced a recommendation the
customer acted on, and the proportion of those that measurably worked (ADR-53).

A subscription renews on evidence. Build the evidence into the product.

---

### ADR-53 — Findings carry recommendations, and recommendations are verified 🆕
**Status:** Accepted · 28 Nov 2026 · *extends ADR-48*

#### Decision 1 — a measurement is not a recommendation

With no engineer on site there is no human filter between the output and the
customer's actions. The output must therefore be actionable on its own.

| Measurement | Recommendation |
|---|---|
| "Beacon airtime 80% on channel 6" | "11 BSSs on channel 6 are beaconing at 1 Mbps. Raise the minimum basic rate to 12 Mbps on this WLAN. Expect ~8% of the channel returned. Risk: 802.11b-only clients disassociate — none seen in 30 days. Verify: beacon airtime should fall below 35% within an hour." |

**A recommendation has five parts**, and all five are required fields:

1. **What to change**
2. **Where exactly** — in this customer's vendor, model and version
3. **Expected effect**, quantified
4. **The risk**, and the evidence for or against it
5. **How to verify** — the metric and the threshold that will prove it worked

Part 2 is where the LLM earns its place. Not to find the problem — the rules do
that — but to translate a finding into *this* customer's platform. The agent
already knows it is a Cisco 9800 on 17.9, because it polled it.

#### Decision 2 — close the loop: verify every recommendation

```
  Tue 14:02  finding       beacon_overhead · ch6 · 80% of airtime
  Tue 15:30  recommended   raise basic rate to 12 Mbps
  Wed 09:00  change seen   detected via SNMP / controller API
  Thu 09:00  VERIFIED      beacon airtime  80% → 31%
                           retry rate      12% →  7%
                           ✅ the change worked
```

**We can do this and a visiting engineer cannot, because the agent is still there
afterwards.** An engineer leaves and never learns whether the advice helped.

Three reasons this matters more than it first appears:

1. **It proves value at renewal.** *"This year we made 23 recommendations, 19
   were applied, 17 measurably improved."* That conversation sells itself.
2. **It catches our own wrong advice.** A recommendation that consistently fails
   to help means the rule is wrong. No other feedback loop tells you that.
3. **It makes the AI trustworthy over time.** A model whose suggestions are
   scored against measured outcomes is a different thing from one that merely
   sounds confident.

**Design it in now.** It requires recording the recommendation, detecting when
the change happened, and comparing matched before-and-after windows. Retrofitting
that is painful, and the matched-window comparison has to be built into the
findings model rather than bolted beside it.

#### Decision 3 — baselines alongside fixed thresholds, never instead of them

This is how the agent "learns" a site, and it is the statistical half of the
product objective.

| Kind | Catches | Example |
|---|---|---|
| **Fixed threshold** | what is wrong by physics or by standard | beacons at 1 Mbps always waste airtime |
| **Learned baseline** | what is unusual *here* | this floor normally runs 12% airtime; it is at 46% |

**Both, not one replacing the other.** A rule may compare against a constant or
against a learned baseline — the rule format (ADR-48) must support the second
from the start, because retrofitting a comparison target into every rule is the
ADR-27 argument yet again.

**Three traps to design against, all of which bite real products:**

| Trap | Consequence | Mitigation |
|---|---|---|
| **Learning a broken normal** | A site that has been bad for six months has "bad" as its baseline, so the real problem never alerts | Fixed thresholds stay active regardless of baseline; flag when a baseline sits outside physical sanity |
| **Seasonality** | Weekday vs weekend, term time vs holiday — a flat average alerts every Monday | Baselines are per hour-of-week, not a single number |
| **Change points** | After a deliberate change the old baseline is invalid and everything alerts | A verified recommendation (Decision 2) resets the baseline deliberately |

That last row is a quiet elegance: **the verification loop and the baseline reset
are the same event.** When a recommendation is applied and confirmed, the agent
knows the old normal no longer applies.

#### Decision 4 — the output must be readable by someone who is not a WiFi expert

The reader is a generalist IT team, not an RF consultant. Recommendations use
their vendor's words and their vendor's menus, state the risk plainly, and
include how to undo it. Jargon that requires our expertise to decode defeats the
entire remote-first model.

---

### ADR-54 — The autonomy ladder: the agent recommends; it does not change config 🆕
**Status:** **Proposed** · 28 Nov 2026 · *needs an explicit decision before any write capability is built*

#### The ladder

```
  1  OBSERVE      collect                                    ← built
  2  DIAGNOSE     findings from rules                        ← Phase 3
  3  RECOMMEND    what to do, where, risk, how to verify     ← ADR-53
  4  VERIFY       did it work?                               ← ADR-53
  ─────────────────────────────────────────────────────────────
  5  ACT ON APPROVAL   agent applies the change after a human approves
  6  ACT AUTONOMOUSLY  agent changes the network by itself
```

#### Proposed decision: stop at 4

The product observes, diagnoses, recommends and verifies. **It does not write
configuration to the customer's network.**

#### Why

**Writing to a production network is a different product with a different risk
profile.** Everything above the line is read-only: the worst failure is a wrong
opinion, which a human filters. At level 5 the worst failure is an outage we
caused, at a customer site, possibly out of hours, possibly across fifty sites at
once if a rule was wrong.

Three specific consequences of crossing the line:

1. **The refusal floor (ADR-38, ADR-49) inverts.** Today the agent's security
   case rests on it being read-only and initiating nothing it was not told to.
   Write access to switches and controllers makes it the single most dangerous
   box on the customer's network — and a far more attractive target.
2. **Credentials change category.** Read-only SNMP and a read-only API account
   are one conversation with a security team. Write credentials to core
   infrastructure are a completely different one, and many customers will simply
   decline.
3. **Liability moves.** "We told you to do X" and "we did X" are different
   sentences in a contract and in a court.

#### What would have to be true to move to level 5

Not never — but not by drift. All of these, deliberately:

- The verification loop (ADR-53) running long enough to show recommendations are
  reliably right, with numbers
- Per-change-type opt-in, never blanket
- Human approval per action, with the same fast-path design as ADR-52
- Automatic rollback on a verification failure, agent-enforced
- A separate, scoped, customer-issued write credential — never reusing the
  read-only one
- A legal and insurance review

> 🎓 **This is a refusal-floor decision, not a roadmap item.** The things a
> product will *never* do are worth writing down with the same care as the things
> it will, because they are what a security review actually asks about — and
> because capabilities tend to arrive one reasonable-looking step at a time. A
> ladder with no stated stopping point gets climbed.

**Marked Proposed** because "the agent can learn and handle itself over time"
admits both readings, and the choice is a commercial and legal one as much as a
technical one. **Decide it explicitly before any write capability is built**, not
after someone has already built a convenient one.

---

*New ADRs go here, and in the index at the top of this file, until it too grows
past the point where it can be rewritten safely — then start
`decisions-55-onward.md`. See main file §3 rule 7.*
