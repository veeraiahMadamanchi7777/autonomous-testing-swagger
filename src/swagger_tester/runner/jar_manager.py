from __future__ import annotations
import hashlib
from pathlib import Path

import requests
from rich.console import Console
from rich.progress import Progress

console = Console()

_BASE_URL = "https://github.com/karatelabs/karate/releases/download/v{version}/karate-{version}.jar"


def ensure_jar(jar_path: str | Path, version: str) -> Path:
    p = Path(jar_path)
    if p.exists():
        return p
    p.parent.mkdir(parents=True, exist_ok=True)
    url = _BASE_URL.format(version=version)
    console.print(f"[yellow]Downloading Karate JAR v{version}...[/yellow]")
    console.print(f"  URL: {url}")
    try:
        response = requests.get(url, stream=True, timeout=60)
        response.raise_for_status()
        total = int(response.headers.get("content-length", 0))
        with Progress() as progress:
            task = progress.add_task(f"Downloading karate-{version}.jar", total=total)
            with open(p, "wb") as f:
                for chunk in response.iter_content(chunk_size=8192):
                    f.write(chunk)
                    progress.advance(task, len(chunk))
        console.print(f"[green]✓[/green] Karate JAR saved to {p}")
    except Exception as e:
        raise RuntimeError(f"Failed to download Karate JAR: {e}\nManual download: {url}") from e
    return p
