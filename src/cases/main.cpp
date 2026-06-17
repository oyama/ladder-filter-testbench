// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Hiroyuki OYAMA
#include <cmath>
#include <exception>
#include <filesystem>
#include <iostream>
#include <stdexcept>
#include <string>
#include <string_view>

#include "case_registry.hpp"
#include "cli_overrides.hpp"
#include "model_registry.hpp"

namespace {
float parse_float_flag(std::string_view flag, const char* value) {
    try {
        return std::stof(std::string(value));
    } catch (const std::exception&) {
        throw std::runtime_error("invalid numeric value for " + std::string(flag) + ": " + value);
    }
}

int parse_int_flag(std::string_view flag, const char* value) {
    try {
        return std::stoi(std::string(value));
    } catch (const std::exception&) {
        throw std::runtime_error("invalid integer value for " + std::string(flag) + ": " + value);
    }
}
}  // namespace

int main(int argc, char** argv) {
    try {
        std::string_view case_name;
        std::string_view model_name;
        std::string_view output_path_arg;
        CliOverrides overrides;
        bool do_list = false;

        for (int i = 1; i < argc; ++i) {
            std::string_view arg = argv[i];
            if (arg == "--models" && i + 1 < argc) {
                model_name = argv[++i];
            } else if (arg == "--output" && i + 1 < argc) {
                output_path_arg = argv[++i];
            } else if (arg == "--sampling-rate" && i + 1 < argc) {
                overrides.sampling_rate = parse_float_flag(arg, argv[++i]);
            } else if (arg == "--input-freq" && i + 1 < argc) {
                overrides.input_freq = parse_float_flag(arg, argv[++i]);
            } else if (arg == "--cutoff" && i + 1 < argc) {
                overrides.cutoff = parse_float_flag(arg, argv[++i]);
            } else if (arg == "--cutoff-start" && i + 1 < argc) {
                overrides.cutoff_start = parse_float_flag(arg, argv[++i]);
            } else if (arg == "--cutoff-end" && i + 1 < argc) {
                overrides.cutoff_end = parse_float_flag(arg, argv[++i]);
            } else if (arg == "--steps-per-octave" && i + 1 < argc) {
                overrides.steps_per_octave = parse_int_flag(arg, argv[++i]);
            } else if (arg == "--f-start" && i + 1 < argc) {
                overrides.f_start = parse_float_flag(arg, argv[++i]);
            } else if (arg == "--f-end" && i + 1 < argc) {
                overrides.f_end = parse_float_flag(arg, argv[++i]);
            } else if (arg == "--resonance-k" && i + 1 < argc) {
                overrides.resonance_k = parse_float_flag(arg, argv[++i]);
            } else if (arg == "--n-amps" && i + 1 < argc) {
                overrides.n_amps = parse_int_flag(arg, argv[++i]);
            } else if (arg == "--record-cycles" && i + 1 < argc) {
                overrides.record_cycles = parse_int_flag(arg, argv[++i]);
            } else if (arg == "--input-csv" && i + 1 < argc) {
                overrides.input_csv = argv[++i];
            } else if (arg == "--input-amp" && i + 1 < argc) {
                overrides.input_amp = parse_float_flag(arg, argv[++i]);
            } else if (arg == "--duration" && i + 1 < argc) {
                overrides.duration = parse_float_flag(arg, argv[++i]);
            } else if (arg == "--cutoff-mod-freq" && i + 1 < argc) {
                overrides.cutoff_mod_freq = parse_float_flag(arg, argv[++i]);
            } else if (arg == "--list") {
                do_list = true;
            } else if (!arg.empty() && arg.front() != '-' && case_name.empty()) {
                case_name = arg;
            } else if (!arg.empty() && arg.front() == '-') {
                std::cerr << "usage: testbench [--list] <case_name> --models <model> [options]\n";
                std::cerr << "error: unknown option: " << arg << '\n';
                return 1;
            } else if (!arg.empty() && arg.front() != '-' && !case_name.empty()) {
                std::cerr << "usage: testbench [--list] <case_name> --models <model> [options]\n";
                std::cerr << "error: unexpected positional argument: " << arg << '\n';
                return 1;
            }
        }

        if (do_list) {
            std::cout << "cases:\n";
            for (auto name : case_names()) {
                std::cout << "  " << name << '\n';
            }
            std::cout << "models:\n";
            for (auto name : model_names()) {
                std::cout << "  " << name << '\n';
            }
            return 0;
        }

        if (case_name.empty()) {
            std::cerr << "usage: testbench [--list] <case_name> --models <model> [options]\n";
            std::cerr << "error: case_name is required (use --list to see available cases)\n";
            return 1;
        }
        if (model_name.empty()) {
            std::cerr << "error: --models is required (use --list to see available models)\n";
            return 1;
        }
        if (overrides.n_amps > 0 && overrides.n_amps < 2) {
            std::cerr << "error: --n-amps must be >= 2\n";
            return 1;
        }
        if (model_name == "teensy") {
            constexpr float teensy_sampling_rate = 44100.0f;
            if (overrides.sampling_rate > 0.0f &&
                std::fabs(overrides.sampling_rate - teensy_sampling_rate) > 0.5f) {
                std::cerr << "error: teensy model only supports --sampling-rate 44100\n";
                return 1;
            }
            overrides.sampling_rate = teensy_sampling_rate;
        }

        dispatch_case(case_name, [&]<typename CaseNS>(std::string_view) {
            typename CaseNS::Config config;
            CaseNS::apply_overrides(config, overrides);
            auto output_path = output_path_arg.empty()
                                   ? std::filesystem::path("build") / "out" /
                                         std::string(case_name) / (std::string(model_name) + ".csv")
                                   : std::filesystem::path(output_path_arg);

            dispatch_model(model_name, [&]<typename FilterT>(std::string_view) {
                CaseNS::template write_csv<FilterT>(output_path, config);
                std::cout << "wrote: " << output_path.string() << '\n';
            });
        });

        return 0;
    } catch (const std::exception& e) {
        std::cerr << "error: " << e.what() << '\n';
        return 1;
    }
}
