# Architecture Decision Log — Network Analyser — ADR-55 onward

**Third file in one log.** `architecture/decisions.md` holds ADR-01…40 and the
rules in §3 that govern all three files. `architecture/decisions-41-onward.md`
holds ADR-41…54. This file holds ADR-55 onward.

**Why a third file, 29 Nov 2026:** the second file reached ~25,000 characters and
fourteen entries. Appending to it means rewriting all of it, which is the exact
shape of the 13 Oct and 28 Nov violations. §3 rule 7 says *split the file before
it forces you to break rule 1* — **before**, not at the moment of failure. So the
split happened while it was still comfortable rather than when it was already too
late.

> **Naming:** `na-agent` (was `wd-probe`), `na-controller` (was `wd-server`),
> `na-client` (was the old `wd-agent`). See ADR-47.

## Index — ADR-55 onward

| ADR | Decision | Status | Built? |
|-----|----------|--------|--------|
| — | **Amendment 1 to ADR-49** — rule 7 reworded: observation is unlimited | Accepted 🆕 | ⬜ |
| 55 | **Licence metric is the agent, not the device** — supersedes ADR-40 | Accepted · **parked for commercial review** 🆕 | ⬜ |
| 56 | Three device categories: analyse everything observed, poll only what is credentialed | Accepted 🆕 | ⬜ |
| 57 | The endpoint inventory is personal data | Accepted 🆕 | ⬜ |

---

### Amendment 1 to ADR-49 — refusal floor rule 7, reworded 🆕
**Status:** Accepted · 29 Nov 2026
**Recorded here, not in ADR-49's own file,** because adding it there would mean
rewriting that file — see the note at the top of this one. ADR-49's original text
stands unchanged; this amends it.

#### What was wrong with the original wording

ADR-49 rule 7 read:

> *"The agent never initiates communication with a device that has not been
> onboarded. It does not scan, does not probe, and does not discover by touching
> anything it was not told to touch."*

It then added *"receiving is not initiating"* — but only as a footnote. In
practice the rule reads as a limit on **analysis**, which was never the intent. It
was a limit on **reaching out**.

That matters, because a network analysis product that only looks at onboarded
devices cannot do its job. The product objective requires discovering clients,
servers, phones and anything else connected. None of those can be onboarded, and
none of them need to be.

#### The reworded rule

> **Rule 7.** The agent **analyses everything it observes.** It **actively polls
> or probes only what it was given credentials or explicit authorisation for.**
> It does not scan, and it cannot be made to scan — not by configuration, and not
> by a compromised controller.

Observation is unlimited. Reaching out is gated. Those are two different things,
and the original wording blurred them.

> 🎓 **Why the gate is worth keeping even though licensing no longer needs it.**
> ADR-55 removes the licensing reason for onboarding entirely. The rule stays
> anyway, because it is a **security** property: the agent cannot be turned into
> a network scanner. That is a sentence worth being able to say in a security
> review, and it is worth more now rather than less — an agent that observes
> thirty thousand endpoints would make a very effective scanner if the refusal
> were only a setting.

---

### ADR-55 — The licence metric is the agent, not the device 🆕
**Status:** Accepted · 29 Nov 2026 · **parked for commercial review 30 Nov 2026**
· **supersedes ADR-40 and ADR-40 Amendment 1**

> ## ⏸ Parked for commercial review — 30 Nov 2026
>
> The licence **metric** is a commercial question and is deliberately left open
> for later discussion. **This ADR remains the working decision in the meantime,
> and that is what makes parking it safe.**
>
> **Why it stays Accepted rather than going back to Proposed.** If the licence
> question were left fully undecided, ADR-40 — licence per device — would still
> be the live decision, and ADR-40 is the one that forces device-counting into
> the agent. ADR-55's main engineering effect is that it **removes** code. Parking
> the commercial debate on top of ADR-55 costs nothing; parking it on top of
> ADR-40 would mean building a counter nobody has decided to keep.
>
> **Why nothing is blocked.** Enforcement is a short-lived signed artefact that
> the agent checks locally (ADR-49). The agent reads claims from it and obeys.
> Whether those claims say *"40 devices"* or *"1 site, band M, tiers A+B"* changes
> no line of the enforcement path. Collection, analysis, rules, findings, storage,
> the control channel and the UI are all untouched by the metric.
>
> **The one condition that keeps it cheap to un-park.** The licence artefact's
> claims must be **free-form** — a signed object with `expiry`, `tenant_path`,
> `capabilities` and then an open claims map — exactly as ADR-21 did for the
> Envelope payload. A rigid licence schema with a `device_count` column would
> decide the metric in the data model, and un-parking would become a migration.
>
> **Review trigger:** before the first commercial contract, or before any
> licence-related schema is frozen, whichever comes first. A parked decision
> should not harden into a permanent one by silence.
>
> *Not parked:* Amendment 1 to ADR-49, ADR-56 and ADR-57. Those travelled in the
> same discussion but are scope and privacy decisions, and two of them have code
> consequences now.

#### What changed and why

ADR-40 licensed per device, and Amendment 1 narrowed that to onboarded devices
rather than visible ones. Two problems surfaced:

1. **Onboarding at scale is painful.** A large campus has 200–700 switches, access
   points and firewalls. Every one of them being a licence event is friction at
   exactly the wrong moment.
2. **Every modern device has an IP and is on the network.** The line between
   "a device" and "a thing on the network" has stopped being useful as a billing
   boundary.

Charging on **captured data volume** was considered and rejected. The decision is
**one licence per enrolled agent**, which in practice means **per site**.

#### Decision

```
  1 agent  =  1 site  =  1 licence

  price varies by:
     site-size band     measured observed-endpoint count, not a guess
     capability tiers   A (management VLAN) / +B (wired capture) / +C (wireless)

  price does NOT vary by:
     how many devices were onboarded
     how many endpoints were observed
     how much data was captured or analysed
```

#### Why the agent is the right unit

| | Predictable for the customer | Rewards coverage | **Verifiable by us** | Precedent |
|---|---|---|---|---|
| **Per agent / site** ✅ | yes | **yes** | **yes — enrollment runs through the controller** | Mist, Nile, most SaaS |
| Per polled device | yes | no — taxes coverage | yes | SolarWinds, PRTG, ManageEngine |
| Per observed endpoint | no — varies daily | no | no | — |
| Per captured GB | no | **actively harmful** | no | Splunk |

Four reasons the agent wins:

1. **One agent is one unit of value.** What we sell is "we monitor this site."
   That is the natural thing to count.
2. **It rewards the behaviour the product needs.** Poll every switch, capture
   what you must, observe every endpoint — the price does not move. So the data
   gets richer, the baselines get better (ADR-53), and the predictions sharpen.
   **A licence model that discourages data collection in a data product is self-
   defeating.**
3. **It is verifiable without trusting the agent.** Enrollment already goes
   through the controller (ADR-43), so the count cannot be under-reported. Any
   metric measured *at the edge* would have to be taken on trust, because our own
   architecture forbids the raw data leaving (ADR-41, ADR-46).
4. **It removes onboarding friction completely.** Adding a device has no price
   consequence, so there is no reason to hesitate.

#### Why captured volume was rejected

> 🎓 **A licence model is a design decision, not a price list.** It changes what
> customers do. Choose the behaviour you want first, then choose the metric that
> rewards it.

Charging per GB makes the customer capture **less** — and the moment they most
want to capture is a major incident, with a wide SPAN over a long window. The
meter spins fastest on their worst day, and the bill arrives afterwards.

This is Splunk's model, and it is the most disliked licence model in the industry
for exactly this reason: teams logged less to control cost, the product became
less useful, and competitors built campaigns around not being Splunk. There is no
need to re-run that experiment.

Three further objections: it is **unpredictable**, so procurement cannot sign it —
a broadcast storm or one oversized SPAN session could triple the volume. It is
**unverifiable**, per point 3 above. And it is **disconnected from value** — a
small site doing one large capture would pay more than a large campus doing none.

#### Decision 2 — size bands are measured, not guessed

The agent reports its **observed endpoint count** as a health metric (ADR-50 L1).
Bands are then set from real distributions across the installed base.

*Measure, do not declare* — the same principle as the 70% Tier A estimate in
`ops/agent-deployment-tiers.md`, which is also marked as awaiting measurement.

**A band change must never break monitoring.** A site that grows mid-term is
flagged at renewal, not cut off. Same reasoning as ADR-49's 30-day grace: losing
a customer's monitoring over a commercial detail is never the right trade.

#### Decision 3 — tiers are capability flags, enforced locally

Tiers B and C appear as flags in the signed licence. An agent without the wireless
flag refuses to start a monitor-mode capture, and it refuses **locally** (ADR-38),
so a compromised controller cannot grant a capability that was not bought.

#### The loophole to watch

One agent per site invites the question *"how big can a site be?"* A customer
could, with ERSPAN, point one agent at several buildings.

**The size bands close this naturally**, because the combined estate lands in a
larger band. That is a second reason the bands have to exist and have to be based
on measured endpoint count rather than on a self-declared site count.

#### What this does not change — and the code it deletes

Agent-side enforcement is **untouched**: a short-lived signed licence artefact,
checked locally, with the state machine in ADR-49. Only the meaning of the number
changes.

And the agent **no longer needs to count devices at all.** A commercial decision
that removes code rather than adding it is rare enough to notice.

For the MSP tree (ADR-51 Decision 2), licence pools become **agent pools** —
"Acme holds 40 agents, 12 allocated to Mumbai Bank" — which is simpler to
allocate and simpler to explain than a device count.

> 🎓 **Third time the Envelope dividend has been collected.** A whole new
> commercial model absorbed without a line of enforcement change, because ADR-40
> and ADR-49 separated *what the licence says* from *how it is enforced*. ADR-35
> and ADR-51 Decision 2 were the first two.

---

### ADR-56 — Three device categories: analyse everything observed, poll only what is credentialed 🆕
**Status:** Accepted · 29 Nov 2026 · *the detail behind Amendment 1 to ADR-49*

#### The three categories

| | How NA gets the data | Credentials | Count at a large site | Licence effect |
|---|---|---|---|---|
| **Observed** | passively | none | 10,000–30,000 | **none** |
| **Polled** | we ask it | yes, read-only | 200–700 | **none** (ADR-55) |
| **Managed** | we write to it | yes, write | — | **not built** (ADR-54) |

**Everything observed is analysed.** No cap, no onboarding, no licence
consequence. This is where discovery, topology, endpoint inventory and traffic
analysis live.

**Polling is gated by credentials**, which is not a product restriction — it is
how SNMP and gNMI work. You cannot poll a switch nobody gave you access to.

#### Decision 1 — discovery is passive first

Sources that require touching nothing:

| Source | Yields |
|---|---|
| SPAN / TAP capture | everything on the mirrored segment |
| sFlow / NetFlow / IPFIX | flows, talkers, volumes — always on, cheap |
| **ARP, CAM/FDB tables read from the switch** | IP↔MAC↔port — the backbone of L2 topology |
| LLDP / CDP neighbours | device-to-device links for L2/L3 topology |
| DHCP traffic | lease, hostname, vendor class, requested-options fingerprint |
| DNS, mDNS, NetBIOS, LLMNR | names, services, OS hints |
| MAC OUI | vendor |

Note that the ARP and CAM tables come from a **polled switch**, and they reveal
every endpoint attached to it. So polling tens of switches yields visibility of
tens of thousands of endpoints. **Coverage of infrastructure buys visibility of
everything else** — which is exactly why ADR-55's "price does not punish
coverage" matters more than it first appears.

#### Decision 2 — OS identification is passive before it is active

The product objective says *"identify operating systems where possible."* Most of
that is achievable without sending a single packet:

- **DHCP option 55** — the *order* of requested options is characteristic per OS
- **DHCP option 60** — vendor class identifier
- **TCP/IP stack signatures** — initial TTL, window size, MSS, option ordering
- **TLS fingerprints** — JA3 / JA4 from the ClientHello
- **HTTP User-Agent**, where traffic is unencrypted
- **Hostnames** from DHCP, mDNS and NetBIOS

Prior art to study rather than reinvent: **p0f**, **Fingerbank**, and Zeek's
fingerprinting scripts.

**Active probing is a separate, authorised action.** A ping sweep, TCP connect
test or nmap-style scan is **off by default** and requires the same artefact shape
as a capture authorisation (ADR-38, ADR-52): signed, scoped, time-boxed, with a
reason and an approver, and **expiry enforced locally**.

The permitted probes are a **fixed menu, not a command string** — the same answer
as rules (ADR-48), LLM queries (ADR-42), controller instructions (ADR-41) and
diagnostics (ADR-50). The menu itself is still to be defined; `exec()` will never
be on it.

#### Decision 3 — onboarding is a bulk operation, not a form

This was the real complaint behind the licence question, and it survives the
licence change: **onboarding 700 devices through 700 forms is bad however it is
priced.**

```
  1. discovery proposes     from LLDP/CDP neighbours and ARP/CAM tables
                            → "we found 214 switches, 503 APs, 6 firewalls"
  2. human approves in bulk one action, with exclusions
  3. credentials by match   "SNMPv3 profile A → all Cisco IOS-XE in 10.20.0.0/16"
                            never one credential entry per device
  4. new devices appear     discovery proposes them; they wait in a pending list
                            until approved — they are never auto-polled
```

Step 4 keeps rule 7 intact. A newly discovered device is **observed and analysed
immediately**, and **polled only after a human says so.** Nothing is scanned, and
nothing is silently reached out to.

> 🎓 **Discovery proposes; a human disposes.** You already use this pattern — it
> is how a sensible NAC deployment works, and how ADR-37 handles AI-suggested
> rules. The machine does the tedious part and the human keeps the authority,
> which is also the only version of this that passes a security review.

---

### ADR-57 — The endpoint inventory is personal data 🆕
**Status:** Accepted · 29 Nov 2026 · *consequence of ADR-56 Decision 1*

#### The problem created by doing the right thing

Analysing every observed device means building an inventory of **every phone,
laptop, tablet and IoT device at the customer** — including personal BYOD
equipment, with MAC addresses, hostnames, OS guesses and traffic patterns.

Under GDPR a MAC address is widely treated as personal data, and a hostname like
`priya-iphone` removes all doubt. We are the company whose central promise is that
data does not leave the site (ADR-46). That promise now has to cover an inventory
we did not have before.

#### Decision 1 — the inventory stays at the edge, as a privacy commitment

ADR-41 and ADR-46 already keep raw data on site for architectural reasons. This
ADR restates it as an explicit **privacy** commitment covering the endpoint
inventory specifically, so it cannot be quietly traded away later for a
convenient cloud feature.

#### Decision 2 — identifiers that travel in a finding are hashed with a per-tenant salt

```
  stays at the edge   full MAC, hostname, OS guess, per-endpoint traffic detail
  may travel          HMAC(identifier, tenant_salt), truncated
  never travels       the salt
```

**A plain hash of a MAC is not anonymisation.** The MAC space is 48 bits, and the
OUI narrows it to 24 unknown bits — brute-forcible in seconds. It must be a keyed
hash with a **per-tenant salt held at the edge**, which also means the same device
hashes differently at two customers and cannot be tracked between them.

This is not new behaviour: the wifi reducer already hashes BSSIDs for the same
reason, with a comment explaining that public wardriving databases map BSSIDs to
street addresses. **Extend the existing `_hash_mac` approach to endpoint
identifiers, and add the per-tenant salt** — which the BSSID path should adopt
too.

Rotating a salt breaks correlation with historical findings. Treat salt rotation
as a deliberate, recorded event, not a routine one.

#### Decision 3 — the endpoint inventory has its own retention limit

Separate from pcap retention (hours) and rollup retention (30 days), because it
is a different kind of data with a different risk. Configurable per tenant, with
a conservative default, and **enforced by the agent** rather than by a cleanup
script someone might disable.

#### Decision 4 — required before the first EU customer: export and delete by endpoint

A data-subject access request will eventually arrive: *"what do you hold about my
phone?"* The customer must be able to answer it, and we must not be the reason
they cannot.

- **Export** everything held about one endpoint, in a readable form
- **Delete** one endpoint's inventory and history, on request, with the deletion
  recorded
- **Show the customer what is collected at all** — ADR-39's proof principle
  applied to privacy rather than to security

Not needed for the lab. Needed before the first customer in a jurisdiction with a
data-subject right, and the export path is a day's work if designed in now versus
a scramble later.

#### Why this is an asset rather than a cost

> *"The device inventory never leaves your site. Identifiers in anything we do
> receive are hashed with a key we never hold. You can export or delete any
> device's record, and you can see exactly what is collected."*

Competitors who ship telemetry to their own cloud cannot say that sentence. ADR-46
put us in the empty quadrant; this is one of the things that makes occupying it
worth the extra engineering.

---

*New ADRs go here, and in the index at the top of this file, until it approaches
the size of its predecessors — then start `decisions-58-onward.md` **before** the
append gets uncomfortable. See main file §3 rule 7.*
