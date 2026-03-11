"""YAML loading layer with Home Assistant include tag support.

Responsibilities:
- Parse YAML files with ruamel.yaml round-trip loader.
- Resolve Home Assistant include tags deterministically.
- Return loaded document objects with source provenance.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from ruamel.yaml import YAML
from ruamel.yaml.error import YAMLError
from ruamel.yaml.nodes import ScalarNode, SequenceNode


@dataclass
class LoadedDocument:
    source_file: Path
    parsed: Any


class YAMLLoaderError(RuntimeError):
    """Raised when YAML load or include resolution fails."""


class YAMLLoader:
    """Load and resolve Home Assistant YAML documents."""

    def __init__(self) -> None:
        self._file_stack: list[Path] = []
        self._documents_by_path: dict[Path, Any] = {}
        self._parse_cache: dict[Path, Any] = {}
        self._in_progress: set[Path] = set()

    def load_file(self, path: Path) -> LoadedDocument:
        """Load one YAML file with include resolution."""
        self._reset_state()
        resolved = path.expanduser().resolve()
        parsed = self._load_yaml_file(resolved)
        return LoadedDocument(source_file=resolved, parsed=parsed)

    def load(self, config_dir: Path) -> list[LoadedDocument]:
        """Load configuration.yaml from config_dir and all contributing documents."""
        self._reset_state()
        root_file = config_dir.expanduser().resolve() / "configuration.yaml"
        self._load_yaml_file(root_file)
        return [
            LoadedDocument(source_file=path, parsed=self._documents_by_path[path])
            for path in sorted(self._documents_by_path, key=lambda p: str(p))
        ]

    def _reset_state(self) -> None:
        self._file_stack.clear()
        self._documents_by_path.clear()
        self._parse_cache.clear()
        self._in_progress.clear()

    def _build_yaml_parser(self) -> YAML:
        yaml = YAML(typ="rt")
        yaml.constructor.add_constructor("!include", self._construct_include)
        yaml.constructor.add_constructor("!include_dir_merge_list", self._construct_include_dir_merge_list)
        yaml.constructor.add_constructor("!include_dir_merge_named", self._construct_include_dir_merge_named)
        yaml.constructor.add_constructor("!include_dir_named", self._construct_include_dir_named)
        yaml.constructor.add_constructor("!include_dir_list", self._construct_include_dir_list)
        yaml.constructor.add_constructor("!secret", self._construct_secret)
        yaml.constructor.add_constructor("!env_var", self._construct_env_var)
        return yaml

    def _load_yaml_file(self, path: Path) -> Any:
        if not path.exists():
            raise YAMLLoaderError(f"Missing YAML file: {path}")
        if not path.is_file():
            raise YAMLLoaderError(f"Expected file path but got: {path}")
        if path in self._parse_cache:
            return self._parse_cache[path]
        if path in self._in_progress:
            raise YAMLLoaderError(f"Circular include detected at: {path}")

        self._in_progress.add(path)
        self._file_stack.append(path)
        try:
            yaml = self._build_yaml_parser()
            with path.open("r", encoding="utf-8") as handle:
                parsed = yaml.load(handle)
        except YAMLError as exc:
            raise YAMLLoaderError(f"Malformed YAML in {path}: {exc}") from exc
        finally:
            self._file_stack.pop()
            self._in_progress.remove(path)

        self._parse_cache[path] = parsed
        self._documents_by_path[path] = parsed
        return parsed

    def _current_file(self) -> Path:
        if not self._file_stack:
            raise YAMLLoaderError("Internal loader error: include with empty file stack")
        return self._file_stack[-1]

    def _resolve_relative(self, relative_path: str) -> Path:
        return (self._current_file().parent / relative_path).resolve()

    def _iter_dir_files(self, dir_path: Path) -> list[Path]:
        if not dir_path.exists():
            raise YAMLLoaderError(f"Missing include directory: {dir_path}")
        if not dir_path.is_dir():
            raise YAMLLoaderError(f"Expected include directory but got: {dir_path}")
        return sorted([child for child in dir_path.iterdir() if child.is_file()], key=lambda p: p.name)

    def _node_scalar_value(self, node: Any) -> str:
        if not isinstance(node, ScalarNode):
            raise YAMLLoaderError(f"Expected scalar include argument in {self._current_file()}")
        return str(node.value)

    def _construct_include(self, _constructor: Any, node: Any) -> Any:
        include_path = self._resolve_relative(self._node_scalar_value(node))
        return self._load_yaml_file(include_path)

    def _construct_include_dir_merge_list(self, _constructor: Any, node: Any) -> list[Any]:
        dir_path = self._resolve_relative(self._node_scalar_value(node))
        merged: list[Any] = []
        for file_path in self._iter_dir_files(dir_path):
            payload = self._load_yaml_file(file_path)
            if not isinstance(payload, list):
                raise YAMLLoaderError(
                    f"!include_dir_merge_list expects list payloads, got {type(payload).__name__} in {file_path}"
                )
            merged.extend(payload)
        return merged

    def _construct_include_dir_list(self, _constructor: Any, node: Any) -> list[Any]:
        dir_path = self._resolve_relative(self._node_scalar_value(node))
        return [self._load_yaml_file(file_path) for file_path in self._iter_dir_files(dir_path)]

    def _construct_include_dir_merge_named(self, _constructor: Any, node: Any) -> dict[str, Any]:
        dir_path = self._resolve_relative(self._node_scalar_value(node))
        merged: dict[str, Any] = {}
        for file_path in self._iter_dir_files(dir_path):
            payload = self._load_yaml_file(file_path)
            if not isinstance(payload, dict):
                raise YAMLLoaderError(
                    f"!include_dir_merge_named expects mapping payloads, got {type(payload).__name__} in {file_path}"
                )
            merged.update(payload)
        return merged

    def _construct_include_dir_named(self, _constructor: Any, node: Any) -> dict[str, Any]:
        dir_path = self._resolve_relative(self._node_scalar_value(node))
        named: dict[str, Any] = {}
        for file_path in self._iter_dir_files(dir_path):
            key = file_path.stem
            if key in named:
                raise YAMLLoaderError(f"Duplicate include_dir_named key {key!r} in {dir_path}")
            named[key] = self._load_yaml_file(file_path)
        return named

    def _construct_secret(self, _constructor: Any, node: Any) -> str:
        secret_name = self._node_scalar_value(node)
        return f"__secret__:{secret_name}"

    def _construct_env_var(self, _constructor: Any, node: Any) -> str:
        if isinstance(node, ScalarNode):
            return f"__env_var__:{node.value}"
        if isinstance(node, SequenceNode):
            values = [str(child.value) for child in node.value]
            if not values:
                raise YAMLLoaderError(f"!env_var requires at least one argument in {self._current_file()}")
            if len(values) == 1:
                return f"__env_var__:{values[0]}"
            return f"__env_var__:{values[0]}|{values[1]}"
        raise YAMLLoaderError(f"Unsupported !env_var node type in {self._current_file()}")
