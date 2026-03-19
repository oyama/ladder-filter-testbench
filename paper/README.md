# Paper

This directory contains working material for a paper based on the testbench.

Initial drafting happens in Markdown so that the argument, figure order, and
claims can be edited quickly before choosing a final submission format.

Current files:

- `outline.md`: paper structure, candidate claims, and figure mapping
- `main.tex`: current LaTeX manuscript draft
- `references.bib`: bibliography entries used by `main.tex`

Figure sources:

- Plot generation still happens through the main testbench under `../build/results/...`
- `make` then copies the paper-specific PNG files into `paper/figures/`
- `main.tex` references only `paper/figures/`, so the manuscript can be bundled
  without depending on `../build/results/`
- The copied figures should be rendered without in-image captions, since the
  manuscript provides its own TeX captions.

Typical local workflow:

1. Regenerate plots from the project root as needed
2. Build the manuscript from `paper/`
3. Inspect float placement, caption length, and figure order in `digital-ladder-filter-evaluation.pdf`

Typical local build:

```bash
cd paper
make
```

This generates:

- `main.pdf`: the direct `latexmk` output
- `digital-ladder-filter-evaluation.pdf`: the shareable manuscript filename for preprint use
- `figures/*.png`: the local figure copies used by `main.tex`

Create an arXiv-style source bundle:

```bash
cd paper
make arxiv-bundle
```

This generates:

- `digital-ladder-filter-evaluation-arxiv.tar.gz`: source bundle containing
  `main.tex`, `references.bib`, `main.bbl`, and `figures/*.png`

Clean auxiliary files:

```bash
cd paper
latexmk -C
```
