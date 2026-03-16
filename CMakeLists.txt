cmake_minimum_required(VERSION 3.22)
project(ladder_filter_testbench LANGUAGES CXX)

set(CMAKE_EXPORT_COMPILE_COMMANDS ON)

include(cmake/python_venv.cmake)
include(cmake/register_test_case.cmake)

add_subdirectory(lib/JUCE)
add_subdirectory(models/huovilainen2004)
add_subdirectory(models/dangelo2014)
add_subdirectory(models/juce)
add_subdirectory(models/teensy)
add_subdirectory(models/daisy)
add_subdirectory(models/mystran2012)
add_subdirectory(models/juce_io_scaled)
add_subdirectory(models/teensy_io_scaled)
add_subdirectory(models/daisy_io_scaled)
add_subdirectory(models/mystran2012_sat_scaled)
add_subdirectory(models/zavalishin2012)
add_subdirectory(models/faust)

set(TESTBENCH_MODEL_TARGETS
  huovilainen2004
  zavalishin2012
  dangelo2014
  juce_model
  teensy_model
  daisy_model
  mystran2012
  juce_io_scaled
  teensy_io_scaled
  daisy_io_scaled
  mystran2012_sat_scaled
  faust_model
)

add_executable(testbench src/tests/main.cpp)
target_include_directories(testbench PRIVATE
  "${CMAKE_SOURCE_DIR}/src"
  "${CMAKE_SOURCE_DIR}"
)
target_link_libraries(testbench PRIVATE ${TESTBENCH_MODEL_TARGETS})
target_compile_features(testbench PRIVATE cxx_std_20)

register_test_case(NAME linear_frequency_response
  MODELS spice huovilainen2004 zavalishin2012 dangelo2014 juce_io_scaled daisy_io_scaled teensy_io_scaled@44100 mystran2012_sat_scaled faust)

register_test_case(NAME linear_cutoff_accuracy
  MODELS spice huovilainen2004 zavalishin2012 dangelo2014 juce_io_scaled daisy_io_scaled teensy_io_scaled@44100 mystran2012_sat_scaled faust)

register_test_case(NAME linear_resonance_gain
  MODELS spice huovilainen2004 zavalishin2012 dangelo2014 juce_io_scaled daisy_io_scaled teensy_io_scaled@44100 mystran2012_sat_scaled faust)

register_test_case(NAME self_oscillation_sustain
  MODELS spice huovilainen2004 zavalishin2012 dangelo2014 juce_io_scaled daisy_io_scaled teensy_io_scaled@44100 mystran2012_sat_scaled faust)

register_test_case(NAME nonlinear_cutoff_shift
  MODELS spice huovilainen2004 zavalishin2012 dangelo2014 juce_io_scaled daisy_io_scaled teensy_io_scaled@44100 mystran2012_sat_scaled faust)

register_test_case(NAME nonlinear_harmonic_spectra
  MODELS spice huovilainen2004 zavalishin2012 dangelo2014 juce_io_scaled daisy_io_scaled teensy_io_scaled@44100 mystran2012_sat_scaled faust)

register_test_case(NAME nonlinear_harmonic_evolution
  MODELS spice huovilainen2004 zavalishin2012 dangelo2014 juce_io_scaled daisy_io_scaled teensy_io_scaled@44100 mystran2012_sat_scaled faust)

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
