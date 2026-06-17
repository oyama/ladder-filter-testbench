// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Hiroyuki OYAMA
#include <cstdio>

#include "pico/stdlib.h"

#include "common/benchmark_config.hpp"
#include "common/benchmark_runner.hpp"
#include "model_suite.hpp"

namespace {

#if defined(PICO_BENCH_BINARY_TYPE_copy_to_ram)
constexpr const char* kBinaryType = "copy_to_ram";
#elif defined(PICO_BENCH_BINARY_TYPE_no_flash)
constexpr const char* kBinaryType = "no_flash";
#else
constexpr const char* kBinaryType = "default";
#endif

#if defined(PICO_DEFAULT_LED_PIN)
constexpr bool kHasDefaultLed = true;
constexpr unsigned int kDefaultLedPin = PICO_DEFAULT_LED_PIN;
#else
constexpr bool kHasDefaultLed = false;
constexpr unsigned int kDefaultLedPin = 0;
#endif

void init_status_led() {
    if constexpr (kHasDefaultLed) {
        gpio_init(kDefaultLedPin);
        gpio_set_dir(kDefaultLedPin, GPIO_OUT);
        gpio_put(kDefaultLedPin, 0);
    }
}

void set_status_led(bool on) {
    if constexpr (kHasDefaultLed) {
        gpio_put(kDefaultLedPin, on ? 1 : 0);
    }
}

void blink_status_led(std::uint32_t period_ms, std::uint32_t total_ms) {
    if constexpr (!kHasDefaultLed) {
        sleep_ms(total_ms);
        return;
    }

    const std::uint32_t half_period_ms = period_ms / 2;
    std::uint32_t elapsed_ms = 0;
    bool led_on = false;
    while (elapsed_ms < total_ms) {
        led_on = !led_on;
        set_status_led(led_on);
        const std::uint32_t sleep_time_ms =
            (elapsed_ms + half_period_ms <= total_ms) ? half_period_ms : (total_ms - elapsed_ms);
        sleep_ms(sleep_time_ms);
        elapsed_ms += sleep_time_ms;
    }
    set_status_led(false);
}

}  // namespace

int main() {
    const targets::common::BenchmarkConfig config{
        .platform_name = "pico2",
        .board_name = "RP2350",
        .binary_type = kBinaryType,
        .model_name = "",
        .case_name = "process_sample",
        .sample_rate_hz = PICO_BENCH_SAMPLE_RATE,
        .block_size = 1,
        .warmup_iterations = PICO_BENCH_WARMUP_ITERATIONS,
        .measured_iterations = PICO_BENCH_MEASURED_ITERATIONS,
        .startup_wait_ms = PICO_BENCH_STARTUP_WAIT_MS,
        .cutoff_hz = PICO_BENCH_CUTOFF_HZ,
        .resonance_k = PICO_BENCH_RESONANCE_K,
        .input_amplitude = PICO_BENCH_INPUT_AMPLITUDE,
        .input_frequency_hz = PICO_BENCH_INPUT_FREQUENCY_HZ,
    };

    stdio_init_all();
    init_status_led();
    if (config.startup_wait_ms > 0) {
        std::printf("waiting %u ms for serial terminal attach (%s)\n", config.startup_wait_ms,
                    config.binary_type.data());
        blink_status_led(250, config.startup_wait_ms);
    }

    set_status_led(true);
    targets::common::print_csv_header();
    targets::pico::run_all(config);
    set_status_led(false);
    return 0;
}
