"""Turn compiled ABI JSON into function selectors and event topics."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, Iterable, Iterator, List, Optional, Sequence

from .keccak import keccak256

FUNCTION = "function"
EVENT = "event"


class AbiError(ValueError):
    """Raised when a file cannot be read or does not look like an ABI list."""


@dataclass(frozen=True)
class AbiEntry:
    """One function or event together with the hash of its signature."""

    kind: str
    name: str
    signature: str
    digest: str

    @property
    def selector(self) -> str:
        return "0x" + self.digest[:8]

    @property
    def topic(self) -> str:
        return "0x" + self.digest

    def to_dict(self) -> Dict[str, str]:
        payload = {"kind": self.kind, "name": self.name, "signature": self.signature}
        if self.kind == EVENT:
            payload["topic"] = self.topic
        else:
            payload["selector"] = self.selector
        return payload


def canonical_type(param: Dict[str, Any]) -> str:
    """Expand tuple components into the form used inside a signature."""
    type_name = param.get("type", "")
    if not type_name.startswith("tuple"):
        return type_name
    inner = ",".join(canonical_type(component) for component in param.get("components", []))
    return "({}){}".format(inner, type_name[len("tuple"):])


def canonical_signature(name: str, inputs: Sequence[Dict[str, Any]]) -> str:
    return "{}({})".format(name, ",".join(canonical_type(item) for item in inputs))


def digest(signature: str) -> str:
    return keccak256(signature.encode("utf-8")).hex()


def entry_from_item(item: Dict[str, Any]) -> Optional[AbiEntry]:
    kind = item.get("type")
    if kind not in (FUNCTION, EVENT):
        return None
    name = item.get("name")
    if not name:
        return None
    signature = canonical_signature(name, item.get("inputs", []))
    return AbiEntry(kind=kind, name=name, signature=signature, digest=digest(signature))


def iter_entries(abi: Iterable[Dict[str, Any]]) -> Iterator[AbiEntry]:
    for item in abi:
        entry = entry_from_item(item)
        if entry is not None:
            yield entry


def parse_abi(payload: Any) -> List[AbiEntry]:
    if not isinstance(payload, list):
        raise AbiError("ABI JSON must be a list of entries")
    return list(iter_entries(payload))


def load_abi(path: Path) -> List[AbiEntry]:
    try:
        text = Path(path).read_text(encoding="utf-8")
    except OSError as exc:
        raise AbiError("cannot read {}: {}".format(path, exc.strerror or exc)) from exc
    try:
        payload = json.loads(text)
    except json.JSONDecodeError as exc:
        raise AbiError("invalid JSON in {}: {}".format(path, exc.msg)) from exc
    return parse_abi(payload)


def select_entries(
    entries: Iterable[AbiEntry],
    functions: bool = True,
    events: bool = True,
    name: Optional[str] = None,
) -> List[AbiEntry]:
    """Keep entries of the requested kinds whose name contains ``name``."""
    needle = name.lower() if name else None
    wanted = []
    for entry in entries:
        if entry.kind == FUNCTION and not functions:
            continue
        if entry.kind == EVENT and not events:
            continue
        if needle and needle not in entry.name.lower():
            continue
        wanted.append(entry)
    return wanted
