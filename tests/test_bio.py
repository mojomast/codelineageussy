from __future__ import annotations

import numpy as np

from codelineage.ast_genomes import extract_function_genomes
from codelineage.bio_algorithms import (
    build_distance_matrix,
    neighbor_joining,
    needleman_wunsch,
    smith_waterman,
)


def test_ast_normalization_strips_names_and_docstrings() -> None:
    source = '''
def sample(value):
    """Docstring."""
    result = value + 7
    return result
'''
    genome = extract_function_genomes(source)[0]

    assert "Expr" not in genome.sequence
    assert genome.sequence[0] == "FunctionDef"
    assert "Name" in genome.sequence
    assert genome.genome


def test_needleman_wunsch_prefers_similar_sequences() -> None:
    left = ["FunctionDef", "Assign", "Return"]
    right = ["FunctionDef", "Assign", "Return"]
    mismatch = ["FunctionDef", "If", "Return"]

    perfect = needleman_wunsch(left, right)
    imperfect = needleman_wunsch(left, mismatch)

    assert perfect.score > imperfect.score
    assert perfect.normalized_score == 1.0


def test_smith_waterman_finds_local_overlap() -> None:
    left = ["For", "If", "Call", "Return"]
    right = ["Assign", "If", "Call", "Return", "Expr"]

    result = smith_waterman(left, right)

    assert result.score > 0
    assert result.aligned_a == ["If", "Call", "Return"]
    assert result.aligned_b == ["If", "Call", "Return"]


def test_neighbor_joining_returns_all_members() -> None:
    labels = ["a", "b", "c"]
    matrix = np.array(
        [
            [0.0, 0.1, 0.4],
            [0.1, 0.0, 0.4],
            [0.4, 0.4, 0.0],
        ]
    )

    tree = neighbor_joining(labels, matrix)

    assert set(tree.members) == {"a", "b", "c"}
    assert tree.left is not None
    assert tree.right is not None
    assert tree.left_length >= 0
    assert tree.right_length >= 0


def test_distance_matrix_is_symmetric() -> None:
    labels, matrix = build_distance_matrix(
        {
            "a": ["FunctionDef", "Return"],
            "b": ["FunctionDef", "Assign", "Return"],
            "c": ["If", "Return"],
        }
    )

    assert labels == ["a", "b", "c"]
    assert np.allclose(matrix, matrix.T)
    assert np.allclose(np.diag(matrix), 0.0)
