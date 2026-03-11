"""Configuration and scan context models for threadline."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal


@dataclass
class ScanError:
    severity: Literal["warning", "error"]
    message: str
    file_path: Path | None = None
    line: int | None = None


@dataclass
class ScanConfig:
    config_dir: Path
    registry_path: Path | None = None
    verbose: bool = False
    quiet: bool = False
    output_format: Literal["terminal", "json", "csv"] = "terminal"

    def resolved_config_dir(self) -> Path:
        return self.config_dir.expanduser().resolve()

    def resolved_registry_path(self) -> Path:
        if self.registry_path is not None:
            return self.registry_path.expanduser().resolve()
        return self.resolved_config_dir() / ".storage" / "core.entity_registry"


@dataclass
class ScanContext:
    config: ScanConfig
    errors: list[ScanError] = field(default_factory=list)
