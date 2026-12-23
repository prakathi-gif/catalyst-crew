"""Load config/sources.toml into typed records."""
from __future__ import annotations

import tomllib
from dataclasses import dataclass
from pathlib import Path

from . import ROOT

CONFIG = ROOT / "config" / "sources.toml"


@dataclass(frozen=True)
class Source:
    topic: str
    payer: str
    url: str
    role: str = "policy"
    note: str | None = None
    # A page the team saved by hand in a browser (for sites that refuse automated
    # clients). Path relative to data/manual/. The file must contain `url`.
    manual_file: str | None = None

    @property
    def source_id(self) -> str:
        return f"{self.topic}|{self.payer}|{self.role}"


@dataclass(frozen=True)
class Config:
    topics: dict[str, str]
    sources: list[Source]
    license_gated: list[dict]


def load(path: Path = CONFIG) -> Config:
    raw = tomllib.loads(path.read_text(encoding="utf-8"))
    sources = [Source(**s) for s in raw.get("source", [])]
    ids = [s.source_id for s in sources]
    dupes = {i for i in ids if ids.count(i) > 1}
    if dupes:
        raise ValueError(f"duplicate source ids: {sorted(dupes)}")
    unknown = {s.topic for s in sources} - set(raw["topics"])
    if unknown:
        raise ValueError(f"sources reference unknown topics: {sorted(unknown)}")
    return Config(raw["topics"], sources, raw.get("license_gated", []))
