# License

## This repository

Copyright (c) 2026 Hiroyuki OYAMA

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in
all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN
THE SOFTWARE.

---

## Third-party components

### models/mystran2012/

Copyright (c) 2012 Teemu Voipio

Originally posted as "Cheap non-linear zero-delay filters" on the KVR Audio
forum: https://www.kvraudio.com/forum/viewtopic.php?p=4925309

> You can use this however you like for pretty much any purpose,
> as long as you don't claim you wrote it. There is no warranty.
>
> Distribution of substantial portions of this code in source form
> must include this copyright notice and list of conditions.

The DSP core is unchanged from the original. The interface
(`set_cutoff`, `set_resonance`, `clear`) was added for this testbench.

### models/dangelo2014/

C++ port by Hiroyuki OYAMA of the Octave reference implementation by
Stefano D'Angelo, published alongside:

> L. D. D'Angelo and L. Välimäki, "Generalized Moog Ladder Filter:
> Part II — Explicit Nonlinear Model Through a Novel Delay-Free Loop
> Implementation Method," IEEE/ACM Trans. Audio Speech Lang. Process.,
> vol. 22, no. 12, pp. 1873–1883, Dec. 2014.

Original Octave source: https://dangelo.audio/taslp-ladder-part2

The original Octave code is released under the MIT License:

Copyright (C) 2014 Stefano D'Angelo

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in
all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN
THE SOFTWARE.

### Optional external model dependencies

Some wrappers in `models/` are designed to work with third-party code that is
not bundled in this public repository. These dependencies must be added
manually under `models/<name>/lib/` if those models are enabled.

- `models/csound/lib/Csound/` — Csound, licensed under the GNU Lesser General
  Public License, version 2.1.
- `models/juce/lib/JUCE/` — JUCE, licensed under AGPLv3 or a commercial JUCE
  license.
- `models/vcvrack/lib/VCVRack-Fundamental/` — VCV Rack Fundamental, licensed
  under GPLv3 (with additional restrictions on names and artwork).

The wrapper code and build glue in this repository remain under the MIT License
unless stated otherwise, but the corresponding upstream dependencies keep their
own license terms.
