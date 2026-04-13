"""Git history traversal for function-level ancestry."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from git import BadName, Repo

from .ast_genomes import FunctionGenome, extract_function_genomes


@dataclass(slots=True)
class FunctionRevision:
    commit: str
    committed_datetime: str
    path: str
    qualname: str
    lineno: int
    genome: list[str]


@dataclass(slots=True)
class FunctionLineage:
    current: FunctionGenome
    revisions: list[FunctionRevision]

    @property
    def commit_count(self) -> int:
        return len(self.revisions)


def _range_bounds(line_range: range) -> tuple[int, int]:
    start = line_range.start
    stop = line_range.stop - 1
    return start, stop


def _read_blob_text(repo: Repo, commit_hexsha: str, path: str) -> str | None:
    try:
        return repo.git.show(f"{commit_hexsha}:{path}")
    except Exception:
        return None


def _match_function(
    genomes: list[FunctionGenome], qualname: str, lineno: int
) -> FunctionGenome | None:
    exact = next((genome for genome in genomes if genome.qualname == qualname), None)
    if exact is not None:
        return exact
    return min(genomes, key=lambda genome: abs(genome.lineno - lineno), default=None)


def trace_function_history(
    repo_path: str | Path, file_path: str, qualname: str
) -> FunctionLineage:
    """Trace a function through commit history using blame-guided ancestry."""

    repo = Repo(Path(repo_path).resolve(), search_parent_directories=True)
    rel_path = Path(file_path).as_posix()
    working_tree_path = Path(repo.working_tree_dir or ".") / rel_path
    current_source = working_tree_path.read_text(encoding="utf-8")
    current_functions = extract_function_genomes(current_source, file_path=rel_path)
    current = next(
        (item for item in current_functions if item.qualname == qualname), None
    )
    if current is None:
        raise ValueError(f"Function {qualname!r} not found in {rel_path}")

    revisions: list[FunctionRevision] = []
    visited: set[tuple[str, str, str]] = set()
    pending: list[tuple[str, str, int]] = []

    try:
        head_commit = repo.head.commit
    except (TypeError, ValueError, BadName) as exc:
        raise ValueError("Repository has no readable HEAD commit") from exc

    pending.append((head_commit.hexsha, rel_path, current.lineno))

    while pending:
        commit_hexsha, path_at_commit, target_line = pending.pop(0)
        state_key = (commit_hexsha, path_at_commit, qualname)
        if state_key in visited:
            continue
        visited.add(state_key)

        source = _read_blob_text(repo, commit_hexsha, path_at_commit)
        if source is None:
            continue

        genomes = extract_function_genomes(source, file_path=path_at_commit)
        match = _match_function(genomes, qualname, target_line)
        if match is None:
            continue

        commit = repo.commit(commit_hexsha)
        revisions.append(
            FunctionRevision(
                commit=commit.hexsha,
                committed_datetime=commit.committed_datetime.isoformat(),
                path=path_at_commit,
                qualname=match.qualname,
                lineno=match.lineno,
                genome=match.sequence,
            )
        )

        try:
            blame_entries = repo.blame_incremental(commit_hexsha, path_at_commit)
        except Exception:
            continue

        for entry in blame_entries:
            start, end = _range_bounds(entry.linenos)
            overlap_start = max(match.lineno, start)
            overlap_end = min(match.end_lineno, end)
            if overlap_start > overlap_end or not entry.commit.parents:
                continue

            parent = entry.commit.parents[0]
            parent_path = getattr(entry, "orig_path", path_at_commit) or path_at_commit
            offset = overlap_start - start
            parent_line = entry.orig_linenos.start + offset
            pending.append((parent.hexsha, parent_path, parent_line))

    revisions.sort(key=lambda item: item.committed_datetime)
    return FunctionLineage(current=current, revisions=revisions)


def collect_repository_functions(repo_path: str | Path) -> list[FunctionGenome]:
    """Extract functions from tracked Python files in the working tree."""

    repo = Repo(Path(repo_path).resolve(), search_parent_directories=True)
    root = Path(repo.working_tree_dir or repo_path)
    genomes: list[FunctionGenome] = []
    for path in repo.git.ls_files("*.py").splitlines():
        full_path = root / path
        if not full_path.exists():
            continue
        genomes.extend(
            extract_function_genomes(
                full_path.read_text(encoding="utf-8"), file_path=path
            )
        )
    return genomes
