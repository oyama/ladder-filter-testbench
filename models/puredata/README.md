# puredata — Pure Data bob~ wrapper

Wraps the `bob~` external from Pure Data (Miller Puckette, 2015, BSD license).

## Provenance

`bob~.c` ships in `extra/bob~/` of the Pure Data source tree and implements the
Moog ladder filter by integrating the continuous-time ODE numerically using a
4th-order Runge-Kutta solver.  It is distinct from the digital-domain models in
this testbench; instead of a bilinear or zero-delay-feedback discretisation, it
computes the analogue equations directly.

The DSP core (`calc_derivatives`, `solver_rungekutte`) is unmodified.

- Repository: <https://github.com/pure-data/pure-data>
- Pinned tag: **0.56-2** (`b1ff370`)
- License: BSD 3-Clause

## Algorithm

The ladder is modelled as four first-order integrators in series with a global
feedback path:

```
ds₁/dt = 2π·fc · (clip(x − k·s₄) − clip(s₁))
dsᵢ/dt = 2π·fc · (clip(sᵢ₋₁) − clip(sᵢ))   i = 2, 3, 4
```

`clip(v, sat)` is a cubic approximation to `sat·tanh(v/sat)`:

```
u = clamp(v/sat, −1, 1)
clip(v, sat) = sat · (u − u³/3)
```

The output is bounded at `±2/3·sat` (reached when `|v| = sat`), whereas
`tanh` continues to rise smoothly past that point.  Internal arithmetic is
**double-precision**.  The default oversample count of 2 means two Runge-Kutta
steps are taken per audio sample.

### Saturation shape vs. tanh-based models

The cubic clip saturates more abruptly than the `tanh` used by
`huovilainen2004`, `mystran2012`, and others.  With `saturation = TWO_VT =
0.052 V` (this wrapper's setting), the deviation becomes significant above
roughly 1 × 2VT:

| Input amplitude | tanh output | cubic clip output | ratio |
|---|---|---|---|
| 0.026 V (0.5×) | 0.02403 V | 0.02383 V | 99 % |
| 0.052 V (1.0×) | 0.03960 V | 0.03467 V | 87 % |
| 0.078 V (1.5×) | 0.04707 V | **0.03467 V** (ceiling) | 74 % |
| 0.104 V (2.0×) | 0.05013 V | **0.03467 V** (ceiling) | 69 % |

For inputs at or above `sat = 0.052 V`, the cubic clip is hard-clamped to its
maximum of `2/3 · sat ≈ 0.0347 V`.  This is an inherent characteristic of
`bob~`'s `clip()` implementation, not a scaling error in the integration layer.

Output is taken from `s₄` (the fourth stage), consistent with
`pd_compatibilitylevel > 51`.

## Platform adaptation (stub/)

`bob~.c` is a Pure Data external: it calls Pd runtime functions
(`class_new`, `outlet_new`, `dsp_add`, etc.) in its setup and DSP-graph
registration routines.  This testbench never invokes those routines, but the
compiler still needs every referenced symbol to be present.

`stub/pd_stub.c` provides no-op implementations for all Pd API functions
reached from `bob~.c`.  None of them are executed at runtime.

`bob_interface.c` brings in `bob~.c` via a direct `#include` so that the
`static` helper functions (`calc_derivatives`, `solver_rungekutte`,
`bob_saturation`, `bob_oversample`, `bob_clear`) are visible in the same
translation unit.  `bob_tilde_setup` is renamed to `bob_tilde_setup_unused_`
before the include to make the intent explicit.

`m_pd.h` is taken from the submodule at `lib/pure-data/src/`.  Two compile
definitions are required:

| Definition | Value | Reason |
|---|---|---|
| `PD_LONGINTTYPE` | `intptr_t` | `t_int` must be pointer-sized on 64-bit targets |
| `PD_FLOATTYPE` | `float` | keeps `t_float` as single-precision, matching the rest of the testbench |

## Signal domain and saturation

`bob~.c` exposes a `saturation` parameter that controls the knee of the cubic
clip function.  Its Pd default is 3.0, tuned for audio-rate signals near ±1.

Testbench signals follow the SPICE reference convention: voltages in the
transistor pair's thermal domain, with full-scale near `2·VT = 0.052 V`.
Setting `saturation = TWO_VT = 0.052` makes the clip knee coincide with this
domain, so the nonlinear operating point matches the other five-stage models
without rescaling the I/O path.

## Resonance mapping

`bob~`'s resonance parameter is the direct feedback coefficient `k` in
`x − k·s₄`.  Self-oscillation onset at `k ≈ 4` is identical to the testbench
convention.  No mapping is applied inside `set_resonance()`.

## Submodule

```bash
git submodule update --init models/puredata/lib/pure-data
```

The submodule is pinned to tag `0.56-2`.  Only two paths from the tree are
used at build time: `src/m_pd.h` and `extra/bob~/bob~.c`.
