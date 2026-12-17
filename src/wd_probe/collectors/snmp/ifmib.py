"""Turn raw SNMP walk results into typed snapshots (ADR-65).

A *snapshot* is "what the device said at one moment": uptime plus every
interface's counters and state. Two snapshots make a rate (see rates.py).

Pure functions only — no network, no pysnmp — so this is easy to test.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from wd_probe.collectors.snmp import oids


@dataclass(frozen=True)
class IfCounters:
    if_index: int
    name: str | None = None
    descr: str | None = None
    alias: str | None = None
    if_type: int | None = None
    admin_status: int | None = None
    oper_status: int | None = None
    last_change: int | None = None          # TimeTicks (1/100 s)
    speed_mbps: float | None = None
    # Traffic counters. `counter_bits` says which kind we got.
    counter_bits: int = 64
    in_octets: int | None = None
    out_octets: int | None = None
    in_ucast: int | None = None
    in_mcast: int | None = None
    in_bcast: int | None = None
    out_ucast: int | None = None
    out_mcast: int | None = None
    out_bcast: int | None = None
    # Error and drop counters — always 32-bit in IF-MIB / EtherLike.
    in_errors: int | None = None
    out_errors: int | None = None
    in_discards: int | None = None
    out_discards: int | None = None
    fcs_errors: int | None = None
    duplex_status: int | None = None
    discontinuity_time: int | None = None

    @property
    def label(self) -> str:
        return self.name or self.descr or f"ifIndex {self.if_index}"


@dataclass(frozen=True)
class DeviceSnapshot:
    ts: datetime                          # agent clock, UTC
    sys_uptime: int                       # device clock, TimeTicks
    sys_name: str | None = None
    sys_descr: str | None = None
    sys_object_id: str | None = None
    interfaces: dict[int, IfCounters] = field(default_factory=dict)


def column_values(walk: dict[str, Any], column_oid: str) -> dict[int, Any]:
    """{"<column>.5": v}  ->  {5: v}.   The ifIndex is the last number."""
    prefix = column_oid + "."
    out: dict[int, Any] = {}
    for oid, value in walk.items():
        if oid.startswith(prefix):
            suffix = oid[len(prefix):]
            if suffix.isdigit():           # ifTable rows have a single index
                out[int(suffix)] = value
    return out


def _int(v: Any) -> int | None:
    return v if isinstance(v, int) else None


def _str(v: Any) -> str | None:
    return v if isinstance(v, str) and v != "" else None


def build_snapshot(
    ts: datetime,
    system: dict[str, Any],
    columns: dict[str, dict[str, Any]],
) -> DeviceSnapshot:
    """Build a snapshot.

    system   — {"sys_uptime": 12345, "sys_name": "...", ...}
    columns  — {"hc_in_octets": {full_oid: value, ...}, ...}   one walk per field
    """
    if _int(system.get("sys_uptime")) is None:
        raise ValueError("sysUpTime missing — cannot compute rates without it")

    by_field: dict[str, dict[int, Any]] = {
        f: column_values(columns.get(f, {}), col)
        for f, col in oids.INTERFACE_COLUMNS.items()
    }

    # Every ifIndex seen in any identity/state column is an interface.
    indexes: set[int] = set()
    for f in ("descr", "name", "oper_status", "admin_status"):
        indexes |= set(by_field[f])

    interfaces: dict[int, IfCounters] = {}
    for i in sorted(indexes):
        g = {f: vals.get(i) for f, vals in by_field.items()}

        # Speed: ifHighSpeed (Mb/s) first. ifSpeed (b/s) saturates at
        # 4,294,967,295 — a 10G port would look like a 4.29G port.
        speed = None
        if _int(g["high_speed_mbps"]):
            speed = float(g["high_speed_mbps"])
        elif _int(g["speed_bps"]):
            speed = g["speed_bps"] / 1_000_000

        # Octets: 64-bit HC counters first, 32-bit only as a fallback.
        if _int(g["hc_in_octets"]) is not None:
            bits, in_oct, out_oct = 64, g["hc_in_octets"], g["hc_out_octets"]
        else:
            bits, in_oct, out_oct = 32, g["in_octets_32"], g["out_octets_32"]

        interfaces[i] = IfCounters(
            if_index=i,
            name=_str(g["name"]),
            descr=_str(g["descr"]),
            alias=_str(g["alias"]),
            if_type=_int(g["if_type"]),
            admin_status=_int(g["admin_status"]),
            oper_status=_int(g["oper_status"]),
            last_change=_int(g["last_change"]),
            speed_mbps=speed,
            counter_bits=bits,
            in_octets=_int(in_oct),
            out_octets=_int(out_oct),
            # Packet counters only exist in the HC table.
            in_ucast=_int(g["hc_in_ucast"]),
            in_mcast=_int(g["hc_in_mcast"]),
            in_bcast=_int(g["hc_in_bcast"]),
            out_ucast=_int(g["hc_out_ucast"]),
            out_mcast=_int(g["hc_out_mcast"]),
            out_bcast=_int(g["hc_out_bcast"]),
            in_errors=_int(g["in_errors"]),
            out_errors=_int(g["out_errors"]),
            in_discards=_int(g["in_discards"]),
            out_discards=_int(g["out_discards"]),
            fcs_errors=_int(g["fcs_errors"]),
            duplex_status=_int(g["duplex_status"]),
            discontinuity_time=_int(g["discontinuity_time"]),
        )

    return DeviceSnapshot(
        ts=ts,
        sys_uptime=system["sys_uptime"],
        sys_name=_str(system.get("sys_name")),
        sys_descr=_str(system.get("sys_descr")),
        sys_object_id=_str(system.get("sys_object_id")),
        interfaces=interfaces,
    )
