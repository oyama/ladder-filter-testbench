# zavalishin2012 — Zavalishin TPT/ZDF ladder filter

An original C++ implementation of the nonlinear transistor-cascade ladder from
*The Art of VA Filter Design* (Zavalishin, 2012/2020). The ladder equations and
the Newton-Raphson solve are kept separate so the filter structure remains
readable at the call site.

- Reference: V. Zavalishin, *The Art of VA Filter Design*, rev. 2.1.2, 2020.
  [PDF](https://www.native-instruments.com/fileadmin/ni_media/downloads/pdf/VAFilterDesign_2.1.2.pdf)
- License: MIT (this implementation)
- Saturator stages: 5 (input + 4 stages, all `tanh`)
- Newton-Raphson nonlinear solver: `newton_raphson_ladder_solver.hpp`

## Variants

The `variants/` subdirectory contains comparison variants used for
saturation-placement experiments. Each variant keeps the same
TPT/ZDF ladder solver and changes only one structural aspect — the
nonlinearity shape or which stages carry a saturator — so the effect
of that one change can be isolated.

Use a variant only when the comparison target is the placement or
shape of the nonlinearity itself, not the overall model fidelity.

### Saturator-shape variants

These replace the base `tanh` with a different nonlinearity at all
five stages (input + stages 1–4):

| Model | Saturator | Stages |
|-------|-----------|--------|
| `zavalishin2012_atan` | `atan` (normalized) | 5 (input + 4 stages) |
| `zavalishin2012_softclip` | cubic soft-clip | 5 (input + 4 stages) |
| `zavalishin2012_hardclip` | hard clip | 5 (input + 4 stages) |

### Boundary-saturation variants

These collapse the distributed nonlinearity to the ladder boundary
rather than distributing it through the stages:

| Model | Description | Saturator stages |
|-------|-------------|-----------------|
| `zavalishin2012_boundary_in` | `tanh(in + FB)` combined at input | 1 (combined input/feedback) |
| `zavalishin2012_boundary_in_fb` | `tanh(in)` + `tanh(FB)` separate at input | 2 (input + feedback) |

### Precision variant

| Model | Change from base | Internal precision |
|-------|------------------|--------------------|
| `zavalishin2012_float` | Internal arithmetic changed from `double` to `float` | `float` |

The `_float` variant keeps the DSP structure identical to the base model and
changes only the internal arithmetic type, allowing the effect of reduced
numeric precision to be isolated from structural differences between models.

### Stage-ablation variants

These retain the base `tanh` saturator but remove it from selected
stages. Each name encodes which stages were ablated (set to linear).
Retained stages always include the input nonlinearity.

| Model | Ablated stages | Retained stages |
|-------|---------------|-----------------|
| `zavalishin2012_ablate_stage234` | 2, 3, 4 | input + stage 1 |
| `zavalishin2012_ablate_stage134` | 1, 3, 4 | input + stage 2 |
| `zavalishin2012_ablate_stage124` | 1, 2, 4 | input + stage 3 |
| `zavalishin2012_ablate_stage123` | 1, 2, 3 | input + stage 4 |
| `zavalishin2012_ablate_stage34`  | 3, 4    | input + stages 1–2 |
| `zavalishin2012_ablate_stage13`  | 1, 3    | input + stages 2, 4 |
| `zavalishin2012_ablate_stage14`  | 1, 4    | input + stages 2–3 |
| `zavalishin2012_ablate_stage23`  | 2, 3    | input + stages 1, 4 |
| `zavalishin2012_ablate_stage24`  | 2, 4    | input + stages 1, 3 |
| `zavalishin2012_ablate_stage12`  | 1, 2    | input + stages 3–4 |
