from __future__ import annotations
import sys
from pathlib import Path

import click
from rich.console import Console
from rich.table import Table

from .config import load_config
from .parser.swagger_parser import parse, SpecLoadError, UnsupportedVersionError
from .parser.spec_validator import validate as validate_spec
from .generators.functional import FunctionalGenerator
from .generators.contract import ContractGenerator
from .generators.schema_validation import SchemaValidationGenerator
from .generators.security import SecurityGenerator
from .generators.auth import AuthGenerator
from .generators.workflow_generator import WorkflowGenerator
from .writer.feature_writer import FeatureWriter, group_by_tag
from .models.scenario import Scenario

console = Console()

ALL_TYPES = ["functional", "contract", "schema", "security", "auth", "workflow"]

GENERATORS = {
    "functional": FunctionalGenerator,
    "contract": ContractGenerator,
    "schema": SchemaValidationGenerator,
    "security": SecurityGenerator,
    "auth": AuthGenerator,
}


@click.command()
@click.argument("swagger_file", type=click.Path(exists=True, readable=True))
@click.option("--config", "config_path", default=None, help="Path to .swaggertester.yaml")
@click.option("--env", default="local", show_default=True, help="Environment profile")
@click.option("--types", default="all", show_default=True, help="Comma-separated test types: functional,contract,schema,security,auth,workflow")
@click.option("--output", "output_dir", default=None, help="Output directory for .feature files")
@click.option("--base-url", default=None, help="Override base URL")
@click.option("--auth-token", default=None, envvar="AUTH_TOKEN", help="Bearer token for auth scenarios")
@click.option("--tag", "tags", multiple=True, help="Only generate for endpoints with this tag")
@click.option("--exclude-tag", "exclude_tags", multiple=True, help="Skip endpoints with this tag")
@click.option("--data", "data_file", default=None, help="Path to test-data.yaml with custom profiles/matrix/rows")
@click.option("--run", is_flag=True, default=False, help="Execute tests with Karate after generation")
@click.option("--parallel", default=None, type=int, help="Karate parallel threads")
@click.option("--report", default=None, help="Report formats: html,json,junit")
@click.option("--dry-run", is_flag=True, default=False, help="Print feature content without writing files")
@click.option("--strict", is_flag=True, default=False, help="Fail on spec quality warnings")
@click.option("--verbose", is_flag=True, default=False, help="Verbose output")
@click.version_option(version="1.0.0", prog_name="swagger-tester")
def main(
    swagger_file: str,
    config_path: str | None,
    env: str,
    types: str,
    output_dir: str | None,
    base_url: str | None,
    auth_token: str | None,
    tags: tuple[str, ...],
    exclude_tags: tuple[str, ...],
    data_file: str | None,
    run: bool,
    parallel: int | None,
    report: str | None,
    dry_run: bool,
    strict: bool,
    verbose: bool,
) -> None:
    """Autonomous Swagger → Karate test generator"""

    config = load_config(config_path)
    from .logging_config import setup_logging
    log = setup_logging(verbose=verbose)
    env_config = config.env(env)
    resolved_base_url = base_url or env_config.base_url
    resolved_output = output_dir or config.output.features_dir

    # Resolve test types
    if types == "all":
        selected_types = config.test_types
    else:
        selected_types = [t.strip() for t in types.split(",")]

    log.debug("Starting swagger-tester: spec=%s env=%s types=%s", swagger_file, env, selected_types)

    console.rule("[bold blue]Autonomous Swagger Test Generator[/bold blue]")
    console.print(f"  Spec:        [cyan]{swagger_file}[/cyan]")
    console.print(f"  Environment: [cyan]{env}[/cyan] ({resolved_base_url})")
    console.print(f"  Test types:  [cyan]{', '.join(selected_types)}[/cyan]")
    console.print(f"  Output:      [cyan]{resolved_output}[/cyan]")
    console.print()

    # Parse spec
    try:
        with console.status("Parsing Swagger spec..."):
            endpoints = parse(swagger_file)
        log.info("Parsed %d endpoints from %s", len(endpoints), swagger_file)
        console.print(f"[green]✓[/green] Parsed [bold]{len(endpoints)}[/bold] endpoints")
    except (SpecLoadError, UnsupportedVersionError) as e:
        console.print(f"[red]✗ Spec error:[/red] {e}")
        sys.exit(2)

    # Filter by tag
    if tags:
        endpoints = [ep for ep in endpoints if any(t in ep.tags for t in tags)]
    if exclude_tags:
        endpoints = [ep for ep in endpoints if not any(t in ep.tags for t in exclude_tags)]

    if verbose:
        for ep in endpoints:
            console.print(f"  [dim]{ep.method:6} {ep.path}[/dim]")

    # Spec validation
    warnings = validate_spec(endpoints, strict=strict)
    if warnings:
        console.print(f"\n[yellow]⚠ Spec warnings ({len(warnings)}):[/yellow]")
        for w in warnings[:10]:
            console.print(f"  [yellow]•[/yellow] {w.endpoint}: {w.message}")
        if strict:
            console.print("[red]Exiting: --strict mode enabled and spec has warnings[/red]")
            sys.exit(2)

    # Load test data overrides if provided
    test_data = None
    if data_file:
        from .data.test_data_loader import TestDataLoader, TestDataError
        try:
            test_data = TestDataLoader(data_file)
            console.print(f"[green]✓[/green] Loaded test data from [cyan]{data_file}[/cyan]")
        except TestDataError as e:
            console.print(f"[red]✗ Test data error:[/red] {e}")
            sys.exit(2)

    # Generate scenarios
    all_scenarios: list[Scenario] = []
    failed_generators: list[str] = []
    with console.status("Generating test scenarios..."):
        # Per-endpoint generators
        for ep in endpoints:
            ep_tag = ep.tags[0] if ep.tags else "default"
            for t in selected_types:
                if t not in GENERATORS:
                    continue
                try:
                    gen = GENERATORS[t](test_data=test_data) if t == "functional" else GENERATORS[t]()
                    new_scenarios = gen.generate(ep)
                    for s in new_scenarios:
                        s.group = ep_tag
                    all_scenarios.extend(new_scenarios)
                except Exception as exc:
                    label = f"{t}/{ep.method} {ep.path}"
                    failed_generators.append(label)
                    if verbose:
                        console.print(f"  [yellow]⚠ Generator failed: {label}: {exc}[/yellow]")

        # Workflow generator — operates on all endpoints at once to detect CRUD chains
        if "workflow" in selected_types:
            try:
                workflow_gen = WorkflowGenerator()
                workflow_scenarios = workflow_gen.generate_from_endpoints(endpoints)
                all_scenarios.extend(workflow_scenarios)
                if verbose and workflow_scenarios:
                    console.print(f"  [dim]Workflow: detected {len(workflow_scenarios)} chained scenarios[/dim]")
            except Exception as exc:
                failed_generators.append("workflow/chain-detection")
                if verbose:
                    console.print(f"  [yellow]⚠ Workflow generator failed: {exc}[/yellow]")

    if failed_generators:
        console.print(f"[yellow]⚠ {len(failed_generators)} generator(s) failed (use --verbose to see details)[/yellow]")

    workflow_count = sum(1 for s in all_scenarios if s.test_type == "workflow")
    console.print(f"[green]✓[/green] Generated [bold]{len(all_scenarios)}[/bold] scenarios", end="")
    if workflow_count:
        console.print(f" ([cyan]{workflow_count} chained workflows[/cyan])")
    else:
        console.print()

    # Group and write
    scenarios_by_tag = group_by_tag(all_scenarios, endpoints)
    writer = FeatureWriter(output_dir=resolved_output, dry_run=dry_run, base_url=resolved_base_url)
    written = writer.write_all(scenarios_by_tag, background_headers=env_config.headers)

    if not dry_run:
        console.print(f"[green]✓[/green] Wrote [bold]{len(written)}[/bold] feature files to [cyan]{resolved_output}[/cyan]")
        for f in written:
            console.print(f"  [dim]{f}[/dim]")

    # Run with Karate
    if run:
        console.print()
        from .runner.karate_runner import run_karate
        exit_code = run_karate(
            features_dir=resolved_output,
            reports_dir=config.output.reports_dir,
            threads=parallel or config.karate.parallel_threads,
            env=env,
            base_url=resolved_base_url,
            auth_token=auth_token or env_config.auth_token,
            jar_path=config.karate.jar_path,
            jar_version=config.karate.jar_version,
        )
        sys.exit(exit_code)
