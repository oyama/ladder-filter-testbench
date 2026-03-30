#pragma once

#include <algorithm>
#include <array>
#include <chrono>
#include <cstdint>
#include <string_view>

#include "common/benchmark_config.hpp"
#include "common/darsana2026_adapter.hpp"
#include "common/benchmark_runner.hpp"
#include "common/process_sample_benchmark.hpp"
#include "models/daisy/ladder_filter.hpp"
#include "models/dangelo2014/ladder_filter.hpp"
#include "models/huovilainen2004/ladder_filter.hpp"
#include "models/huovilainen2004/variants/huovilainen2004_float/ladder_filter.hpp"
#include "models/mystran2012/ladder_filter.hpp"
#include "models/mystran2012/variants/mystran2012_float/ladder_filter.hpp"
#include "models/teensy/ladder_filter.hpp"
#include "models/zavalishin2012/ladder_filter.hpp"
#include "models/zavalishin2012/variants/zavalishin2012_float/ladder_filter.hpp"

namespace targets::host_bench {

template <typename Model>
inline targets::common::BenchmarkResult benchmark_process_sample(
    const targets::common::BenchmarkConfig& config) {
    using Clock = std::chrono::steady_clock;

    Model model(static_cast<float>(config.sample_rate_hz));
    targets::common::configure_model(model, config);
    const auto input = targets::common::make_input_table(config);

    const float warmup_sink =
        targets::common::run_process_sample_iterations(model, input, config.warmup_iterations);
    targets::common::prevent_optimization(warmup_sink);

    const auto start = Clock::now();
    const float measured_sink =
        targets::common::run_process_sample_iterations(model, input, config.measured_iterations);
    const auto end = Clock::now();
    targets::common::prevent_optimization(measured_sink);

    const auto total_ns =
        std::chrono::duration_cast<std::chrono::nanoseconds>(end - start).count();

    return targets::common::BenchmarkResult{
        .counter_name = "ns",
        .counter_hz = 1000000000ULL,
        .ticks_total = static_cast<std::uint64_t>(total_ns),
        .ticks_per_iteration =
            static_cast<double>(total_ns) / static_cast<double>(config.measured_iterations),
        .elapsed_us = static_cast<std::uint64_t>(total_ns / 1000),
        .elapsed_us_per_iteration =
            (static_cast<double>(total_ns) / 1000.0) /
            static_cast<double>(config.measured_iterations),
        .estimated_cycles = 0,
        .estimated_cycles_per_iteration = 0.0,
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

inline targets::common::BenchmarkResult benchmark_teensy_process_block(
    const targets::common::BenchmarkConfig& config) {
    using Clock = std::chrono::steady_clock;

    AudioFilterLadder filter;
    filter.frequency(config.cutoff_hz);
    filter.resonance(std::clamp(config.resonance_k, 0.0f, teensy_model::LadderFilter::MAX_RESONANCE_K) /
                     4.0f);
    filter.passbandGain(0.0f);
    filter.inputDrive(1.0f);

    constexpr std::size_t kBlockSize = AUDIO_BLOCK_SAMPLES;
    const auto input_table = targets::common::make_input_table(config);

    audio_block_t input_block{};
    const std::size_t total_blocks = config.measured_iterations / kBlockSize;
    const std::size_t warmup_blocks =
        (config.warmup_iterations + kBlockSize - 1) / kBlockSize;

    auto fill_block = [&](std::size_t block_index) {
        for (std::size_t i = 0; i < kBlockSize; ++i) {
            const float x =
                input_table[(block_index * kBlockSize + i) & (input_table.size() - 1)] *
                teensy_model::LadderFilter::INV_TWO_VT *
                teensy_model::LadderFilter::INTERNAL_SCALE;
            input_block.data[i] = static_cast<int16_t>(
                std::clamp(x * 32767.0f, -32768.0f, 32767.0f));
        }
    };

    for (std::size_t block = 0; block < warmup_blocks; ++block) {
        fill_block(block);
        filter.mock_set_input(&input_block);
        filter.update();
    }

    const auto start = Clock::now();
    for (std::size_t block = 0; block < total_blocks; ++block) {
        fill_block(block + warmup_blocks);
        filter.mock_set_input(&input_block);
        filter.update();
    }
    const auto end = Clock::now();

    const auto total_ns =
        std::chrono::duration_cast<std::chrono::nanoseconds>(end - start).count();

    return targets::common::BenchmarkResult{
        .counter_name = "ns",
        .counter_hz = 1000000000ULL,
        .ticks_total = static_cast<std::uint64_t>(total_ns),
        .ticks_per_iteration =
            static_cast<double>(total_ns) / static_cast<double>(config.measured_iterations),
        .elapsed_us = static_cast<std::uint64_t>(total_ns / 1000),
        .elapsed_us_per_iteration =
            (static_cast<double>(total_ns) / 1000.0) /
            static_cast<double>(config.measured_iterations),
        .estimated_cycles = 0,
        .estimated_cycles_per_iteration = 0.0,
    };
}

inline void run_teensy_block(const targets::common::BenchmarkConfig& base_config) {
    auto config = base_config;
    config.model_name = "teensy";
    config.case_name = "process_block";
    config.block_size = AUDIO_BLOCK_SAMPLES;
    config.warmup_iterations =
        ((config.warmup_iterations + config.block_size - 1) / config.block_size) * config.block_size;
    config.measured_iterations =
        ((config.measured_iterations + config.block_size - 1) / config.block_size) * config.block_size;
    const auto result = benchmark_teensy_process_block(config);
    targets::common::print_csv_row(config, result);
}

inline void run_all(const targets::common::BenchmarkConfig& base_config) {
    run_one<mystran2012::LadderFilter>(base_config, "mystran2012");
    run_one<mystran2012_float::LadderFilter>(base_config, "mystran2012_float");
    run_one<dangelo2014::LadderFilter>(base_config, "dangelo2014");
    run_one<zavalishin2012::LadderFilter>(base_config, "zavalishin2012");
    run_one<zavalishin2012_float::LadderFilter>(base_config, "zavalishin2012_float");
    run_one<huovilainen2004::LadderFilter>(base_config, "huovilainen2004");
    run_one<huovilainen2004_float::LadderFilter>(base_config, "huovilainen2004_float");
#if TARGETS_HAVE_DARSANA2026
    run_one<darsana2026::LadderFilter>(base_config, "darsana2026");
    run_one<darsana2026::LadderFilter2x>(base_config, "darsana2026_2x");
#endif
    run_one<daisy_model::LadderFilter>(base_config, "daisy");
    run_one<teensy_model::LadderFilter>(base_config, "teensy");
    run_teensy_block(base_config);
}

}  // namespace targets::host_bench
