#pragma once
// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Hiroyuki OYAMA

#include <cstdint>
#include <cstdio>

#include "benchmark_config.hpp"

namespace targets::common {

struct BenchmarkResult {
    const char* counter_name = "ticks";
    std::uint64_t counter_hz = 0;
    std::uint64_t ticks_total = 0;
    double ticks_per_iteration = 0.0;
    std::uint64_t elapsed_us = 0;
    double elapsed_us_per_iteration = 0.0;
    std::uint64_t estimated_cycles = 0;
    double estimated_cycles_per_iteration = 0.0;
};

inline double cpu_budget_cycles_per_sample(const BenchmarkConfig& config,
                                           const BenchmarkResult& result) {
    if (config.sample_rate_hz == 0 || result.counter_hz == 0) {
        return 0.0;
    }
    return static_cast<double>(result.counter_hz) / static_cast<double>(config.sample_rate_hz);
}

inline double cpu_occupancy_percent(const BenchmarkConfig& config, const BenchmarkResult& result) {
    const double budget = cpu_budget_cycles_per_sample(config, result);
    const double cycles = result.estimated_cycles_per_iteration > 0.0
                              ? result.estimated_cycles_per_iteration
                              : result.ticks_per_iteration;
    if (budget <= 0.0) {
        return 0.0;
    }
    return 100.0 * cycles / budget;
}

inline void print_csv_header() {
    std::printf(
        "platform,board,binary_type,model_name,case_name,sample_rate_hz,block_size,warmup_iterations,measured_iterations,startup_wait_ms,cutoff_hz,resonance_k,input_amplitude,input_frequency_hz,counter_name,counter_hz,ticks_total,ticks_per_iteration,elapsed_us,elapsed_us_per_iteration,estimated_cycles,estimated_cycles_per_iteration,cpu_budget_cycles_per_sample,cpu_occupancy_percent\n");
}

inline void print_csv_row(const BenchmarkConfig& config, const BenchmarkResult& result) {
    const double cpu_budget = cpu_budget_cycles_per_sample(config, result);
    const double occupancy_percent = cpu_occupancy_percent(config, result);
    std::printf(
        "%.*s,%.*s,%.*s,%.*s,%.*s,%u,%zu,%zu,%zu,%u,%.3f,%.3f,%.6f,%.3f,%s,%llu,%llu,%.6f,%llu,%.6f,%llu,%.6f,%.6f,%.6f\n",
        static_cast<int>(config.platform_name.size()), config.platform_name.data(),
        static_cast<int>(config.board_name.size()), config.board_name.data(),
        static_cast<int>(config.binary_type.size()), config.binary_type.data(),
        static_cast<int>(config.model_name.size()), config.model_name.data(),
        static_cast<int>(config.case_name.size()), config.case_name.data(),
        config.sample_rate_hz,
        config.block_size,
        config.warmup_iterations,
        config.measured_iterations,
        config.startup_wait_ms,
        static_cast<double>(config.cutoff_hz),
        static_cast<double>(config.resonance_k),
        static_cast<double>(config.input_amplitude),
        static_cast<double>(config.input_frequency_hz),
        result.counter_name,
        static_cast<unsigned long long>(result.counter_hz),
        static_cast<unsigned long long>(result.ticks_total),
        result.ticks_per_iteration,
        static_cast<unsigned long long>(result.elapsed_us),
        result.elapsed_us_per_iteration,
        static_cast<unsigned long long>(result.estimated_cycles),
        result.estimated_cycles_per_iteration,
        cpu_budget,
        occupancy_percent);
}

}  // namespace targets::common
