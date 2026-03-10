# Moog Ladder Filter Testbench

Testbench for evaluating digital implementations of the Moog Ladder Filter.
Compares an analog SPICE simulation (reference) with various digital models
and visualizes results using a common CSV output format and shared analysis scripts.

## Models

| Model | Algorithm | Saturator stages | Sample rate |
|-------|-----------|-----------------|-------------|
| `spice` | Authentic BJT ladder (ngspice) | 5 (BJT differential pairs) | 384 kHz |
| `huovilainen2004` | Huovilainen New Moog (HNM) | 5 (input + 4 stages) | 384 kHz |
| `mystran2012` | Mystran zero-delay feedback | 5 (input + 4 stages) | 384 kHz |
| `dangelo2014` | D'Angelo & Valimaki (DAFX 2014) | 5 (input + 4 stages) | 384 kHz |
| `juce` | JUCE `dsp::LadderFilter` | 2 (input + feedback) | 384 kHz |
| `daisy` | DaisySP `LadderFilter` (HNM port) | 1 (input only) | 384 kHz |
| `teensy` | Teensy Audio `AudioFilterLadder` (HNM port) | 1 (input only) | 44.1 kHz |

## Test Cases

| Case | What it measures |
|------|-----------------|
| `linear_frequency_response` | Frequency response via ESS deconvolution (9 octaves, k=2) |
| `resonance_peak_accuracy` | Resonance peak frequency and height vs resonance k |
| `resonance_q_accuracy` | Q factor of resonance peak (derived from `resonance_peak_accuracy`) |
| `self_oscillation_sustain` | Self-oscillation onset and waveform near k=4 |
| `nonlinear_fc_shift` | Cutoff frequency shift under large-signal input |
| `nonlinear_harmonics` | Harmonic distortion spectra via Farina (2000) ESS deconvolution |

## Key Findings

Digital ladder filter implementations reproduce **linear-domain behaviour faithfully** — frequency response shape, resonance peak frequency, and Q factor align well across all models when compared against the SPICE reference.

Accuracy diverges in the **nonlinear domain**. Two independent factors govern how well a model reproduces the analog harmonic distortion profile:

**1. Saturator input level.** In the analog circuit the operating point of each tanh stage is governed by the BJT thermal voltage (V_T ≈ 26 mV). Academic implementations (Huovilainen 2004, Mystran 2012, D'Angelo 2014) normalise by 2·V_T internally; embedded/mobile-oriented ports (JUCE, DaisySP, Teensy Audio) do not, making the effective saturation depth input-amplitude-dependent rather than physically grounded.

**2. Number of saturator stages.** The analog ladder contains four BJT differential pairs, each contributing its own nonlinearity. Models that place tanh at every stage (Huovilainen 2004, Mystran 2012, D'Angelo 2014: all 5 stages) reproduce the complex even/odd harmonic mix seen in SPICE — including the characteristic behaviour where even-order harmonics dominate at moderate drive levels. Models that reduce the saturator count for implementation simplicity (JUCE: 2 stages, DaisySP/Teensy: 1 stage) produce a qualitatively simpler and flatter harmonic distribution that diverges from the analog reference even when the input level is correctly normalised.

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

Configure (Python venv is created automatically in `build/.venv`):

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
# Generate all model CSVs
cmake --build build --target case_linear_frequency_response_plot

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
```

List available cases and models:

```bash
build/testbench --list
```

## Output

CSVs are written to `build/out/<case_name>/<model_name>.csv`.
Plots are written to `build/out/<case_name>/Figure_*.png`.

### CSV format

```
cutoff_hz, resonance_k, input_amp, sampling_rate, num_samples, time_s, input_v, output_v
```
