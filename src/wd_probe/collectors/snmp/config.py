"""SNMP targets and SNMPv3 credentials (ADR-65).

The config file says WHICH environment variable holds a key. It never holds
the key itself. So the file is safe to commit, copy and show in a support
bundle, and the secret lives only where the agent runs.

Example: config/snmp-targets.example.toml
"""

from __future__ import annotations

import os
import tomllib
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field, SecretStr, field_validator

AuthProtocol = Literal["sha", "sha224", "sha256", "sha384", "sha512"]
PrivProtocol = Literal["aes128", "aes192", "aes256"]


class ConfigError(ValueError):
    """The targets file or the environment is wrong. Message says how to fix it."""


class SnmpV3Credentials(BaseModel):
    """authPriv only. MD5 and DES are not in the allowed lists on purpose."""
    username: str
    auth_protocol: AuthProtocol = "sha256"
    priv_protocol: PrivProtocol = "aes128"
    auth_key: SecretStr          # SecretStr prints as '**********' in logs
    priv_key: SecretStr

    @field_validator("auth_key", "priv_key")
    @classmethod
    def _min_length(cls, v: SecretStr) -> SecretStr:
        # RFC 3414: a USM password must be at least 8 characters.
        if len(v.get_secret_value()) < 8:
            raise ValueError("SNMPv3 keys must be at least 8 characters (RFC 3414)")
        return v


class SnmpTarget(BaseModel):
    name: str                                 # friendly name, e.g. "lab-sw1"
    host: str
    port: int = 161
    site_id: str = "lab"
    credentials: SnmpV3Credentials
    # SNMPv3 context. Empty for most devices. Some use it to pick a VLAN or
    # VRF (Cisco BRIDGE-MIB per VLAN), and the lab simulator needs "public".
    context_name: str = ""
    poll_interval_s: int = Field(default=60, ge=10)
    timeout_s: float = Field(default=5.0, gt=0)
    retries: int = Field(default=2, ge=0)
    max_repetitions: int = Field(default=25, ge=1, le=100)


def _secret_from_env(var: str, target: str, what: str) -> str:
    value = os.environ.get(var)
    if not value:
        raise ConfigError(
            f"target '{target}': {what} is read from environment variable "
            f"{var}, which is not set. Example:  export {var}='...'"
        )
    return value


def load_targets(path: Path | str) -> list[SnmpTarget]:
    """Read a TOML targets file and resolve keys from the environment."""
    path = Path(path).expanduser()
    if not path.exists():
        raise ConfigError(f"targets file not found: {path}")
    data = tomllib.loads(path.read_text())

    defaults = data.get("defaults", {})
    raw_targets = data.get("target", [])
    if not raw_targets:
        raise ConfigError(f"{path}: no [[target]] entries")

    targets: list[SnmpTarget] = []
    for raw in raw_targets:
        raw = {**defaults, **raw}
        name = raw.get("name", raw.get("host", "?"))

        if raw.get("version", "v3") != "v3":
            raise ConfigError(f"target '{name}': only SNMPv3 is supported (ADR-65)")
        for forbidden in ("auth_key", "priv_key", "community"):
            if forbidden in raw:
                raise ConfigError(
                    f"target '{name}': '{forbidden}' must not be written in the file. "
                    f"Use '{forbidden}_env' to name an environment variable instead."
                )
        for needed in ("username", "auth_key_env", "priv_key_env"):
            if needed not in raw:
                raise ConfigError(f"target '{name}': missing '{needed}'")

        creds = SnmpV3Credentials(
            username=raw["username"],
            auth_protocol=raw.get("auth_protocol", "sha256"),
            priv_protocol=raw.get("priv_protocol", "aes128"),
            auth_key=_secret_from_env(raw["auth_key_env"], name, "auth key"),
            priv_key=_secret_from_env(raw["priv_key_env"], name, "privacy key"),
        )
        fields = {k: raw[k] for k in SnmpTarget.model_fields if k in raw and k != "credentials"}
        targets.append(SnmpTarget(credentials=creds, **fields))

    names = [t.name for t in targets]
    if len(names) != len(set(names)):
        raise ConfigError(f"{path}: target names must be unique, got {names}")
    return targets
