// CMSIS DSP stub for non-ARM platforms.
//
// arm_fir_interpolate_init_f32 and arm_fir_decimate_init_f32 return 1 (error),
// causing AudioFilterLadder::initpoly() to set polyCapable = false / polyOn = false.
// update() then uses the linear-interpolation path, which has no ARM dependencies.
#pragma once
#include <cmath>
#include <cstdint>

struct arm_fir_interpolate_instance_f32 {
    uint8_t L; uint16_t phaseLength; const float* pCoeffs; float* pState;
};
struct arm_fir_decimate_instance_f32 {
    uint8_t M; uint16_t numTaps; const float* pCoeffs; float* pState;
};

// Return non-zero so that initpoly() falls back to linear interpolation.
inline int arm_fir_interpolate_init_f32(
    arm_fir_interpolate_instance_f32*, uint8_t, uint16_t,
    const float*, float*, uint32_t) { return 1; }

inline int arm_fir_decimate_init_f32(
    arm_fir_decimate_instance_f32*, uint16_t, uint8_t,
    const float*, float*, uint32_t) { return 1; }

// Never called (polyOn = false), but must be declared for the header to compile.
inline void arm_fir_interpolate_f32(
    arm_fir_interpolate_instance_f32*, const float*, float*, uint32_t) {}
inline void arm_fir_decimate_f32(
    arm_fir_decimate_instance_f32*, const float*, float*, uint32_t) {}
