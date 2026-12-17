"""Two snapshots -> one interval sample per interface (ADR-65 counter rules).

This is the file where silent bugs live in every SNMP tool, so each rule
from ADR-65 is a small named function with its own test.

    Rule 1  prefer 64-bit counters               (ifmib.py chooses)
    Rule 2  one 32-bit wrap is corrected;        counter_delta()
            a 64-bit counter going down is a reset
    Rule 3  device reboot -> all unavailable     interval_samples()
    Rule 4  interface counter reset -> that one  interval_samples()
    Rule 5  time comes from sysUpTime            interval_seconds()
    Rule 6  first poll -> state only             interval_samples(prev=None)
    Rule 7  unavailable is never zero            None, with a reason
    Rule 8  unsupported column -> null           None passes straight through
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any

from wd_probe.collectors.snmp.ifmib import DeviceSnapshot, IfCounters
from wd_probe.collectors.snmp.oids import ADMIN_OPER_STATUS, DUPLEX_STATUS

WRAP_32 = 2**32
TICKS_PER_SECOND = 100

# Reasons a rate is unavailable. Rules read these, so keep them stable.
FIRST_POLL = "first_poll"
DEVICE_REBOOTED = "device_rebooted"
COUNTERS_RESET = "counters_reset"
BAD_INTERVAL = "bad_interval"


def counter_delta(prev: int | None, cur: int | None, bits: int) -> int | None:
    """How much a counter grew between two readings.  None = cannot know.

    Teacher note — the odometer again. A 32-bit counter is a 10-digit
    odometer that rolls over to zero. If the new reading is smaller, it
    rolled over ONCE (we poll fast enough that twice is unlikely), so add
    the size of the dial. A 64-bit counter never rolls over in practice
    (about 4,600 years at 1 Tb/s), so a smaller reading means someone reset
    it — and the honest answer is "I don't know", not a huge number.
    """
    if prev is None or cur is None:
        return None
    if cur >= prev:
        return cur - prev
    if bits == 32:
        return cur + WRAP_32 - prev
    return None


def interval_seconds(prev: DeviceSnapshot, cur: DeviceSnapshot) -> float | None:
    """Seconds between two polls, measured on the DEVICE's clock.

    If our poll was delayed 3 s by a slow switch, the agent clock would say
    63 s while the counters really cover 60 s — a 5% error in every rate.
    sysUpTime is stamped by the same box that counts the packets.

    sysUpTime itself is a 32-bit counter of 1/100 s and wraps after about
    497 days. That case is corrected the same way as any 32-bit wrap.
    """
    ticks = counter_delta(prev.sys_uptime, cur.sys_uptime, 32)
    if ticks is None or ticks == 0:
        return None
    seconds = ticks / TICKS_PER_SECOND
    wall = (cur.ts - prev.ts).total_seconds()
    # A "wrap" that implies far more time than really passed was a reboot.
    if wall > 0 and seconds > wall * 2 + 60:
        return None
    return seconds


def device_rebooted(prev: DeviceSnapshot, cur: DeviceSnapshot) -> bool:
    if cur.sys_uptime >= prev.sys_uptime:
        return False
    return interval_seconds(prev, cur) is None


@dataclass
class IfInterval:
    """One interface, one poll interval. Becomes an IF_SAMPLE envelope payload."""
    if_index: int
    name: str
    descr: str | None
    alias: str | None
    if_type: int | None
    admin_status: str | None
    oper_status: str | None
    oper_changed: bool | None          # ifLastChange moved since last poll
    speed_mbps: float | None
    duplex: str | None
    counter_bits: int

    rates_status: str = "ok"           # "ok" | "unavailable"   (ADR-48)
    unavailable_reason: str | None = None
    interval_s: float | None = None

    in_bps: float | None = None
    out_bps: float | None = None
    in_util_pct: float | None = None
    out_util_pct: float | None = None
    in_ucast_pps: float | None = None
    in_mcast_pps: float | None = None
    in_bcast_pps: float | None = None
    out_ucast_pps: float | None = None
    out_mcast_pps: float | None = None
    out_bcast_pps: float | None = None

    # Counts FOR THIS INTERVAL, not rates. Rule D1 sums them over 15 minutes.
    in_errors: int | None = None
    out_errors: int | None = None
    in_discards: int | None = None
    out_discards: int | None = None
    fcs_errors: int | None = None

    def to_payload(self) -> dict[str, Any]:
        return asdict(self)


def _state(i: IfCounters, prev: IfCounters | None) -> IfInterval:
    oper_changed = None
    if prev is not None and prev.last_change is not None and i.last_change is not None:
        oper_changed = i.last_change != prev.last_change
    return IfInterval(
        if_index=i.if_index,
        name=i.label,
        descr=i.descr,
        alias=i.alias,
        if_type=i.if_type,
        admin_status=ADMIN_OPER_STATUS.get(i.admin_status) if i.admin_status else None,
        oper_status=ADMIN_OPER_STATUS.get(i.oper_status) if i.oper_status else None,
        oper_changed=oper_changed,
        speed_mbps=i.speed_mbps,
        duplex=DUPLEX_STATUS.get(i.duplex_status) if i.duplex_status else None,
        counter_bits=i.counter_bits,
    )


def _unavailable(s: IfInterval, reason: str) -> IfInterval:
    s.rates_status = "unavailable"
    s.unavailable_reason = reason
    return s


def _rate(delta: int | None, seconds: float, scale: float = 1.0) -> float | None:
    return None if delta is None else round(delta * scale / seconds, 3)


def _util(bps: float | None, speed_mbps: float | None) -> float | None:
    if bps is None or not speed_mbps:
        return None      # speed 0 or unknown: utilisation is unknown, not 0%
    return round(min(100.0, 100.0 * bps / (speed_mbps * 1_000_000)), 3)


def interval_samples(
    prev: DeviceSnapshot | None, cur: DeviceSnapshot
) -> list[IfInterval]:
    """One IfInterval per interface in `cur`."""
    out: list[IfInterval] = []

    if prev is None:
        return [_unavailable(_state(i, None), FIRST_POLL) for i in cur.interfaces.values()]

    if device_rebooted(prev, cur):
        return [_unavailable(_state(i, None), DEVICE_REBOOTED)
                for i in cur.interfaces.values()]

    seconds = interval_seconds(prev, cur)

    for idx, i in cur.interfaces.items():
        p = prev.interfaces.get(idx)
        s = _state(i, p)

        if p is None:                         # interface appeared (new module)
            out.append(_unavailable(s, FIRST_POLL))
            continue
        if seconds is None:
            out.append(_unavailable(s, BAD_INTERVAL))
            continue
        if (i.discontinuity_time is not None and p.discontinuity_time is not None
                and i.discontinuity_time != p.discontinuity_time):
            out.append(_unavailable(s, COUNTERS_RESET))
            continue
        if i.counter_bits != p.counter_bits:  # HC column vanished or appeared
            out.append(_unavailable(s, COUNTERS_RESET))
            continue

        bits = i.counter_bits
        in_oct = counter_delta(p.in_octets, i.in_octets, bits)
        out_oct = counter_delta(p.out_octets, i.out_octets, bits)
        if bits == 64 and (
            (p.in_octets is not None and i.in_octets is not None and in_oct is None)
            or (p.out_octets is not None and i.out_octets is not None and out_oct is None)
        ):
            # A 64-bit counter went down with no discontinuity marker:
            # still a reset (rule 2). Some devices never set the marker.
            out.append(_unavailable(s, COUNTERS_RESET))
            continue

        s.interval_s = round(seconds, 2)
        s.in_bps = _rate(in_oct, seconds, 8)
        s.out_bps = _rate(out_oct, seconds, 8)
        s.in_util_pct = _util(s.in_bps, i.speed_mbps)
        s.out_util_pct = _util(s.out_bps, i.speed_mbps)
        s.in_ucast_pps = _rate(counter_delta(p.in_ucast, i.in_ucast, 64), seconds)
        s.in_mcast_pps = _rate(counter_delta(p.in_mcast, i.in_mcast, 64), seconds)
        s.in_bcast_pps = _rate(counter_delta(p.in_bcast, i.in_bcast, 64), seconds)
        s.out_ucast_pps = _rate(counter_delta(p.out_ucast, i.out_ucast, 64), seconds)
        s.out_mcast_pps = _rate(counter_delta(p.out_mcast, i.out_mcast, 64), seconds)
        s.out_bcast_pps = _rate(counter_delta(p.out_bcast, i.out_bcast, 64), seconds)
        s.in_errors = counter_delta(p.in_errors, i.in_errors, 32)
        s.out_errors = counter_delta(p.out_errors, i.out_errors, 32)
        s.in_discards = counter_delta(p.in_discards, i.in_discards, 32)
        s.out_discards = counter_delta(p.out_discards, i.out_discards, 32)
        s.fcs_errors = counter_delta(p.fcs_errors, i.fcs_errors, 32)
        out.append(s)

    return out
