# teensy — Teensy Audio Library AudioFilterLadder (Huovilainen New Moog)

A testbench wrapper around `AudioFilterLadder` from the Teensy Audio Library
(Richard van Hoesel, MIT, 2021). The algorithm is Huovilainen New Moog (HNM)
as described in *Computer Music Journal* (June 2006). The DSP core is
unmodified; Arduino platform stubs allow compilation on Linux/macOS.

- Reference: Teensy Audio Library — `AudioFilterLadder`
  [Repository](https://github.com/PaulStoffregen/Audio)
- License: MIT (Teensy Audio Library), MIT (wrapper)
- Saturator stages: 1 (combined input + feedback, Padé-approx `tanh`)
- Oversampling: 4× polyphase FIR (arm_fir_interpolate / arm_fir_decimate)
- Fixed sample rate: 44100 Hz (`AUDIO_SAMPLE_RATE_EXACT`)

## Integration notes

The testbench wrapper applies the following adjustments at the model boundary;
the internal DSP structure is unchanged:

- **I/O scaling**: input multiplied by `1/(2·VT)`, output multiplied by `2·VT`,
  to match the SPICE reference voltage domain (`VT = 0.026 V`).
- **Resonance mapping**: `resonance(k / 4.0)` so that internal `K = k`, matching
  the testbench self-oscillation convention near `k ≈ 4`.
- **Passband gain**: `passbandGain(0.0)` disables the default `pbg = 0.5`
  input feedforward boost.
- **Block latency**: the filter processes audio in 128-sample blocks; output
  lags input by one block (128 samples at 44100 Hz ≈ 2.9 ms).

## Platform adaptation (stubs/)

`Arduino.h`, `AudioStream.h`, and `arm_math.h` stubs allow compilation outside
the Arduino/Teensy SDK. The `arm_math.h` stub implements
`arm_fir_interpolate_f32` and `arm_fir_decimate_f32` as portable polyphase FIR
routines, enabling the same oversampling path as real Teensy hardware.

## Submodule

```bash
git submodule update --init models/teensy/lib/Teensy
```
