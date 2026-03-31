# dangelo2014 — D'Angelo & Välimäki generalized Moog ladder (Part II)

An original C++ implementation of the nonlinear Moog ladder filter described in
D'Angelo & Välimäki (2014). The implementation is a direct port of the author's
Octave reference distributed with the paper. The delay-free loop is resolved
analytically rather than iteratively. Internal arithmetic uses `float` precision.

- Reference: S. D'Angelo and V. Välimäki, "Generalized Moog ladder filter:
  Part II — Explicit nonlinear model through a novel delay-free loop
  implementation method," *IEEE/ACM Trans. Audio Speech Lang. Process.*,
  vol. 22, no. 12, pp. 1873–1883, Dec. 2014.
  [DOI](https://doi.org/10.1109/TASLP.2014.2352556) ·
  [Code](https://dangelo.audio/taslp-ladder-part2)
- License: MIT (this implementation; original Octave code copyright 2014 Stefano D'Angelo)
- Saturator stages: 5 (input + 4 stages, `std::tanh`)
