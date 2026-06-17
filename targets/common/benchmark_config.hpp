#pragma once
// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Hiroyuki OYAMA

#include <cstddef>
#include <cstdint>
#include <string_view>

namespace targets::common {

struct BenchmarkConfig {
    std::string_view platform_name;
    std::string_view board_name;
    std::string_view binary_type;
    std::string_view model_name;
    std::string_view case_name;
    std::uint32_t sample_rate_hz = 48000;
    std::size_t block_size = 1;
    std::size_t warmup_iterations = 1024;
    std::size_t measured_iterations = 65536;
    std::uint32_t startup_wait_ms = 0;
    float cutoff_hz = 1000.0f;
    float resonance_k = 4.0f;
    float input_amplitude = 0.1f;
    float input_frequency_hz = 997.0f;
};

}  // namespace targets::common
