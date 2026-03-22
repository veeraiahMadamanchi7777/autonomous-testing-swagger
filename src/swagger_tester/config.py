from __future__ import annotations
import os
import re
from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, Field


class EnvironmentConfig(BaseModel):
    base_url: str = "http://localhost:8080"
    auth_token: str = ""
    headers: dict[str, str] = Field(default_factory=dict)


class KarateConfig(BaseModel):
    jar_path: str = "karate/karate.jar"
    jar_version: str = "1.4.1"
    parallel_threads: int = 4


class SecurityConfig(BaseModel):
    sql_injection: bool = True
    xss: bool = True
    path_traversal: bool = True
    command_injection: bool = True
    oversized_inputs: bool = True
    null_injection: bool = True
    type_confusion: bool = True
    max_payload_length: int = 10000


class OutputConfig(BaseModel):
    features_dir: str = "output/features"
    reports_dir: str = "output/reports"
    report_formats: list[str] = Field(default_factory=lambda: ["html", "json"])
    feature_file_grouping: str = "tag"


class Config(BaseModel):
    test_types: list[str] = Field(default_factory=lambda: ["functional", "contract", "schema", "security", "auth"])
    output: OutputConfig = Field(default_factory=OutputConfig)
    karate: KarateConfig = Field(default_factory=KarateConfig)
    environments: dict[str, EnvironmentConfig] = Field(default_factory=lambda: {"local": EnvironmentConfig()})
    security: SecurityConfig = Field(default_factory=SecurityConfig)

    def env(self, name: str) -> EnvironmentConfig:
        return self.environments.get(name, EnvironmentConfig())


_ENV_VAR_PATTERN = re.compile(r"\$\{([^}]+)\}")


def _resolve_env_vars(value: Any) -> Any:
    if isinstance(value, str):
        def replacer(match: re.Match) -> str:
            return os.environ.get(match.group(1), match.group(0))
        return _ENV_VAR_PATTERN.sub(replacer, value)
    if isinstance(value, dict):
        return {k: _resolve_env_vars(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_resolve_env_vars(v) for v in value]
    return value


def load_config(path: str | Path | None = None) -> Config:
    if path is None:
        candidates = [Path(".swaggertester.yaml"), Path(".swaggertester.yml")]
        for c in candidates:
            if c.exists():
                path = c
                break

    if path is None or not Path(path).exists():
        return Config()

    raw = yaml.safe_load(Path(path).read_text(encoding="utf-8")) or {}
    raw = _resolve_env_vars(raw)
    return Config.model_validate(raw)
