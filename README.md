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

| Model | Algorithm | Saturator stages |
|-------|-----------|-----------------|
| `spice` | Authentic BJT ladder (ngspice) | 5 (BJT differential pairs) |
| `huovilainen2004` | Huovilainen New Moog (HNM) | 5 (input + 4 stages) |
| `mystran2012` | Mystran "Cheap non-linear zero-delay filters" | 5 (input + 4 stages) |
| `dangelo2014` | D'Angelo & Valimaki (IEEE/ACM TASLP 2014) | 5 (input + 4 stages) |
| `juce` | JUCE `dsp::LadderFilter` | 2 (input + feedback) |
| `daisy` | DaisySP `LadderFilter` (HNM port) | 1 (input only) |
| `teensy` | Teensy Audio Library `AudioFilterLadder` (HNM port) | 1 (input only) |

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

## Input Scaling and VT Normalisation

The nonlinearity in the analog ladder comes from BJT differential pairs whose
tanh transfer function is parameterised by the thermal voltage V_T ≈ 26 mV.
The operating level of each saturator is determined by the ratio of the signal
amplitude to 2·V_T.

Digital models differ in how they handle this scale:

- **Internally normalised** (`VT_NORMALIZED = true`): V_T scaling is embedded
  in the tanh argument inside the model (e.g. `tanh(x / (2·V_T))`), so the
  model's input and output are in physical voltage units with no external
  scaling needed.
  *Huovilainen 2004 and D'Angelo 2014 belong to this group.*

- **Not normalised** (`VT_NORMALIZED = false`): the model passes the signal
  straight into the tanh without V_T scaling, so it operates in dimensionless
  normalised units. At raw voltage amplitudes the saturator is far from its
  intended operating point; the caller must pre-scale the input by 1/(2·V_T)
  and post-scale the output by 2·V_T to reach the same operating level as the
  analog reference.
  *Mystran 2012, JUCE, DaisySP, and Teensy Audio belong to this group.*

If all models are driven with the same raw voltage amplitude without accounting
for this difference, the two groups appear to disagree on nonlinear behaviour
when in fact they are simply operating at different points on the tanh curve.
The testbench applies the 1/(2·V_T) pre-scale and 2·V_T post-scale for
non-normalised models in every nonlinear test case, so that all models are
evaluated at the same physical operating level.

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
git clone --recurse-submodules <repo-url>
cd ladder-filter-testbench
```

Configure, build, and run all cases (Python venv is created automatically in `.venv`):

```bash
cmake -S . -B build
cmake --build build --target plots
```

Plots are written to `build/out/<case_name>/Figure_*.png`.

## Running Individual Cases

Each case has two targets:

- `case_<name>` — run all models and write CSVs to `build/out/<name>/`
- `case_<name>_plot` — generate a comparison plot from those CSVs

```bash
cmake --build build --target case_linear_frequency_response_plot
```

To run a single model manually:

```bash
# Digital model
build/testbench --case linear_frequency_response --model dangelo2014 \
                --output /tmp/dangelo.csv

# SPICE reference
.venv/bin/python -m tools.spice --case linear_frequency_response \
                                --output /tmp/spice.csv
```

To regenerate selected models for one case and plot only those models:

```bash
.venv/bin/python -m tools.run --case nonlinear_cutoff_shift \
                              --model spice dangelo2014 juce
```

Per-model sampling-rate overrides use the same `model@rate` form as CMake:

```bash
.venv/bin/python -m tools.run --case self_oscillation_sustain \
                              --model spice teensy@44100 mystran2012
```

List available cases and models:

```bash
build/testbench --list
```
