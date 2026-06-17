// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Hiroyuki OYAMA
#include "common/benchmark_config.hpp"
#include "common/benchmark_runner.hpp"
#include "model_suite.hpp"

int main() {
    const targets::common::BenchmarkConfig config{
        .platform_name = "host",
        .board_name = "desktop",
        .binary_type = "native",
        .model_name = "",
        .case_name = "process_sample",
        .sample_rate_hz = 48000,
        .block_size = 1,
        .warmup_iterations = 1024,
        .measured_iterations = 262144,
        .startup_wait_ms = 0,
        .cutoff_hz = 1000.0f,
        .resonance_k = 4.0f,
        .input_amplitude = 0.1f,
        .input_frequency_hz = 997.0f,
    };
    targets::common::print_csv_header();
    targets::host_bench::run_all(config);
    return 0;
}
