cmake_minimum_required(VERSION 3.22)
project(ladder_filter_testbench LANGUAGES C CXX)

set(CMAKE_EXPORT_COMPILE_COMMANDS ON)
list(APPEND CMAKE_MODULE_PATH "${CMAKE_SOURCE_DIR}/cmake")

include(cmake/python_venv.cmake)
include(cmake/testbench_csound.cmake)
include(cmake/testbench_register_case.cmake)
include(cmake/testbench_register_model.cmake)

add_subdirectory(lib/JUCE)

# Build the bundled Csound host API with only the pieces needed by the
# testbench, then normalize its platform-dependent target name.
testbench_csound_configure_options()
add_subdirectory(lib/Csound EXCLUDE_FROM_ALL)
testbench_csound_setup_alias()
testbench_csound_ensure_plugin_dir()

# spice is not a digital model; it seeds the default list before testbench_register_model() calls.
set(TESTBENCH_DEFAULT_MODELS spice)

testbench_register_model(NAME huovilainen2004         DEFAULT)
testbench_register_model(NAME zavalishin2012          DEFAULT)
testbench_register_model(NAME dangelo2014             DEFAULT)
testbench_register_model(NAME faust                   DEFAULT  TARGET faust_model)
testbench_register_model(NAME juce                    NAMESPACE juce_model   TARGET juce_model)
testbench_register_model(NAME teensy                  NAMESPACE teensy_model TARGET teensy_model)
testbench_register_model(NAME daisy                                          TARGET daisy_model)
testbench_register_model(NAME csound
                         DEFAULT
                         NAMESPACE csound_model
                         TARGET csound_model)
testbench_register_model(NAME mystran2012)
testbench_register_model(NAME juce_io_scaled)
testbench_register_model(NAME teensy_io_scaled        DEFAULT  DEFAULT_SAMPLING_RATE 44100)
testbench_register_model(NAME daisy_io_scaled         DEFAULT)
testbench_register_model(NAME mystran2012_sat_scaled  DEFAULT)

# Generate src/model_registry.hpp in the build tree.
generate_model_registry()

add_executable(testbench src/tests/main.cpp)
target_include_directories(testbench PRIVATE
  "${MODEL_REGISTRY_INCLUDE_DIR}"
  "${CMAKE_SOURCE_DIR}/src"
  "${CMAKE_SOURCE_DIR}"
)
target_link_libraries(testbench PRIVATE ${TESTBENCH_MODULE_TARGETS})
target_compile_features(testbench PRIVATE cxx_std_20)

testbench_register_case(NAME linear_frequency_response)
testbench_register_case(NAME linear_cutoff_accuracy)
testbench_register_case(NAME linear_resonance_gain)
testbench_register_case(NAME self_oscillation_sustain)
testbench_register_case(NAME nonlinear_cutoff_shift)
testbench_register_case(NAME nonlinear_harmonic_spectra)
testbench_register_case(NAME nonlinear_harmonic_evolution)

add_custom_target(plots
  DEPENDS
    case_linear_frequency_response_plot
    case_linear_cutoff_accuracy_plot
    case_linear_resonance_gain_plot
    case_self_oscillation_sustain_plot
    case_nonlinear_cutoff_shift_plot
    case_nonlinear_harmonic_spectra_plot
    case_nonlinear_harmonic_evolution_plot
)

add_custom_target(report
  COMMAND "${VENV_PYTHON}" -m testbench.report
          --build-dir "${CMAKE_BINARY_DIR}"
          --output "${CMAKE_BINARY_DIR}/results/report.md"
  DEPENDS
    python_venv
    case_linear_frequency_response
    case_linear_cutoff_accuracy
    case_linear_resonance_gain
    case_self_oscillation_sustain
    case_nonlinear_cutoff_shift
    case_nonlinear_harmonic_spectra
    case_nonlinear_harmonic_evolution
  WORKING_DIRECTORY "${CMAKE_SOURCE_DIR}"
  COMMENT "Generating quantitative metrics report -> results/report.md"
)
