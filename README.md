# Moog Ladder Filter Testbench

This repository is a testbench for comparing an analog SPICE reference of the Moog ladder filter with digital filter implementations, referred to here as digital ladder-filters.

The central question addressed in this repository is the following.

How close does a virtual-analog digital ladder-filter need to be to the analog reference to be sufficient?

This testbench compares digital ladder-filters from the following perspectives.

- linear-domain frequency characteristics
- self-oscillation characteristics
- nonlinear behaviour and timbre

In the linear domain, the focus is the basic accuracy of the model as a low-pass filter.
For self-oscillation, the focus is its suppression and sustain characteristics.
In the nonlinear domain, the focus is large-signal behaviour and the timbral changes that result from it.

## Hypothesis

The hypothesis examined in this repository is the following.

The differences between digital ladder-filters are determined less by their linear behaviour than by their nonlinear behaviour and timbre.

Many implementations show broadly similar behaviour in the linear domain.
By contrast, much larger differences appear in cutoff shift under increased input level, resonance compression, self-oscillation sustain, and harmonic structure.

For that reason, linear frequency response alone is not sufficient when comparing virtual-analog digital ladder-filters.
Nonlinear behaviour must also be examined together with the timbral differences it produces.

## Scope

This testbench is intended to compare how closely digital ladder-filters reproduce the behaviour of an analog Moog ladder reference.

Its main focus is on linear-domain frequency characteristics, self-oscillation characteristics, and nonlinear behaviour and timbre.

CPU cost, UI behaviour, real-time parameter modulation, plugin integration, and product-level readiness are outside the scope of this repository.

## Models

The digital ladder-filters compared here include not only implementations with an explicit ladder structure, but also implementations that approximate the behaviour of the Moog ladder filter.

| Model | Algorithm | Saturator stages |
|-------|-----------|-----------------|
| `spice` | Authentic BJT ladder (ngspice) | 5 (BJT differential pairs) |
| `huovilainen2004` | Huovilainen New Moog (HNM) | 5 (input + 4 stages) |
| `mystran2012` | Mystran "Cheap non-linear zero-delay filters" | 5 (input + 4 stages) |
| `mystran2012_sat_scaled` | Mystran 2012 variant with scaled saturator input | 5 (input + 4 stages) |
| `dangelo2014` | D'Angelo & Valimaki (IEEE/ACM TASLP 2014) | 5 (input + 4 stages) |
| `juce` | JUCE `dsp::LadderFilter` | 2 (input + feedback) |
| `juce_io_scaled` | JUCE variant with tuned input/output scaling | 2 (input + feedback) |
| `teensy` | Teensy Audio Library `AudioFilterLadder` (HNM port) | 1 (input only) |
| `teensy_io_scaled` | Teensy variant with tuned input/output scaling | 1 (input only) |
| `daisy` | DaisySP `LadderFilter` (HNM port) | 1 (input only) |
| `daisy_io_scaled` | DaisySP variant with tuned input/output scaling | 1 (input only) |

## Test Cases

Each case is designed to examine one aspect of linear-domain frequency behaviour, self-oscillation behaviour, or nonlinear behaviour and timbre.

| Case | What it measures |
|------|-----------------|
| `linear_frequency_response` | Frequency response via ESS deconvolution (9 octaves, k=2) |
| `linear_resonance_peak` | Resonance peak frequency and height vs cutoff |
| `linear_resonance_gain` | Q factor of resonance peak (derived from `linear_resonance_peak`) |
| `self_oscillation_sustain` | Self-oscillation suppression and sustain near k=4 |
| `nonlinear_cutoff_shift` | Cutoff frequency shift under large-signal input |
| `nonlinear_harmonic_spectra` | Harmonic distortion spectra via Farina (2000) ESS deconvolution |
| `nonlinear_harmonic_evolution` | Harmonic evolution vs input amplitude and resonance |

## Key Findings

1. In the linear domain, many digital ladder-filters behave similarly.
   Frequency response, resonance-peak position, and Q factor alone do not separate implementations strongly.

2. The main differences appear in nonlinear behaviour and timbre.
   Clear differences emerge in large-signal cutoff shift, resonance compression, self-oscillation sustain, and harmonic structure.

3. Differences in nonlinear behaviour are strongly influenced by saturation level management and structure.
   To reproduce nonlinear behaviour and timbre close to the analog reference, it matters both at what level the saturators operate and how they are structurally arranged.
   A controlled comparison between `mystran2012` and `mystran2012_sat_scaled`
   shows that saturator-input tuning alone can materially change nonlinear
   behaviour and timbre relative to the SPICE reference.

These nonlinear differences are influenced not only by the algorithm itself,
but also by the signal scale assumed by each implementation. Some models are
designed around normalized floating-point DSP signals, while others inherit
library-specific conventions such as int16 block processing. The analog SPICE
reference, by contrast, is defined in physical voltage units. As a result,
input level handling is part of the model behaviour being compared.

## Requirements

- **CMake** 3.22 or later
- **C++20** compiler (Clang or GCC)
- **Python** 3.9 or later
- **[ngspice](https://ngspice.sourceforge.io/)** — required for SPICE simulation

### Install ngspice

```bash
# macOS (Homebrew)
brew install ngspice

# Ubuntu / Debian
sudo apt install ngspice
```

## Setup and Build

Clone with submodules:

```bash
git clone --recurse-submodules https://github.com/oyama/ladder-filter-test-bench.git
cd ladder-filter-testbench
```

Configure, build, and run all cases (Python venv is created automatically in `.venv`):

```bash
cmake -S . -B build
cmake --build build --target plots
```

Plots are written to `build/results/<case_name>/Figure_*.png`.

## Usage

The primary entry point is `testbench.run`.
It drives both ngspice-based analog reference measurements and C++ digital ladder-filter implementations through a single Python interface, then generates a plot from the selected outputs.

Use it when you want to regenerate one case for a selected set of models and plot only those results.

To regenerate selected models for one case and plot only those models:

```bash
.venv/bin/python -m testbench.run --case nonlinear_cutoff_shift \
                              --model spice dangelo2014 juce
```

Per-model sampling-rate overrides use the same `model@rate` form as CMake:

```bash
.venv/bin/python -m testbench.run --case self_oscillation_sustain \
                              --model spice teensy@44100 mystran2012
```

List available cases and models:

```bash
.venv/bin/python -m testbench.run --list
```

If needed, lower-level execution paths can be inspected in `CMakeLists.txt`
and the underlying `testbench.spice`, `testbench.plot`, and `build/testbench` entry points.

To add a new digital ladder-filter implementation, see
[`models/README.md`](models/README.md).
