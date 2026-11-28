// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Hiroyuki OYAMA
TESTBENCH_CASE(linear_frequency_response, linear_frequency_response, sampling_rate, resonance_k, input_amp, duration, f_start, f_end)
TESTBENCH_CASE(linear_cutoff_accuracy, linear_cutoff_accuracy, sampling_rate, cutoff_start, cutoff_end, steps_per_octave, resonance_k, input_amp, duration, f_start, f_end)
TESTBENCH_CASE(linear_resonance_gain, linear_resonance_gain, sampling_rate, cutoff_start, cutoff_end, steps_per_octave, resonance_k, input_amp, duration, f_start, f_end)
TESTBENCH_CASE(self_oscillation_sustain, self_oscillation_sustain, sampling_rate, cutoff, resonance_k, input_amp, input_freq)
TESTBENCH_CASE(nonlinear_cutoff_shift, nonlinear_cutoff_shift, sampling_rate, cutoff, resonance_k, record_cycles)
TESTBENCH_CASE(nonlinear_harmonic_spectra, nonlinear_harmonic_spectra, sampling_rate, cutoff, resonance_k, input_amp, duration, f_start, f_end)
TESTBENCH_CASE(nonlinear_drive_sweep, nonlinear_drive_sweep, sampling_rate, cutoff, input_freq, resonance_k, n_amps, record_cycles, input_csv, input_amp)
TESTBENCH_CASE(nonlinear_cutoff_sweep, nonlinear_cutoff_sweep, sampling_rate, cutoff_start, cutoff_end, resonance_k, input_amp, input_freq, duration)
TESTBENCH_EXPERIMENTAL_CASE(audio_rate_cutoff_fm, audio_rate_cutoff_fm, sampling_rate, cutoff_start, cutoff_end, resonance_k, input_amp, input_freq, duration)
TESTBENCH_EXPERIMENTAL_CASE(audio_rate_cutoff_fm_saw, audio_rate_cutoff_fm_saw, sampling_rate, cutoff_start, cutoff_end, resonance_k, input_amp, input_freq, duration)
TESTBENCH_EXPERIMENTAL_CASE(audio_rate_cutoff_fm_pulse, audio_rate_cutoff_fm_pulse, sampling_rate, cutoff_start, cutoff_end, resonance_k, input_amp, input_freq, duration)
