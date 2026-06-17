#pragma once
// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Hiroyuki OYAMA

#ifdef __cplusplus
extern "C" {
#endif

typedef void *bob_handle_t;

/* Create a bob~ filter instance.
 *   sr         - sample rate in Hz
 *   saturation - saturation level (default in Pd: 3.0; use TWO_VT=0.052 to
 *                match VT-normalised domain used by other testbench models)
 *   oversample - Runge-Kutta sub-steps per audio sample (default: 2)
 */
bob_handle_t bob_create(float sr, float saturation, int oversample);
void         bob_destroy(bob_handle_t h);
void         bob_reset(bob_handle_t h);
void         bob_set_cutoff(bob_handle_t h, float hz);
void         bob_set_resonance(bob_handle_t h, float k);
float        bob_process(bob_handle_t h, float input);

#ifdef __cplusplus
}
#endif
