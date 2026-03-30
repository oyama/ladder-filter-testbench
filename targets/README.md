# Targets

`targets/` holds runtime-oriented builds that complement the existing
quality-focused `testbench/` tooling.

The intent is to keep algorithm evaluation and platform benchmarking separate:

- `testbench/`
  - SPICE comparison
  - harmonic/error plots
  - quality regression checks
- `targets/`
  - host-side microbenchmarks
  - board-level cycle measurements
  - platform-specific integration experiments

Directory layout:

- `common/`
  - shared benchmark data structures and helper logic
- `host_bench/`
  - desktop microbenchmark target
- `pico2/`
  - Pico SDK target for RP2350 benchmarking

Recommended build directories:

- `build-target-host/`
- `build-target-pico2/`

For board targets, benchmark output should be emitted as CSV over UART so the
result stream can be captured directly from a serial terminal. A startup wait
is included before measurement begins to allow terminal attachment after reset.

The Pico target exposes workload parameters as CMake cache variables, but the
default configure path only needs `PICO_SDK_PATH`.

Current focus:

- `RP2350 copy_to_ram`
  - primary cycle benchmark target
