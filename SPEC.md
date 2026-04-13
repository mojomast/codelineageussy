# Detailed Spec: CodeLineage — Phylogenetic Analysis of Code Evolution

## Overview
CodeLineage applies bioinformatics algorithms (phylogeny) to describe code evolution. It treats normalized AST sequences as "genomes" and git history as the "fossil record" to detect speciation (copies diverged), convergent evolution (independent logic similarity), vestigial code, and horizontal gene transfer (copy-paste across modules).

## Architecture
1. **Core Engine**: Orchestrates AST extraction, history traversal, and evolutionary modeling.
2. **Genomic Parser**: Converts Python functions into normalized AST sequences (node type strings).
3. **Fossil Record**: Map functions through git history, tracking renames, copies, and modifications using git's object database.
4. **Bio-Aligned Algorithms**:
    - **Global Alignment**: Adapted Needleman-Wunsch for AST sequence similarity.
    - **Local Alignment**: Adapted Smith-Waterman for finding shared sub-structures.
    - **Phylogenetic Tree**: Neighbor-Joining algorithm producing a distance-based tree.
5. **Detections**:
    - **Speciation**: Functions sharing an ancestor that have diverged past a threshold.
    - **Convergent Evolution**: High sequence similarity (>85%) but disparate lineages.
    - **Horizontal Gene Transfer**: Discontinuity in the tree (low lineage overlap, high structural identity).
6. **Visualization**: SVG exporter for the phylogenetic tree and JSON exports.

## CLI Design
```bash
codelineage analyze [repo_path] # Extract AST genomes and walk history
codelineage tree [--output phylogeny.svg] # Generate SVG phylogeny tree
codelineage audit # List detections (speciation, convergence, etc.)
```

## Technical Approach
- **Normalization**: Strip variable names, constant values, and docstrings. Represent as a space-separated string of node types (e.g., `FunctionDef Arg Assign BinOp Return`).
- **Git Integration**: Use `GitPython` to iterate through commits. Track individual functions via their starting line range and name, using `git blame` and `git show` to follow modifications.
- **Tree Construction**: Distance matrix computed via `1 - (alignment_score / max_score)`. Neighbor-Joining (Saitou & Nei) builds the bifurcating tree.
- **D3-like SVG**: Layout the tree (root on left/top, branches flowing right/down) with labeled nodes representing functions/clades.

## Project Structure
```
codelineage/
├── pyproject.toml
├── src/
│   └── codelineage/
│       ├── __init__.py
│       ├── cli.py
│       ├── core.py
│       ├── bio_algorithms.py
│       ├── git_archaeology.py
│       ├── ast_genomes.py
│       ├── detections.py
│       └── viz.py
└── tests/
    ├── test_bio.py
    └── test_git.py
```

## Quality Gates
- `ast.parse` succeeds on all generated code.
- Phylogenetic trees accurately represent a synthetic repo with known copy-paste events.
- No memory leaks during deep history strolls.
- `Neighbor-Joining` implementation is numerically stable.
