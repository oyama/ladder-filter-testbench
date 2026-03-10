# Moog Ladder Filter Testbench

Testbench for evaluating digital implementations of the Moog Ladder Filter.
Compares an analog SPICE simulation (reference) with various digital models
and visualizes results using a common CSV output format and shared analysis scripts.

## Scope

This project is a measurement tool for comparing how closely digital ladder
filter implementations reproduce the behaviour of an analog ladder filter
reference.

The focus is on core filter behaviour: linear response, resonance behaviour,
self-oscillation, large-signal cutoff shift, and harmonic distortion.

It is not intended as a benchmark for product-readiness. CPU cost, UI-facing
behaviour, real-time parameter modulation, and plugin integration concerns are
outside the current scope.

## Models

| Model | Algorithm | Saturator stages | Sample rate |
|-------|-----------|-----------------|-------------|
| `spice` | Authentic BJT ladder (ngspice) | 5 (BJT differential pairs) | Depends on test case |
| `huovilainen2004` | Huovilainen New Moog (HNM) | 5 (input + 4 stages) | Depends on test case |
| `mystran2012` | Mystran zero-delay feedback | 5 (input + 4 stages) | Depends on test case |
| `dangelo2014` | D'Angelo & Valimaki (IEEE/ACM TASLP 2014) | 5 (input + 4 stages) | Depends on test case |
| `juce` | JUCE `dsp::LadderFilter` | 2 (input + feedback) | Depends on test case |
| `daisy` | DaisySP `LadderFilter` (HNM port) | 1 (input only) | Depends on test case |
| `teensy` | Teensy Audio `AudioFilterLadder` (HNM port) | 1 (input only) | 44.1 kHz |

## Test Cases

| Case | What it measures |
|------|-----------------|
| `linear_frequency_response` | Frequency response via ESS deconvolution (9 octaves, k=2) |
| `linear_resonance_peak` | Resonance peak frequency and height vs cutoff |
| `linear_resonance_gain` | Q factor of resonance peak (derived from `linear_resonance_peak`) |
| `self_oscillation_sustain` | Self-oscillation onset and waveform near k=4 |
| `nonlinear_cutoff_shift` | Cutoff frequency shift under large-signal input |
| `nonlinear_harmonic_spectra` | Harmonic distortion spectra via Farina (2000) ESS deconvolution |
| `nonlinear_harmonic_evolution` | Harmonic evolution vs input amplitude and resonance |

## Key Findings

1. **Linear behaviour is broadly consistent across models.** Frequency response,
   resonance peak frequency, and measured Q track the SPICE reference well over
   most of the tested range.

2. **The main differences appear in the nonlinear domain.** Large-signal cutoff
   shift and harmonic distortion separate the models much more clearly than the
   linear tests do.

3. **Two factors dominate nonlinear accuracy.**
   The first is saturator operating level: in this testbench, Huovilainen 2004
   and D'Angelo 2014 normalise by 2·V_T internally, while Mystran 2012, JUCE,
   DaisySP, and Teensy Audio rely on the harness to place signals on the same
   voltage scale in nonlinear tests.
   The second is saturator count: the analog ladder contains four BJT
   differential pairs, and models with a tanh at every stage reproduce the
   SPICE harmonic structure more closely than implementations with only one or
   two nonlinear stages.

## Requirements

- **CMake** 3.22 or later
- **C++20** compiler (Clang or GCC)
- **Python** 3.11 or later
- **[ngspice](https://ngspice.sourceforge.io/)** — required for SPICE simulation

### Install ngspice

```bash
# macOS (Homebrew)
brew install ngspice

# Ubuntu / Debian
sudo apt install ngspice
```

## Setup

Clone with submodules:

```bash
git clone --recurse-submodules <repo-url>
cd ladder-filter-testbench
```

Configure (Python venv is created automatically in `.venv`):

```bash
cmake -S . -B build
```

## Build

```bash
cmake --build build --target testbench
```

## Running Test Cases

Each case has two targets:

- `case_<name>` — run all models and write CSVs to `build/out/<name>/`
- `case_<name>_plot` — generate a comparison plot from those CSVs

### Run a single case

```bash
# Generate comparison plot
cmake --build build --target case_linear_frequency_response_plot
```

Output: `build/out/linear_frequency_response/Figure_1.png`

### Run all cases

```bash
cmake --build build --target case_linear_frequency_response_plot \
                    --target case_linear_resonance_peak_plot \
                    --target case_linear_resonance_gain_plot \
                    --target case_self_oscillation_sustain_plot \
                    --target case_nonlinear_cutoff_shift_plot \
                    --target case_nonlinear_harmonic_spectra_plot \
                    --target case_nonlinear_harmonic_evolution_plot
```

### Run a single model manually

```bash
build/testbench --case linear_frequency_response --model dangelo2014 \
                --output /tmp/dangelo.csv

build/testbench --case linear_frequency_response --model teensy \
                --output /tmp/teensy.csv
```

List available cases and models:

```bash
build/testbench --list
```

## Output

CSVs are written to `build/out/<case_name>/<model_name>.csv`.
Plots are written to `build/out/<case_name>/Figure_*.png`.
