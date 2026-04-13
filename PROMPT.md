# Build CodeLineage: Phylogenetic Analysis of Code Evolution

Use the attached SPEC.md to build a complete Python CLI tool called `codelineage`. 

## Instructions
1. Initialize the project in the current directory.
2. Follow the Technical Approach and Architecture in SPEC.md.
3. Use `GitPython` and `rich`, `click`, `numpy`, `matplotlib` (for tree layout/viz).
4. Implement the core bio-bioinformatics algorithms (Needleman-Wunsch, Smith-Waterman, Neighbor-Joining) adapted for AST sequences.
5. Create a robust `ast_genomes.py` that handles normalization.
6. Build `git_archaeology.py` to trace function history across commits.
7. Ensure `codelineage analyze` and `codelineage tree` commands work.
8. Add comprehensive tests for the bio-algorithms and git-tracing.
9. Verify with `ast.parse` and `pytest`.

Make sure to handle Python versions and `pip install -e .[dev]` properly.
Check that the `neighbor-joining` implementation correctly merges nodes and calculates branch lengths.
Output a nice SVG tree visualization.
