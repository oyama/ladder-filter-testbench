// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Hiroyuki OYAMA
// CMSIS DSP stub — portable polyphase FIR interpolation/decimation.
//
// Replaces the previous error-returning stubs with a correct portable
// implementation so that AudioFilterLadder uses the polyphase FIR path
// (polyCapable = true, polyOn = true) instead of linear interpolation.
//
// This matters for fc near Nyquist/4 (≥ ~10 kHz at 44.1 kHz) where linear
// interpolation introduces aliasing while the polyphase FIR does not.
//
// State buffer layout (matches CMSIS conventions):
//   interpolation: [history: phaseLen-1][current block: blockSize]
//   decimation:    [history: numTaps-1 ][current block: blockSize]
//
// Polyphase interpolation (upsample by L, then filter):
//   y[n*L + p] = Σ_k  h[p + k*L] · x[n-k],  k = 0..phaseLen-1
//
// Decimation (filter then downsample by M):
//   y[m] = Σ_k  h[k] · x[m*M - k],  k = 0..numTaps-1

#pragma once
#include <cstdint>
#include <cstring>

struct arm_fir_interpolate_instance_f32 {
    uint8_t L;
    uint16_t phaseLength;
    const float* pCoeffs;
    float* pState;  // length = phaseLength - 1 + blockSize
};

struct arm_fir_decimate_instance_f32 {
    uint8_t M;
    uint16_t numTaps;
    const float* pCoeffs;
    float* pState;  // length = numTaps - 1 + blockSize
};

inline int arm_fir_interpolate_init_f32(arm_fir_interpolate_instance_f32* S, uint8_t L,
                                        uint16_t numTaps,  // numTaps = total taps = L * phaseLen
                                        const float* pCoeffs, float* pState,
                                        uint32_t /*blockSize*/) {
    S->L = L;
    S->phaseLength = numTaps / L;  // taps per phase (CMSIS computes this internally)
    S->pCoeffs = pCoeffs;
    S->pState = pState;
    std::memset(pState, 0, sizeof(float) * (S->phaseLength - 1));
    return 0;  // success → polyCapable = true
}

inline int arm_fir_decimate_init_f32(arm_fir_decimate_instance_f32* S, uint16_t numTaps, uint8_t M,
                                     const float* pCoeffs, float* pState, uint32_t /*blockSize*/) {
    S->M = M;
    S->numTaps = numTaps;
    S->pCoeffs = pCoeffs;
    S->pState = pState;
    std::memset(pState, 0, sizeof(float) * (numTaps - 1));
    return 0;  // success
}

// Upsample by L using polyphase FIR.
// Input: blockSize samples → Output: blockSize*L samples.
inline void arm_fir_interpolate_f32(arm_fir_interpolate_instance_f32* S, const float* pSrc,
                                    float* pDst, uint32_t blockSize) {
    const uint8_t L = S->L;
    const uint16_t phaseLen = S->phaseLength;
    const float* h = S->pCoeffs;
    float* state = S->pState;

    // Append current block after history region.
    std::memcpy(state + phaseLen - 1, pSrc, sizeof(float) * blockSize);

    for (uint32_t n = 0; n < blockSize; n++) {
        // state[n + phaseLen - 1]     = x[n]   (newest)
        // state[n + phaseLen - 1 - k] = x[n-k] (k-th past sample)
        for (uint8_t p = 0; p < L; p++) {
            float acc = 0.0f;
            for (uint16_t k = 0; k < phaseLen; k++)
                acc += h[p + k * L] * state[n + phaseLen - 1 - k];
            pDst[n * L + p] = acc;
        }
    }

    // Retain last phaseLen-1 samples as history for the next block.
    std::memmove(state, state + blockSize, sizeof(float) * (phaseLen - 1));
}

// Downsample by M using direct FIR (compute every M-th output).
// Input: blockSize samples → Output: blockSize/M samples.
inline void arm_fir_decimate_f32(arm_fir_decimate_instance_f32* S, const float* pSrc, float* pDst,
                                 uint32_t blockSize) {
    const uint8_t M = S->M;
    const uint16_t numTaps = S->numTaps;
    const float* h = S->pCoeffs;
    float* state = S->pState;

    std::memcpy(state + numTaps - 1, pSrc, sizeof(float) * blockSize);

    uint32_t outIdx = 0;
    for (uint32_t n = 0; n < blockSize; n += M) {
        float acc = 0.0f;
        for (uint16_t k = 0; k < numTaps; k++)
            acc += h[k] * state[n + numTaps - 1 - k];
        pDst[outIdx++] = acc;
    }

    std::memmove(state, state + blockSize, sizeof(float) * (numTaps - 1));
}
