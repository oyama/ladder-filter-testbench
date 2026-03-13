# Adding a Model

This directory contains the digital filter models compared by the testbench.
It also contains comparison variants derived from an existing model, such as
`*_io_scaled` and `*_sat_scaled`, when a specific implementation detail needs
to be isolated and compared explicitly.

Use a separate variant only when the comparison target is intentionally
different from the original model.

Each model lives in `models/<name>/` and is exposed to the harness through a
small C++ type that implements the `LadderFilter` interface.

## Directory Layout

Create a new directory:

```text
models/<name>/
├── CMakeLists.txt
└── ladder_filter.hpp
```

If the implementation needs `.cpp` files or third-party sources, add them in
that directory or compile them from a vendored submodule in `CMakeLists.txt`.

For interface-only variants, copying and modifying `ladder_filter.hpp` is often
sufficient. If the comparison requires changing the underlying DSP core rather
than only interface-level scaling or parameter mapping, copy the required
source files into the variant directory and keep the diff against the original
as small as possible.

## Required C++ Interface

Every model must satisfy the `LadderFilterModel` concept in
[src/model_api.hpp](/../src/model_api.hpp):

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
self-oscillation begins near `k ~= 4`. If the wrapped implementation uses a
different range or internal mapping, convert it inside `set_resonance()`.

If the implementation has built-in passband compensation, extra drive, or a
fixed output gain, neutralize that inside the model integration layer so the
model is compared against the others on equal terms.

Examples:

- [models/daisy/ladder_filter.hpp](daisy/ladder_filter.hpp)
- [models/juce/ladder_filter.hpp](juce/ladder_filter.hpp)
- [models/teensy/ladder_filter.hpp](teensy/ladder_filter.hpp)

## Sample Rate Constraints

If a model does not truly support arbitrary sample rates, document that clearly
in the wrapper and enforce it at the integration boundary.

The current example is `teensy`, which always runs at 44.1 kHz regardless of
the constructor argument. The CLI compensates for that in
[src/tests/main.cpp](../src/tests/main.cpp).

If your model has a fixed rate, add the same kind of protection rather than
quietly emitting misleading CSV metadata.

## CMake Integration

Add the new model subdirectory in the top-level
[CMakeLists.txt](../CMakeLists.txt):

```cmake
add_subdirectory(models/<name>)
```

Then add the model target to `TESTBENCH_MODEL_TARGETS`:

```cmake
set(TESTBENCH_MODEL_TARGETS
  ...
  <cmake_target>
)
```

Use the simplest target shape that fits the implementation:

- Header-only implementations can use an `INTERFACE` library.
- Implementations with compiled sources should use a `STATIC` library.

Examples:

- [models/dangelo2014/CMakeLists.txt](dangelo2014/CMakeLists.txt)
- [models/juce/CMakeLists.txt](juce/CMakeLists.txt)
- [models/daisy/CMakeLists.txt](daisy/CMakeLists.txt)

## Registry Integration

Register the model in
[src/model_registry.hpp](../src/model_registry.hpp):

1. Add `#include "models/<name>/ladder_filter.hpp"`.
2. Add the public model name to `model_names()`.
3. Add a `dispatch_model()` branch that calls the model type.

The string in `model_names()` is the CLI name shown by `python -m testbench.run --list`
and the CSV filename stem used by the case targets and `testbench.run`.

## Case Registration

Adding a model library and registry entry is not enough to make the model run
in the benchmark targets. Each case opts into its model list explicitly in the
top-level [CMakeLists.txt](../CMakeLists.txt).

Add the model name to the relevant `register_test_case(... MODELS ...)` and
`register_plot_case(... MODELS ...)` calls:

```cmake
register_test_case(NAME linear_frequency_response
  MODELS spice ... <name>)
```

Use `register_plot_case(... MODELS ...)` when a plot reuses CSVs from another
case and still needs the model listed for legend/input ordering.

## Verification

Minimum checks after adding a model:

```bash
cmake --build build --target testbench
./build/testbench --list
./build/testbench --case linear_frequency_response --model <name> --output /tmp/<name>.csv
cmake --build build --target case_linear_frequency_response_plot
```

If the model has a fixed sample rate, also verify the CLI rejects unsupported
rates or otherwise forces the correct effective rate.

## Recommended Documentation in the Wrapper

At the top of `ladder_filter.hpp`, document:

- provenance of the algorithm or upstream implementation
- what was changed in the wrapper
- resonance mapping
- gain normalization or compensation disabled
- sample rate limitations
- any latency, block processing, oversampling, or quantization behavior

That context matters because this repository is not only a benchmark runner; it
is also a record of how each external implementation was adapted for fair
comparison.
