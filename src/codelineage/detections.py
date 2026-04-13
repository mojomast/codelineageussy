"""Evolutionary pattern detection heuristics."""

from __future__ import annotations

from dataclasses import dataclass

from .bio_algorithms import needleman_wunsch, smith_waterman
from .git_archaeology import FunctionLineage


@dataclass(slots=True)
class Detection:
    kind: str
    confidence: float
    subject: str
    details: str


def detect_speciation(
    lineage: FunctionLineage, threshold: float = 0.45
) -> Detection | None:
    if lineage.commit_count < 2:
        return None
    first = lineage.revisions[0].genome
    last = lineage.revisions[-1].genome
    similarity = needleman_wunsch(first, last).normalized_score
    if similarity <= 1.0 - threshold:
        return Detection(
            kind="speciation",
            confidence=1.0 - similarity,
            subject=lineage.current.qualname,
            details=f"Function diverged from its earliest observed genome to {similarity:.2%} similarity.",
        )
    return None


def detect_convergence(
    left_name: str,
    left: list[str],
    right_name: str,
    right: list[str],
    threshold: float = 0.85,
) -> Detection | None:
    similarity = needleman_wunsch(left, right).normalized_score
    if similarity >= threshold:
        return Detection(
            kind="convergent_evolution",
            confidence=similarity,
            subject=f"{left_name} ~ {right_name}",
            details=f"Independent functions show {similarity:.2%} structural similarity.",
        )
    return None


def detect_horizontal_transfer(
    left_name: str, left: list[str], right_name: str, right: list[str]
) -> Detection | None:
    local_similarity = smith_waterman(left, right).normalized_score
    global_similarity = needleman_wunsch(left, right).normalized_score
    if local_similarity >= 0.9 and global_similarity < 0.75:
        return Detection(
            kind="horizontal_gene_transfer",
            confidence=local_similarity,
            subject=f"{left_name} -> {right_name}",
            details="Large local structural overlap suggests copy-paste transfer between modules.",
        )
    return None
