#pragma once
// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Hiroyuki OYAMA

#include <algorithm>
#include <cstddef>
#include <string_view>

#include "benchmark_pico.hpp"
#include "common/benchmark_config.hpp"
#include "common/darsana2026_adapter.hpp"
#include "common/benchmark_runner.hpp"
#include "common/process_sample_benchmark.hpp"
#include "models/daisy/ladder_filter.hpp"
#include "models/dangelo2014/ladder_filter.hpp"
#include "models/dangelo2014/variants/dangelo2014_lut/ladder_filter.hpp"
#include "models/huovilainen2004/ladder_filter.hpp"
#include "models/huovilainen2004/variants/huovilainen2004_float/ladder_filter.hpp"
#include "models/huovilainen2004/variants/huovilainen2004_lut/ladder_filter.hpp"
#include "models/mystran2012/ladder_filter.hpp"
#include "models/mystran2012/variants/mystran2012_float/ladder_filter.hpp"
#include "models/teensy/ladder_filter.hpp"
#include "models/zavalishin2012/ladder_filter.hpp"
#include "models/zavalishin2012/variants/zavalishin2012_float/ladder_filter.hpp"
#include "models/zavalishin2012/variants/zavalishin2012_lut/ladder_filter.hpp"

namespace targets::pico {

template <typename Model>
inline targets::common::BenchmarkResult benchmark_process_sample(
    const targets::common::BenchmarkConfig& config) {
    Model model(static_cast<float>(config.sample_rate_hz));
    targets::common::configure_model(model, config);
    const auto input = targets::common::make_input_table(config);

    const float warmup_sink =
        targets::common::run_process_sample_iterations(model, input, config.warmup_iterations);
    targets::common::prevent_optimization(warmup_sink);

    const auto counter_hz = read_counter_hz();
    const std::size_t max_window_iterations = max_measurement_iterations_per_window();

    std::uint64_t total_cycles = 0;
    std::uint64_t total_elapsed_us = 0;
    float measured_sink = 0.0f;

    if (max_window_iterations == 0 || config.measured_iterations <= max_window_iterations) {
        init_cycle_counter();
        const auto start = capture_clock();
        measured_sink =
            targets::common::run_process_sample_iterations(model, input, config.measured_iterations);
        const auto end = capture_clock();
        total_cycles = elapsed_cycles(start, end);
        total_elapsed_us = elapsed_us(start, end);
    } else {
        std::size_t remaining = config.measured_iterations;
        while (remaining > 0) {
            const std::size_t chunk_iterations = std::min(remaining, max_window_iterations);
            init_cycle_counter();
            const auto start = capture_clock();
            measured_sink +=
                targets::common::run_process_sample_iterations(model, input, chunk_iterations);
            const auto end = capture_clock();
            total_cycles += elapsed_cycles(start, end);
            total_elapsed_us += elapsed_us(start, end);
            remaining -= chunk_iterations;
        }
    }
    targets::common::prevent_optimization(measured_sink);

    const auto estimated_cycles = estimate_cycles(total_elapsed_us, counter_hz);

    return targets::common::BenchmarkResult{
        .counter_name = counter_name(),
        .counter_hz = counter_hz,
        .ticks_total = total_cycles,
        .ticks_per_iteration =
            static_cast<double>(total_cycles) / static_cast<double>(config.measured_iterations),
        .elapsed_us = total_elapsed_us,
        .elapsed_us_per_iteration =
            static_cast<double>(total_elapsed_us) / static_cast<double>(config.measured_iterations),
        .estimated_cycles = total_cycles ? total_cycles : estimated_cycles,
        .estimated_cycles_per_iteration =
            static_cast<double>(total_cycles ? total_cycles : estimated_cycles) /
            static_cast<double>(config.measured_iterations),
    };
}

template <typename Model>
inline void run_one(
    const targets::common::BenchmarkConfig& base_config,
    std::string_view model_name) {
    auto config = base_config;
    config.model_name = model_name;
    const auto result = benchmark_process_sample<Model>(config);
    targets::common::print_csv_row(config, result);
}

inline void run_all(const targets::common::BenchmarkConfig& base_config) {
    run_one<mystran2012::LadderFilter>(base_config, "mystran2012");
    run_one<mystran2012_float::LadderFilter>(base_config, "mystran2012_float");
    run_one<dangelo2014::LadderFilter>(base_config, "dangelo2014");
    run_one<dangelo2014_lut::LadderFilter>(base_config, "dangelo2014_lut");
    run_one<zavalishin2012::LadderFilter>(base_config, "zavalishin2012");
    run_one<zavalishin2012_float::LadderFilter>(base_config, "zavalishin2012_float");
    run_one<zavalishin2012_lut::LadderFilter>(base_config, "zavalishin2012_lut");
    run_one<huovilainen2004::LadderFilter>(base_config, "huovilainen2004");
    run_one<huovilainen2004_float::LadderFilter>(base_config, "huovilainen2004_float");
    run_one<huovilainen2004_lut::LadderFilter>(base_config, "huovilainen2004_lut");
    run_one<daisy_model::LadderFilter>(base_config, "daisy");
    run_one<teensy_model::LadderFilter>(base_config, "teensy");
}

}  // namespace targets::pico
