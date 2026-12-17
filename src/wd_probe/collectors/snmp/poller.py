"""The polling loop (ADR-65).

For each target, every poll_interval_s:
    1. GET the system scalars, walk each interface column  -> snapshot
    2. compare with the previous snapshot                  -> IfInterval list
    3. write Envelopes to the sink: one IF_SAMPLE per interface,
       plus one SNMP_DEVICE_POLL saying whether the poll worked

The sink is passed in (today: the SQLite Spool; later: PostgreSQL store).
The poller never imports a database — ADR-61, layer L2.
"""

from __future__ import annotations

import asyncio
import hashlib
import logging
import time
from collections.abc import Callable, Iterable
from datetime import datetime, timezone
from typing import Protocol

from wd_probe.collectors.snmp import oids
from wd_probe.collectors.snmp.client import PysnmpClient, SnmpClient, SnmpError
from wd_probe.collectors.snmp.config import SnmpTarget
from wd_probe.collectors.snmp.ifmib import DeviceSnapshot, build_snapshot
from wd_probe.collectors.snmp.rates import interval_samples
from wd_probe.contracts import (
    CaptureKind,
    CapturePoint,
    CaptureSession,
    Envelope,
    SampleType,
)

log = logging.getLogger("wd_probe.snmp")


class EnvelopeSink(Protocol):
    """What the poller needs from a store. The existing Spool already fits."""
    def save_session(self, s: CaptureSession) -> None: ...
    def add_many(self, envelopes: Iterable[Envelope], batch: int = 500) -> int: ...


ClientFactory = Callable[[SnmpTarget], SnmpClient]


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


async def take_snapshot(client: SnmpClient) -> DeviceSnapshot:
    """One full poll of one device. Columns are walked one after another,
    not in parallel, to keep the load on the switch CPU low."""
    ts = _utcnow()
    raw = await client.get(list(oids.SYSTEM_SCALARS.values()))
    system = {f: raw.get(oid) for f, oid in oids.SYSTEM_SCALARS.items()}
    columns = {}
    for field, column_oid in oids.INTERFACE_COLUMNS.items():
        columns[field] = await client.walk(column_oid)
    return build_snapshot(ts, system, columns)


class TargetPoller:
    """Polls one device. Keeps the previous snapshot in memory."""

    def __init__(self, target: SnmpTarget, client: SnmpClient, sink: EnvelopeSink) -> None:
        self.target = target
        self.client = client
        self.sink = sink
        self.prev: DeviceSnapshot | None = None
        self.session = CaptureSession(
            capture_point=CapturePoint(
                id=f"snmp-{target.name}",
                kind=CaptureKind.SNMP_POLL,
                site_id=target.site_id,
                description=f"SNMPv3 poll of {target.name} ({target.host})",
            ),
            notes="ADR-65 SNMP collector",
        )
        sink.save_session(self.session)

    def _env(self, sample_type: SampleType, ts: datetime, payload: dict) -> Envelope:
        return Envelope(
            session_id=self.session.id,
            capture_point_id=self.session.capture_point.id,
            sample_type=sample_type,
            ts=ts,
            payload=payload,
        )

    async def poll_once(self) -> int:
        """Poll, write samples, return how many envelopes were written."""
        started = time.monotonic()
        try:
            snap = await take_snapshot(self.client)
        except (SnmpError, ValueError, OSError) as exc:
            # The device did not answer. Say so — IF-01 needs to tell
            # "port down" apart from "we could not ask".
            log.warning("poll failed: %s", exc)
            env = self._env(SampleType.SNMP_DEVICE_POLL, _utcnow(), {
                "target": self.target.name,
                "host": self.target.host,
                "reachable": False,
                "error": str(exc),
                "poll_ms": round((time.monotonic() - started) * 1000),
            })
            return self.sink.add_many([env])

        intervals = interval_samples(self.prev, snap)
        self.prev = snap

        envs = [self._env(SampleType.IF_SAMPLE, snap.ts,
                          {"target": self.target.name, **iv.to_payload()})
                for iv in intervals]
        envs.append(self._env(SampleType.SNMP_DEVICE_POLL, snap.ts, {
            "target": self.target.name,
            "host": self.target.host,
            "reachable": True,
            "error": None,
            "poll_ms": round((time.monotonic() - started) * 1000),
            "sys_name": snap.sys_name,
            "sys_object_id": snap.sys_object_id,
            "sys_descr": snap.sys_descr,
            "sys_uptime_s": snap.sys_uptime / 100,
            "interface_count": len(snap.interfaces),
        }))
        written = self.sink.add_many(envs)
        log.info("%s: %d interfaces, %d samples written", self.target.name,
                 len(snap.interfaces), written)
        return written

    async def run(self, stop: asyncio.Event, once: bool = False) -> None:
        # Start offset: spread devices across the interval so that 50 switches
        # are not all asked at the same second. Stable per name.
        offset = int(hashlib.sha1(self.target.name.encode()).hexdigest(), 16) % max(
            1, self.target.poll_interval_s // 2)
        if not once and offset:
            try:
                await asyncio.wait_for(stop.wait(), timeout=offset)
                return
            except TimeoutError:
                pass
        while not stop.is_set():
            cycle_start = time.monotonic()
            await self.poll_once()
            if once:
                return
            sleep_for = max(0.0, self.target.poll_interval_s
                            - (time.monotonic() - cycle_start))
            try:
                await asyncio.wait_for(stop.wait(), timeout=sleep_for)
            except TimeoutError:
                pass


async def run_pollers(
    targets: list[SnmpTarget],
    sink: EnvelopeSink,
    *,
    once: bool = False,
    client_factory: ClientFactory = PysnmpClient,
    stop: asyncio.Event | None = None,
) -> None:
    """Poll every target until `stop` is set (or one round, with once=True)."""
    stop = stop or asyncio.Event()
    pollers = [TargetPoller(t, client_factory(t), sink) for t in targets]
    try:
        await asyncio.gather(*(p.run(stop, once=once) for p in pollers))
    finally:
        for p in pollers:
            await p.client.close()
