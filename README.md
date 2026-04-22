# CodeLineage — Phylogenetic Analysis of Code Evolution

CodeLineage applies phylogenetic methods from evolutionary biology to software repositories. It treats code as DNA — parsing ASTs into genomic fingerprints — and reconstructs the evolutionary tree of a codebase from its git history.

## Overview

Traditional code analysis treats files as static documents. CodeLineage treats them as **evolving organisms**:

- **AST Genome**: Each file's abstract syntax tree is hashed into a genetic fingerprint
- **Ancestry Trees**: Git history is traversed to build parent-child relationships
- **Phylogenetic Distance**: Files are compared by structural similarity and historical co-evolution
- **Clade Detection**: Natural groupings (modules that evolved together) are identified automatically

## Installation

```bash
pip install .
```

## Usage

```bash
# Analyze current repository
codelineage analyze

# Generate evolutionary tree
codelineage tree

# Write full report
codelineage report --output lineage.html
```

## Architecture

- `core.py` — Main analysis engine (AST hashing, git traversal, tree building)
- `cli.py` — Click-based command-line interface
- `bio/` — Biological analogy layer (genome, clade, distance metrics)
- `git/` — Git history adapter
- `viz/` — Visualization utilities

## Development

```bash
python -m pytest tests/ -q
```

## License

MIT
