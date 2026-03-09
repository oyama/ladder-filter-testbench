cmake_minimum_required(VERSION 3.20)
project(ladder_filter_testbench LANGUAGES CXX)

include(cmake/python_venv.cmake)
include(cmake/register_test_case.cmake)

add_subdirectory(models/dangelo2014)
add_subdirectory(models/huovilainen2004)
add_subdirectory(models/mystran2012)
add_subdirectory(lib/JUCE)
add_subdirectory(models/juce)
add_subdirectory(models/teensy_audio)

add_executable(testbench src/tests/main.cpp)
target_include_directories(testbench PRIVATE
  "${CMAKE_SOURCE_DIR}/src"
  "${CMAKE_SOURCE_DIR}"
)
target_link_libraries(testbench PRIVATE dangelo2014 huovilainen2004 mystran2012 juce_model teensy_audio)
target_compile_features(testbench PRIVATE cxx_std_20)

register_test_case(NAME resonance_peak_accuracy
  MODELS spice huovilainen2004 mystran2012 dangelo2014 juce)

register_plot_case(NAME resonance_q_accuracy
  FROM resonance_peak_accuracy
  MODELS spice huovilainen2004 mystran2012 dangelo2014 juce)

register_test_case(NAME linear_response_shape
  MODELS spice huovilainen2004@384000 mystran2012@384000 dangelo2014@384000 juce@384000 teensy_audio@44100)

register_test_case(NAME self_oscillation
  MODELS spice huovilainen2004 mystran2012 dangelo2014 juce teensy_audio@44100)

register_test_case(NAME nonlinear_fc_shift
  MODELS spice huovilainen2004 mystran2012 dangelo2014 juce teensy_audio@44100)

register_test_case(NAME nonlinear_harmonics
  MODELS spice huovilainen2004 mystran2012 dangelo2014 juce teensy_audio@44100)
