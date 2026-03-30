# Pico Targets

This directory is intended for Pico SDK-based benchmarking on RP2350.

Build examples:

```sh
PICO_SDK_PATH=/Users/oyama/src/github.com/raspberrypi/pico-sdk \
cmake -S targets/pico2 -B build-target-pico2

cmake --build build-target-pico2
```

Typical workload overrides can be passed at configure time:

```sh
PICO_SDK_PATH=/Users/oyama/src/github.com/raspberrypi/pico-sdk \
cmake -S targets/pico2 -B build-target-pico2 \
  -DPICO_BENCH_BINARY_TYPE=copy_to_ram \
  -DPICO_BENCH_STARTUP_WAIT_MS=5000 \
  -DPICO_BENCH_MEASURED_ITERATIONS=262144 \
  -DPICO_BENCH_CUTOFF_HZ=1000.0 \
  -DPICO_BENCH_RESONANCE_K=4.0 \
  -DPICO_BENCH_INPUT_AMPLITUDE=0.1 \
  -DPICO_BENCH_INPUT_FREQUENCY_HZ=997.0
```

The built UF2 is emitted under the chosen build directory. Flash that image to
the board, connect a UART terminal or USB CDC terminal, reset the board, and
capture the CSV lines printed after the startup wait.

A practical convention is to save the captured CSV under:

```text
build/results/benchmark_cpu_occupancy/rp2350.csv
```

and plot it with:

```sh
python -m testbench.plot benchmark_cpu_occupancy \
  --input build/results/benchmark_cpu_occupancy/rp2350.csv
```

Binary-type guidance:

- `copy_to_ram`
  - preferred for cycle benchmarking, because it reduces XIP cache effects
- `default`
  - useful when you want a more deployment-like XIP run
- `no_flash`
  - available if you want SRAM-only experimentation

The intended reporting format is CSV over UART or USB CDC. The program waits
briefly after boot before starting the benchmark so a serial terminal can
attach. The CSV output also records `binary_type`, so `copy_to_ram` and XIP
runs can be compared without mixing logs.

Cycle counting uses `DWT_CYCCNT` on `RP2350`.

Current benchmark set:

- `mystran2012`
- `mystran2012_float`
- `dangelo2014`
- `zavalishin2012`
- `zavalishin2012_float`
- `huovilainen2004`
- `darsana2026` when the private repo is available
- `darsana2026_2x` when the private repo is available
- `teensy`
- `daisy`

These are all run as `process_sample` workloads so the same CSV schema can be
used on both host and Pico targets.
