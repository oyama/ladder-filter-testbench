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

### models/puredata/lib/pure-data/

Copyright (c) 2015 Miller Puckette and others.

This software uses `extra/bob~/bob~.c` and `src/m_pd.h` from the Pure Data
source tree (tag 0.56-2). The following terms (the "Standard Improved BSD
License") apply:

Redistribution and use in source and binary forms, with or without
modification, are permitted provided that the following conditions are met:

1. Redistributions of source code must retain the above copyright notice,
   this list of conditions and the following disclaimer.
2. Redistributions in binary form must reproduce the above copyright notice,
   this list of conditions and the following disclaimer in the documentation
   and/or other materials provided with the distribution.
3. The name of the author may not be used to endorse or promote products
   derived from this software without specific prior written permission.

THIS SOFTWARE IS PROVIDED BY THE AUTHOR "AS IS" AND ANY EXPRESS OR IMPLIED
WARRANTIES, INCLUDING, BUT NOT LIMITED TO, THE IMPLIED WARRANTIES OF
MERCHANTABILITY AND FITNESS FOR A PARTICULAR PURPOSE ARE DISCLAIMED. IN NO
EVENT SHALL THE AUTHOR BE LIABLE FOR ANY DIRECT, INDIRECT, INCIDENTAL,
SPECIAL, EXEMPLARY, OR CONSEQUENTIAL DAMAGES (INCLUDING, BUT NOT LIMITED TO,
PROCUREMENT OF SUBSTITUTE GOODS OR SERVICES; LOSS OF USE, DATA, OR PROFITS;
OR BUSINESS INTERRUPTION) HOWEVER CAUSED AND ON ANY THEORY OF LIABILITY,
WHETHER IN CONTRACT, STRICT LIABILITY, OR TORT (INCLUDING NEGLIGENCE OR
OTHERWISE) ARISING IN ANY WAY OUT OF THE USE OF THIS SOFTWARE, EVEN IF
ADVISED OF THE POSSIBILITY OF SUCH DAMAGE.

### Optional external model dependencies

Some wrappers in `models/` are designed to work with third-party code that is
not bundled in this public repository. These dependencies must be added
manually under `models/<name>/lib/` if those models are enabled.

The wrapper code and build glue in this repository remain under the MIT License
unless stated otherwise, but the corresponding upstream dependencies keep their
own license terms.
