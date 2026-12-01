# ML Engine — Requirements and Architecture Fit

**Status:** Draft for approval · v2 · 30 Nov 2026
**Owner:** Murali Krishna Bonu
**Built on:** ADR-41 (the pivot), ADR-43, ADR-44, ADR-45, ADR-46, ADR-48, ADR-53, ADR-54, ADR-56, ADR-57, `ops/agent-deployment-tiers.md`
**Proposed ADRs:** ADR-58 (§11) and ADR-59 (§12). They go into `decisions-55-onward.md` once you accept them.

> Items marked *(Claude's view)* are suggestions or guesses, not decisions.

**v2 changes (30 Nov):** owner's five inputs added — no fixed timeline; follow
current industry trends (§10); learning across sites (§2.2); opt-in data sharing
for learning (§12, ADR-59); root cause as ranked causes with evidence (§5, §13).

---

## 0. Record of a correction — 30 Nov 2026

While reviewing these requirements, Claude said the product "works in sessions
(a survey or a troubleshooting run)". **That was out of date.**

| Period | Shape | Where it is recorded |
|---|---|---|
| Sep → 27 Nov 2026 | An engineer visits the site with a laptop. The laptop captures pcap, reduces it, and uploads it to a server for analysis. Work happens in **sessions**. | ADR-15, `design-v0.1…v0.3`, Phase 1-W |
| **28 Nov 2026 →** | A **permanent `na-agent`** lives at every site. It collects SNMP, gNMI, sFlow/NetFlow, syslog, LLDP/CDP, ARP/CAM tables, wired SPAN capture and wireless monitor capture. **All analysis runs in the agent.** The controller only does management and the UI. | **ADR-41**, ADR-47, `ops/agent-deployment-tiers.md` |

**Why the confusion happened:** `ops/status.md` was dated 26 Nov, before the
pivot. It was refreshed on 30 Nov. **Rule:** when the status file and the ADR log
disagree, the ADR log wins.

**What this means for ML:** the agent runs all the time, so weeks of continuous
data per site exist by design. The remaining gap is that the SNMP, gNMI and sFlow
collectors are **decided but not built yet**.

---

## 1. Objective

Build a machine learning engine for the Network Analyser. It must:

- learn how each site's network normally behaves
- spot anomalies
- predict performance problems before users feel them
- **keep learning over time**, inside one site and, where the customer allows it,
  across sites (§2.2)
- give clear evidence to the rules engine and the AI agent

**Planning stance:** there is no fixed timeline. The owner's lab is enough for
Phase 1 and Phase 2. A second developer (AI/ML student) is joining.

---

## 2. Where ML lives

### 2.1 Inference always runs in the agent

ADR-41 says every feature is built in the agent, and the controller holds no
business logic. ML inference follows the same rule, so **the agent keeps working
when it is offline.**

```
 CUSTOMER SITE — na-agent                         ║  na-controller
                                                   ║
 collectors (SNMP · gNMI · sFlow · capture)       ║  shows findings
     ↓                                             ║  LLM asks the site
 Envelope → local store                           ║  questions (ask_site)
     ↓                                             ║
 ML module                                         ║  no inference here
   feature builder → baselines/models              ║
   → anomaly evidence                              ║
     ↓                                             ║
 rules engine (ADR-48) → findings                 ║
   fired · clear · unavailable                     ║
     ↓                                             ║
 upload findings + rollups ─────────────────────────▶
 (+ opt-in learning data, §12)
```

| Your requirement | How the architecture covers it |
|---|---|
| Training and inference can run locally | Site baselines are trained and used in the agent |
| No external ML API | The agent has one outbound connection, to our controller only (ADR-42) |
| Site-specific learning | Each agent learns its own site |
| Signed model releases | Shared models travel on the **config channel**, signed with the **config key** (ADR-43, ADR-44) |
| Mixed agent versions | The agent reports `ml_schema` in its capability report (ADR-44) |

**Module, not a separate service** *(Claude's view)*. Start ML as a package in
the agent (for example `na_agent/ml/`) with a clean interface.

### 2.2 Learning across sites — the "learning plane" (owner's input, 30 Nov)

**The need:** one enterprise with 10 sites should be able to learn from all 10,
not just one at a time. Knowledge should keep growing.

**Design** *(Claude's view)*: add a **learning plane**. It is separate from the
controller's management code, so ADR-41 ("the controller has no business logic")
still holds.

```
  site 1 agent ─┐                         ┌─▶ signed model ─▶ site 1 agent
  site 2 agent ─┼─ opt-in learning data ─▶│ LEARNING   │      (inference
  …             │   (§12 classes 1–2)     │ SERVICE    │       stays local)
  site 10 agent ┘                         └─▶ signed model ─▶ site 10 agent
```

- **Training** may run in the learning service. **Inference never moves.** It
  stays in the agent.
- Models come back down as **signed config** (ADR-43, ADR-44), checked by the
  agent before loading.
- **Where the learning service runs** follows the deployment model (ADR-45):

| Customer controller | Learning service runs | Learns from |
|---|---|---|
| **Own on-prem controller** | in the customer's data centre, next to their controller | their own sites only |
| **Our cloud, opted in** | in our cloud, isolated per tenant | their own sites (tenant model) |
| **Our cloud, fleet opt-in** | in our cloud | many customers, **class 2 data only** (§12) |
| **Not opted in** (default) | nowhere | each site learns alone |

- **Later option — federated learning** *(Claude's view)*: each agent trains
  locally and shares only model updates, never the data. This keeps learning
  across sites even for customers who do not opt in to data sharing. Open-source
  framework to study: **Flower** (Python, works with scikit-learn and XGBoost).

---

## 3. How ML, rules and the LLM work together

| Layer | Job | Can it change anything? |
|---|---|---|
| **ML** | Produces evidence: expected value, anomaly score, ranked causes | No |
| **Rules engine** | Makes the decision: fired, clear or unavailable | No (rules change only through approval, ADR-37) |
| **LLM** | Explains the finding and writes the recommendation | No (ADR-54) |

ML output becomes a **comparison target** inside a rule (ADR-53 Decision 3):

```yaml
id: uplink_util_unusual
requires:
  sample_type: if_counter
  baseline: if_util_hour_of_week     # produced by the ML module
  baseline_ready: true               # the honesty gate
window: 15m
compute:
  util:  mean(util_pct)
  score: baseline_score(util)        # NEW aggregate — needs a rule_schema bump (ADR-48 D4)
when: score > score_limit and util > min_util
for: 15m
params: { score_limit: 4, min_util: 20 }
message: >
  {interface} on {device} is at {util:.0f}% — normal for this hour is
  {expected:.0f}% (score {score:.1f}).
```

**Cold start uses the third state.** While a baseline is learning, the rule
reports `unavailable` with a reason, for example *"baseline still learning — day 4
of 21"*. A fleet or tenant model (§2.2) can shorten this for new sites.

**Research supports "the LLM explains, it does not detect."** A 2026 benchmark
found general LLMs flagged almost everything as an anomaly on observability data
(recall ~1.0, precision ~0.2). Purpose-built time-series models did far better.

---

## 4. Data sources for each ML feature

| ML feature | Data it needs | Tier | Collector built? |
|---|---|---|---|
| Interface traffic baseline | IF-MIB `ifHCInOctets`, `ifHCOutOctets`, errors, discards; sFlow | A | ⬜ |
| Broadcast / multicast / unicast anomaly | IF-MIB `ifHCInBroadcastPkts`, `ifHCInMulticastPkts`, `ifHCInUcastPkts` | A | ⬜ |
| Utilisation anomaly | IF-MIB counters + `ifHighSpeed` | A | ⬜ |
| CPU / memory anomaly | vendor MIBs or gNMI paths | A | ⬜ |
| Device behaviour baseline | ARP/CAM tables, sFlow, capture | A / B | ⬜ — **personal data, see §8** |
| Wi-Fi retry / airtime | monitor-mode capture | C | partly (Phase 1-W) |

Broadcast and multicast anomalies come from plain SNMP counters. **No packet
capture is needed** for Phase 1.

---

## 5. Phases

**Phase 1 — statistical baselines** *(Claude's view: no scikit-learn needed yet)*
- Hour-of-week baseline (168 slots), median and MAD
- Order: interface traffic → broadcast/multicast → utilisation → CPU/memory

**Phase 2 — forecasting and congestion prediction**
- `slope` and `forecast` are already in the rule vocabulary (ADR-48 Decision 3)
- Evaluate a small **time-series foundation model** as a challenger (§10)
- Use any model **only if** it beats the Phase 1 statistics on the same data

**Phase 3 — correlation and root cause support**
- Event correlation using topology (*"these 40 alerts sit behind one switch"*)
- **Root cause = a ranked list of possible causes, each with evidence for and
  against** (§13). Never one confident answer.
- Adaptive thresholds are recommendations to a human, never applied
  automatically (ADR-37, ADR-54)
- Cross-site learning (§2.2) for opted-in tenants

**Rule for all phases:** one feature at a time. Proof of concept → validate →
record → approval → next.

---

## 6. Learning rules

Original requirements, all kept:
- collect history · feature engineering · behavioural baselines
- site-specific, device-role and interface-role baselines
- handle missing and invalid telemetry · detect data drift
- model versions · rollback · engineer feedback
- never train automatically on suspicious or incident data

Added after review:

| Topic | Rule |
|---|---|
| **Cold start** | New site → `unavailable` until the minimum learning period ends. Fixed-threshold rules keep working. |
| **Counter wrap** | Prefer 64-bit `ifHC*`. Detect and correct a 32-bit wrap. |
| **Counter reset** | Detect a device reboot with `sysUpTime` and drop that interval. |
| **Polling gaps** | Mark as missing. Never fill with zero. |
| **Speed change** | A link changes speed → start a new baseline for that interface. |
| **Broken normal** | Fixed thresholds always stay active (ADR-53). |
| **Seasonality** | Hour-of-week slots, not one flat average (ADR-53). |
| **Change points** | A verified recommendation resets the baseline on purpose (ADR-53 D2). |
| **Incident data** | Samples inside a fired-finding window are left out of training by default. Re-including them is an audited engineer action. |
| **Cross-site data** | Data from another site never trains a model without that tenant's opt-in (§12). |

---

## 7. Output contract

```
metric · entity (device / interface) · window_start · window_end
observed · expected · expected_low · expected_high
anomaly_score · confidence
baseline_id · baseline_version · model_version · model_scope (site | tenant | fleet)
ml_schema · reason (top contributing features, plain words)
learning_state (learning | ready | stale)
```

A wire contract: versioned, with a parity test (ADR-28, ADR-48 D4).
`model_scope` records whether the result came from a site, tenant or fleet model.

---

## 8. Security and privacy

| Requirement | How it is met |
|---|---|
| Local training and inference | Site models in the agent; inference always in the agent |
| No external ML API | One outbound destination (ADR-42) |
| Validate model artefacts | Signature checked with the config key before loading (ADR-43) |
| Signed model releases | Shared models travel on the config channel only (ADR-44) |
| Restricted permissions | The ML module has no network access. It reads the local store and writes only its own tables. |
| Training data poisoning | Incident-window exclusion, broken-normal guard, feedback through approval. For cross-site models: one site's data cannot dominate a shared model. |
| Audit history | Every finding records `baseline_version`, `model_version` and `model_scope` |
| **Endpoint data** | Personal data (ADR-57). Stays at the edge **even when a tenant opts in** (§12, class 3). |

---

## 9. Validation and shadow mode

Every ML feature must have: training and validation data, documented algorithm,
benchmarks, precision and recall where labels exist, false-positive evaluation
including **false alarms per site per day**, model version, known limitations.

**Shadow mode:** findings stored with status `shadow`, not shown to the customer,
compared with reality, then switched on.

**Labels:** lab-injected anomalies first. Later, engineer feedback on ranked
causes (§13) becomes real labels.

---

## 10. Technology and industry trends

**Principle (owner's input, 30 Nov):** NA must follow current industry trends and
standards, so it is not out of date when it is ready.

**How to do that safely** *(Claude's view)*: put every model **behind one
interface** (§7 output contract). Phase 1 statistics, a foundation model, or a
future model all produce the same output. Then adopting a new trend means
swapping one implementation, not redesigning the product.

### Trends to track (checked 30 Nov 2026)

| Trend | What it is | Fit for NA |
|---|---|---|
| **Time-series foundation models (TSFMs)** | Pre-trained forecasting models, e.g. Google TimesFM, Amazon Chronos, IBM Tiny Time Mixers. They can forecast with little or no training on your data. | **Strong.** Helps cold start and per-site data shortage. Evaluated on ISP telemetry in a NOMS 2026 paper. |
| **Network-native foundation models** | Models pre-trained on network telemetry itself. Cisco's APEX (2026) was trained on ~4,500 wireless networks and has a 10.5M-parameter edge version. | **Watch.** Shows small models can run at the edge. Generic models transfer poorly to bursty network data. |
| **Observability-tuned TSFMs** | e.g. Toto, which led a 2026 anomaly benchmark on observability data | **Evaluate in Phase 2** |
| **Federated learning** | Learn across sites by sharing model updates, not data. Flower is the main open-source framework. | **Strong fit** for privacy-first cross-site learning (§2.2) |
| **LLM + tools (MCP)** | LLM calls tools to ask the site questions | Already in the design (ADR-42 `ask_site`) |
| **ONNX** *(Claude's view)* | A standard model file format | Good for signed, portable, version-pinned models on the agent |

### Libraries

| Tool | When | Note |
|---|---|---|
| Pandas, NumPy, SciPy | Phase 1 | Enough for baselines |
| scikit-learn | Phase 1–2 | Isolation Forest as a challenger |
| A small TSFM (e.g. Tiny Time Mixers) | Phase 2 | Check CPU/RAM on the agent VM and the licence first |
| River | Defer | Online learning clashes with incident exclusion unless filtered |
| XGBoost | Phase 3 | Needs labels from engineer feedback (§13) |
| Flower | Phase 3 | Federated option for cross-site learning |
| MLflow | **Learning service only** | Fine where training runs centrally (§2.2). Too heavy for every agent. |

**Licence check before adding any model or library:** MIT, BSD or Apache-2.0
preferred (project rule). Model weights often have their own licence.

---

## 11. Proposed ADR-58 — ML inference runs in the agent; it produces evidence, and rules decide

**Status:** Proposed · 30 Nov 2026 · *updated in v2*

1. ML **inference** always runs in `na-agent`, so the agent works offline (ADR-41).
2. Site baselines are trained in the agent. Tenant and fleet models may be
   trained in a separate **learning service**, never in the controller's
   management code (§2.2, ADR-59).
3. ML produces evidence only. The rules engine makes every decision (ADR-48, ADR-53).
4. Statistics first. A model is used only when it beats the statistics on the
   same validation data.
5. A baseline that is still learning reports `unavailable`, never `clear`.
6. Every model reaching an agent is signed config (ADR-43, ADR-44).
7. Neither the LLM nor the ML module can change a model, baseline or rule
   without the approval workflow (ADR-37, ADR-54).

---

## 12. Proposed ADR-59 — Opt-in learning data sharing *(owner's amendment, 30 Nov)*

**Status:** Proposed · 30 Nov 2026 · **would amend ADR-46**

### The request

If a customer agrees in their contract, the agent may send selected data to the
controller side so the product can keep learning. This is **optional**. Some
verticals (education, hospitality, SMB) are usually comfortable with it. Only
counters and related data are needed, not user data.

### What changes

ADR-46 says nothing raw leaves a site, "not pcap, not flow records, not
counters". This ADR adds one exception: **counters and derived learning data may
leave, only when the tenant has opted in.** The default stays "nothing raw
leaves".

### Decision 1 — data is split into four classes

| Class | Examples | Default | With opt-in |
|---|---|---|---|
| **1. Infrastructure telemetry** | interface counters, errors, drops, CPU, memory, sFlow aggregates **without endpoint identifiers** | stays at site | ✅ may be shared |
| **2. Derived learning data** | baselines, model parameters, anomaly scores, finding outcomes, engineer feedback labels | stays at site | ✅ may be shared (most useful for learning) |
| **3. Endpoint data** | MAC, hostname, per-endpoint traffic, OS guess, DNS and TLS names | stays at site | ❌ **never shared** (ADR-57). Hashed identifiers only. |
| **4. Raw capture** | pcap, payload | stays at site | ❌ **never shared** |

**Why class 3 never moves, even in hospitality** *(Claude's view)*: a hotel is
not worried about *its own* data, but the endpoints are **guests' phones and
laptops**. Foreign guests can bring GDPR into scope, and brand standards like
Marriott GPNS have their own data rules. Counters about switches and APs are not
personal data, so class 1 and 2 are a safe basis for opt-in.

### Decision 2 — opt-in is explicit, per tenant and per class

- A flag in the **signed licence/config**, set only by a tenant Owner (ADR-51), linked to the contract.
- Chosen **per class** (1 and/or 2) and **per destination** (own controller / our cloud / fleet learning).
- Shown to the customer as a list of exactly what is sent (ADR-39 proof principle).
- **Revocable:** turning it off stops uploads at once, and shared data is deleted on request.
- Enforced by the agent, so a controller mistake cannot widen it.

### Decision 3 — a multi-site customer chooses the destination

| Customer | Recommended setup |
|---|---|
| Enterprise with own on-prem controller | Cross-site learning on their controller; nothing reaches our cloud |
| Enterprise on our cloud | Tenant-scoped learning, isolated per tenant (RLS, ADR-51) |
| Education / hospitality / SMB, comfortable sharing | Tenant learning + optional fleet learning (class 2 only for fleet) |
| Defence / BFSI / regulated | No opt-in. Site learning only, or federated learning later. |

### Why this is reasonable

- **Volume is small.** Counters every 1–5 minutes are tiny compared with pcap.
  ADR-41's volume argument was mainly about raw capture and flows.
- **Privacy promise stays true** for anyone who does not opt in, and endpoint
  data never moves for anyone.
- **The product gets smarter** for customers who share: shorter cold start,
  better models, more labels.

### Risks to manage

- Our sales message changes from "data never leaves" to **"data never leaves
  unless you choose, and personal data never leaves at all."** Keep that sentence
  exact.
- Fleet models mix customers. A model must not leak one customer's patterns to
  another. Fleet learning uses class 2 only, and only aggregated outputs.
- Contract and legal review is needed before the first opted-in customer.

---

## 13. Root cause: ranked causes with evidence *(owner's input, 30 Nov)*

An exact root cause is hard. So the product gives a **ranked list of possible
causes**, each with evidence.

```
  Symptom: users on floor 3 report slow Wi-Fi, 14:00–14:40

  1. Channel congestion on AP-3F-02 (ch 36)        confidence: high
     for:     airtime 91% (normal 30%), retry 24% (normal 6%)
     against: none found

  2. Uplink saturation on sw-3F-01 Gi1/0/48        confidence: medium
     for:     uplink 88% (normal 40%) during the same window
     against: wired users on floor 3 had normal latency

  3. DHCP server slow                               confidence: low
     for:     —
     against: DHCP response time normal (12 ms)
```

How it works *(Claude's view)*:
- A **cause library** per symptom: for "slow Wi-Fi", check RF, uplink, DHCP, DNS, WAN.
- Each cause is checked with rules and ML evidence. Evidence **against** matters
  as much as evidence for.
- Topology (ADR-56) links symptoms to shared upstream devices.
- The LLM explains the list in plain words. It does not change the ranking.
- **The engineer marks which cause was right.** That becomes a real label. Over
  time these labels improve the ranking (XGBoost in Phase 3) and solve the
  "too few labels" problem.

---

## 14. Realism check *(Claude's view)*

| Area | Verdict |
|---|---|
| Phase 1 baselines and anomalies | ✅ Realistic. Mature methods, simple data. |
| Forecasting | ✅ Realistic for slow trends and daily peaks. Weak for sudden events. |
| Congestion prediction | 🟡 Slow build-up yes; sudden events can only be detected fast, not predicted. |
| Device behaviour | 🟡 Realistic but heavy, with privacy work (ADR-57). |
| Event correlation | 🟡 Realistic once topology exists. |
| Root cause | 🟡 Realistic as ranked causes with evidence (§13). Not as one certain answer. |
| Security and validation | ✅ Realistic. Mostly reuses existing ADRs. |

**Safe to promise:** "learns what is normal for your site", "warns before a link
fills up", "ranks likely causes with evidence".
**Not safe to promise yet:** "predicts outages", "finds the root cause automatically".

**Product note:** competitors already have ML. NA's difference is privacy by
default, evidence on every finding, and verified recommendations (ADR-53).

---

## 15. Open questions

- Agent resource budget for ML (CPU, RAM, disk), especially for a TSFM.
- Minimum learning period: 2 weeks minimum, 3–4 weeks for confidence *(Claude's view)*.
- Shadow mode scope: per rule, or per site?
- ADR-59: who in a tenant can turn opt-in on, and what the contract wording is.
- Where the learning service lives in code: a separate deployable next to the controller.
- First SNMP collector ADR (library, poll interval, MIB list).

---

## 16. First proof of concept

1. Build the SNMP collector for IF-MIB counters on the lab switch.
2. Collect 2–3 lab ports continuously for 2–3 weeks.
3. Build the hour-of-week baseline (median + MAD).
4. Inject known anomalies with iperf3 and traffic generators: broadcast burst,
   slow growth, a link at 95%.
5. Measure detection rate, false alarms per day and time to detect.
6. Phase 2 extra: run a small TSFM on the same data and compare.
7. Write the result as an ADR, get approval, then start the next feature.
