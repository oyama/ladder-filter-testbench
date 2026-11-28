// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Hiroyuki OYAMA
#include <cerrno>
#include <cmath>
#include <cstdio>
#include <exception>
#include <filesystem>
#include <iostream>
#include <random>
#include <stdexcept>
#include <string>
#include <string_view>
#include <system_error>

#include "case_registry.hpp"
#include "cli_overrides.hpp"
#include "model_registry.hpp"

namespace {
// Numeric flags must consume the whole token and be finite: std::stof/stoi
// alone accept a numeric prefix ("48000abc") and "nan"/"inf".
float parse_float_flag(std::string_view flag, const char* value) {
    const std::string text(value);
    try {
        std::size_t consumed = 0;
        const float parsed = std::stof(text, &consumed);
        if (consumed != text.size() || !std::isfinite(parsed)) {
            throw std::invalid_argument("not a finite number");
        }
        return parsed;
    } catch (const std::exception&) {
        throw std::runtime_error("invalid numeric value for " + std::string(flag) + ": " + value);
    }
}

int parse_int_flag(std::string_view flag, const char* value) {
    const std::string text(value);
    try {
        std::size_t consumed = 0;
        const int parsed = std::stoi(text, &consumed);
        if (consumed != text.size()) {
            throw std::invalid_argument("trailing characters");
        }
        return parsed;
    } catch (const std::exception&) {
        throw std::runtime_error("invalid integer value for " + std::string(flag) + ": " + value);
    }
}

// CliOverrides uses 0 as "not set" for these fields, so an explicit zero or
// negative value would silently fall back to the case default. Reject it.
float parse_positive_float_flag(std::string_view flag, const char* value) {
    const float parsed = parse_float_flag(flag, value);
    if (!(parsed > 0.0f)) {
        throw std::runtime_error(std::string(flag) + " must be > 0, got: " + value);
    }
    return parsed;
}

int parse_positive_int_flag(std::string_view flag, const char* value) {
    const int parsed = parse_int_flag(flag, value);
    if (parsed <= 0) {
        throw std::runtime_error(std::string(flag) + " must be > 0, got: " + value);
    }
    return parsed;
}

// Where the output is really written. A symlink is followed by hand because
// weakly_canonical leaves a link whose target does not exist yet unresolved,
// and the rename would then replace the link instead of creating its target.
// absolute() first: weakly_canonical("out.csv") may return the bare relative
// name (libstdc++), which has no parent directory to create.
std::filesystem::path resolve_output_path(std::filesystem::path path) {
    for (int depth = 0; depth < 40 && std::filesystem::is_symlink(path); ++depth) {
        const auto target = std::filesystem::read_symlink(path);
        path = target.is_absolute() ? target : path.parent_path() / target;
    }
    return std::filesystem::weakly_canonical(std::filesystem::absolute(path));
}

// Unique sibling of the final path, so concurrent writers never share a file.
// The name is reserved by creating it exclusively ("x" fails if it exists), so
// two writers that draw the same random value cannot both use it.
std::filesystem::path make_partial_path(const std::filesystem::path& final_path) {
    std::filesystem::create_directories(final_path.parent_path());
    std::random_device entropy;
    for (int attempt = 0; attempt < 100; ++attempt) {
        auto partial = final_path;
        partial += "." + std::to_string(entropy()) + ".partial";
        if (std::FILE* reserved = std::fopen(partial.string().c_str(), "wx")) {
            std::fclose(reserved);
            return partial;
        }
        if (errno != EEXIST) {
            break;
        }
    }
    throw std::runtime_error("Failed to create a temporary file next to: " + final_path.string());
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
            // A value is required and may not itself look like a long option;
            // negative numbers (single dash) still reach the numeric parsers.
            const auto value_for = [&](std::string_view flag) -> const char* {
                if (i + 1 >= argc || std::string_view(argv[i + 1]).starts_with("--")) {
                    throw std::runtime_error("missing value for " + std::string(flag));
                }
                return argv[++i];
            };
            if (arg == "--models") {
                model_name = value_for(arg);
            } else if (arg == "--output") {
                output_path_arg = value_for(arg);
            } else if (arg == "--sampling-rate") {
                overrides.sampling_rate = parse_positive_float_flag(arg, value_for(arg));
            } else if (arg == "--input-freq") {
                overrides.input_freq = parse_positive_float_flag(arg, value_for(arg));
            } else if (arg == "--cutoff") {
                overrides.cutoff = parse_positive_float_flag(arg, value_for(arg));
            } else if (arg == "--cutoff-start") {
                overrides.cutoff_start = parse_positive_float_flag(arg, value_for(arg));
            } else if (arg == "--cutoff-end") {
                overrides.cutoff_end = parse_positive_float_flag(arg, value_for(arg));
            } else if (arg == "--steps-per-octave") {
                overrides.steps_per_octave = parse_positive_int_flag(arg, value_for(arg));
            } else if (arg == "--f-start") {
                overrides.f_start = parse_positive_float_flag(arg, value_for(arg));
            } else if (arg == "--f-end") {
                overrides.f_end = parse_positive_float_flag(arg, value_for(arg));
            } else if (arg == "--resonance-k") {
                overrides.resonance_k = parse_float_flag(arg, value_for(arg));
            } else if (arg == "--n-amps") {
                overrides.n_amps = parse_positive_int_flag(arg, value_for(arg));
            } else if (arg == "--record-cycles") {
                overrides.record_cycles = parse_positive_int_flag(arg, value_for(arg));
            } else if (arg == "--input-csv") {
                overrides.input_csv = value_for(arg);
            } else if (arg == "--input-amp") {
                overrides.input_amp = parse_float_flag(arg, value_for(arg));
            } else if (arg == "--duration") {
                overrides.duration = parse_positive_float_flag(arg, value_for(arg));
            } else if (arg == "--cutoff-mod-freq") {
                overrides.cutoff_mod_freq = parse_positive_float_flag(arg, value_for(arg));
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
        if (overrides.n_amps == 1) {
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
            const auto output_path = resolve_output_path(
                output_path_arg.empty()
                    ? std::filesystem::path("build") / "out" / std::string(case_name) /
                          (std::string(model_name) + ".csv")
                    : std::filesystem::path(output_path_arg));

            dispatch_model(model_name, [&]<typename FilterT>(std::string_view) {
                // Write to a unique sibling and publish with a rename, so the
                // final path only ever holds a complete CSV. A failed run leaves
                // any previous CSV untouched.
                const auto partial_path = make_partial_path(output_path);
                try {
                    CaseNS::template write_csv<FilterT>(partial_path, config);
                    std::filesystem::rename(partial_path, output_path);
                } catch (...) {
                    std::error_code ignored;
                    std::filesystem::remove(partial_path, ignored);
                    throw;
                }
                std::cout << "wrote: " << output_path.string() << '\n';
            });
        });

        return 0;
    } catch (const std::exception& e) {
        std::cerr << "error: " << e.what() << '\n';
        return 1;
    }
}
