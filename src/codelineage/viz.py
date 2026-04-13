"""Tree layout and SVG export."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import matplotlib.pyplot as plt

from .bio_algorithms import TreeNode


@dataclass(slots=True)
class LayoutBounds:
    max_x: float = 0.0
    max_y: float = 0.0


def _assign_positions(
    node: TreeNode,
    x: float,
    y_counter: list[int],
    positions: dict[str, tuple[float, float]],
    bounds: LayoutBounds,
) -> float:
    if node.is_leaf():
        y = float(y_counter[0])
        y_counter[0] += 1
        positions[node.name] = (x, y)
        bounds.max_x = max(bounds.max_x, x)
        bounds.max_y = max(bounds.max_y, y)
        return y

    left_x = x + node.left_length
    right_x = x + node.right_length
    left_y = _assign_positions(node.left, left_x, y_counter, positions, bounds)
    right_y = _assign_positions(node.right, right_x, y_counter, positions, bounds)
    node_y = (left_y + right_y) / 2.0
    positions[node.name] = (x, node_y)
    bounds.max_x = max(bounds.max_x, left_x, right_x)
    bounds.max_y = max(bounds.max_y, node_y)
    return node_y


def export_tree_svg(
    root: TreeNode, output_path: str | Path, title: str = "CodeLineage Phylogeny"
) -> Path:
    """Render a tree to an SVG file using matplotlib."""

    positions: dict[str, tuple[float, float]] = {}
    bounds = LayoutBounds()
    _assign_positions(root, 0.0, [0], positions, bounds)

    figure_height = max(4.0, (bounds.max_y + 1.0) * 0.7)
    figure_width = max(8.0, (bounds.max_x + 1.0) * 2.0)
    fig, ax = plt.subplots(figsize=(figure_width, figure_height))

    def draw(node: TreeNode) -> None:
        x, y = positions[node.name]
        if node.is_leaf():
            ax.text(x + 0.03, y, node.name, va="center", ha="left", fontsize=9)
            return

        left = node.left
        right = node.right
        left_x, left_y = positions[left.name]
        right_x, right_y = positions[right.name]
        ax.plot([x, x], [left_y, right_y], color="#34495e", linewidth=1.4)
        ax.plot([x, left_x], [left_y, left_y], color="#34495e", linewidth=1.4)
        ax.plot([x, right_x], [right_y, right_y], color="#34495e", linewidth=1.4)
        draw(left)
        draw(right)

    draw(root)
    ax.set_title(title)
    ax.set_axis_off()
    ax.set_xlim(-0.05, bounds.max_x + 1.2)
    ax.set_ylim(bounds.max_y + 0.5, -0.5)
    fig.tight_layout()

    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output_path, format="svg", bbox_inches="tight")
    plt.close(fig)
    return output_path
