# Moog Ladder Filter Testbench

This repository is a digital ladder-filter evaluation framework. It benchmarks
multiple implementations against a shared SPICE reference of the Moog ladder
filter under matched operating conditions.

The core idea is simple: linear agreement is useful, but it is not enough. The
largest differences between ladder-filter implementations usually appear under
nonlinear operation: harmonic structure, large-signal cutoff shift,
self-oscillation behaviour, and saturation placement.

## Demo

This demo compares the analog SPICE Moog ladder reference with several digital ladder-filter implementations during a high-resonance cutoff sweep.
It is intended to show, at a glance, what this repository is comparing: how each model tracks the sweep, reshapes the spectrum, and departs from the analog reference under nonlinear conditions.
The point is to make the comparison target clear before getting into the detailed plots and metrics.

https://github.com/user-attachments/assets/21a715db-37cb-435d-bdeb-bfac458096b1

## Quick Start

Requirements:

- **CMake** 3.22 or later
- **C++20** compiler (Clang or GCC)
- **Python** 3.9 or later
- **[ngspice](https://ngspice.sourceforge.io/)** — required for SPICE simulation

Windows users should use WSL2 with Ubuntu. The commands in this README assume
a Unix-like shell environment, and native Windows setup is not the primary
target.

Install ngspice:

```bash
# macOS (Homebrew)
brew install ngspice

# Ubuntu / Debian
sudo apt install ngspice
```

Configure, build, and generate a representative plot:

```bash
cmake -S . -B build
cmake --build build --target python_venv testbench -j
source .venv/bin/activate
testbench-run nonlinear_harmonic_spectra --models spice huovilainen2004 zavalishin2012
```

This writes figures to `build/results/<case_name>/Figure_*.png`.

If you want to compare only bundled digital models without ngspice:

```bash
testbench-run nonlinear_harmonic_spectra --models huovilainen2004 zavalishin2012 dangelo2014
```

For run modes (`all`, individual cases, audio, video), see
[Usage](#usage).
For full setup context (including optional external models), see
[Setup and Build](#setup-and-build).

## What This Repository Is For

Many ladder-filter implementations look broadly similar in a linear frequency
response plot. That does not mean they behave similarly once resonance and
drive are high enough for the nonlinear structure to matter.

This framework is designed to make that difference explicit. It compares
multiple ladder-style implementations under a shared reference and a shared set
of operating conditions, so that linear and nonlinear agreement can be read in
one quantitative frame before any listening-based interpretation.

The scope is deliberately narrow. This repository focuses on ladder behaviour:
linear frequency characteristics, self-oscillation, large-signal cutoff shift,
and harmonic structure. CPU cost, UI behaviour, host automation, audio-rate
parameter smoothing, and product-level readiness are outside scope.

Typical use is:

- add or integrate one digital ladder-filter model
- run the existing case set against the shared SPICE reference
- compare the new model against the existing baselines with the same plots and metrics

## Framework Overview

The repository combines:

- C++ model runners for digital implementations
- ngspice-based analog reference measurement
- Python orchestration for case execution and normalization
- shared plotting and reporting over per-case CSV outputs

The main entry point is `testbench-run`, which executes one case or a group of
cases for a chosen model set and writes results under `build/results/`.

## Models

The digital ladder-filters compared here include not only implementations with an explicit ladder structure, but also implementations that approximate the behaviour of the Moog ladder filter.

For consistency, some integrations apply analog-domain I/O scaling at the
boundary when the underlying implementation expects a different internal signal
scale than the SPICE reference. This keeps the compared models in a shared
operating domain without changing their internal DSP structure.


| Model | Algorithm | Saturator stages / note |
|-------|-----------|-------------------------|
| `spice` | Authentic BJT ladder (ngspice) | 5 (BJT differential pairs) |
| `huovilainen2004` | Huovilainen New Moog (HNM) | 5 (input + 4 stages) |
| `zavalishin2012` | Zavalishin TPT/ZDF transistor-cascade (*The Art of VA Filter Design*, 2012) | 5 (input + 4 stages) |
| `dangelo2013` | D'Angelo & Välimäki (ICASSP 2013) | 5 (input + 4 stages; stage scaling differs by section) |
| `dangelo2014` | D'Angelo & Välimäki (IEEE/ACM TASLP 2014) | 5 (input + 4 stages) |
| `faust` | FAUST standard library `ve.moogLadder` — linear 4-pole TPT/ZDF ladder (no saturation) | 0 |
| `daisy` | DaisySP `LadderFilter` (HNM port) with analog-domain I/O scaling | 1 (input only) |
| `teensy` | Teensy `AudioFilterLadder` (HNM port) with analog-domain I/O scaling | 1 (input only) |
| `mystran2012` | Mystran "Cheap non-linear zero-delay filters" with analog-domain I/O scaling | 5 (input + 4 stages) |
| `zavalishin2012_atan` | Zavalishin-core saturator variant | 5 (`atan`, input + 4 stages) |
| `zavalishin2012_softclip` | Zavalishin-core saturator variant | 5 (soft clip, input + 4 stages) |
| `zavalishin2012_hardclip` | Zavalishin-core saturator variant | 5 (hard clip, input + 4 stages) |
| `zavalishin2012_boundary_in` | Zavalishin-core boundary-saturation variant (`tanh(in+FB)`) | 1 (combined input/feedback nonlinearity) |
| `zavalishin2012_ablate_stage234` | Zavalishin-core placement variant (ablate stages 2-4) | 2 (input + stage1 retained) |
| `zavalishin2012_ablate_stage134` | Zavalishin-core placement variant (ablate stages 1, 3, 4) | 2 (input + stage2 retained) |
| `zavalishin2012_ablate_stage124` | Zavalishin-core placement variant (ablate stages 1, 2, 4) | 2 (input + stage3 retained) |
| `zavalishin2012_ablate_stage123` | Zavalishin-core placement variant (ablate stages 1-3) | 2 (input + stage4 retained) |
| `zavalishin2012_ablate_stage34` | Zavalishin-core placement variant (ablate stages 3-4) | 3 (input + stages 1-2 retained) |
| `zavalishin2012_ablate_stage13` | Zavalishin-core placement variant (ablate stages 1, 3) | 3 (input + stages 2 and 4 retained) |
| `zavalishin2012_ablate_stage14` | Zavalishin-core placement variant (ablate stages 1, 4) | 3 (input + stages 2-3 retained) |
| `zavalishin2012_ablate_stage23` | Zavalishin-core placement variant (ablate stages 2-3) | 3 (input + stages 1 and 4 retained) |
| `zavalishin2012_ablate_stage24` | Zavalishin-core placement variant (ablate stages 2, 4) | 3 (input + stages 1 and 3 retained) |
| `zavalishin2012_ablate_stage12` | Zavalishin-core placement variant (ablate stages 1-2) | 3 (input + stages 3-4 retained) |
| `zavalishin2012_boundary_in_fb` | Zavalishin-core boundary-saturation variant (`tanh(in)` + `tanh(FB)`) | 2 (input + feedback) |

## Test Cases

Each case is designed to examine one aspect of linear-domain frequency behaviour, self-oscillation behaviour, or nonlinear behaviour and timbre.

| Case | What it measures |
|------|-----------------|
| `linear_frequency_response` | Frequency response via ESS deconvolution (k=2) |
| `linear_cutoff_accuracy` | Measured cutoff frequency accuracy from the ESS-derived response (upper −3 dB crossing) vs nominal cutoff parameter |
| `linear_resonance_gain` | Q factor of the resonance peak from the ESS-derived response |
| `self_oscillation_sustain` | Sustained self-oscillation at a fixed high-resonance evaluation point (`k=4.3`) |
| `nonlinear_cutoff_shift` | Cutoff frequency shift under large-signal input |
| `nonlinear_harmonic_spectra` | Harmonic spectra via Farina (2000) ESS deconvolution |
| `nonlinear_drive_sweep` | Harmonic evolution vs input amplitude and resonance |
| `nonlinear_cutoff_sweep` | Harmonic evolution during a high-resonance cut-off sweep |

The three linear cases intentionally share the same ESS measurement framework.
Continuous log-sweep lock-in analysis smeared sharp resonance peaks, and
SPICE-side impulse approximations proved too sensitive to stimulus/collection
details. ESS deconvolution preserved low-frequency resonance shape and gave the
most stable cross-model comparison for Figures 1–3.

## Usage

Activate the virtual environment before calling Python entry points:

```bash
# macOS / Linux
source .venv/bin/activate

# Windows
.venv\Scripts\activate
```

### Plots

The primary entry point is `testbench-run`. It drives both ngspice-based
analog reference measurements and C++ digital ladder-filter implementations
through a single Python interface, then generates a plot from the selected
outputs.

Use `testbench-run all --models ...` when you want the common workflow of
running the same model set across every plot-producing case. Use an individual
case name when you want to run just one case, and use `testbench-run --list`
to see the available case names.

<img width="1885" height="1575" alt="Figure_main_mixed_spectra" src="https://github.com/user-attachments/assets/224b369e-512d-46bb-b5c7-43acbc9dbf6e" />


The nonlinear harmonic spectra figure above compares `spice`,
`huovilainen2004`, `dangelo2014`, and `zavalishin2012` so the kinds of
deviations surfaced by the benchmark are visible at a glance.

To regenerate selected models for one case and plot only those models:

```bash
testbench-run nonlinear_cutoff_shift --models spice dangelo2014 mystran2012
```

To run the same comparison set across every case:

```bash
testbench-run all --models spice huovilainen2004 zavalishin2012
```

Per-model sampling-rate overrides use the `model@rate` form:

```bash
testbench-run self_oscillation_sustain --models spice teensy@44100 mystran2012
```

Case-specific options are exposed directly on the unified CLI:

```bash
testbench-run self_oscillation_sustain \
    --models spice mystran2012 \
    --cutoff 1200  --input-freq 1000
```

If needed, lower-level execution paths can be inspected in
`testbench.plot`, `testbench.spice`, and `build/testbench`.

To add a new digital ladder-filter implementation, see
[`models/README.md`](models/README.md).

### Audio

`testbench-audio` generates WAV files that let you hear the timbral changes
that the nonlinear harmonic evolution plots show visually.
Listen to `build/audio/nonlinear_drive_sweep/huovilainen2004.wav` or
`build/audio/nonlinear_drive_sweep/mystran2012.wav` to hear how the same
C2 sawtooth morphs as each model's saturation structure activates.

Available audio cases:
- `nonlinear_drive_sweep`
- `nonlinear_cutoff_sweep`

Each WAV contains five amplitude levels of a sawtooth input (0.001–0.390 V,
linearly spaced in the SPICE voltage domain) passed through the ladder filter.
The fundamental (H1) is held constant across segments so that harmonic
redistribution caused by saturation is audible as pure timbre change.

Default parameters match the `nonlinear_drive_sweep` test case:
C2 (65.41 Hz) sawtooth, cutoff 1000 Hz, resonance k = 0, 96 kHz (44100 Hz for `teensy`).

```bash
# Generate audio demos for nonlinear_drive_sweep
testbench-audio nonlinear_drive_sweep --models spice huovilainen2004 dangelo2014 zavalishin2012 mystran2012

# Specific models only
testbench-audio nonlinear_drive_sweep --models huovilainen2004 mystran2012

# Generate the resonant cut-off sweep audio demo
testbench-audio nonlinear_cutoff_sweep --models spice daisy mystran2012

# Force regeneration (including CSVs)
testbench-audio nonlinear_drive_sweep --force
```

WAV files are written under `build/audio/<case>/`.

### Video

`testbench-video` assembles captioned MP4 demos from generated WAV files.

```bash
# Build a drive-sweep comparison video
testbench-video nonlinear_drive_sweep \
  --models spice huovilainen2004 dangelo2014 zavalishin2012 mystran2012

# Build a cutoff-sweep comparison video
testbench-video nonlinear_cutoff_sweep \
  --models spice huovilainen2004 dangelo2014 zavalishin2012 mystran2012

# Build an ablation-focused drive-sweep video
testbench-video structure_ablation_drive_sweep \
  --models spice zavalishin2012 zavalishin2012_atan zavalishin2012_softclip \
          zavalishin2012_boundary_in_fb zavalishin2012_boundary_in \
          zavalishin2012_ablate_stage12 zavalishin2012_ablate_stage13 \
          zavalishin2012_ablate_stage14 zavalishin2012_ablate_stage23 \
          zavalishin2012_ablate_stage24 zavalishin2012_ablate_stage34 \
          zavalishin2012_ablate_stage123 zavalishin2012_ablate_stage124 \
          zavalishin2012_ablate_stage134 zavalishin2012_ablate_stage234

# Build an ablation-focused cutoff-sweep video
testbench-video structure_ablation_cutoff_sweep \
  --models spice zavalishin2012 zavalishin2012_atan zavalishin2012_softclip \
          zavalishin2012_boundary_in_fb zavalishin2012_boundary_in \
          zavalishin2012_ablate_stage12 zavalishin2012_ablate_stage13 \
          zavalishin2012_ablate_stage14 zavalishin2012_ablate_stage23 \
          zavalishin2012_ablate_stage24 zavalishin2012_ablate_stage34 \
          zavalishin2012_ablate_stage123 zavalishin2012_ablate_stage124 \
          zavalishin2012_ablate_stage134 zavalishin2012_ablate_stage234
```

## Setup and Build

Clone the repository:

```bash
git clone https://github.com/oyama/ladder-filter-testbench.git
cd ladder-filter-testbench
```

Some optional models are maintained as external modules and are not bundled in
this repository. If you need those integrations, add the corresponding model
repositories separately under `models/<name>/`:

- [`csound`](https://github.com/oyama/ladder-filter-testbench-model-csound)
- [`juce`](https://github.com/oyama/ladder-filter-testbench-model-juce)
- [`vcvrack`](https://github.com/oyama/ladder-filter-testbench-model-vcvrack)

Configure and build (Python venv is created automatically in `.venv`):

```bash
cmake -S . -B build
cmake --build build --target python_venv testbench -j
```

After build, activate `.venv` and use the commands in [Usage](#usage).

## Representative Metrics

The metrics below summarize the patterns described above. They are intended as
comparative error measures against the SPICE reference, not as universal
perceptual thresholds.

These nonlinear differences are influenced not only by the algorithm itself,
but also by the signal scale assumed by each implementation. Some models are
designed around normalized floating-point DSP signals, while others inherit
library-specific conventions such as int16 block processing. The analog SPICE
reference, by contrast, is defined in physical voltage units. As a result,
input level handling is part of the model behaviour being compared.

In quantitative terms, the linear-domain differences are modest while the
nonlinear-domain differences are much larger. In one representative mixed-model
comparison, the default models cluster at `0.116–0.363 dB` in linear response
summary error, but their nonlinear summaries already separate clearly in
H1-normalized linear units:

| Model | Linear (dB) | Spectra (% H1) | Sweep (% H1) | Level (% H1) |
|-------|-------------|----------------|--------------|--------------|
| `huovilainen2004` | 0.116 | 0.04 | 0.17 | 0.05 |
| `dangelo2014` | 0.363 | 0.06 | 0.22 | 0.18 |

`Spectra`, `Sweep`, and `Level` are averages of H2–H9 RMSE in linear
amplitude after H1 normalization, reported as percent of H1. These values are
representative rather than exhaustive. Full per-case results are in the
[Metrics Report](#quantitative-metrics-report).

## Resonance Convention Notes

The shared resonance parameter `k` is defined at the benchmark boundary, with
`k ~= 4` intended as a nominal onset convention: models should approach the
self-oscillation boundary in that region under the common interface.
The `self_oscillation_sustain` case itself is evaluated at `k=4.3`, because
oscillation onset and sustained oscillation amplitude are not the same
observable. The higher setting gives a more stable comparison point once
oscillation is already present.

These remappings are observational calibrations at the model boundary. They do
not modify the internal state update, nonlinearity placement, or feedback
topology of the integrated models.

## Quantitative Metrics Report

A summary report of quantitative metrics across all test cases can be generated with:

```bash
source .venv/bin/activate
testbench-report --build-dir build --output build/results/report.md
```

The report is written to `build/results/report.md` as a Markdown table.
Each test case reports one or more numerical metrics comparing each model against the SPICE reference:

| Case | Metrics |
|------|---------|
| `linear_frequency_response` | Magnitude bias and std vs SPICE (dB) — passband + transition band |
| `linear_cutoff_accuracy` | Cutoff frequency RMSE and max error vs SPICE (cents) |
| `linear_resonance_gain` | Q factor RMSE and max error vs SPICE |
| `self_oscillation_sustain` | RMS amplitude in the final 0.5 s after excitation ends (mV) |
| `nonlinear_cutoff_shift` | Resonance peak frequency RMSE and max error vs SPICE (cents) |
| `nonlinear_harmonic_spectra` | Per-harmonic (H2–H9) RMSE vs SPICE (linear level, H1-normalized) |
| `nonlinear_cutoff_sweep` | Per-harmonic (H2–H9) RMSE vs SPICE over swept cutoff (linear level, H1-normalized) |
| `nonlinear_drive_sweep` | Per-harmonic (H2–H9) RMSE vs SPICE at k=0 (linear level, H1-normalized) |

The report is generated directly via `testbench-report` from the current `build/results` CSV outputs.

## Limitations

**SPICE reference accuracy.**
The SPICE simulation serves as the reference for comparison throughout this testbench.
Its accuracy depends on the fidelity of the component models used.
The BJT parameters used here are generic SPICE defaults, not measurements taken from a specific physical unit.
Temperature dependence of the thermal voltage (V_T = kT/q), component tolerances, and higher-order device effects such as the Early effect are not modelled.
No comparison against physical hardware has been performed.
The SPICE reference should therefore be understood as a simulation-based reference rather than a ground truth derived from a real instrument.

**Sampling rate.**
Each test case runs at a fixed sampling rate chosen to make the behaviour being measured clearly visible.
Some cases deliberately use a lower rate than a production context would typically require, because differences between models become more pronounced at lower rates.
Results obtained at one sampling rate do not necessarily predict behaviour at another.
Users evaluating a model for a specific application should run the relevant test cases at the sampling rate that application requires.

## References

1. A. Farina, "Simultaneous Measurement of Impulse Response and Distortion with a Swept-Sine Technique," in *108th AES Convention*, Paris, France, 2000, AES Paper 5093.

2. A. Huovilainen, "Non-Linear Digital Implementation of the Moog Ladder Filter," in *Proceedings of the International Conference on Digital Audio Effects (DAFx)*, Naples, Italy, 2004.

3. V. Zavalishin, *The Art of VA Filter Design*, 2012. Native Instruments white paper. URL: https://www.native-instruments.com/fileadmin/ni_media/downloads/pdf/VAFilterDesign_2.1.2.pdf

4. S. D'Angelo and V. Välimäki, "An Improved Virtual Analog Model of the Moog Ladder Filter," in *Proc. IEEE International Conference on Acoustics, Speech and Signal Processing (ICASSP)*, Vancouver, Canada, 2013, pp. 729–733. DOI: [10.1109/ICASSP.2013.6637744](https://doi.org/10.1109/ICASSP.2013.6637744)

5. S. D'Angelo and V. Välimäki, "Generalized Moog Ladder Filter: Part II---Explicit Nonlinear Model through a Novel Delay-Free Loop Implementation Method," *IEEE/ACM Transactions on Audio, Speech, and Language Processing*, vol. 22, no. 12, pp. 1873–1883, 2014. DOI: [10.1109/TASLP.2014.2352556](https://doi.org/10.1109/TASLP.2014.2352556)

6. T. Voipio (mystran), "Cheap Non-Linear Zero-Delay Filters", KVR Audio Forum, 2012. URL: https://www.kvraudio.com/forum/viewtopic.php?t=350246

7. Teensy Audio Library. URL: https://github.com/PaulStoffregen/Audio

8. DaisySP DSP Library. URL: https://github.com/electro-smith/DaisySP

9. ngspice Circuit Simulator. URL: https://ngspice.sourceforge.io/

The benchmark itself is usable independently of the companion paper.
Paper material, when present, lives under [`paper/`](paper/README.md).
