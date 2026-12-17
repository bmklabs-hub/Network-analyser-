"""The SNMP client — the only file that imports pysnmp (ADR-65).

Everything above this file sees a small `SnmpClient` protocol that returns
plain Python values:  {"1.3.6.1.2.1.2.2.1.8.3": 1, ...}

Teacher note — why the protocol matters:
  * Tests use a FakeSnmpClient with a dict inside. No switch, no network.
  * If pysnmp ever has to be replaced, only this file changes.
  * This is the same "adapter" idea as RadioCollector in design v0.2.
"""

from __future__ import annotations

from typing import Any, Protocol, runtime_checkable

from wd_probe.collectors.snmp.config import SnmpTarget


class SnmpError(RuntimeError):
    """The device did not answer, or answered with an SNMP error."""


@runtime_checkable
class SnmpClient(Protocol):
    async def get(self, oids: list[str]) -> dict[str, Any]:
        """GET scalars. Missing objects are left out of the result."""
        ...

    async def walk(self, column_oid: str) -> dict[str, Any]:
        """Walk one column. Returns {full_oid: value}; empty if unsupported."""
        ...

    async def close(self) -> None: ...


def _oid_str(name: Any) -> str:
    """Numeric dotted OID, e.g. '1.3.6.1.2.1.2.2.1.8.3'. Never a MIB name."""
    oid = name.getOid() if hasattr(name, "getOid") else name
    return ".".join(str(x) for x in tuple(oid))


def _to_python(value: Any) -> Any:
    """Convert a pysnmp value to int / str. Returns None for 'no such ...'."""
    from pysnmp.proto import rfc1902, rfc1905

    if isinstance(value, (rfc1905.NoSuchObject, rfc1905.NoSuchInstance,
                          rfc1905.EndOfMibView)):
        return None
    if hasattr(value, "getOid"):        # pysnmp resolves OID values to a MIB name
        return _oid_str(value)
    if isinstance(value, rfc1902.ObjectIdentifier):
        return ".".join(str(x) for x in value.asTuple())   # numbers, not MIB names
    if isinstance(value, rfc1902.OctetString):
        raw = bytes(value)
        try:
            return raw.decode("utf-8").rstrip("\x00")
        except UnicodeDecodeError:
            return raw.hex(":")
    if isinstance(value, rfc1902.IpAddress):
        return value.prettyPrint()
    try:
        return int(value)          # Integer, Counter32/64, Gauge32, TimeTicks
    except (TypeError, ValueError):
        return value.prettyPrint()


class PysnmpClient:
    """SNMPv3 authPriv client built on pysnmp 7.x (asyncio)."""

    def __init__(self, target: SnmpTarget) -> None:
        self.target = target
        self._engine = None
        self._auth = None
        self._transport = None

    async def _setup(self) -> None:
        if self._engine is not None:
            return
        from pysnmp.hlapi.v3arch import asyncio as hl

        auth_map = {
            "sha": hl.usmHMACSHAAuthProtocol,
            "sha224": hl.usmHMAC128SHA224AuthProtocol,
            "sha256": hl.usmHMAC192SHA256AuthProtocol,
            "sha384": hl.usmHMAC256SHA384AuthProtocol,
            "sha512": hl.usmHMAC384SHA512AuthProtocol,
        }
        priv_map = {
            "aes128": hl.usmAesCfb128Protocol,
            "aes192": hl.usmAesCfb192Protocol,
            "aes256": hl.usmAesCfb256Protocol,
        }
        c = self.target.credentials
        self._engine = hl.SnmpEngine()
        self._auth = hl.UsmUserData(
            c.username,
            authKey=c.auth_key.get_secret_value(),
            privKey=c.priv_key.get_secret_value(),
            authProtocol=auth_map[c.auth_protocol],
            privProtocol=priv_map[c.priv_protocol],
        )
        self._transport = await hl.UdpTransportTarget.create(
            (self.target.host, self.target.port),
            timeout=self.target.timeout_s,
            retries=self.target.retries,
        )

    async def get(self, oids: list[str]) -> dict[str, Any]:
        await self._setup()
        from pysnmp.hlapi.v3arch import asyncio as hl

        err_ind, err_status, err_index, var_binds = await hl.get_cmd(
            self._engine, self._auth, self._transport, self._context(hl),
            *[hl.ObjectType(hl.ObjectIdentity(o)) for o in oids],
        )
        self._raise_on_error(err_ind, err_status, err_index)
        out: dict[str, Any] = {}
        for name, value in var_binds:
            v = _to_python(value)
            if v is not None:
                out[_oid_str(name)] = v
        return out

    async def walk(self, column_oid: str) -> dict[str, Any]:
        await self._setup()
        from pysnmp.hlapi.v3arch import asyncio as hl

        out: dict[str, Any] = {}
        prefix = column_oid + "."
        async for err_ind, err_status, err_index, var_binds in hl.bulk_walk_cmd(
            self._engine, self._auth, self._transport, self._context(hl),
            0, self.target.max_repetitions,
            hl.ObjectType(hl.ObjectIdentity(column_oid)),
            lexicographicMode=False,     # stop at the end of this column
        ):
            self._raise_on_error(err_ind, err_status, err_index)
            for name, value in var_binds:
                oid = _oid_str(name)
                if not oid.startswith(prefix):
                    return out
                v = _to_python(value)
                if v is not None:
                    out[oid] = v
        return out

    def _context(self, hl):
        return hl.ContextData(contextName=self.target.context_name)

    def _raise_on_error(self, err_ind: Any, err_status: Any, err_index: Any) -> None:
        if err_ind:
            # e.g. "No SNMP response received before timeout",
            #      "Wrong SNMP PDU digest" (wrong auth key), "unknownUserName"
            raise SnmpError(f"{self.target.name}: {err_ind}")
        if err_status:
            raise SnmpError(
                f"{self.target.name}: {err_status.prettyPrint()} at index {err_index}"
            )

    async def close(self) -> None:
        if self._engine is not None:
            self._engine.close_dispatcher()
            self._engine = None
