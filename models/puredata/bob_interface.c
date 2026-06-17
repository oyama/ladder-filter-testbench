// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Hiroyuki OYAMA
/* C bridge to Pure Data's bob~.c (Miller Puckette, 2015).
 *
 * Strategy: #include bob~.c directly so that the static functions
 * (calc_derivatives, solver_rungekutte, bob_saturation, bob_oversample,
 * bob_clear) are visible in this translation unit.  We then expose a
 * plain C API (bob_create / bob_process / …) that the C++ wrapper uses.
 *
 * We never call bob_tilde_setup(), bob_new(), or bob_dsp(), so the Pd
 * runtime stubs in stub/pd_stub.c only need to compile and link – they
 * are never executed.
 */

#include <stdint.h>   /* intptr_t – must precede m_pd.h */
#include <stdlib.h>
#include <string.h>

/* bob~.c starts with: #include "m_pd.h"
 * The compiler resolves that relative to bob~.c's own directory first;
 * failing that it falls back to the -I paths supplied by CMake
 * (lib/pure-data/src/).  No extra #include is needed here. */

/* Rename the Pd setup entry-point so it doesn't conflict if the symbol
 * somehow leaks, and to make clear it is intentionally never called. */
#define bob_tilde_setup bob_tilde_setup_unused_

#include "lib/pure-data/extra/bob~/bob~.c"

#undef bob_tilde_setup

#include "bob_interface.h"

/* ---- public C API -------------------------------------------------------- */

bob_handle_t bob_create(float sr, float saturation, int oversample)
{
    t_bob *x = (t_bob *)calloc(1, sizeof(t_bob));
    if (!x) return NULL;
    x->x_sr = (FLOAT)sr;
    bob_saturation(x, (t_float)saturation);
    bob_oversample(x, (t_float)oversample);
    return (bob_handle_t)x;
}

void bob_destroy(bob_handle_t h)
{
    free((t_bob *)h);
}

void bob_reset(bob_handle_t h)
{
    bob_clear((t_bob *)h);
}

void bob_set_cutoff(bob_handle_t h, float hz)
{
    ((t_bob *)h)->x_params.p_cutoff = (FLOAT)hz;
}

void bob_set_resonance(bob_handle_t h, float k)
{
    FLOAT r = (FLOAT)k;
    ((t_bob *)h)->x_params.p_resonance = r < 0.0 ? 0.0 : r;
}

float bob_process(bob_handle_t h, float input)
{
    t_bob *x = (t_bob *)h;
    x->x_params.p_input = (FLOAT)input;
    FLOAT stepsize = 1.0 / (x->x_oversample * x->x_sr);
    FLOAT err;
    for (int j = 0; j < x->x_oversample; j++)
        solver_rungekutte(x->x_state, &err, stepsize, &x->x_params);
    /* pd_compatibilitylevel = 52 > 51, so output is state[3] */
    return (float)x->x_state[3];
}
