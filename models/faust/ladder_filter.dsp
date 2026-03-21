// FAUST DSP source for the testbench faust model.
//
// Uses ve.moogLadder from the FAUST standard vaeffects library.
// The model is a linear TPT/ZDF 4-pole ladder filter (no saturation stages).
//
// Parameter mapping (testbench conventions → ve.moogLadder internals):
//
//   cutoff (Hz)   →  normFreq = (log10(cutoff / 2) − 1) / 3
//                       normFreq 0..1 maps logarithmically to 20..20000 Hz
//                       via the internal formula cf = 2 × 10^(3·normFreq + 1)
//
//   k (0..4.5)    →  converted to the Q parameter expected by ve.moogLadder:
//                       Q = k * (25 - 1/sqrt(2)) / 4 + 1/sqrt(2)
//
//                       This follows the inverse of the mapping implemented in
//                       the FAUST library source:
//                         https://github.com/grame-cncm/faustlibraries
//                         vaeffects.lib, moogLadder(normFreq, Q, x):
//                           k = 4 * (Q - 1/sqrt(2)) / (25 - 1/sqrt(2))
//
//                       The same parameter range is documented in:
//                         https://faustlibraries.grame.fr/libs/vaeffects/#vemoogladder
//                       where Q spans 0.707...25 and feedback = 4 is described
//                       as the self-oscillation threshold.
//
// To regenerate the C++ output:
//   faust -lang cpp -cn FaustLadder -scn faust_interface \
//         -a /dev/null -i \
//         ladder_filter.dsp -o generated/ladder_filter.cpp
//
// Reference:
//   FAUST vaeffects.lib, ve.moogLadder — (MIT License)

import("stdfaust.lib");

cutoff = hslider("cutoff[unit:Hz]", 1000, 20, 20000, 1);
k      = hslider("k", 0, 0, 4.5, 0.001);

normFreq = (log10(cutoff / 2.0) - 1.0) / 3.0;
Q        = k * (25.0 - 1.0 / sqrt(2.0)) / 4.0 + 1.0 / sqrt(2.0);

process = ve.moogLadder(normFreq, Q);
