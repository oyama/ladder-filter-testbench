# Models

This directory contains the digital filter models compared by the testbench.
It also contains comparison variants derived from an existing model, such as
alternate saturation-placement variants, when a specific implementation detail
needs to be isolated and compared explicitly.

Use a separate variant only when the comparison target is intentionally
different from the original model.

Each model lives in `models/<name>/` and is exposed to the harness through a
small C++ type that implements the `LadderFilter` interface.

Design rules:

- Keep each model self-contained under `models/<name>/`.
- Vendor third-party code under `models/<name>/lib/` when possible.
- Enable models explicitly in the top-level `CMakeLists.txt`; do not auto-discover them.

This keeps optional third-party dependencies and their license boundaries
explicit, instead of making them look like an inseparable part of the core
repository. In this public repository, dependencies such as Csound, JUCE, and
VCV Rack Fundamental are expected to be added manually under `models/<name>/lib/`
when those models are needed.

## Directory Layout

Create a new directory:

```text
models/<name>/
├── CMakeLists.txt
└── ladder_filter.hpp
```

If the implementation needs `.cpp` files or third-party sources, add them in
that directory or compile them from a vendored submodule in `CMakeLists.txt`.
When possible, keep third-party code under `models/<name>/lib/` so the model
owns its dependency layout.

For interface-only variants, copying and modifying `ladder_filter.hpp` is often
sufficient. If the comparison requires changing the underlying DSP core rather
than only interface-level scaling or parameter mapping, copy the required
source files into the variant directory and keep the diff against the original
as small as possible.

Examples of intentional comparison variants in this repository include
`zavalishin2012_boundary_in_fb` and `zavalishin2012_boundary_in`, which implement boundary saturation while keeping the same
ladder-solver framing while changing where the nonlinearity is placed.

## Required C++ Interface

Every model must satisfy the `LadderFilterModel` concept in
[src/model_api.hpp](../src/model_api.hpp):

```cpp
class LadderFilter {
public:
    explicit LadderFilter(float sampling_rate);
    void clear();
    void set_cutoff(float hz);
    void set_resonance(float k);
    float process(float x);
};
```

Semantics:

- `sampling_rate` is the requested test rate in Hz.
- `clear()` resets all internal state.
- `set_cutoff()` takes cutoff frequency in Hz.
- `set_resonance()` takes the shared testbench resonance parameter `k`.
- `process()` consumes one sample and returns one sample.

## Resonance and Gain Conventions

The testbench compares models using a common resonance convention where
self-oscillation onset lies near `k ~= 4`. The dedicated
`self_oscillation_sustain` case itself is evaluated at a slightly higher fixed
point (`k=4.3`) so that sustained oscillation amplitude can be compared after
onset has already been reached. If the integrated implementation uses a
different range or internal mapping, convert it inside `set_resonance()`.
This normalization is meant to align nominal control usage at the model
boundary, not to force identical sustained oscillation amplitudes.

If the implementation has built-in passband compensation, extra drive, or a
fixed output gain, neutralize that inside the model integration layer so the
model is compared against the others on equal terms.

Likewise, if the integrated implementation expects a different internal signal
scale than the SPICE reference, correct the input/output voltage scale so the
saturator operates at a consistent level across models. Prefer doing this as
part of the main integration layer instead of creating a separate variant, unless the
point of the comparison is to isolate that scaling choice itself.

Examples:

- [models/daisy/ladder_filter.hpp](daisy/ladder_filter.hpp)
- [models/dangelo2014/ladder_filter.hpp](dangelo2014/ladder_filter.hpp)
- [models/teensy/ladder_filter.hpp](teensy/ladder_filter.hpp)

## Sample Rate Constraints

If a model does not truly support arbitrary sample rates, document that clearly
in the integration layer and enforce it at the integration boundary.

The current example is `teensy`, which always runs at 44.1 kHz regardless of
the constructor argument. The CLI compensates for that in
[src/tests/main.cpp](../src/tests/main.cpp).

If your model has a fixed rate, add the same kind of protection rather than
quietly emitting misleading CSV metadata.

## CMake Integration

### Model within this repository

Add the model to the top-level [CMakeLists.txt](../CMakeLists.txt) with a
single `testbench_register_model()` call:

```cmake
testbench_register_model(<name> DEFAULT)
```

This call:

- runs `add_subdirectory(models/<name>)` automatically
- registers the model in the generated `model_registry.hpp`
- adds it to `TESTBENCH_DEFAULT_MODELS` (because `DEFAULT` is specified)

Available keyword arguments:

| Keyword | Default | Description |
|---------|---------|-------------|
| first positional argument | — | Model name string (required). Used in `--models`, CSV filenames, and plots. |
| `NAMESPACE` | same as `NAME` | C++ namespace and CMake target name (by convention these are equal). |
| `DIRECTORY` | `models/<NAME>` | Subdirectory path relative to the source root. |
| `DEFAULT` | off | Include in `TESTBENCH_DEFAULT_MODELS`. |
| `DEFAULT_SAMPLING_RATE` | — | Appends `@<hz>` to the default entry (e.g. for fixed-rate models). |

When the C++ namespace and CMake target differ from the model registration name,
you can declare them from inside the model's own `CMakeLists.txt` instead of
passing `NAMESPACE` to the top-level call:

```cmake
testbench_set_model_namespace(teensy_model)
```

This keeps the namespace detail co-located with the model's build definition.

Use the simplest CMake target shape that fits the implementation inside
`models/<name>/CMakeLists.txt`:

- Header-only implementations use an `INTERFACE` library.
- Implementations with compiled sources use a `STATIC` library.

Examples:

- [models/dangelo2014/CMakeLists.txt](dangelo2014/CMakeLists.txt)
- [models/daisy/CMakeLists.txt](daisy/CMakeLists.txt)
- [models/teensy/CMakeLists.txt](teensy/CMakeLists.txt)

### Model in an external repository

Models whose upstream dependencies are not bundled in this public repository
(for example because of GPL, LGPL, AGPL, or commercial-license boundaries) can
still be integrated by cloning or adding those dependencies manually under
`models/<name>/lib/`. Prefer placing the model itself directly at `models/<name>/`
so the top-level project still sees a normal model directory.

1. Clone or add the external model repository:

   ```bash
   git submodule add <url> models/<name>
   ```

2. In the top-level `CMakeLists.txt`, call `testbench_register_model()` as
   usual:

   ```cmake
   testbench_register_model(<name>)
   ```

   The external repository must contain a `CMakeLists.txt` and a
   `ladder_filter.hpp` that satisfy the interface described above.

## Case Registration

`testbench_register_model()` only makes the model available to the C++
`testbench` binary. It does not automatically include the model in Python-side
comparison runs. Models without `DEFAULT` must be added explicitly on the CLI:

```bash
testbench-run linear_frequency_response \
  --models spice huovilainen2004 <name>
```

Models marked `DEFAULT` are still available for repositories or scripts that
want to define their own default comparison sets, but the current build system
does not generate per-case CMake targets.

## Plot Style

Add an entry in [testbench/plot/styles.py](../testbench/plot/styles.py) so the
model appears in plots with a consistent label and a default visual style:

```python
"<name>": {"label": "<Display Name>", "color": "<color>",
            "linewidth": 0.8, "linestyle": "-"},
```

The label is used everywhere. The default colour and line style are used by
multi-panel plots and as the base style for model-specific displays. Single-plot
comparison overlays may override the colour assignment based on the user-specified
model order so a small selected subset remains easy to read.

Also add the name to `MODEL_ORDER` in the same file to control its position in
plot legends and metric tables.

## Verification

Minimum checks after adding a model:

```bash
cmake -B build   # re-run CMake to regenerate model_registry.hpp
cmake --build build --target testbench
./build/testbench --list
./build/testbench linear_frequency_response --models <name> --output /tmp/<name>.csv
cmake --build build --target case_linear_frequency_response
```

If the model has a fixed sample rate, also verify the CLI rejects unsupported
rates or otherwise forces the correct effective rate.

## Recommended Documentation in the Integration Layer

At the top of `ladder_filter.hpp`, document:

- provenance of the algorithm or upstream implementation
- what was changed in the integration layer
- resonance mapping
- gain normalization or compensation disabled
- sample rate limitations
- any latency, block processing, oversampling, or quantization behavior

That context matters because this repository is not only a benchmark runner; it
is also a record of how each external implementation was adapted for fair
comparison.
