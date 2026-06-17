// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Hiroyuki OYAMA
/* Minimal Pure Data runtime stubs for building bob~.c without a Pd instance.
 *
 * bob~.c references Pd API functions (class_new, outlet_new, etc.) in functions
 * that are compiled but never called from our C bridge (bob_interface.c).
 * These stubs satisfy the linker without bringing in the full Pd runtime.
 */

#include <stdint.h>
#include <stdarg.h>
#include <stdio.h>
#include <string.h>
#include "m_pd.h"

/* ---- globals declared EXTERN in m_pd.h ---------------------------------- */

int pd_compatibilitylevel = 52;   /* > 51 → bob_perform outputs state[3] */

t_pdinstance pd_maininstance;     /* pd_this = &pd_maininstance (no PDINSTANCE) */

/* symbols used by bob_new() and other setup functions */
t_symbol s_pointer  = {"pointer",  NULL, NULL};
t_symbol s_float    = {"float",    NULL, NULL};
t_symbol s_symbol   = {"symbol",   NULL, NULL};
t_symbol s_bang     = {"bang",     NULL, NULL};
t_symbol s_list     = {"list",     NULL, NULL};
t_symbol s_anything = {"anything", NULL, NULL};
t_symbol s_signal   = {"signal",   NULL, NULL};
t_symbol s__N       = {"#N",       NULL, NULL};
t_symbol s__X       = {"#X",       NULL, NULL};
t_symbol s_x        = {"x",        NULL, NULL};
t_symbol s_y        = {"y",        NULL, NULL};
t_symbol s_         = {"",         NULL, NULL};

/* ---- Pd API stubs -------------------------------------------------------- */

t_symbol *gensym(const char *s)
{
    (void)s;
    return NULL;
}

t_pd *pd_new(t_class *cls)
{
    (void)cls;
    return NULL;
}

t_outlet *outlet_new(t_object *owner, t_symbol *s)
{
    (void)owner; (void)s;
    return NULL;
}

t_inlet *inlet_new(t_object *owner, t_pd *dest, t_symbol *s1, t_symbol *s2)
{
    (void)owner; (void)dest; (void)s1; (void)s2;
    return NULL;
}

void outlet_float(t_outlet *x, t_float f)
{
    (void)x; (void)f;
}

void dsp_add(t_perfroutine f, int n, ...)
{
    (void)f; (void)n;
}

t_class *class_new(t_symbol *name, t_newmethod newmethod, t_method freemethod,
    size_t size, int flags, t_atomtype arg1, ...)
{
    (void)name; (void)newmethod; (void)freemethod;
    (void)size; (void)flags; (void)arg1;
    return NULL;
}

void class_addmethod(t_class *c, t_method fn, t_symbol *sel,
    t_atomtype arg1, ...)
{
    (void)c; (void)fn; (void)sel; (void)arg1;
}

void class_doaddfloat(t_class *c, t_method fn)
{
    (void)c; (void)fn;
}

/* CLASS_MAINSIGNALIN expands to class_domainsignalin() */
void class_domainsignalin(t_class *c, int onset)
{
    (void)c; (void)onset;
}

void post(const char *fmt, ...)
{
    va_list ap;
    va_start(ap, fmt);
    vfprintf(stderr, fmt, ap);
    va_end(ap);
    fputc('\n', stderr);
}
