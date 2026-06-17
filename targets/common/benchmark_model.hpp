#pragma once
// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Hiroyuki OYAMA

#include <span>
#include <string_view>

namespace targets::common {

class BenchmarkModel {
   public:
    virtual ~BenchmarkModel() = default;

    virtual std::string_view name() const = 0;
    virtual void reset() = 0;
    virtual void set_cutoff(float cutoff_hz) = 0;
    virtual void set_resonance(float resonance) = 0;
    virtual float process_sample(float input) = 0;

    virtual void process_block(std::span<const float> input, std::span<float> output) {
        const std::size_t count = input.size();
        for (std::size_t i = 0; i < count; ++i) {
            output[i] = process_sample(input[i]);
        }
    }
};

}  // namespace targets::common
