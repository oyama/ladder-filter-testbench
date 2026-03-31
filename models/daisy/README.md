# daisy — DaisySP LadderFilter (Huovilainen New Moog)

A testbench wrapper around `daisysp::LadderFilter` from the DaisySP library
(Infrasonic Audio LLC / Electro-Smith). The algorithm is Huovilainen New Moog
(HNM) as described in *Computer Music Journal* (June 2006), originally
implemented by Richard van Hoesel (v1.03, 2021). The DSP core is unmodified.

- Reference: DaisySP library — `LadderFilter`
  [Repository](https://github.com/electro-smith/DaisySP)
- License: BSD-3-Clause (DaisySP), MIT (wrapper)
- Saturator stages: 1 (combined input + feedback, Padé-approx `tanh`)
- Oversampling: 4× linear

## Integration notes

The testbench wrapper applies the following adjustments at the model boundary;
the internal DSP structure is unchanged:

- **I/O scaling**: input multiplied by `1/(2·VT)`, output multiplied by `2·VT`,
  to match the SPICE reference voltage domain (`VT = 0.026 V`).
- **Resonance mapping**: `SetRes(k / 4.0)` so that internal `K = k`, matching
  the testbench self-oscillation convention near `k ≈ 4`.
- **Passband gain**: `SetPassbandGain(0.0)` disables the default `pbg = 0.5`
  input feedforward boost.
- **Input drive**: `SetInputDrive(1.0)` restores unity-gain on the input path
  (default is 0.5).

## Submodule

```bash
git submodule update --init models/daisy/lib/DaisySP
```
