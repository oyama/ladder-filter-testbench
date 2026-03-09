# Moog Ladder Filter Testbench

Testbench for evaluating digital implementations of the Moog Ladder Filter.
Compares an analog SPICE simulation (reference) with various digital models
and visualizes results using a common CSV output format and shared analysis scripts.

## Models

| Model | Algorithm | Sample rate |
|-------|-----------|-------------|
| `spice` | Authentic BJT ladder (ngspice) | 384 kHz |
| `huovilainen2004` | Huovilainen New Moog (HNM) | 384 kHz |
| `mystran2012` | Mystran zero-delay feedback | 384 kHz |
| `dangelo2014` | D'Angelo & Valimaki (DAFX 2014) | 384 kHz |
| `juce` | JUCE `dsp::LadderFilter` | 384 kHz |
| `daisy` | DaisySP `LadderFilter` (HNM port) | 384 kHz |
| `teensy` | Teensy Audio `AudioFilterLadder` (HNM port) | 44.1 kHz |

## Test Cases

| Case | What it measures |
|------|-----------------|
| `linear_response_shape` | Frequency response via ESS deconvolution (9 octaves, k=2) |
| `resonance_peak_accuracy` | Resonance peak frequency and height vs resonance k |
| `resonance_q_accuracy` | Q factor of resonance peak (derived from `resonance_peak_accuracy`) |
| `self_oscillation` | Self-oscillation onset and waveform near k=4 |
| `nonlinear_fc_shift` | Cutoff frequency shift under large-signal input |
| `nonlinear_harmonics` | Harmonic distortion spectra via Farina (2000) ESS deconvolution |

## Key Findings

Digital ladder filter implementations reproduce **linear-domain behaviour faithfully** — frequency response shape, resonance peak frequency, and Q factor align well across all models when compared against the SPICE reference.

Accuracy diverges in the **nonlinear domain**. The input level to the saturator is a critical parameter: in the analog circuit it is governed by the BJT thermal voltage (V_T ≈ 26 mV), which sets the precise operating point of the tanh characteristic. Academic implementations (Huovilainen 2004, Mystran 2012, D'Angelo 2014) handle this with care, but embedded/mobile-oriented ports (JUCE, DaisySP, Teensy Audio) treat it loosely — the saturation gain is chosen for convenience rather than physical accuracy. As a result, harmonic distortion profiles differ substantially between these groups even when driven at the same nominal input amplitude.

## Requirements

- **CMake** 3.20 or later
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
cmake --build build --target case_linear_response_shape

# Generate comparison plot
cmake --build build --target case_linear_response_shape_plot
```

Output: `build/out/linear_response_shape/Figure_1.png`

### Run all cases

```bash
cmake --build build --target case_linear_response_shape_plot \
                    --target case_resonance_peak_accuracy_plot \
                    --target case_resonance_q_accuracy_plot \
                    --target case_self_oscillation_plot \
                    --target case_nonlinear_fc_shift_plot \
                    --target case_nonlinear_harmonics_plot
```

### Run a single model manually

```bash
build/testbench --case linear_response_shape --model dangelo2014 \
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
