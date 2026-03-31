# dangelo2013 — D'Angelo & Välimäki improved virtual analog Moog ladder

An original C++ implementation of the improved virtual analog Moog ladder filter
described in D'Angelo & Välimäki (2013). The implementation is a direct port of
the author's Octave reference (`moog_ladder_old.m`) distributed with the paper.
Internal arithmetic uses `double` precision.

- Reference: S. D'Angelo and V. Välimäki, "An improved virtual analog model of
  the Moog ladder filter," *Proc. IEEE ICASSP*, 2013.
  [DOI](https://doi.org/10.1109/ICASSP.2013.6637744) ·
  [Code](https://dangelo.audio/icassp13-ladder)
- License: MIT (this implementation; original Octave code copyright 2014 Stefano D'Angelo)
- Saturator stages: 5 (input + 4 stages, `std::tanh`)
