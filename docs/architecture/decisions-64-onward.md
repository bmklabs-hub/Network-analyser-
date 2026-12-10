# Architecture Decision Log — Network Analyser — ADR-64 onward

**Fifth file in one log.** `architecture/decisions.md` holds ADR-01…40, the
master index and the §3 rules that govern every file.
`decisions-41-onward.md` holds ADR-41…54. `decisions-55-onward.md` holds
ADR-55…57. `decisions-58-onward.md` holds ADR-58…63. This file holds ADR-64 onward.

**Why a new file, 5 Dec 2026:** the project tool can only replace a document
whole. Adding ADR-64 to `decisions-58-onward.md` would have meant rewriting that
file — the shape of the 13 Oct and 28 Nov violations. §3 rule 7 prefers a split
over a whole-file rewrite, so a new file was started.

**To do (manual):** add ADR-64 to the master index in `decisions.md`.

> **Naming:** `na-agent` (was `wd-probe`), `na-controller` (was `wd-server`),
> `na-client` (was the old `wd-agent`). See ADR-47.

## Index — ADR-64 onward

| ADR | Decision | Status | Built? |
|-----|----------|--------|--------|
| 64 | Sensor hardware strategy — own listen-only sensor, not repurposed vendor APs | **Proposed** 🆕 | ⬜ |

---

### ADR-64 — Sensor hardware strategy: our own listen-only sensor, not repurposed vendor APs
**Status:** Proposed · 5 Dec 2026 · *builds on ADR-33 (vendor API tier), ADR-35 (own sensor), ADR-21 (domain-neutral envelope), ADR-49 rule 7 (refusal floor), ADR-62 (appliance)*

#### The question

Should Tier C wireless monitoring (see `ops/agent-deployment-tiers.md`) use the
customer's existing vendor APs (Cisco, Aruba, Ruckus) switched into monitor or
sniffer mode, or our own sensor hardware that NA controls and that is used only
for analysis, never for client service?

#### Decision

1. **Do not take control of vendor APs as sensors.** No controller admin rights
   requested for this purpose.
2. **Build our own listen-only sensor**, managed by `na-controller` through the
   same agent contract as `na-agent`. Because of ADR-21 this is a new form factor,
   not a new architecture.
3. **Three tiers stay together:** vendor API for coverage (ADR-33), our sensor
   for permanent verifiable data (ADR-35), mobile probe for checking at the point
   of pain.
4. **Lab first on a mini-PC with USB radios; production later on PoE,
   ceiling-mount, multi-radio hardware** (OpenWrt-class MediaTek boards, or a
   Quantum AP sensor-mode firmware — see Open questions).
5. **Locked channels are the default mode.** Hopping is opt-in (see Constraint 3).

#### Why not vendor APs

| Problem | Effect |
|---|---|
| The controller owns the AP's mode | Needs admin rights on the customer's controller — rarely granted to a third party |
| Each vendor streams captures differently | One adapter per vendor — not vendor-neutral underneath |
| AP in monitor mode stops serving guests | Coverage hole during analysis — unacceptable in hospitality |
| Closed firmware | We cannot run our own drop accounting or quality checks — breaks the "verifiable" property |
| Off-label use | Risk with vendor TAC and LSP contracts |

Vendor sniffer mode may come back later as an **on-demand connector** for single
incidents. It is not the foundation.

#### Constraints on our own sensor

1. **Radio generation.** A Wi-Fi 5 radio (MT7612U) cannot decode Wi-Fi 6/6E/7
   data frames — it sees beacons and legacy-rate frames only. Sensors must use
   Wi-Fi 6E or Wi-Fi 7 radios with in-kernel Linux monitor support.
2. **One radio = one channel.** Multi-radio: one locked per band (2.4 / 5 / 6 GHz),
   optionally one hopping (ADR-35 tension).
3. **Listen-only must be provable, not promised.** In 2026 a bug was reported on
   the mt76 MT7921/MT7925 drivers: in monitor mode, retuning across more than four
   channels emits a short narrowband RF burst. A hopping sensor on these chips is
   therefore *not* strictly silent. Locked-channel mode avoids it. No injection,
   no deauth "containment", ever.
4. **Kernel pinning.** MT7921AU had a monitor-mode regression in kernels
   6.17–6.18 (fixed in 6.19.8). The sensor image pins a tested kernel, per
   ADR-62's OS-as-firmware rule.
5. **Backhaul and power.** Wired backhaul with PoE. A sensor must not use Wi-Fi
   backhaul — it would add airtime to the network it measures.
6. **Fleet management** — enrollment, heartbeat, remote upgrade, retention — is
   the real work (ADR-35).
7. **Privacy.** Probe requests carry guest MACs: endpoint data under ADR-57 and
   ADR-59 class 3. Hash, short retention, never leaves the site.
8. **Certification.** A sold device with radios may need type approval (WPC/ETA
   in India, FCC/CE abroad). Pre-certified radio modules reduce this. **Needs a
   compliance review before the first commercial sensor.**

#### Lab adapter shortlist (5 Dec 2026)

| Gen | Adapter | Chipset / driver | Notes |
|---|---|---|---|
| Wi-Fi 6E | **ALFA AWUS036AXML** | MT7921AUN / `mt7921u` | First choice. Tri-band incl. 6 GHz, in-kernel since 5.18, widely documented |
| Wi-Fi 6E | ALFA AWUS036AXM, BrosTrend AXE3000, generic MT7921AU | same | Same chip, cheaper; check chipset, not brand |
| Wi-Fi 7 | **Netgear Nighthawk A9000** | MT7925U / `mt7925u` | Reported to pass monitor-mode tests. Max 160 MHz, no 320 MHz. Some units need re-plug after boot |
| Wi-Fi 7 | Netgear A8500 | MT7925 | USB ID added to kernel in 2026 — needs a recent kernel |
| Wi-Fi 7 (M.2) | MT7925 M.2 cards (e.g. AzureWave AW-EB600NF) | `mt7925e` | Good for an internal multi-radio mini-PC sensor |
| **Avoid for now** | MT7927 (Filogic 380) cards | `mt7925` + patches | 320 MHz, but driver support still landing in 2026 |
| Keep | MT7612U (existing) | `mt76x2u` | 5 GHz Wi-Fi 5 only — fine for legacy/beacon tests, not for HE/EHT analysis |

**Rule:** buy by chipset, verify with `iw list` (monitor in supported modes) and a
real capture before trusting any adapter.

#### Open questions

- **Quantum AP sensor-mode firmware.** As an OEM, the company could add a
  listen-only mode to Quantum APs — "Quantum sensors analyse any vendor's Wi-Fi."
  Large commercial upside, needs a firmware team. To raise with the PLM.
- Which OpenWrt-class PoE board to standardise on for production — price a
  2–3 radio option before committing.
- Exact certification route for a sold sensor.

> 🎓 **A sensor that can transmit is a security risk. A sensor that cannot
> transmit is an instrument.** The hopping RF-burst finding shows why "passive"
> has to be tested, not assumed — the same lesson as drop accounting: an
> instrument must be able to prove its own behaviour.

---

*New ADRs go here, and in the index above, until this file approaches the size of
its predecessors. See main file §3 rule 7.*
