#pragma once
// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Hiroyuki OYAMA

#include <array>
#include <cmath>
#include <cstddef>
#include <numbers>
#include <span>

#include "benchmark_config.hpp"

namespace targets::common {

constexpr std::size_t kInputTableSize = 64;

inline std::array<float, kInputTableSize> make_input_table(const BenchmarkConfig& config) {
    std::array<float, kInputTableSize> input{};
    const float omega =
        2.0f * std::numbers::pi_v<float> * config.input_frequency_hz / config.sample_rate_hz;
    for (std::size_t i = 0; i < input.size(); ++i) {
        input[i] = config.input_amplitude * std::sin(omega * static_cast<float>(i));
    }
    return input;
}

template <typename Model>
inline void configure_model(Model& model, const BenchmarkConfig& config) {
    model.clear();
    model.set_cutoff(config.cutoff_hz);
    model.set_resonance(config.resonance_k);
}

template <typename Model>
inline float run_process_sample_iterations(
    Model& model,
    std::span<const float> input_table,
    std::size_t iterations) {
    float sink = 0.0f;
    const std::size_t mask = input_table.size() - 1;
    for (std::size_t i = 0; i < iterations; ++i) {
        sink += model.process(input_table[i & mask]);
    }
    return sink;
}

inline void prevent_optimization(float value) {
#if defined(__clang__) || defined(__GNUC__)
    asm volatile("" : : "g"(value) : "memory");
#else
    (void)value;
#endif
}

}  // namespace targets::common
