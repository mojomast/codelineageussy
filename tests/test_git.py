from __future__ import annotations

from pathlib import Path

from git import Actor, Repo

from codelineage.git_archaeology import (
    collect_repository_functions,
    trace_function_history,
)


AUTHOR = Actor("CodeLineage Test", "tests@example.com")


def _commit_all(repo: Repo, message: str) -> None:
    repo.git.add(A=True)
    repo.index.commit(message, author=AUTHOR, committer=AUTHOR)


def test_collect_repository_functions_reads_tracked_python(tmp_path: Path) -> None:
    repo = Repo.init(tmp_path)
    sample = tmp_path / "module.py"
    sample.write_text(
        "def alpha():\n    return 1\n\ndef beta():\n    return 2\n",
        encoding="utf-8",
    )
    _commit_all(repo, "initial")

    functions = collect_repository_functions(tmp_path)

    assert {item.qualname for item in functions} == {"alpha", "beta"}


def test_trace_function_history_tracks_prior_commit(tmp_path: Path) -> None:
    repo = Repo.init(tmp_path)
    module = tmp_path / "module.py"
    module.write_text(
        "def evolve(value):\n    return value + 1\n",
        encoding="utf-8",
    )
    _commit_all(repo, "initial")

    module.write_text(
        "def evolve(value):\n    updated = value + 1\n    return updated * 2\n",
        encoding="utf-8",
    )
    _commit_all(repo, "mutate")

    lineage = trace_function_history(tmp_path, "module.py", "evolve")

    assert lineage.current.qualname == "evolve"
    assert lineage.commit_count >= 2
    assert lineage.revisions[0].commit != lineage.revisions[-1].commit
