"""AST normalization and function genome extraction."""

from __future__ import annotations

import ast
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable


CONTROL_NODES = (
    ast.FunctionDef,
    ast.AsyncFunctionDef,
    ast.arguments,
    ast.arg,
    ast.Assign,
    ast.AnnAssign,
    ast.AugAssign,
    ast.Return,
    ast.For,
    ast.AsyncFor,
    ast.While,
    ast.If,
    ast.With,
    ast.AsyncWith,
    ast.Try,
    ast.ExceptHandler,
    ast.Call,
    ast.Expr,
    ast.Attribute,
    ast.Name,
    ast.Compare,
    ast.BoolOp,
    ast.BinOp,
    ast.UnaryOp,
    ast.Dict,
    ast.List,
    ast.Tuple,
    ast.ListComp,
    ast.DictComp,
    ast.SetComp,
    ast.GeneratorExp,
    ast.Subscript,
    ast.Lambda,
    ast.Match,
    ast.match_case,
)


@dataclass(slots=True)
class FunctionGenome:
    """Normalized representation of a Python function."""

    name: str
    qualname: str
    file_path: str
    lineno: int
    end_lineno: int
    sequence: list[str]
    source: str

    @property
    def genome(self) -> str:
        return " ".join(self.sequence)


class GenomeNormalizer(ast.NodeTransformer):
    """Strip values and names while preserving control-flow structure."""

    def visit_Name(self, node: ast.Name) -> ast.AST:
        return ast.copy_location(ast.Name(id="VAR", ctx=node.ctx), node)

    def visit_arg(self, node: ast.arg) -> ast.AST:
        return ast.copy_location(
            ast.arg(arg="ARG", annotation=None, type_comment=None), node
        )

    def visit_Attribute(self, node: ast.Attribute) -> ast.AST:
        normalized = self.generic_visit(node)
        normalized.attr = "ATTR"
        return normalized

    def visit_Constant(self, node: ast.Constant) -> ast.AST:
        value = node.value
        if isinstance(value, str):
            return ast.copy_location(ast.Constant(value="STR"), node)
        if value is None:
            return ast.copy_location(ast.Constant(value=None), node)
        if isinstance(value, bool):
            return ast.copy_location(ast.Constant(value=value), node)
        return ast.copy_location(ast.Constant(value=0), node)

    def visit_Expr(self, node: ast.Expr) -> ast.AST | None:
        if isinstance(node.value, ast.Constant) and isinstance(node.value.value, str):
            return None
        return self.generic_visit(node)


def normalize_function_node(node: ast.AST) -> ast.AST:
    """Return a normalized copy of a function node."""

    cloned = ast.fix_missing_locations(
        GenomeNormalizer().visit(ast.parse(ast.unparse(node)))
    )
    return cloned.body[0]


def sequence_from_function_node(node: ast.AST) -> list[str]:
    """Convert a function AST into a normalized node-type sequence."""

    normalized = normalize_function_node(node)
    return [
        type(item).__name__
        for item in ast.walk(normalized)
        if isinstance(item, CONTROL_NODES)
    ]


def extract_function_genomes(
    source: str, file_path: str = "<memory>"
) -> list[FunctionGenome]:
    """Extract normalized genomes for top-level and nested functions."""

    tree = ast.parse(source)
    lines = source.splitlines()
    genomes: list[FunctionGenome] = []

    def visit_functions(nodes: Iterable[ast.stmt], parents: list[str]) -> None:
        for child in nodes:
            if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
                qualname = ".".join([*parents, child.name])
                start = child.lineno
                end = getattr(child, "end_lineno", child.lineno)
                snippet = "\n".join(lines[start - 1 : end])
                genomes.append(
                    FunctionGenome(
                        name=child.name,
                        qualname=qualname,
                        file_path=file_path,
                        lineno=start,
                        end_lineno=end,
                        sequence=sequence_from_function_node(child),
                        source=snippet,
                    )
                )
                visit_functions(child.body, [*parents, child.name])
            elif isinstance(child, ast.ClassDef):
                visit_functions(child.body, [*parents, child.name])

    visit_functions(tree.body, [])
    return genomes


def extract_function_genomes_from_path(path: str | Path) -> list[FunctionGenome]:
    """Read a file and extract function genomes."""

    path = Path(path)
    return extract_function_genomes(
        path.read_text(encoding="utf-8"), file_path=str(path)
    )
