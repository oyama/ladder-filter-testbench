#include <exception>
#include <filesystem>
#include <iostream>
#include <string_view>

#include "model_registry.hpp"
#include "linear_response_shape.hpp"

struct Runner {
    linear_response_shape::Config config;

    template <typename FilterT>
    void operator()(std::string_view model_name) const {
        static_assert(LadderFilterModel<FilterT>);

        const std::filesystem::path output_path =
            std::filesystem::path("build") /
            "out" /
            "linear_response_shape" /
            (std::string(model_name) + ".csv");

        linear_response_shape::write_csv<FilterT>(output_path, config);
        std::cout << "Wrote: " << output_path << '\n';
    }
};

int main(int argc, char** argv) {
    try {
        std::string_view model_name = "dangelo2014";

        for (int i = 1; i < argc; ++i) {
            std::string_view arg = argv[i];
            if (arg == "--model" && i + 1 < argc) {
                model_name = argv[++i];
            }
        }

        Runner runner;
        dispatch_model(model_name, runner);
        return 0;
    } catch (const std::exception& e) {
        std::cerr << "Error: " << e.what() << '\n';
        return 1;
    }
}
