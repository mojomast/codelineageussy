"""Core analysis orchestration."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from itertools import combinations
from pathlib import Path

from .bio_algorithms import build_distance_matrix, neighbor_joining
from .detections import (
    detect_convergence,
    detect_horizontal_transfer,
    detect_speciation,
)
from .git_archaeology import collect_repository_functions, trace_function_history
from .viz import export_tree_svg


@dataclass(slots=True)
class AnalysisResult:
    repo_path: str
    functions: list[dict]
    detections: list[dict]
    tree_members: list[str]


def analyze_repository(repo_path: str | Path) -> AnalysisResult:
    """Analyze all tracked Python functions in a repository."""

    repo_path = str(Path(repo_path).resolve())
    functions = collect_repository_functions(repo_path)
    detections: list[dict] = []
    genomes = {f"{item.file_path}:{item.qualname}": item.sequence for item in functions}

    for item in functions:
        try:
            lineage = trace_function_history(repo_path, item.file_path, item.qualname)
        except Exception:
            continue
        speciation = detect_speciation(lineage)
        if speciation is not None:
            detections.append(asdict(speciation))

    keys = list(genomes)
    for left_name, right_name in combinations(keys, 2):
        left = genomes[left_name]
        right = genomes[right_name]
        convergence = detect_convergence(left_name, left, right_name, right)
        if convergence is not None:
            detections.append(asdict(convergence))
            continue
        transfer = detect_horizontal_transfer(left_name, left, right_name, right)
        if transfer is not None:
            detections.append(asdict(transfer))

    return AnalysisResult(
        repo_path=repo_path,
        functions=[asdict(item) | {"genome": item.genome} for item in functions],
        detections=detections,
        tree_members=keys,
    )


def write_analysis_report(result: AnalysisResult, output_path: str | Path) -> Path:
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(asdict(result), indent=2), encoding="utf-8")
    return output_path


def generate_tree(repo_path: str | Path, output_path: str | Path) -> Path:
    """Generate an SVG phylogeny for repository functions."""

    functions = collect_repository_functions(repo_path)
    genomes = {f"{item.file_path}:{item.qualname}": item.sequence for item in functions}
    if not genomes:
        raise ValueError("No tracked Python functions found")
    labels, matrix = build_distance_matrix(genomes)
    tree = neighbor_joining(labels, matrix)
    return export_tree_svg(tree, output_path)
