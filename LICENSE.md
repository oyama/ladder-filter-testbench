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

### lib/JUCE/

JUCE is used as a submodule and is subject to its own license terms.
See `lib/JUCE/LICENSE.md`.

### Csound integration

The Csound wrapper and build integration in this repository are original code
written for this project and are released under the MIT License. This includes:

- `models/csound/ladder_filter.hpp`
- `models/csound/CMakeLists.txt`
- `cmake/testbench_csound.cmake`

These files wrap and link against the bundled `lib/Csound` submodule, but they
do not copy Csound source code into the repository's model implementation.

Csound itself is a separate third-party dependency and is licensed under the
GNU Lesser General Public License, version 2.1. See:

- `lib/Csound/COPYING`
- `lib/Csound/README.md`
