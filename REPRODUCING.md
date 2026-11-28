# Reproducing the DAFx 2026 figures and tables

This document maps every figure and quantitative table in

> H. Oyama, *Quantifying Nonlinear Behavior in Digital Moog Ladder Filters:
> Cross-Implementation Comparison and Common-Core Ablation*, DAFx 2026

to the exact `testbench` commands that regenerate it. The benchmark is
deterministic, so no measured data is shipped: every figure and table is
produced from source by the commands below.

Exact dB / %-of-H1 values can shift slightly with platform, compiler, and
ngspice build; the **structural conclusions** (model clustering, the
JUCE boundary-saturation departure, and the earlier-stage ablation ordering)
are stable across these.

## 1. Prerequisites

Build the testbench and set up the Python environment as in the
[README](README.md) Quick Start, adding the variant flag:

```bash
git submodule update --init --recursive
cmake -S . -B build -DTESTBENCH_VARIANTS=ON
cmake --build build
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -e .
```

`-DTESTBENCH_VARIANTS=ON` registers the implementation and ablation variants
used by the common-core ablation (Figs. 8–9, Table 4); they are off by default
to keep `testbench --list` focused on the canonical models. Omit the flag if
you only need the cross-implementation figures (Figs. 2–7, Table 3).

All commands below assume the activated virtual environment and the build tree
at `./build` (the default). Results are written under `build/results/<case>/`,
including a `Figure_*.png` per run.

The reference was generated with **ngspice 46**.

### Optional external models

The bundled models (SPICE, Huovilainen 2004, D'Angelo 2013/2014, Zavalishin
2012 and its ablation variants, etc.) reproduce out of the box. The
cross-implementation figures additionally use three models whose upstream
sources carry GPL/LGPL/commercial terms and therefore live in separate
optional packages — install them first if you want the full comparison set:

| Model | Package | Pinned upstream |
|-------|---------|-----------------|
| Csound `moogladder` | [`-model-csound`](https://github.com/oyama/ladder-filter-testbench-model-csound) | Csound 6.18.1 |
| VCV Rack Fundamental `VCF` | [`-model-vcvrack`](https://github.com/oyama/ladder-filter-testbench-model-vcvrack) | Fundamental v2.6.4 |
| JUCE `dsp::LadderFilter` | [`-model-juce`](https://github.com/oyama/ladder-filter-testbench-model-juce) | JUCE 8.0.13 |

Follow each package's README to clone it under `models/` and register it,
then re-run CMake. The common-core ablation (Figs. 8–9, Table 4) uses only
bundled models and needs none of these optional packages---just the
`-DTESTBENCH_VARIANTS=ON` build flag above.

## 2. Model sets

```bash
MIXED="spice huovilainen2004 dangelo2014 csound vcvrack juce"

STRUCTURE="spice zavalishin2012 zavalishin2012_atan zavalishin2012_softclip \
           zavalishin2012_boundary_in_fb zavalishin2012_boundary_in"

ABLATION="zavalishin2012_ablate_stage12 zavalishin2012_ablate_stage13 \
          zavalishin2012_ablate_stage14 zavalishin2012_ablate_stage23 \
          zavalishin2012_ablate_stage24 zavalishin2012_ablate_stage34 \
          zavalishin2012_ablate_stage123 zavalishin2012_ablate_stage124 \
          zavalishin2012_ablate_stage134 zavalishin2012_ablate_stage234"
```

## 3. Figures

Figure 1 is a circuit schematic and is not produced by a benchmark run; the
netlist is `models/spice/ladder_filter_core.cir`.

### Cross-implementation comparison (Figs. 2–7)

```bash
# Fig. 2 — linear frequency response
testbench-run linear_frequency_response --models $MIXED --sampling-rate 96000

# Fig. 3 — self-oscillation sustain
testbench-run self_oscillation_sustain   --models $MIXED --sampling-rate 96000

# Fig. 4 — large-signal cutoff shift
testbench-run nonlinear_cutoff_shift     --models $MIXED --sampling-rate 96000

# Fig. 5 — nonlinear harmonic spectra (static)
testbench-run nonlinear_harmonic_spectra --models $MIXED --sampling-rate 384000

# Fig. 6 — harmonic structure during a cutoff sweep.
# JUCE uses a 40-second slow sweep so its 50 ms internal smoother lag stays
# negligible. A cached CSV is only reused for an identical request, so JUCE
# (--duration 40) and the other models are generated separately and the
# combined figure is plotted from the CSVs.
testbench-run nonlinear_cutoff_sweep --models juce --sampling-rate 96000 --duration 40
testbench-run nonlinear_cutoff_sweep --models ${MIXED/ juce/} --sampling-rate 96000
python -m testbench.plot nonlinear_cutoff_sweep --models $MIXED \
  --input $(for m in $MIXED; do echo ${TESTBENCH_BUILD_DIR:-build}/results/nonlinear_cutoff_sweep/$m.csv; done)

# Fig. 7 — harmonic growth during a drive sweep
testbench-run nonlinear_drive_sweep      --models $MIXED --sampling-rate 96000
```

### Common-core ablation (Figs. 8–9)

```bash
# Fig. 8a — linear response of the structure/function ablation set
testbench-run linear_frequency_response  --models $STRUCTURE --sampling-rate 96000

# Fig. 8b — nonlinear harmonic spectra of the same set
testbench-run nonlinear_harmonic_spectra --models $STRUCTURE --sampling-rate 384000

# Fig. 9 — static spectra of the ten partial stage-linearization variants
testbench-run nonlinear_harmonic_spectra --models $ABLATION --sampling-rate 384000
```

Each run writes its figure to `build/results/<case>/Figure_*.png`; pass
`--plot-output <path>` to choose the filename.

## 4. Quantitative tables

Tables 1 (boundary conventions) and 2 (test conditions) are documentation of
the setup and need no run.

The summary tables aggregate the per-case CSVs written above:

- **Table 3** (cross-implementation summary — Linear dB, Spectra/Cutoff/Drive
  % H1): run the Fig. 2, 5, 6, and 7 commands for `$MIXED`, then
- **Table 4** (ablation summary): run the Fig. 8 and 9 commands, then

```bash
testbench-report          # prints the cross-case metrics summary
testbench-report --output report.csv   # or write to CSV
```

`testbench-report` scans `build/results/<case>/*.csv` and reports each model's
deviation from the SPICE reference, so it summarizes whichever model sets you
have run.

## 5. Audio and video demos (optional)

The accompanying sweep demos are rendered with `testbench-audio`:

```bash
testbench-audio nonlinear_drive_sweep  --models $MIXED
testbench-audio nonlinear_cutoff_sweep --models $MIXED
```
