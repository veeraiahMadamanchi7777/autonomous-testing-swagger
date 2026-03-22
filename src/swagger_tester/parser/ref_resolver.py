from __future__ import annotations
import json
import re
from pathlib import Path
from typing import Any

import requests
import yaml


class RefResolutionError(Exception):
    pass


class RefResolver:
    def __init__(self, base_path: Path, base_spec: dict[str, Any]) -> None:
        self._base_path = base_path
        self._base_spec = base_spec
        self._cache: dict[str, Any] = {}
        self._resolving: set[str] = set()

    def resolve(self, spec: Any) -> Any:
        if isinstance(spec, dict):
            if "$ref" in spec:
                return self._resolve_ref(spec["$ref"])
            return {k: self.resolve(v) for k, v in spec.items()}
        if isinstance(spec, list):
            return [self.resolve(item) for item in spec]
        return spec

    def _resolve_ref(self, ref: str) -> Any:
        if ref in self._resolving:
            return {"type": "object", "_circular_ref": ref}
        if ref in self._cache:
            return self._cache[ref]

        self._resolving.add(ref)
        try:
            resolved = self._fetch_ref(ref)
            resolved = self.resolve(resolved)
            self._cache[ref] = resolved
            return resolved
        finally:
            self._resolving.discard(ref)

    def _fetch_ref(self, ref: str) -> Any:
        if ref.startswith("#"):
            return self._resolve_local(ref)
        if ref.startswith("http://") or ref.startswith("https://"):
            return self._resolve_remote(ref)
        return self._resolve_file(ref)

    def _resolve_local(self, ref: str) -> Any:
        parts = ref.lstrip("#/").split("/")
        node: Any = self._base_spec
        for part in parts:
            part = part.replace("~1", "/").replace("~0", "~")
            if isinstance(node, dict) and part in node:
                node = node[part]
            else:
                raise RefResolutionError(f"Cannot resolve local $ref: {ref}")
        return node

    def _resolve_remote(self, ref: str) -> Any:
        url, fragment = (ref.split("#", 1) + [""])[:2]
        if url not in self._cache:
            try:
                resp = requests.get(url, timeout=10)
                resp.raise_for_status()
                self._cache[url] = yaml.safe_load(resp.text)
            except Exception as e:
                raise RefResolutionError(f"Failed to fetch remote $ref {url}: {e}")
        doc = self._cache[url]
        if fragment:
            return self._resolve_in_doc(doc, "#" + fragment)
        return doc

    def _resolve_file(self, ref: str) -> Any:
        file_part, fragment = (ref.split("#", 1) + [""])[:2]
        file_path = (self._base_path / file_part).resolve()
        try:
            file_path.relative_to(self._base_path.resolve())
        except ValueError:
            raise RefResolutionError(
                f"Security: $ref '{ref}' resolves outside the spec directory. "
                "Path traversal is not permitted."
            )
        key = str(file_path)
        if key not in self._cache:
            if not file_path.exists():
                raise RefResolutionError(f"File $ref not found: {file_path}")
            text = file_path.read_text(encoding="utf-8")
            self._cache[key] = yaml.safe_load(text) if file_path.suffix in (".yaml", ".yml") else json.loads(text)
        doc = self._cache[key]
        if fragment:
            return self._resolve_in_doc(doc, "#" + fragment)
        return doc

    def _resolve_in_doc(self, doc: Any, fragment: str) -> Any:
        parts = fragment.lstrip("#/").split("/")
        node = doc
        for part in parts:
            part = part.replace("~1", "/").replace("~0", "~")
            if isinstance(node, dict) and part in node:
                node = node[part]
            else:
                raise RefResolutionError(f"Cannot resolve fragment {fragment}")
        return node
