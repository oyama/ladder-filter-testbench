# mystran2012 — Mystran non-linear zero-delay ladder filter

An implementation of the non-linear zero-delay ladder filter by Teemu Voipio
(mystran), as posted to the KVR Audio forum in 2012. The half-sample input
delay and `tanhXdX` Padé approximant are unchanged from the original. Internal
arithmetic uses `double` precision.

- Reference: T. Voipio (mystran), "Cheap non-linear zero-delay filters,"
  KVR Audio forum, 2012.
  [Post](https://www.kvraudio.com/forum/viewtopic.php?t=349859)
- License: Copyright 2012 Teemu Voipio (permissive; see source header)
- Saturator stages: 5 (input + 4 stages, Padé-approx `tanh`)

## Variants

| Model | Change from base | Internal precision |
|-------|------------------|--------------------|
| `mystran2012_float` | Internal arithmetic changed from `double` to `float` | `float` |

The `_float` variant is provided for precision-ablation experiments: it keeps
the DSP structure identical to the base model and changes only the internal
arithmetic type, allowing the effect of reduced numeric precision to be
isolated from structural differences between models.
