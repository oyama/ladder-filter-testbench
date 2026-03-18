#include <cmath>
#include <exception>
#include <filesystem>
#include <iostream>
#include <string_view>
#include <vector>

#include "case_registry.hpp"
#include "model_registry.hpp"

template<typename T>
concept HasInputFreq = requires(T c, float f) { c.input_freq = f; };

template<typename T>
concept HasInputFreqHz = requires(T c, float f) { c.input_freq_hz = f; };

template<typename T>
concept HasCutoffHz = requires(T c, float f) { c.cutoff_hz = f; };

template<typename T>
concept HasResizeAmps = requires(T c, std::size_t n) { c.resize_amps(n); };

template<typename T>
concept HasRecordCycles = requires(T c, int n) { c.record_cycles = n; };

template<typename T>
concept HasResonanceKs = requires(T c, float f) { c.resonance_ks = std::vector<float>{f}; };

template<typename T>
concept HasResonanceK = requires(T c, float f) { c.resonance_k = f; };

template<typename T>
concept HasInputCsv = requires(T c, std::string s) { c.input_csv = s; };

template<typename T>
concept HasExternalInputAmp = requires(T c, float f) { c.external_input_amp = f; };

template<typename T>
concept HasInputAmp = requires(T c, float f) { c.input_amp = f; };

int main(int argc, char** argv) {
    try {
        std::string_view case_name;
        std::string_view model_name;
        std::string_view output_path_arg;
        float sampling_rate_override = 0.0f;
        float freq_override          = 0.0f;
        float cutoff_override        = 0.0f;
        float resonance_k_override   = -1.0f;
        int   n_amps_override        = 0;
        int   record_cycles_override = 0;
        std::string input_csv_override;
        float input_amp_override     = -1.0f;
        bool do_list = false;

        for (int i = 1; i < argc; ++i) {
            std::string_view arg = argv[i];
            if (arg == "--case" && i + 1 < argc) {
                case_name = argv[++i];
            } else if (arg == "--models" && i + 1 < argc) {
                model_name = argv[++i];
            } else if (arg == "--output" && i + 1 < argc) {
                output_path_arg = argv[++i];
            } else if (arg == "--sampling-rate" && i + 1 < argc) {
                sampling_rate_override = std::stof(std::string(argv[++i]));
            } else if (arg == "--freq" && i + 1 < argc) {
                freq_override = std::stof(std::string(argv[++i]));
            } else if (arg == "--cutoff" && i + 1 < argc) {
                cutoff_override = std::stof(std::string(argv[++i]));
            } else if (arg == "--resonance-k" && i + 1 < argc) {
                resonance_k_override = std::stof(std::string(argv[++i]));
            } else if (arg == "--n-amps" && i + 1 < argc) {
                n_amps_override = std::stoi(std::string(argv[++i]));
            } else if (arg == "--record-cycles" && i + 1 < argc) {
                record_cycles_override = std::stoi(std::string(argv[++i]));
            } else if (arg == "--input-csv" && i + 1 < argc) {
                input_csv_override = argv[++i];
            } else if (arg == "--input-amp" && i + 1 < argc) {
                input_amp_override = std::stof(std::string(argv[++i]));
            } else if (arg == "--list") {
                do_list = true;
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
            std::cerr << "error: --case is required (use --list to see available cases)\n";
            return 1;
        }
        if (model_name.empty()) {
            std::cerr << "error: --models is required (use --list to see available models)\n";
            return 1;
        }
        if (n_amps_override > 0 && n_amps_override < 2) {
            std::cerr << "error: --n-amps must be >= 2\n";
            return 1;
        }
        if (model_name == "teensy") {
            constexpr float teensy_sampling_rate = 44100.0f;
            if (sampling_rate_override > 0.0f
                && std::fabs(sampling_rate_override - teensy_sampling_rate) > 0.5f) {
                std::cerr << "error: teensy model only supports --sampling-rate 44100\n";
                return 1;
            }
            sampling_rate_override = teensy_sampling_rate;
        }

        dispatch_case(case_name, [&]<typename CaseNS>(std::string_view) {
            typename CaseNS::Config config;
            if (sampling_rate_override > 0.0f)
                config.sampling_rate = sampling_rate_override;
            if constexpr (HasInputFreq<typename CaseNS::Config>)
                if (freq_override > 0.0f)
                    config.input_freq = freq_override;
            if constexpr (HasInputFreqHz<typename CaseNS::Config>)
                if (freq_override > 0.0f)
                    config.input_freq_hz = freq_override;
            if constexpr (HasCutoffHz<typename CaseNS::Config>)
                if (cutoff_override > 0.0f)
                    config.cutoff_hz = cutoff_override;
            if constexpr (HasResonanceKs<typename CaseNS::Config>)
                if (resonance_k_override >= 0.0f)
                    config.resonance_ks = {resonance_k_override};
            if constexpr (HasResonanceK<typename CaseNS::Config>)
                if (resonance_k_override >= 0.0f)
                    config.resonance_k = resonance_k_override;
            if constexpr (HasResizeAmps<typename CaseNS::Config>)
                if (n_amps_override > 0)
                    config.resize_amps(static_cast<std::size_t>(n_amps_override));
            if constexpr (HasRecordCycles<typename CaseNS::Config>)
                if (record_cycles_override > 0)
                    config.record_cycles = record_cycles_override;
            if constexpr (HasInputCsv<typename CaseNS::Config>)
                if (!input_csv_override.empty())
                    config.input_csv = input_csv_override;
            if constexpr (HasExternalInputAmp<typename CaseNS::Config>)
                if (input_amp_override > 0.0f)
                    config.external_input_amp = input_amp_override;
            if constexpr (HasInputAmp<typename CaseNS::Config>)
                if (input_amp_override > 0.0f)
                    config.input_amp = input_amp_override;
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
