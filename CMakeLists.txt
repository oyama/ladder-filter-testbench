cmake_minimum_required(VERSION 3.22)
project(ladder_filter_testbench LANGUAGES C CXX)

set(CMAKE_EXPORT_COMPILE_COMMANDS ON)
list(APPEND CMAKE_MODULE_PATH "${CMAKE_SOURCE_DIR}/cmake")

include(cmake/python_venv.cmake)
include(cmake/testbench_register_case.cmake)
include(cmake/testbench_register_model.cmake)

# spice is not a digital model; it seeds the default list before testbench_register_model() calls.
set(TESTBENCH_DEFAULT_MODELS spice)

testbench_register_model(huovilainen2004 DEFAULT)
testbench_register_model(zavalishin2012 DEFAULT)
testbench_register_model(zavalishin2012_stage1)
testbench_register_model(zavalishin2012_atan)
testbench_register_model(dangelo2014 DEFAULT)
testbench_register_model(faust TARGET faust_model)
testbench_register_model(teensy NAMESPACE teensy_model TARGET teensy_model)
testbench_register_model(daisy TARGET daisy_model)
testbench_register_model(mystran2012)

testbench_register_model(csound NAMESPACE csound_model TARGET csound_model)
testbench_register_model(juce NAMESPACE juce_model TARGET juce_model)
testbench_register_model(vcvrack TARGET vcvrack_model)

# Optional external models with separate license boundaries.
# Enable these explicitly after vendoring their upstream dependencies under
# models/<name>/lib/.
# testbench_register_model(csound NAMESPACE csound_model TARGET csound_model)
# testbench_register_model(juce NAMESPACE juce_model TARGET juce_model)
# testbench_register_model(vcvrack TARGET vcvrack_model)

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
testbench_apply_runtime_paths(testbench)

testbench_register_case(linear_frequency_response  SAMPLING_RATE 192000)
testbench_register_case(linear_cutoff_accuracy     SAMPLING_RATE 192000)
testbench_register_case(linear_resonance_gain)
testbench_register_case(self_oscillation_sustain   SAMPLING_RATE 192000)
testbench_register_case(nonlinear_cutoff_shift     SAMPLING_RATE 192000)
testbench_register_case(nonlinear_cutoff_sweep     SAMPLING_RATE 192000)
testbench_register_case(nonlinear_harmonic_spectra)
testbench_register_case(nonlinear_harmonic_evolution SAMPLING_RATE 192000)

add_custom_target(plots DEPENDS ${TESTBENCH_CASE_TARGETS})

add_custom_target(report
  COMMAND "${VENV_PYTHON}" -m testbench.report
          --build-dir "${CMAKE_BINARY_DIR}"
          --output "${CMAKE_BINARY_DIR}/results/report.md"
  DEPENDS
    python_venv
    ${TESTBENCH_CASE_TARGETS}
  WORKING_DIRECTORY "${CMAKE_SOURCE_DIR}"
  COMMENT "Generating quantitative metrics report -> results/report.md"
)
