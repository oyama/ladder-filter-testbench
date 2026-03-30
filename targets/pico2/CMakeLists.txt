cmake_minimum_required(VERSION 3.22)

set(PICO_BENCH_BINARY_TYPE "copy_to_ram" CACHE STRING "Pico benchmark binary type")
set_property(CACHE PICO_BENCH_BINARY_TYPE PROPERTY STRINGS default copy_to_ram no_flash)
set(PICO_BENCH_SAMPLE_RATE 48000 CACHE STRING "Benchmark sample rate in Hz")
set(PICO_BENCH_WARMUP_ITERATIONS 1024 CACHE STRING "Warmup iterations for process_sample benchmark")
set(PICO_BENCH_MEASURED_ITERATIONS 65536 CACHE STRING "Measured iterations for process_sample benchmark")
set(PICO_BENCH_STARTUP_WAIT_MS 3000 CACHE STRING "UART attach wait time after boot in milliseconds")
set(PICO_BENCH_CUTOFF_HZ 1000.0 CACHE STRING "Benchmark cutoff in Hz")
set(PICO_BENCH_RESONANCE_K 4.0 CACHE STRING "Benchmark resonance k")
set(PICO_BENCH_INPUT_AMPLITUDE 0.1 CACHE STRING "Benchmark sine input amplitude")
set(PICO_BENCH_INPUT_FREQUENCY_HZ 997.0 CACHE STRING "Benchmark sine input frequency in Hz")

if(NOT DEFINED ENV{PICO_SDK_PATH})
  message(FATAL_ERROR "PICO_SDK_PATH is required to configure targets/pico2")
endif()

set(PICO_BOARD "pico2" CACHE STRING "" FORCE)

include($ENV{PICO_SDK_PATH}/external/pico_sdk_import.cmake)

project(ladder_filter_targets_pico LANGUAGES C CXX ASM)

set(REPO_ROOT "${CMAKE_CURRENT_SOURCE_DIR}/../..")
include("${REPO_ROOT}/cmake/testbench_register_model.cmake")

pico_sdk_init()

add_subdirectory("${REPO_ROOT}/models/daisy" "${CMAKE_BINARY_DIR}/targets_models_daisy")
set(TESTBENCH_TEENSY_AUDIO_BLOCK_SAMPLES 128 CACHE STRING
  "Audio block size used by the Teensy AudioStream stub for Pico benchmarks" FORCE)
add_subdirectory("${REPO_ROOT}/models/teensy" "${CMAKE_BINARY_DIR}/targets_models_teensy")

add_executable(pico_bench
  main.cpp
)

pico_set_binary_type(pico_bench ${PICO_BENCH_BINARY_TYPE})

set(TESTBENCH_DARSANA2026_REPO
  "${REPO_ROOT}/../ladder-filter-testbench-model-darsana2026"
  CACHE PATH "Path to the private darsana2026 model repository")

target_include_directories(pico_bench PRIVATE
  "${CMAKE_CURRENT_SOURCE_DIR}/.."
  "${REPO_ROOT}"
)
if(EXISTS "${TESTBENCH_DARSANA2026_REPO}/ladder_filter.hpp")
  target_include_directories(pico_bench PRIVATE "${TESTBENCH_DARSANA2026_REPO}")
  target_compile_definitions(pico_bench PRIVATE TARGETS_HAVE_DARSANA2026=1)
else()
  target_compile_definitions(pico_bench PRIVATE TARGETS_HAVE_DARSANA2026=0)
endif()
target_compile_features(pico_bench PRIVATE cxx_std_20)
target_compile_definitions(pico_bench PRIVATE
  TARGET_PICO_BOARD_RP2350=1
  TARGETS_HAVE_DAISY=1
  PICO_BENCH_BINARY_TYPE_${PICO_BENCH_BINARY_TYPE}=1
  PICO_BENCH_SAMPLE_RATE=${PICO_BENCH_SAMPLE_RATE}
  PICO_BENCH_WARMUP_ITERATIONS=${PICO_BENCH_WARMUP_ITERATIONS}
  PICO_BENCH_MEASURED_ITERATIONS=${PICO_BENCH_MEASURED_ITERATIONS}
  PICO_BENCH_STARTUP_WAIT_MS=${PICO_BENCH_STARTUP_WAIT_MS}
  PICO_BENCH_CUTOFF_HZ=${PICO_BENCH_CUTOFF_HZ}f
  PICO_BENCH_RESONANCE_K=${PICO_BENCH_RESONANCE_K}f
  PICO_BENCH_INPUT_AMPLITUDE=${PICO_BENCH_INPUT_AMPLITUDE}f
  PICO_BENCH_INPUT_FREQUENCY_HZ=${PICO_BENCH_INPUT_FREQUENCY_HZ}f
)
target_compile_options(pico_bench PRIVATE
  -O3
  -Ofast
  -ffast-math
  -funroll-loops
)

target_link_libraries(pico_bench PRIVATE
  hardware_clocks
  hardware_irq
  hardware_timer
  pico_time
  pico_stdlib
  teensy_model
  daisy_model
)

pico_enable_stdio_uart(pico_bench 1)
pico_enable_stdio_usb(pico_bench 1)
pico_add_extra_outputs(pico_bench)
