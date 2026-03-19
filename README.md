# Moog Ladder Filter Testbench

This repository is a testbench for comparing an analog SPICE reference of the Moog ladder filter with digital ladder-filter implementations.

The central question: how close does a virtual-analog digital ladder-filter need to be to the analog reference to be sufficient?

This testbench finds that linear accuracy is necessary but not sufficient.
The clearest differences emerge in nonlinear behaviour, harmonic structure, and how saturation is managed.

## Demo

Public demo assets will be added after the repository launch.

### Harmonic Evolution Animation

<!-- TODO: insert animated GIF of nonlinear_harmonic_evolution plot
     showing H2–H9 levels vs input amplitude for all four representative models -->

### Audio Samples

Each clip is a C2 (65 Hz) sawtooth wave passed through a ladder filter at five
increasing input amplitudes (low → high).
The fundamental (H1) level is held constant across steps, so amplitude-driven
saturation is audible as pure timbre change — brightening harmonics at low
levels give way to a characteristic Moog warmth as the saturators compress at
higher levels.
One clip is generated per model; differences between clips reflect differences
in saturation structure.

<!-- TODO: insert audio player / download links for
     huovilainen2004.wav, daisy.wav,
     mystran2012.wav, faust.wav, spice.wav -->

## Hypothesis

The hypothesis: the differences between digital ladder-filters are determined less by their linear behaviour than by their nonlinear behaviour and the timbral differences it produces.

Many implementations show broadly similar behaviour in the linear domain.
By contrast, much larger differences appear in cutoff shift under increased input level, resonance compression, self-oscillation sustain, and harmonic structure.
For that reason, linear frequency response alone is not sufficient when comparing virtual-analog digital ladder-filters.
Nonlinear behaviour must also be examined together with the timbral differences it produces.

This testbench focuses on linear-domain frequency characteristics, self-oscillation characteristics, and nonlinear behaviour and the timbral differences it produces.
CPU cost, UI behaviour, real-time parameter modulation, plugin integration, and product-level readiness are outside its scope.

## Key Findings

1. In the linear domain, many digital ladder-filters behave similarly.
   Frequency response, resonance-peak position, and Q factor alone do not separate implementations strongly.

2. The main differences appear in nonlinear behaviour and timbre.
   Clear differences emerge in large-signal cutoff shift, resonance compression, self-oscillation sustain, and harmonic structure.

3. Differences in nonlinear behaviour are strongly influenced by saturation level management and structure.
   To reproduce nonlinear behaviour and timbre close to the analog reference, it matters both at what level the saturators operate and how they are structurally arranged.
   The testbench wrappers normalize input/output level where needed so that the
   saturators operate at a consistent level relative to the analog reference.
   In practice this means mapping external testbench signals into the analog
   ladder's `2*Vt`-scale domain before the nonlinear stages, then mapping the
   output back into the common external voltage domain.
   These are principled corrections to the operating point, not empirical fits to
   the SPICE output. A controlled comparison against the unscaled Mystran 2012
   implementation showed that the saturator operating point alone can
   materially change nonlinear behaviour and timbre relative to the SPICE reference
   (see [Models](#models) for the full list of implementations and their variants).

## Models

The digital ladder-filters compared here include not only implementations with an explicit ladder structure, but also implementations that approximate the behaviour of the Moog ladder filter.

For consistency, wrapper integrations apply analog-domain I/O scaling when the
underlying implementation expects a different internal signal scale than the
SPICE reference. This keeps the compared models on a shared saturation-level
basis without changing their internal DSP structure.

Models that rely on external dependencies not bundled in this public repository
are marked as optional below. These can be enabled later by placing the
required upstream code under `models/<name>/lib/`.

Optional model repositories:

- `csound`: <https://github.com/oyama/ladder-filter-testbench-model-csound>
- `juce`: <https://github.com/oyama/ladder-filter-testbench-model-juce>
- `vcvrack`: <https://github.com/oyama/ladder-filter-testbench-model-vcvrack>

| Model | Algorithm | Saturator stages |
|-------|-----------|-----------------|
| `spice` | Authentic BJT ladder (ngspice) | 5 (BJT differential pairs) |
| `huovilainen2004` | Huovilainen New Moog (HNM) | 5 (input + 4 stages) |
| `zavalishin2012` | Zavalishin TPT/ZDF transistor-cascade (*The Art of VA Filter Design*, 2012) | 5 (input + 4 stages) |
| `dangelo2014` | D'Angelo & Välimäki (IEEE/ACM TASLP 2014) | 5 (input + 4 stages) |
| `juce` *(optional)* | JUCE `dsp::LadderFilter` with analog-domain I/O scaling | 2 (input + feedback) |
| `teensy` | Teensy `AudioFilterLadder` (HNM port) with analog-domain I/O scaling | 1 (input only) |
| `daisy` | DaisySP `LadderFilter` (HNM port) with analog-domain I/O scaling | 1 (input only) |
| `csound` *(optional)* | Huovilainen-style nonlinear ladder (`moogladder` opcode) with analog-domain I/O scaling | 5 (input + 4 stages) |
| `mystran2012` | Mystran "Cheap non-linear zero-delay filters" with analog-domain I/O scaling | 5 (input + 4 stages) |
| `faust` | FAUST standard library `ve.moogLadder` — linear 4-pole TPT/ZDF ladder (no saturation) | 0 |

## Test Cases

Each case is designed to examine one aspect of linear-domain frequency behaviour, self-oscillation behaviour, or nonlinear behaviour and timbre.

| Case | What it measures |
|------|-----------------|
| `linear_frequency_response` | Frequency response via ESS deconvolution (8 octaves, k=2) |
| `linear_cutoff_accuracy` | Measured cutoff frequency accuracy (upper −3 dB crossing) vs nominal cutoff parameter |
| `linear_resonance_gain` | Q factor of resonance peak (same measurement as `linear_cutoff_accuracy`) |
| `self_oscillation_sustain` | Self-oscillation behaviour near k=4 — whether models sustain or suppress oscillation |
| `nonlinear_cutoff_shift` | Cutoff frequency shift under large-signal input |
| `nonlinear_harmonic_spectra` | Harmonic spectra via Farina (2000) ESS deconvolution |
| `nonlinear_harmonic_evolution` | Harmonic evolution vs input amplitude and resonance |
| `nonlinear_cutoff_sweep` | Harmonic evolution during a high-resonance cut-off sweep |

## Representative Metrics

The metrics below summarize the patterns described above.
These nonlinear differences are influenced not only by the algorithm itself,
but also by the signal scale assumed by each implementation. Some models are
designed around normalized floating-point DSP signals, while others inherit
library-specific conventions such as int16 block processing. The analog SPICE
reference, by contrast, is defined in physical voltage units. As a result,
input level handling is part of the model behaviour being compared.

In quantitative terms, the linear domain differences are modest: cutoff accuracy
is within 2 cents RMSE for the lowest-error implementations (`dangelo2014`,
`zavalishin2012`, `mystran2012`) and below 50 cents for most others.
Nonlinear differences are far larger: resonance peak shift under large-signal
input ranges from 5 cents RMSE (`huovilainen2004`) to over 400 cents
(`juce`).
H2–H5 harmonic spectrum RMSE vs SPICE ranges from under 1 dB
(`huovilainen2004`, `mystran2012`) to over 25 dB
(`teensy`).

Representative metrics vs SPICE for the default comparison models:

| Model | Linear cutoff RMSE (cents) | Large-signal cutoff-shift RMSE (cents) | H2–H5 average RMSE (dB) |
|-------|----------------------------|----------------------------------------|-------------------------|
| `huovilainen2004` | 18.965 | 4.727 | 1.653 |
| `zavalishin2012` | 1.702 | 10.848 | 2.176 |
| `dangelo2014` | 1.500 | 26.563 | 2.246 |

These values are representative rather than exhaustive.
Full per-case results are in the [Metrics Report](#quantitative-metrics-report).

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

Clone the repository:

```bash
git clone --recurse-submodules https://github.com/oyama/ladder-filter-testbench.git
cd ladder-filter-testbench
```

The bundled submodules are limited to permissively licensed dependencies used by
the default build. Some optional models depend on third-party code with separate
license boundaries and are therefore not vendored in this public repository.
Those optional model packages can be installed from their dedicated repositories,
then initialized under `models/<name>/lib/` when needed:

- `csound`: <https://github.com/oyama/ladder-filter-testbench-model-csound>
- `juce`: <https://github.com/oyama/ladder-filter-testbench-model-juce>
- `vcvrack`: <https://github.com/oyama/ladder-filter-testbench-model-vcvrack>

Configure, build, and run all cases (Python venv is created automatically in `.venv`):

```bash
cmake -S . -B build
cmake --build build --target plots
```

Plots are written to `build/results/<case_name>/Figure_*.png`.

## Usage

Activate the virtual environment first:

```bash
# macOS / Linux
source .venv/bin/activate

# Windows
.venv\Scripts\activate
```

### Plots

The primary entry point is `testbench.run`.
It drives both ngspice-based analog reference measurements and C++ digital ladder-filter implementations through a single Python interface, then generates a plot from the selected outputs.
CMake's built-in case targets use a standard comparison set by default, but
`testbench.run --models ...` lets you choose any registered subset explicitly.

![Nonlinear harmonic spectra sample](paper/figures/Figure_6_paper.png)

The nonlinear harmonic spectra shown above plots `spice`, `huovilainen2004`, `dangelo2014`, and `zavalishin2012` RF compared to the SPICE reference so you can immediately see the kinds of deviations the benchmark surfaces.

To regenerate selected models for one case and plot only those models:

```bash
python -m testbench.run nonlinear_cutoff_shift \
                        --models spice dangelo2014 mystran2012
```

See `paper/figures/Figure_6_paper.png` for an example of the nonlinear harmonic spectra plot that compares `spice`, `huovilainen2004`, `dangelo2014`, and `zavalishin2012` in the frequency domain.

Per-model sampling-rate overrides use the same `model@rate` form as CMake:

```bash
python -m testbench.run self_oscillation_sustain \
                        --models spice teensy@44100 mystran2012
```

Case-specific options are exposed directly on the unified CLI:

```bash
python -m testbench.run self_oscillation_sustain \
                        --models spice mystran2012 \
                        --cutoff-hz 1200 \
                        --input-freq 1000
```

List available cases and models:

```bash
python -m testbench.run --list
```

Show the available options for one case:

```bash
python -m testbench.run --describe-case self_oscillation_sustain
```

If needed, lower-level execution paths can be inspected in `CMakeLists.txt`
and the underlying `testbench.spice`, `testbench.plot`, and `build/testbench` entry points.

To add a new digital ladder-filter implementation, or to enable an optional
externally provided model such as `csound`, `juce`, or `vcvrack`, see
[`models/README.md`](models/README.md) and the model-specific repositories
listed above.

### Audio

`testbench.audio` generates WAV files that let you hear the timbral changes
that the nonlinear harmonic evolution plots show visually.
Listen to `build/audio/nonlinear_harmonic_evolution/huovilainen2004.wav` or
`build/audio/nonlinear_harmonic_evolution/mystran2012.wav` to hear how the same
C2 sawtooth morphs as each model's saturation structure activates.

Available audio cases:
- `nonlinear_harmonic_evolution` (default)
- `nonlinear_cutoff_sweep`

Each WAV contains five amplitude levels of a sawtooth input (0.001–0.390 V,
linearly spaced in the SPICE voltage domain) passed through the ladder filter.
The fundamental (H1) is held constant across segments so that harmonic
redistribution caused by saturation is audible as pure timbre change.

Default parameters match the `nonlinear_harmonic_evolution` test case:
C2 (65.41 Hz) sawtooth, cutoff 1000 Hz, resonance k = 0, 48 kHz.

```bash
# Generate default audio demos for nonlinear_harmonic_evolution
python -m testbench.audio

# Specific models only
python -m testbench.audio --model huovilainen2004 mystran2012

# Generate the resonant cut-off sweep audio demo
python -m testbench.audio --case nonlinear_cutoff_sweep --model spice daisy mystran2012

# Force regeneration (including CSVs)
python -m testbench.audio --force
```

WAV files are written to `build/audio/`, with per-case subdirectories where needed.
For a quick preview, listen to `build/audio/nonlinear_harmonic_evolution/huovilainen2004.wav`
and `build/audio/nonlinear_harmonic_evolution/mystran2012.wav` to hear how the same C2 sawtooth morphs as each model's saturation structures kick in.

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

## Quantitative Metrics Report

A summary report of quantitative metrics across all test cases can be generated with:

```bash
cmake --build build --target report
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
| `nonlinear_harmonic_spectra` | Per-harmonic (H2–H5) magnitude RMSE vs SPICE (dB) |
| `nonlinear_harmonic_evolution` | Per-harmonic (H2–H9) harmonic spectrum RMSE vs SPICE at k=0 (dB) |

The report can also be generated directly without CMake:

```bash
python -m testbench.report --build-dir build --output build/results/report.md
```

## References

1. A. Farina, "Simultaneous Measurement of Impulse Response and Distortion with a Swept-Sine Technique", presented at the 108th AES Convention, Paris, France, Feb. 2000, Paper 5093.

2. A. Huovilainen, "Non-Linear Digital Implementation of the Moog Ladder Filter", in Proceedings of the International Conference on Digital Audio Effects (DAFx-04), Naples, Italy, Oct. 2004, pp. 61–64. URL: https://dafx.de/paper-archive/2004/P_061.PDF

3. V. Zavalishin, "The Art of VA Filter Design", rev. 2.1.2, 2020. URL: https://www.native-instruments.com/fileadmin/ni_media/downloads/pdf/VAFilterDesign_2.1.2.pdf

4. S. D'Angelo and V. Välimäki, "Generalized Moog Ladder Filter: Part II — Explicit Nonlinear Model through a Novel Delay-Free Loop Implementation Method", IEEE/ACM Trans. Audio, Speech, Lang. Process., vol. 22, no. 12, pp. 1873–1883, Dec. 2014. DOI: [10.1109/TASLP.2014.2352556](https://doi.org/10.1109/TASLP.2014.2352556)

5. T. Voipio (mystran), "Cheap Non-Linear Zero-Delay Filters", KVR Audio Forum, 2012. URL: https://www.kvraudio.com/forum/viewtopic.php?t=350246

6. JUCE Framework. URL: https://github.com/juce-framework/JUCE

7. Teensy Audio Library. URL: https://github.com/PaulStoffregen/Audio

8. DaisySP DSP Library. URL: https://github.com/electro-smith/DaisySP

9. ngspice Circuit Simulator. URL: https://ngspice.sourceforge.io/
