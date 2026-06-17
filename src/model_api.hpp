#pragma once
// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Hiroyuki OYAMA

#include <concepts>

// Concept satisfied by every digital ladder-filter model in this testbench.
//
// Requirements:
//   T(sampling_rate)        — construct with sample rate in Hz
//   filter.clear()          — reset all internal state to zero
//   filter.set_cutoff(x)    — set cut-off frequency in Hz
//   filter.set_resonance(x) — set resonance (k), range [0, 4]
//   filter.process(x)       — process one sample; returns filtered output
template <typename T>
concept LadderFilterModel =
    requires(T filter, float sampling_rate, float x) {
        { T(sampling_rate) } -> std::same_as<T>;
        { filter.clear() } -> std::same_as<void>;
        { filter.set_cutoff(x) } -> std::same_as<void>;
        { filter.set_resonance(x) } -> std::same_as<void>;
        { filter.process(x) } -> std::same_as<float>;
    };
