from __future__ import annotations
import json
from pathlib import Path
from typing import Any

import yaml

from ..models.endpoint import Endpoint
from .ref_resolver import RefResolver, RefResolutionError


class SpecLoadError(Exception):
    pass


class UnsupportedVersionError(Exception):
    pass


def load_file(path: str | Path) -> dict[str, Any]:
    p = Path(path)
    if not p.exists():
        raise SpecLoadError(f"Spec file not found: {path}")
    _MAX_SPEC_SIZE = 50 * 1024 * 1024  # 50 MB
    size = p.stat().st_size
    if size > _MAX_SPEC_SIZE:
        raise SpecLoadError(
            f"Spec file is too large ({size // (1024*1024)} MB). Maximum allowed is 50 MB."
        )
    text = p.read_text(encoding="utf-8")
    try:
        if p.suffix in (".yaml", ".yml"):
            raw = yaml.safe_load(text)
        else:
            raw = json.loads(text)
    except (yaml.YAMLError, json.JSONDecodeError) as e:
        raise SpecLoadError(f"Failed to parse spec file {path}: {e}")
    if not isinstance(raw, dict):
        raise SpecLoadError(f"Spec file must be a JSON/YAML object: {path}")
    return raw


def detect_version(raw: dict[str, Any]) -> str:
    if "swagger" in raw and str(raw["swagger"]).startswith("2"):
        return "2.0"
    if "openapi" in raw and str(raw["openapi"]).startswith("3"):
        return "3.x"
    raise UnsupportedVersionError(
        "Cannot detect OpenAPI version. Expected 'swagger: 2.0' or 'openapi: 3.x.x'."
    )


def parse(path: str | Path) -> list[Endpoint]:
    p = Path(path)
    raw = load_file(p)
    version = detect_version(raw)

    resolver = RefResolver(base_path=p.parent, base_spec=raw)
    resolved = resolver.resolve(raw)

    if version == "2.0":
        from .openapi2 import parse as parse_v2
        return parse_v2(resolved)
    else:
        from .openapi3 import parse as parse_v3
        return parse_v3(resolved)
