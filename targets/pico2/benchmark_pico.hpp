#pragma once
// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Hiroyuki OYAMA

#include <cstdint>

#include "hardware/clocks.h"
#include "hardware/regs/m33.h"
#include "hardware/structs/m33.h"
#include "pico/platform.h"

#include "pico/time.h"

namespace targets::pico {

struct ClockSnapshot {
    std::uint32_t cycle_counter = 0;
    std::uint64_t time_us = 0;
};

inline std::uint32_t read_counter_hz() {
    return clock_get_hz(clk_sys);
}

inline const char* counter_name() {
    return "dwt_cyccnt";
}

inline std::size_t max_measurement_iterations_per_window() {
    return 0;
}

inline void init_cycle_counter() {
    m33_hw->demcr |= M33_DEMCR_TRCENA_BITS;
    m33_hw->dwt_ctrl |= M33_DWT_CTRL_CYCCNTENA_BITS;
    m33_hw->dwt_cyccnt = 0;
}

inline ClockSnapshot capture_clock() {
    return ClockSnapshot{
        .cycle_counter = m33_hw->dwt_cyccnt,
        .time_us = time_us_64(),
    };
}

inline std::uint64_t elapsed_cycles(const ClockSnapshot& start, const ClockSnapshot& end) {
    return static_cast<std::uint32_t>(end.cycle_counter - start.cycle_counter);
}

inline std::uint64_t elapsed_us(const ClockSnapshot& start, const ClockSnapshot& end) {
    return end.time_us - start.time_us;
}

inline std::uint64_t estimate_cycles(std::uint64_t elapsed_us_value, std::uint32_t counter_hz) {
    return (elapsed_us_value * static_cast<std::uint64_t>(counter_hz)) / 1000000ULL;
}

}  // namespace targets::pico
