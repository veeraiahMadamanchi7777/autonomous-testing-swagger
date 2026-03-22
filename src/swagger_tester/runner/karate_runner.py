from __future__ import annotations
import os
import shutil
import subprocess
from pathlib import Path

from rich.console import Console

from .jar_manager import ensure_jar

console = Console()


def _check_java() -> None:
    if not shutil.which("java"):
        raise RuntimeError(
            "Java not found on PATH. Install Java 11+ and ensure 'java' is accessible.\n"
            "  macOS:  brew install openjdk\n"
            "  Ubuntu: sudo apt install openjdk-17-jdk\n"
            "  Windows: https://adoptium.net"
        )


def run_karate(
    features_dir: str,
    reports_dir: str,
    threads: int = 4,
    env: str = "local",
    base_url: str = "",
    auth_token: str = "",
    jar_path: str = "karate/karate.jar",
    jar_version: str = "1.4.1",
) -> int:
    try:
        _check_java()
    except RuntimeError as e:
        console.print(f"[red]✗ {e}[/red]")
        return 4

    try:
        jar = ensure_jar(jar_path, jar_version)
    except RuntimeError as e:
        console.print(f"[red]✗ {e}[/red]")
        return 4

    Path(reports_dir).mkdir(parents=True, exist_ok=True)

    cmd = [
        "java",
        f"-DBASE_URL={base_url}",
        f"-DAUTH_TOKEN={auth_token}",
        "-jar", str(jar),
        features_dir,
        "--output", reports_dir,
        "--threads", str(threads),
        "-e", env,
    ]

    env_vars = os.environ.copy()
    env_vars["KARATE_ENV"] = env
    env_vars["BASE_URL"] = base_url
    env_vars["AUTH_TOKEN"] = auth_token

    console.rule("[bold]Running Karate Tests[/bold]")
    console.print(f"  Command: [dim]{' '.join(cmd)}[/dim]\n")

    process = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, env=env_vars)
    assert process.stdout is not None
    for line in process.stdout:
        console.print(line.rstrip())

    exit_code = process.wait()
    console.print()
    if exit_code == 0:
        console.print(f"[green]✓ All tests passed[/green]")
    else:
        console.print(f"[red]✗ Tests failed (exit code {exit_code})[/red]")
    console.print(f"  Report: [cyan]{reports_dir}[/cyan]")
    return exit_code
