"""Command line interface for CodeLineage."""

from __future__ import annotations

from pathlib import Path

import click
from rich.console import Console
from rich.table import Table

from .core import analyze_repository, generate_tree, write_analysis_report


console = Console()


@click.group()
def main() -> None:
    """CodeLineage CLI."""


@main.command()
@click.argument(
    "repo_path",
    type=click.Path(exists=True, file_okay=False, path_type=Path),
    default=Path("."),
)
@click.option(
    "--output",
    type=click.Path(dir_okay=False, path_type=Path),
    default=Path("codelineage-analysis.json"),
    show_default=True,
)
def analyze(repo_path: Path, output: Path) -> None:
    """Extract AST genomes and walk git history."""

    result = analyze_repository(repo_path)
    report = write_analysis_report(result, output)

    table = Table(title="CodeLineage Analysis")
    table.add_column("Metric")
    table.add_column("Value", justify="right")
    table.add_row("Repository", result.repo_path)
    table.add_row("Functions", str(len(result.functions)))
    table.add_row("Detections", str(len(result.detections)))
    table.add_row("Report", str(report))
    console.print(table)


@main.command()
@click.argument(
    "repo_path",
    type=click.Path(exists=True, file_okay=False, path_type=Path),
    default=Path("."),
)
@click.option(
    "--output",
    type=click.Path(dir_okay=False, path_type=Path),
    default=Path("phylogeny.svg"),
    show_default=True,
)
def tree(repo_path: Path, output: Path) -> None:
    """Generate an SVG phylogeny tree."""

    output_path = generate_tree(repo_path, output)
    console.print(f"[green]Tree written to[/green] {output_path}")


@main.command()
@click.argument(
    "repo_path",
    type=click.Path(exists=True, file_okay=False, path_type=Path),
    default=Path("."),
)
def audit(repo_path: Path) -> None:
    """List detections from a fresh analysis run."""

    result = analyze_repository(repo_path)
    table = Table(title="Evolutionary Detections")
    table.add_column("Kind")
    table.add_column("Subject")
    table.add_column("Confidence", justify="right")
    table.add_column("Details")
    for detection in result.detections:
        table.add_row(
            detection["kind"],
            detection["subject"],
            f"{detection['confidence']:.2f}",
            detection["details"],
        )
    if not result.detections:
        console.print("No evolutionary events detected.")
        return
    console.print(table)


if __name__ == "__main__":
    main()
