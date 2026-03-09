add_library(teensy_audio STATIC
    ${CMAKE_SOURCE_DIR}/lib/TeensyAudio/filter_ladder.cpp
)

target_include_directories(teensy_audio PUBLIC
    ${CMAKE_CURRENT_SOURCE_DIR}          # ladder_filter.hpp
    ${CMAKE_CURRENT_SOURCE_DIR}/stubs    # Arduino.h, AudioStream.h, arm_math.h
    ${CMAKE_SOURCE_DIR}/lib/TeensyAudio  # filter_ladder.h
)

target_compile_features(teensy_audio PUBLIC cxx_std_20)
