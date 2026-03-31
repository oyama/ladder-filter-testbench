# huovilainen2004 — Huovilainen New Moog ladder filter

An original C++ implementation of the nonlinear Moog ladder filter described
in Huovilainen (2004). The 2× oversampled structure and half-sample
phase-compensation delay from Section 5 of the paper are included. Internal
arithmetic uses `double` precision.

- Reference: A. Huovilainen, "Non-linear digital implementation of the Moog
  ladder filter," Proc. DAFx-04, Naples, 2004.
  [PDF](https://dafx.de/paper-archive/2004/P_061.PDF)
- License: MIT (this implementation)
- Saturator stages: 5 (input + 4 stages, `std::tanh`)

## Variants

| Model | Change from base | Internal precision |
|-------|------------------|--------------------|
| `huovilainen2004_float` | Internal arithmetic changed from `double` to `float` | `float` |

The `_float` variant is provided for precision-ablation experiments: it keeps
the DSP structure identical to the base model and changes only the internal
arithmetic type, allowing the effect of reduced numeric precision to be
isolated from structural differences between models.
