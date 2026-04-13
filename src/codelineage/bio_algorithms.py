"""Bioinformatics-inspired algorithms for AST sequences."""

from __future__ import annotations

from dataclasses import dataclass, field
from itertools import combinations

import numpy as np


@dataclass(slots=True)
class AlignmentResult:
    score: float
    normalized_score: float
    aligned_a: list[str]
    aligned_b: list[str]


@dataclass(slots=True)
class TreeNode:
    name: str
    left: "TreeNode | None" = None
    right: "TreeNode | None" = None
    left_length: float = 0.0
    right_length: float = 0.0
    members: tuple[str, ...] = field(default_factory=tuple)
    height: float = 0.0

    def is_leaf(self) -> bool:
        return self.left is None and self.right is None


def _traceback(
    sequence_a: list[str],
    sequence_b: list[str],
    trace: np.ndarray,
    start_i: int,
    start_j: int,
    stop_on_zero: bool = False,
    score_matrix: np.ndarray | None = None,
) -> tuple[list[str], list[str]]:
    aligned_a: list[str] = []
    aligned_b: list[str] = []
    i, j = start_i, start_j

    while i > 0 or j > 0:
        if stop_on_zero and score_matrix is not None and score_matrix[i, j] <= 0:
            break

        direction = trace[i, j]
        if direction == 1:
            aligned_a.append(sequence_a[i - 1])
            aligned_b.append(sequence_b[j - 1])
            i -= 1
            j -= 1
        elif direction == 2:
            aligned_a.append(sequence_a[i - 1])
            aligned_b.append("-")
            i -= 1
        elif direction == 3:
            aligned_a.append("-")
            aligned_b.append(sequence_b[j - 1])
            j -= 1
        else:
            break

    aligned_a.reverse()
    aligned_b.reverse()
    return aligned_a, aligned_b


def needleman_wunsch(
    sequence_a: list[str],
    sequence_b: list[str],
    match_score: float = 2.0,
    mismatch_penalty: float = -1.0,
    gap_penalty: float = -1.0,
) -> AlignmentResult:
    """Global alignment for normalized AST sequences."""

    rows = len(sequence_a) + 1
    cols = len(sequence_b) + 1
    scores = np.zeros((rows, cols), dtype=float)
    trace = np.zeros((rows, cols), dtype=int)

    for i in range(1, rows):
        scores[i, 0] = scores[i - 1, 0] + gap_penalty
        trace[i, 0] = 2
    for j in range(1, cols):
        scores[0, j] = scores[0, j - 1] + gap_penalty
        trace[0, j] = 3

    for i in range(1, rows):
        for j in range(1, cols):
            diagonal = scores[i - 1, j - 1] + (
                match_score
                if sequence_a[i - 1] == sequence_b[j - 1]
                else mismatch_penalty
            )
            up = scores[i - 1, j] + gap_penalty
            left = scores[i, j - 1] + gap_penalty
            best = max(diagonal, up, left)
            scores[i, j] = best
            trace[i, j] = 1 if best == diagonal else 2 if best == up else 3

    aligned_a, aligned_b = _traceback(
        sequence_a, sequence_b, trace, len(sequence_a), len(sequence_b)
    )
    max_score = max(1.0, match_score * max(len(sequence_a), len(sequence_b), 1))
    return AlignmentResult(
        score=float(scores[-1, -1]),
        normalized_score=max(0.0, min(1.0, scores[-1, -1] / max_score)),
        aligned_a=aligned_a,
        aligned_b=aligned_b,
    )


def smith_waterman(
    sequence_a: list[str],
    sequence_b: list[str],
    match_score: float = 3.0,
    mismatch_penalty: float = -2.0,
    gap_penalty: float = -2.0,
) -> AlignmentResult:
    """Local alignment for shared AST substructures."""

    rows = len(sequence_a) + 1
    cols = len(sequence_b) + 1
    scores = np.zeros((rows, cols), dtype=float)
    trace = np.zeros((rows, cols), dtype=int)
    best_score = 0.0
    best_i = 0
    best_j = 0

    for i in range(1, rows):
        for j in range(1, cols):
            diagonal = scores[i - 1, j - 1] + (
                match_score
                if sequence_a[i - 1] == sequence_b[j - 1]
                else mismatch_penalty
            )
            up = scores[i - 1, j] + gap_penalty
            left = scores[i, j - 1] + gap_penalty
            best = max(0.0, diagonal, up, left)
            scores[i, j] = best
            trace[i, j] = (
                0 if best == 0.0 else 1 if best == diagonal else 2 if best == up else 3
            )
            if best > best_score:
                best_score = best
                best_i = i
                best_j = j

    aligned_a, aligned_b = _traceback(
        sequence_a,
        sequence_b,
        trace,
        best_i,
        best_j,
        stop_on_zero=True,
        score_matrix=scores,
    )
    max_score = max(1.0, match_score * min(len(sequence_a), len(sequence_b), 1_000_000))
    return AlignmentResult(
        score=best_score,
        normalized_score=max(0.0, min(1.0, best_score / max_score)),
        aligned_a=aligned_a,
        aligned_b=aligned_b,
    )


def pairwise_distance(sequence_a: list[str], sequence_b: list[str]) -> float:
    """Convert global alignment score into a distance metric."""

    result = needleman_wunsch(sequence_a, sequence_b)
    return max(0.0, min(1.0, 1.0 - result.normalized_score))


def build_distance_matrix(
    genomes: dict[str, list[str]],
) -> tuple[list[str], np.ndarray]:
    """Build a symmetric distance matrix for named genomes."""

    labels = list(genomes)
    size = len(labels)
    matrix = np.zeros((size, size), dtype=float)
    for left_index, right_index in combinations(range(size), 2):
        distance = pairwise_distance(
            genomes[labels[left_index]], genomes[labels[right_index]]
        )
        matrix[left_index, right_index] = distance
        matrix[right_index, left_index] = distance
    return labels, matrix


def neighbor_joining(labels: list[str], distances: np.ndarray) -> TreeNode:
    """Construct a phylogenetic tree with the Neighbor-Joining algorithm."""

    if len(labels) == 0:
        raise ValueError("neighbor_joining requires at least one label")
    if len(labels) == 1:
        return TreeNode(name=labels[0], members=(labels[0],))

    current_nodes = [TreeNode(name=label, members=(label,)) for label in labels]
    current_distances = distances.astype(float).copy()
    next_id = 0

    while len(current_nodes) > 2:
        n = len(current_nodes)
        row_sums = current_distances.sum(axis=1)
        q_matrix = np.full_like(current_distances, fill_value=np.inf, dtype=float)

        for i in range(n):
            for j in range(i + 1, n):
                q_matrix[i, j] = (
                    (n - 2) * current_distances[i, j] - row_sums[i] - row_sums[j]
                )

        i, j = np.unravel_index(np.argmin(q_matrix), q_matrix.shape)
        delta = (row_sums[i] - row_sums[j]) / (n - 2)
        dij = current_distances[i, j]
        left_length = max(0.0, 0.5 * (dij + delta))
        right_length = max(0.0, dij - left_length)

        merged = TreeNode(
            name=f"internal_{next_id}",
            left=current_nodes[i],
            right=current_nodes[j],
            left_length=left_length,
            right_length=right_length,
            members=tuple(
                sorted((*current_nodes[i].members, *current_nodes[j].members))
            ),
            height=max(
                current_nodes[i].height + left_length,
                current_nodes[j].height + right_length,
            ),
        )
        next_id += 1

        remaining_indices = [index for index in range(n) if index not in {i, j}]
        new_size = len(remaining_indices) + 1
        new_distances = np.zeros((new_size, new_size), dtype=float)
        new_nodes = [current_nodes[index] for index in remaining_indices] + [merged]

        for a, old_a in enumerate(remaining_indices):
            for b, old_b in enumerate(remaining_indices):
                new_distances[a, b] = current_distances[old_a, old_b]

        for new_index, old_index in enumerate(remaining_indices):
            value = 0.5 * (
                current_distances[i, old_index] + current_distances[j, old_index] - dij
            )
            new_distances[new_index, -1] = value
            new_distances[-1, new_index] = value

        current_nodes = new_nodes
        current_distances = new_distances

    final_distance = current_distances[0, 1]
    left_length = max(0.0, final_distance / 2.0)
    right_length = max(0.0, final_distance / 2.0)
    return TreeNode(
        name=f"internal_{next_id}",
        left=current_nodes[0],
        right=current_nodes[1],
        left_length=left_length,
        right_length=right_length,
        members=tuple(sorted((*current_nodes[0].members, *current_nodes[1].members))),
        height=max(
            current_nodes[0].height + left_length,
            current_nodes[1].height + right_length,
        ),
    )
