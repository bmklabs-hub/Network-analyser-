# na-agent — Service Architecture, Privilege Model and Appliance Image

**Status:** Draft for approval · v1 · 1 Dec 2026
**Owner:** Murali Krishna Bonu
**Built on:** ADR-38, ADR-41, ADR-42, ADR-43, ADR-44, ADR-45, ADR-48, ADR-49,
ADR-50, ADR-52, ADR-56, ADR-57, `ops/agent-deployment-tiers.md`,
`architecture/ml-engine-requirements.md`
**Proposed ADRs:** ADR-60 (§2), ADR-61 (§3), ADR-62 (§4–6). They move into
`decisions-55-onward.md` once accepted.

> Items marked *(Claude's view)* are suggestions, not decisions.

---

## 1. The two authentication levels

These are different questions, judged in different places. Keeping them separate
is what makes offline operation possible.

| | Question | Judged by | Frequency | Survives offline? |
|---|---|---|---|---|
| **1. Agent authentication** (ADR-43) | *"Are you the agent you claim to be?"* | the **controller** | every connection and every signed message | no — and it does not need to |
| **2. Licence validation** (ADR-49) | *"Are you allowed to do this work?"* | the **agent itself** | continuously, locally | **yes** |

```
  AUTHENTICATION                          LICENCE
  agent's own key pair                    our config signing key
  generated on the box, never sent        agent only VERIFIES, never signs
  proves identity to the controller       proves entitlement to itself
  checked remotely                        checked locally
  renewed over the existing channel       re-issued every check-in, valid 7 days
```

> 🎓 **Why this split matters.** Identity can only be judged by the other end —
> that is what identity means. Entitlement can travel as a signed artefact with an
> expiry, so it can be checked with no network at all.
>
> Had licensing been a question the agent *asks* the controller, a cloud outage
> plus a power cut would leave a dead agent at a customer site, on the one day they
> most needed it. Instead the agent holds a short-lived signed licence and simply
> reads it (ADR-49). Revocation happens by **not renewing**, which is far more
> robust than pushing a revocation message to a box that may not be listening.

**Neither level involves RBAC.** Roles and permissions belong to the controller
(ADR-51). The agent has no users, no GUI and no LAN access (ADR-38).

---

## 2. Proposed ADR-60 — a modular monolith, not microservices

**Status:** Proposed · 1 Dec 2026

### Decision

The agent is **one modular Python application** plus a very small number of
separate processes, each justified by privilege or lifecycle — **never by
decomposition for its own sake.** It is **not** built as a set of
network-connected microservices.

### Why

> 🎓 **Modularity is a property of code. Process isolation is a deployment
> decision.** Module boundaries and enforced interfaces give modularity. Twelve
> containers can be a tangled mess; one process can be beautifully modular.

Microservices exist so separate teams can deploy separately, and so pieces can
scale independently across many machines. **The agent is one VM at one customer
site, built by one small team.** None of those benefits apply; all the costs do:

| Cost | Why it hurts this product specifically |
|---|---|
| Function calls become network calls | Twelve internal APIs with serialisation, timeouts, retries, partial failure. A function call cannot time out. |
| Memory | A Python process with numpy and pandas loaded is 150–250 MB resident. Twelve is 2–3 GB at idle, before any data is collected. |
| Remote debugging | ADR-50 targets resolving 19 of 20 support cases without logging in. Twelve log streams and twelve health states over a one-way channel makes that unreachable. |
| Atomic rollback | ADR-44 needs commit-confirmed firmware with self-revert. **Version skew between services at a customer site is a fault you cannot diagnose remotely.** |
| Consistency with ADR-41 | "The whole engine runs in the agent" means one engine, one version, one rollback. |

### The processes that *are* separate, and why

| Process | Reason, in one sentence | Privileges |
|---|---|---|
| **`na-capture`** | It is the only thing needing `CAP_NET_RAW`, so keeping it tiny means the large codebase never has it. **Mandatory** — the dumpcap model. | NET_RAW, NET_ADMIN, host network |
| **`na-engine`** | Everything else: collectors, normalisation, discovery, topology, rules, ML, diagnostics. One release, one rollback. | **none, and no network at all** |
| **`na-store`** | Different lifecycle from the code; its data must survive upgrades. | none |
| **`na-channel`** | The only process with egress, so a bug anywhere else cannot reach the internet. | egress to one FQDN |

`tshark` and `zeek` run as short-lived subprocesses, not services. The admin CLI
is a **client** on a unix socket (ADR-42), not a service. Capture hands pcap to the
engine through a **shared spool directory**, not an API — the outbox pattern
already in the design.

### Rejected — one service per capability

The list originally proposed was Discovery, Monitoring, Topology, Rules and
Diagnostics as separate services. Rejected for a specific reason worth recording:

**Discovery and Monitoring is the wrong boundary.** Discovery needs ARP, LLDP and
MAC tables. Those *come from SNMP*, which Monitoring also needs. Two services
means two pollers hitting the same switch with the same credentials — double load
on the device, two credential stores, and races on the same MIB walk.

**The right boundary is collectors versus consumers:**

```
  COLLECTORS — own the conversation with the device, one per transport
     snmp · gnmi · sflow/netflow/ipfix · syslog · capture · wifi-monitor
        ↓   Envelope (ADR-21)
  STORE — normalised; vendor differences already gone
        ↓
  CONSUMERS — read the store, never touch a device
     discovery · topology · monitoring views · rules · ML · diagnostics
```

Discovery, topology and monitoring become **views over the same collected data**,
not separate collection pipelines. One SNMP walk feeds all three.

---

## 3. Proposed ADR-61 — the module graph is acyclic, and CI enforces it

**Status:** Proposed · 1 Dec 2026

### The layers — arrows point down only

```
  L5  io              channel · uploader · admin CLI    → may import L0–L4
  L4  orchestration   task manager · scheduler          → may import L0–L3
  L3  analysis        discovery · topology · rules
                      · ml · diagnostics                → may import L0–L1 ONLY
  L2  collectors      snmp · gnmi · sflow · syslog
                      · capture · wifi                  → may import L0–L1 ONLY
  L1  store           normalised data                   → may import L0
  L0  contracts       Envelope, types, enums            → imports NOTHING
```

**L2 and L3 cannot see each other at all.** Collectors write to the store and know
nothing about analysis. Analysis reads the store and knows nothing about
collectors.

### The cycle that will tempt you, and how to break it

A rule spots high utilisation and wants a five-minute capture. The obvious move is
for the rules module to call the capture module — which creates
analysis → collectors → store → analysis.

Invert it instead:

```
  rules engine   writes a CaptureRequest onto a queue        ← and is now finished
  task manager   reads the queue
                 checks the signed authorisation (ADR-52)
                 runs the capture through the collector it owns
```

The rules module never learns that capture exists.

> 🎓 **The acyclic structure is itself a security control.** If a rule could call
> capture directly, a rule could start a capture with no authorisation. Because
> only the task manager owns the collectors, **the approval gate is the only
> door** — there is no second path around it.
>
> The same applies to traceroute, MTR, ICMP and port probing in the diagnostics
> module: they are *requests*, checked by the orchestrator against an
> authorisation (ADR-56 Decision 2), never direct calls.

### Enforcement

`import-linter` (or an equivalent) runs in CI with the layers above declared as
contracts. A forbidden import **fails the build.**

> **A CI rule that fails on a forbidden import gives more real modularity than
> twelve containers do.** Modularity has to be a test that fails, not an intention.

### The test for whether it worked

Draw the module call graph. **If it is acyclic, any node can be lifted into its
own process later, mechanically.** If it has cycles, no deployment technology will
save you. *Build the seams now; defer the processes until something measured
forces one out.*

---

## 4. Proposed ADR-62 — the appliance: minimal Debian, systemd isolation, A/B image updates

**Status:** Proposed · 1 Dec 2026

### Decision 1 — the OS

**Minimal Debian stable**, shipped as an **OVA / qcow2 appliance**. The customer
imports one VM and never manages an operating system.

| Option | Verdict |
|---|---|
| **Debian stable, minimal** ✅ | No subscription conversation for long support. Small default footprint. Conservative update policy — which matters when patching is hard. No snap daemon. |
| Ubuntu Server LTS minimal | Also fine, and already known from the lab. A preference, not a correctness issue. Long support raises a Pro/subscription question. |
| **Alpine** ❌ | musl instead of glibc breaks or complicates numpy, pandas and scipy wheels. A trap for a Python ML agent, not a saving. |
| Fedora CoreOS / Flatcar / Talos | Immutable and A/B by design — the right *idea* — but container-first or Kubernetes-only, which pushes back toward the decomposition ADR-60 rejected. **Borrow the pattern, not the distro.** *(Claude's view)* |

An appliance also answers "does the customer allow Docker / permit this distro /
mandate RHEL" — they are not managing it. This is how FortiAnalyzer and
ManageEngine ship.

### Decision 2 — privilege separation by systemd, not containers

Docker was considered and is **not used**. systemd gives stronger isolation here
at lower cost:

```ini
# na-engine.service — the large codebase, with NO network at all
PrivateNetwork=yes
ProtectSystem=strict
ReadWritePaths=/data/na
NoNewPrivileges=yes
CapabilityBoundingSet=
PrivateTmp=yes
ProtectHome=yes
MemoryMax=...

# na-capture.service — tiny; the only thing with capture rights
AmbientCapabilities=CAP_NET_RAW CAP_NET_ADMIN
CapabilityBoundingSet=CAP_NET_RAW CAP_NET_ADMIN
NoNewPrivileges=yes

# na-channel.service — the only process allowed out
IPAddressDeny=any
IPAddressAllow=<controller address>
```

`PrivateNetwork=yes` on the engine deserves attention: the module holding every
parser, all the analysis and all the ML **cannot reach the network at all** — not
the LAN, not the internet. That is stronger than a Docker bridge network, and it
costs one line. It also satisfies ML requirement §8 ("the ML module has no network
access") structurally rather than by convention.

Each service runs as its **own unix user**, with its own writable paths.

### Decision 3 — no sshd, and `ss -ltn` stays the proof

**No SSH server is installed on the appliance.** This follows directly from
ADR-42: a running sshd puts port 22 in `ss -ltn` and destroys the ten-second
proof that the agent accepts nothing inbound.

| Need | How it is met without a listener |
|---|---|
| First-boot setup (IP, enrollment code) | cloud-init on the OVA, or a console wizard over the hypervisor console |
| Admin CLI | unix socket `/run/na-agent.sock`, mode 0660 (ADR-42) |
| Support diagnostics | L0–L3 of ADR-50 — bundle, health, fixed command menu |
| Emergency access | hypervisor console only, which the customer controls |

### Decision 4 — the OS is part of the firmware, from version 1

**Correction to the original requirement.** "No OS updates" is not a sentence to
give a security team: an unpatched Linux box on a customer's management VLAN for
three years is exactly what they will ask about. The accurate statement is:

> **There are no OS updates the customer has to perform.** The OS, Python, the
> tools and the agent ship as one signed image. Patching happens on our release
> cadence, tested by us before it leaves.

Mechanism — **A/B slots**, which is ADR-44's commit-confirmed pattern applied one
level lower:

```
  slot A    root filesystem v2.3.1    ← running
  slot B    root filesystem v2.4.0    ← new image written here
  /data     persistent — survives every update (store, spool, keys, config)
  /boot     shared, selects the slot
```

1. Download and **verify the signature with the firmware key** (ADR-43) — offline
   or online, same check
2. Write to the inactive slot
3. Reboot into it
4. **If it does not check in within N minutes, the bootloader reverts to the old
   slot** — decided locally, because the likeliest reason for no check-in is that
   the controller is unreachable
5. Never push to the whole fleet: canary one, then 5%, then the rest (ADR-44)

Runtime rules that make this work: **read-only root**, no package manager at
runtime, no `unattended-upgrades`, and all writable state under `/data`.

> 🎓 You already know this mechanism. A switch holds two IOS images and boots the
> other one if the new one fails. `commit confirmed` on a Juniper. `reload in` on a
> Cisco. The only new part is that the "image" here includes the operating system.

**Critical CVE path:** the same channel, with the canary stage shortened. The
answer to "a serious OpenSSL bug was announced" must be *"we ship a new image"*,
not *"please SSH in and run apt."*

---

## 5. The tools manifest — defined before ship

Nothing is installed at runtime, so this list **is** the image. Every version is
pinned, the build is reproducible, and the manifest lives in git and is produced
by CI.

### Runtime — required

| Tool | Why | Notes |
|---|---|---|
| **Python** 3.12 *(Claude's view — pin one minor version)* | the agent | no compilers at runtime; wheels built at image-build time |
| **dumpcap** | privileged capture | from `wireshark-common`. **Not** the Wireshark GUI. |
| **tshark** | pcap reduction | the existing reducer depends on it. It caused the 24 test errors on the controller VM — it belongs on the **agent**, never on the controller. |
| **libpcap** | capture | |
| **iproute2**, **ethtool** | NIC setup, offload control, drop counters | required by `ops/agent-deployment-tiers.md` §4 |
| **iw** | monitor mode, channel control | Tier C |
| **chrony** or systemd-timesyncd | time | **correlation across sites is worthless without it** |
| **ca-certificates** | TLS, plus an optional extra CA for inspection mode (ADR-43) | |
| datastore | the local store | SQLite or PostgreSQL/TimescaleDB — **open item, §7** |

### Runtime — optional, decide before Phase 1 ships

| Tool | Cost | Decision needed |
|---|---|---|
| **Zeek** | large image growth, real CPU | does Phase 1 need it, or is tshark enough? |
| **mtr**, **traceroute** | tiny | active, so **authorisation-gated** (ADR-56 D2) |
| **iperf3** | tiny | active; only for approved diagnostics |

### Python libraries

| Phase | Libraries |
|---|---|
| now | pydantic v2, httpx, an SNMP library, Jinja2 |
| ML Phase 1 | numpy, pandas, scipy |
| ML Phase 2 | scikit-learn; possibly a small TSFM (check CPU/RAM and the model licence) |

**Licence check before anything is added:** MIT, BSD or Apache-2.0 preferred
(project rule). Model weights carry their own licences.

### Explicitly NOT on the image

| Excluded | Reason |
|---|---|
| **sshd** | would appear in `ss -ltn` and break the ADR-42 proof |
| compilers (gcc, make) | build at image-build time, not on a customer's box |
| a usable package manager at runtime | read-only root; updates are images (§4) |
| **nmap** and scanner tooling | ADR-49 rule 7 — the agent must not be convertible into a scanner |
| any GUI, X11, desktop package | ADR-38: the agent has no GUI |
| Wireshark GUI | `dumpcap` and `tshark` only |

---

## 6. Air-gapped and on-prem paths

Both fall out of the above with no extra mechanism (ADR-45):

- **Image delivery:** the same signed image file, carried by hand instead of
  downloaded. The signature **is** the security — there is no TLS session to
  trust.
- **Licence:** a signed file, installed by hand, time-limited (ADR-49).
- **Diagnostics:** the ADR-50 L2 bundle written to a file instead of uploaded —
  one mechanism, two delivery paths.

---

## 7. Open items

| Item | Needs |
|---|---|
| **Datastore choice** — SQLite vs PostgreSQL/TimescaleDB on the agent | decide before the first collector is written; it shapes the store interface |
| **Zeek: in or out of Phase 1** | affects image size and the agent VM's resource floor |
| **Agent resource floor** (vCPU, RAM, disk) by site-size band | must be measured, then published; ties to ADR-55's bands and ML §15 |
| **A/B implementation** — bootloader scheme, slot sizes, `/data` layout | the one genuinely new piece of engineering here |
| **Image build pipeline** — reproducible, CI-built, signed, SBOM | DevOps; also the source of the §5 manifest |
| **Debian vs Ubuntu** — final call | low risk either way; Debian recommended |
| Python version pin | 3.12 suggested; confirm wheel availability for the ML stack |

---

## 8. What to record in the decision log

| ADR | Covers | Section |
|---|---|---|
| **ADR-60** | Modular monolith, not microservices; collectors-vs-consumers boundary | §2 |
| **ADR-61** | Acyclic module graph, enforced by CI; requests-not-calls for anything gated | §3 |
| **ADR-62** | The appliance: minimal Debian, systemd isolation, no sshd, OS-as-firmware with A/B slots | §4–6 |

Still owed from before: ADR-58 and ADR-59 from `ml-engine-requirements.md`, and the
master index in `decisions.md`.
