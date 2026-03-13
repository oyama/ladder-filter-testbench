add_library(teensy_io_scaled STATIC
    ${CMAKE_SOURCE_DIR}/lib/Teensy/filter_ladder.cpp
)

target_include_directories(teensy_io_scaled PUBLIC
    ${CMAKE_CURRENT_SOURCE_DIR}                 # ladder_filter.hpp
    ${CMAKE_SOURCE_DIR}/models/teensy/stubs     # Arduino.h, AudioStream.h, arm_math.h
    ${CMAKE_SOURCE_DIR}/lib/Teensy              # filter_ladder.h
)

target_compile_features(teensy_io_scaled PUBLIC cxx_std_20)
