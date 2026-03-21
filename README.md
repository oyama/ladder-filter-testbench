# Moog Ladder Filter Testbench

This repository benchmarks digital ladder-filter implementations against a
common SPICE reference of the Moog ladder filter.

The core claim is simple: linear agreement is useful, but it is not enough.
The strongest differences between ladder-filter implementations usually appear
under nonlinear operation: harmonic structure, large-signal cutoff shift,
self-oscillation behaviour, and saturation placement.

## Demo

This demo compares the analog SPICE Moog ladder reference with several digital ladder-filter implementations during a high-resonance cutoff sweep.
It is intended to show, at a glance, what this repository is comparing: how each model tracks the sweep, reshapes the spectrum, and departs from the analog reference under nonlinear conditions.
The point is to make the comparison target clear before getting into the detailed plots and metrics.

https://github.com/user-attachments/assets/21a715db-37cb-435d-bdeb-bfac458096b1

## What This Repository Is For

Many ladder-filter implementations look broadly similar in a linear frequency
response plot. That does not mean they behave similarly once resonance and
drive are high enough for the nonlinear structure to matter.

This testbench is designed to make that difference explicit. It compares
multiple ladder-style implementations under a shared reference and a shared set
of operating conditions, so that linear and nonlinear agreement can be read in
one quantitative frame before any listening-based interpretation.

The scope is deliberately narrow. This repository focuses on ladder behaviour:
linear frequency characteristics, self-oscillation, large-signal cutoff shift,
and harmonic structure. CPU cost, UI behaviour, host automation, audio-rate
parameter smoothing, and product-level readiness are outside scope.

## Key Findings

1. In the linear domain, many digital ladder-filters behave similarly.
   Frequency response, resonance-peak position, and Q factor alone do not separate implementations strongly.

2. The main differences appear in nonlinear behaviour and timbre.
   Clear differences emerge in large-signal cutoff shift, resonance compression, self-oscillation sustain, and harmonic structure.

3. Differences in nonlinear behaviour are strongly influenced by saturation level management and structure.
   To reproduce nonlinear behaviour and timbre close to the analog reference,
   it matters both at what level the saturators operate and how they are
   structurally arranged. Where needed, the benchmark applies boundary-level
   I/O scaling so that compared models operate in a shared signal domain
   without changing their internal DSP structure. A controlled comparison
   against the unscaled Mystran 2012 implementation showed that the saturator
   operating point alone can materially change nonlinear behaviour and timbre
   relative to the SPICE reference (see [Models](#models)).

## Models

The digital ladder-filters compared here include not only implementations with an explicit ladder structure, but also implementations that approximate the behaviour of the Moog ladder filter.

For consistency, some integrations apply analog-domain I/O scaling at the
boundary when the underlying implementation expects a different internal signal
scale than the SPICE reference. This keeps the compared models in a shared
operating domain without changing their internal DSP structure.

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

<img width="1885" height="1575" alt="Figure_main_mixed_spectra" src="https://github.com/user-attachments/assets/224b369e-512d-46bb-b5c7-43acbc9dbf6e" />


The nonlinear harmonic spectra figure above compares `spice`,
`huovilainen2004`, `dangelo2014`, and `zavalishin2012` so the kinds of
deviations surfaced by the benchmark are visible at a glance.

To regenerate selected models for one case and plot only those models:

```bash
python -m testbench.run nonlinear_cutoff_shift \
                        --models spice dangelo2014 mystran2012
```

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
Listen to `build/audio/nonlinear_drive_sweep/huovilainen2004.wav` or
`build/audio/nonlinear_drive_sweep/mystran2012.wav` to hear how the same
C2 sawtooth morphs as each model's saturation structure activates.

Available audio cases:
- `nonlinear_drive_sweep` (default)
- `nonlinear_cutoff_sweep`

Each WAV contains five amplitude levels of a sawtooth input (0.001–0.390 V,
linearly spaced in the SPICE voltage domain) passed through the ladder filter.
The fundamental (H1) is held constant across segments so that harmonic
redistribution caused by saturation is audible as pure timbre change.

Default parameters match the `nonlinear_drive_sweep` test case:
C2 (65.41 Hz) sawtooth, cutoff 1000 Hz, resonance k = 0, 48 kHz.

```bash
# Generate default audio demos for nonlinear_drive_sweep
python -m testbench.audio

# Specific models only
python -m testbench.audio --model huovilainen2004 mystran2012

# Generate the resonant cut-off sweep audio demo
python -m testbench.audio --case nonlinear_cutoff_sweep --model spice daisy mystran2012

# Force regeneration (including CSVs)
python -m testbench.audio --force
```

WAV files are written to `build/audio/`, with per-case subdirectories where needed.
For a quick preview, listen to `build/audio/nonlinear_drive_sweep/huovilainen2004.wav`
and `build/audio/nonlinear_drive_sweep/mystran2012.wav` to hear how the same C2 sawtooth morphs as each model's saturation structures kick in.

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
| `nonlinear_drive_sweep` | Per-harmonic (H2–H9) harmonic spectrum RMSE vs SPICE at k=0 (dB) |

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
