#pragma once
// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Hiroyuki OYAMA

#include <algorithm>
#include <cmath>
#include <filesystem>
#include <fstream>
#include <iomanip>
#include <optional>
#include <sstream>
#include <stdexcept>
#include <string>
#include <vector>

#include "../model_api.hpp"
#include "cli_overrides.hpp"

namespace nonlinear_drive_sweep {

// Linear amplitude sweep: 0.001–0.390 V in 40 steps (matches old test8).
inline std::vector<float> make_amps(std::size_t n = 40) {
    const float lo = 0.001f, hi = 0.390f;
    if (n == 0) return {};
    if (n == 1) return {lo};
    std::vector<float> amps(n);
    for (std::size_t i = 0; i < n; ++i)
        amps[i] = lo + (hi - lo) * static_cast<float>(i) / static_cast<float>(n - 1);
    return amps;
}

struct Config {
    float sampling_rate = 96000.0f;  // 96 kHz shared paper-rate condition
    float cutoff_hz = 1000.0f;
    float input_freq = 65.41f;  // C2
    std::vector<float> resonance_ks = {0.0f};
    std::vector<float> amps = make_amps(40);
    int settle_cycles = 20;
    int record_cycles = 10;
    float min_settle_s = 0.10f;
    float min_record_s = 0.05f;
    std::string input_csv;
    std::optional<float> external_input_amp;

    void resize_amps(std::size_t n) {
        amps = make_amps(n);
    }
};

struct InputSample {
    float time_s = 0.0f;
    float input_v = 0.0f;
};

inline std::vector<InputSample> read_input_csv(const std::filesystem::path& path) {
    std::ifstream ifs(path);
    if (!ifs) {
        throw std::runtime_error("Failed to open input CSV: " + path.string());
    }

    std::vector<InputSample> rows;
    std::string line;
    bool first = true;
    while (std::getline(ifs, line)) {
        if (line.empty())
            continue;
        if (first) {
            first = false;
            continue;
        }
        std::stringstream ss(line);
        std::string t_str;
        std::string x_str;
        if (!std::getline(ss, t_str, ',') || !std::getline(ss, x_str, ','))
            throw std::runtime_error("Malformed input CSV row: " + line);
        if (!x_str.empty() && x_str.back() == '\r')
            x_str.pop_back();  // tolerate Windows CRLF line endings
        try {
            rows.push_back({std::stof(t_str), std::stof(x_str)});
        } catch (const std::exception&) {
            throw std::runtime_error("Malformed numeric field in input CSV '" +
                                     path.string() + "' row: " + line);
        }
    }
    if (rows.empty())
        throw std::runtime_error("Input CSV is empty: " + path.string());
    return rows;
}

template <LadderFilterModel FilterT>
inline void write_csv(const std::filesystem::path& path, const Config& config) {
    std::filesystem::create_directories(path.parent_path());

    std::ofstream ofs(path);
    if (!ofs) {
        throw std::runtime_error("Failed to open output CSV: " + path.string());
    }

    ofs << "cutoff_hz,resonance_k,freq_hz,input_amp,sampling_rate,num_samples,time_s,output_v\n";
    ofs << std::setprecision(9);

    const float dt = 1.0f / config.sampling_rate;
    const bool use_external_input = !config.input_csv.empty();
    const auto external_input =
        use_external_input ? read_input_csv(config.input_csv) : std::vector<InputSample>{};

    for (float k : config.resonance_ks) {
        if (use_external_input) {
            FilterT filter(config.sampling_rate);
            filter.clear();
            filter.set_cutoff(config.cutoff_hz);
            filter.set_resonance(k);

            const float input_amp =
                config.external_input_amp.has_value() ? *config.external_input_amp : [&] {
                    float max_abs = 0.0f;
                    for (const auto& sample : external_input)
                        max_abs = std::max(max_abs, std::abs(sample.input_v));
                    return max_abs;
                }();
            const std::size_t record_samples = external_input.size();

            for (const auto& sample : external_input) {
                const float out = filter.process(sample.input_v);
                ofs << config.cutoff_hz << ',' << k << ',' << config.input_freq << ',' << input_amp
                    << ',' << config.sampling_rate << ',' << record_samples << ',' << sample.time_s
                    << ',' << out << '\n';
            }
            continue;
        }

        for (float amp : config.amps) {
            const float period = 1.0f / config.input_freq;
            const std::size_t settle_samples =
                static_cast<std::size_t>(std::max(config.min_settle_s, config.settle_cycles * period) *
                                         config.sampling_rate);
            // Approximately an integer number of periods (rounded to a whole
            // sample) so the recording window aligns with the sawtooth cycle —
            // important for clean FFT analysis.
            const std::size_t record_samples = static_cast<std::size_t>(
                std::lround(std::max(config.min_record_s, config.record_cycles * period) *
                            config.sampling_rate));

            FilterT filter(config.sampling_rate);
            filter.clear();
            filter.set_cutoff(config.cutoff_hz);
            filter.set_resonance(k);

            // Phase is derived from the absolute sample index in double precision.
            // It is continuous across the settle/record boundary and cannot drift:
            // accumulating time in float (t += dt) rounds the same way on every
            // step within a binade, which shifted the sawtooth frequency by up to
            // 0.44 % depending on the sampling rate.
            const double cycles_per_sample = static_cast<double>(config.input_freq) /
                                             static_cast<double>(config.sampling_rate);
            const auto saw_at = [&](std::size_t n) {
                const double cycles = cycles_per_sample * static_cast<double>(n);
                const double phase = cycles - std::floor(cycles);
                return amp * static_cast<float>(2.0 * phase - 1.0);
            };

            // Settle
            for (std::size_t n = 0; n < settle_samples; ++n) {
                filter.process(saw_at(n));
            }

            // Record
            for (std::size_t n = 0; n < record_samples; ++n) {
                const float t_rec = static_cast<float>(n) * dt;
                const float out = filter.process(saw_at(settle_samples + n));

                ofs << config.cutoff_hz << ',' << k << ',' << config.input_freq << ',' << amp << ','
                    << config.sampling_rate << ',' << record_samples << ',' << t_rec << ',' << out
                    << '\n';
            }
        }
    }
}

struct Case {
    using Config = nonlinear_drive_sweep::Config;

    static void apply_overrides(Config& config, const CliOverrides& overrides) {
        if (overrides.sampling_rate > 0.0f) config.sampling_rate = overrides.sampling_rate;
        if (overrides.cutoff > 0.0f) config.cutoff_hz = overrides.cutoff;
        if (overrides.input_freq > 0.0f) config.input_freq = overrides.input_freq;
        if (overrides.resonance_k.has_value()) config.resonance_ks = {*overrides.resonance_k};
        if (overrides.n_amps > 0) config.resize_amps(static_cast<std::size_t>(overrides.n_amps));
        if (overrides.record_cycles > 0) config.record_cycles = overrides.record_cycles;
        if (!overrides.input_csv.empty()) config.input_csv = overrides.input_csv;
        if (overrides.input_amp.has_value()) config.external_input_amp = *overrides.input_amp;
    }

    template <LadderFilterModel FilterT>
    static void write_csv(const std::filesystem::path& path, const Config& config) {
        nonlinear_drive_sweep::write_csv<FilterT>(path, config);
    }
};

}  // namespace nonlinear_drive_sweep
