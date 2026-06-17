#pragma once
// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Hiroyuki OYAMA

#include <optional>
#include <string>

struct CliOverrides {
    float sampling_rate = 0.0f;
    float input_freq = 0.0f;
    float cutoff = 0.0f;
    float cutoff_start = 0.0f;
    float cutoff_end = 0.0f;
    int steps_per_octave = 0;
    float f_start = 0.0f;
    float f_end = 0.0f;
    std::optional<float> resonance_k;
    int n_amps = 0;
    int record_cycles = 0;
    std::string input_csv;
    std::optional<float> input_amp;
    float duration = 0.0f;
    float cutoff_mod_freq = 0.0f;
};
