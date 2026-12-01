# na-agent — Deployment Tiers, Switch Requirements and Capture Fidelity

**Status:** living document · created 28 Nov 2026
**Decisions behind it:** ADR-38 (capture authorisation), ADR-48 (three-state
findings), ADR-49 (refusal floor rule 7), ADR-52 (plumbing vs permission)

This answers the question that started it: *"the agent VM sits on a switch in the
management VLAN — how can tcpdump run, and what does the switch port need?"*

---

## 1. The short answer

A switch port in the management VLAN gives the agent **SNMP, gNMI, sFlow, syslog
and API access**. That is most of the product.

It does **not** give packet capture of other VLANs. A port in access mode in VLAN
10 sees only VLAN 10 broadcast and multicast, plus unicast addressed to the agent
itself. That is how a switch is supposed to work.

So packet capture needs a **second interface** and a **switch-side change**. The
two jobs never share one NIC.

| | NIC 1 — management | NIC 2 — capture |
|---|---|---|
| VLAN | management | SPAN destination |
| IP address | yes | **none, ever** |
| Promiscuous | no | yes |
| Sends traffic | yes | **nothing at all** |
| Used for | SNMP, gNMI, sFlow, syslog, controller | pcap only |

> 🎓 **Why NIC 2 must have no IP address.** On Cisco and most vendors a SPAN
> *destination* port stops taking part in normal switching — incoming frames are
> dropped. An IP on that interface would not work, and the attempt would waste an
> afternoon. Separately, an interface with no IP and no DHCP client **cannot
> initiate anything**, which is what makes ADR-49 rule 7 provable rather than
> promised. Make the unsafe path impossible, not merely discouraged.

---

## 2. The three tiers

```
  TIER A  management VLAN only          ← most sites, most of the time
          SNMP · gNMI · sFlow/NetFlow · syslog · LLDP/CDP · ARP/CAM/FDB
          topology · utilisation · errors · drops · device health · prediction
          ≈ 70% of the product's value, zero switch changes beyond an access port

  TIER B  + wired packet capture        ← approval-gated (ADR-52)
          SPAN or TAP into NIC 2
          DHCP · DNS · ARP detail · TCP retransmits · MTU · application latency

  TIER C  + wireless monitoring         ← approval-gated (ADR-52)
          tri-band radios in monitor mode
          airtime · retries · beacon overhead · roaming · RF interference
```

**The 70% figure is an estimate, not a measurement.** Once Phase 3 findings exist,
count what fraction of real findings came from Tier A data and replace this number
with the real one. *Measure, do not declare.*

**Tiers B and C are plumbed once and used per incident.** The cabling, the SPAN
session and the sensor mounting go through change control one time. Each capture
after that needs only a per-incident approval, which is a tap on a phone (ADR-52).
Mixing those two things up is what makes packet capture take a week.

---

## 3. Switch configuration for Tier B

### 3.1 Cisco IOS / IOS-XE — local SPAN

```
monitor session 1 source vlan 20 both
monitor session 1 destination interface GigabitEthernet1/0/48 encapsulation replicate
```

Or mirror specific ports instead of a whole VLAN:

```
monitor session 1 source interface Gi1/0/1 - 4 both
monitor session 1 destination interface Gi1/0/48 encapsulation replicate
```

Check it:

```
show monitor session 1
```

### 3.2 The one keyword that matters: `encapsulation replicate`

Without it the switch **strips the 802.1Q tag** and drops L2 control frames.

| Without `encapsulation replicate` | With it |
|---|---|
| VLAN tag removed | VLAN tag preserved |
| CDP, LLDP, STP, VTP not mirrored | mirrored |
| You cannot tell which VLAN a frame came from | you can |

If you mirror four VLANs and the tags are gone, every frame looks alike and the
capture is close to useless for anything VLAN-specific. **Always include it.**

### 3.3 Juniper

```
forwarding-options {
    analyzer NA {
        input  { ingress { vlan v20; } egress { vlan v20; } }
        output { interface ge-0/0/47.0; }
    }
}
```

### 3.4 Aruba / HPE (AOS-CX)

```
mirror session 1
    source interface 1/1/1 both
    destination interface 1/1/48
    enable
```

### 3.5 Rules that apply to every vendor

- The destination port must be **at least as fast** as the mirrored traffic —
  preferably much faster. See §5.
- Most platforms allow only **two SPAN sessions**. Plan which you spend them on.
- VLAN-based SPAN (VSPAN) and port-based SPAN behave differently on some
  platforms; test on the customer's actual model, do not trust the data sheet.
- **Record the switch, port and VLAN scope with every capture.** This becomes the
  capture's scope metadata (§7).

---

## 4. Host configuration for the capture NIC

Run this once, at boot, on NIC 2. The order matters: bring the link up, then turn
off the offloads, then start capturing.

```bash
IF=ens19

# 1. No IP, no DHCP, no IPv6 autoconfiguration. It must send nothing.
ip link set "$IF" up
ip addr flush dev "$IF"
sysctl -w net.ipv6.conf.$IF.disable_ipv6=1
sysctl -w net.ipv6.conf.$IF.autoconf=0

# 2. See every frame, not just ours
ip link set "$IF" promisc on

# 3. Turn off every offload that rewrites what you capture
ethtool -K "$IF" gro off lro off tso off gso off rx-vlan-offload off

# 4. More room before the kernel starts dropping
ethtool -G "$IF" rx 4096          # ring buffer (may need a different max)
```

Also mark the interface unmanaged in NetworkManager, or it will helpfully put a
link-local address on it and start sending.

### Why each offload has to go

| Offload | What it does to your capture |
|---|---|
| **GRO / LRO** | Glues many real packets into one giant fake one. Destroys per-packet timing, retransmit counts, and any MSS or MTU analysis. |
| **rx-vlan-offload** | **Strips the VLAN tag before tcpdump sees it** — undoing the whole point of `encapsulation replicate`. |
| TSO / GSO | Transmit-side; harmless to disable and keeps the interface genuinely silent. |

> 🎓 This is the most common reason a capture "looks wrong for no reason". The
> switch did its job, the NIC quietly changed the evidence, and the analysis blames
> the network. **The agent should check these settings itself at capture start and
> refuse rather than produce a quietly wrong result** — ADR-48's third state.

---

## 5. SPAN oversubscription — the silent failure

Mirroring a 10 G uplink in **both** directions can produce up to 20 Gbps aimed at
the destination port. Into a 1 G port, the switch drops the excess **silently**.

The capture still opens. The analysis still runs. The numbers are wrong, and
nothing in the capture says so.

### The cross-check only this product can do

The agent holds **both** the SNMP byte counters and the capture, for the same
interface, over the same window:

```
  IF-MIB ifHCInOctets + ifHCOutOctets on the source port, over the window
  vs.
  bytes actually written to the capture file, over the same window

  captured  ≈  counted   →  the capture is complete
  captured  ≪  counted   →  SPAN dropped traffic — report UNAVAILABLE
```

Add the local drop counters as well: `dumpcap`'s own drop report,
`/sys/class/net/$IF/statistics/rx_dropped`, and `ethtool -S $IF`. Those catch
drops on the host; the SNMP comparison catches drops in the switch. **Both, because
they fail in different places.**

> 🎓 **A pure packet tool cannot do this** — it has no counters. A pure SNMP tool
> cannot do this — it has no capture. Holding both is what makes the check
> possible, and it turns the single most dangerous failure mode in packet analysis
> into a stated fact. Design it into the capture pipeline from the first version,
> not as a later improvement.

**Practical mitigations:** mirror one direction when that answers the question;
mirror specific ports rather than a whole VLAN; use a 10 G destination port; apply
a capture filter at the switch where the platform supports it; keep captures short
and targeted.

---

## 6. Virtualisation — where this quietly breaks

The agent is usually a VM. A hypervisor's virtual switch does its own filtering,
and that filtering will throw your mirrored traffic away without a word.

| Hypervisor | What goes wrong | What to do |
|---|---|---|
| **VMware vSphere** | The port group drops frames not addressed to the VM's MAC; VLAN tags are stripped | Set **Promiscuous Mode = Accept** on a **dedicated** port group (never the production one, or you flood every VM on it), and set that port group's **VLAN ID = 4095** to pass all tags. On a distributed switch, prefer a native **Port Mirroring** session. |
| **Proxmox (Linux bridge)** | The bridge learns MACs and will not forward known unicast to the VM's port | `bridge link set dev tapX flood on learning off`, physical NIC in promisc, bridge with no IP. Workable but fiddly — see the recommendation below. |
| **Hyper-V** | No true promiscuous mode on an external switch | Use the VM NIC **Port Mirroring** setting (source VM = Source, agent VM = Destination) for VM-to-VM traffic; for a physical SPAN feed use DDA passthrough. |
| **KVM / libvirt** | Same bridge behaviour as Proxmox | Same fix, or passthrough. |

### Recommendation: pass the physical NIC through to the agent VM

For a physical SPAN feed, **PCI passthrough** (VT-d / IOMMU) beats every bridge
workaround:

- The VM owns the real hardware, so no virtual switch can filter anything
- `ethtool -K` controls the **actual** NIC, so §4 genuinely takes effect
- Hardware timestamps and ring buffers behave as documented
- One sentence to put in a customer runbook instead of a page of bridge options

This is the recommended setup for the Proxmox lab and the default advice for
customers. Document the bridge workarounds as the fallback for sites that cannot
do passthrough.

---

## 7. Capture scope is recorded, not assumed

Every capture carries its scope, and **findings honour it** (ADR-48's `requires:`
gate):

```yaml
capture_scope:
  method: local_span               # local_span | rspan | erspan | tap | wireless_monitor
  switch: sw-core-01
  source: { vlan: [20], direction: both }
  destination_if: ens19
  vlan_tags_preserved: true        # encapsulation replicate confirmed
  offloads_disabled: true          # checked at start, not assumed
  snmp_cross_check: { counted_bytes: 48213119874, captured_bytes: 48209776112, ratio: 0.99993 }
  host_drops: 0
  started: 2026-11-28T14:02:11Z
  duration_s: 300
  authorisation_id: auth-7f3c91
```

A rule that needs VLAN 10 data, run against a capture that covered only VLAN 20,
reports **`unavailable` with the reason attached**. It does not quietly return
"nothing found", because "nothing found" and "could not look" are different
answers and conflating them is how a monitoring product loses trust.

---

## 8. Choosing a capture method

| Method | Fidelity | Cost | Use when |
|---|---|---|---|
| **Local SPAN** | good | a free port on that switch | the default for Tier B |
| **RSPAN** | good | a dedicated VLAN across trunks; consumes uplink bandwidth | the agent is not on the same switch |
| **ERSPAN** | good | GRE encapsulation the capture must strip; higher-end switches only | one central agent, several remote switches |
| **Physical TAP** | best — no switch CPU, no oversubscription | cabling, a maintenance window, per-link | a critical link worth doing properly |
| **sFlow / NetFlow** | sampled, not complete | almost nothing — always on | Tier A. Volumes, talkers, trends. **Cannot** analyse DHCP, DNS or ARP detail. |

**Start every investigation at Tier A.** sFlow and SNMP answer *where* and *how
much*. Escalate to capture only when the question is *why*, and then capture
narrowly: one VLAN, one direction, five minutes.

---

## 9. What to hand the customer's IT team

One page, before any capture is ever requested:

1. **Access port in the management VLAN** for NIC 1, and the one firewall line:
   *allow outbound TCP 443 to `controller.example.com`; no inbound rule required*
   (ADR-42, with `ss -ltn` as the proof)
2. **Read-only SNMPv3 credentials**, or a read-only API account — never write
   (ADR-54)
3. **A SPAN destination port** wired to NIC 2, configured once, left idle until a
   capture is approved
4. **Where the wireless sensor goes, if Tier C** — placement decides what can ever
   be seen, and the agent cannot fix a bad location (ADR-35)
5. **Who approves a capture**, and on what device the approval arrives (ADR-51
   Decision 4, ADR-52 Decision 2)

Items 1–3 are a one-time change request. After that, troubleshooting takes
minutes.

---

## 10. Open items

- **Replace the 70% estimate** with a measured figure once Phase 3 findings exist.
- **Confirm per-platform SPAN behaviour** on the models customers actually run,
  especially VSPAN versus port SPAN and the session limit.
- **Decide where the offload and scope checks live** — probably a capture
  pre-flight in the agent that writes `capture_scope` and can refuse.
- **Wireless Tier C needs its own document**: channel plan versus locked capture
  (ADR-24), sensor placement, and what a ceiling-mounted radio can and cannot say
  about a problem at a desk.
