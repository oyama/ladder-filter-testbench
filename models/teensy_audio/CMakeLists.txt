add_library(teensy_model STATIC
    ${CMAKE_SOURCE_DIR}/lib/Teensy/filter_ladder.cpp
)

target_include_directories(teensy_model PUBLIC
    ${CMAKE_CURRENT_SOURCE_DIR}          # ladder_filter.hpp
    ${CMAKE_CURRENT_SOURCE_DIR}/stubs    # Arduino.h, AudioStream.h, arm_math.h
    ${CMAKE_SOURCE_DIR}/lib/Teensy  # filter_ladder.h
)

target_compile_features(teensy_model PUBLIC cxx_std_20)
