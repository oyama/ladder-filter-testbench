# spice — Authentic BJT Moog ladder reference (ngspice)

An ngspice simulation of a four-stage transistor-cascade ladder filter with
NPN BJT differential pairs. This is the analog reference against which all
digital models in this testbench are compared.

- Simulator: [ngspice](https://ngspice.sourceforge.io/)
- License: MIT (circuit description)
- Nonlinear elements: 5 BJT differential pairs (input stage + 4 ladder stages)
- Simulation oversample: 8× (time step = `1 / (8 × fs)`)

## Circuit

The core circuit (`ladder_filter_core.cir`) is a BJT transistor-cascade ladder
with four RC stages and a global feedback path:

- Supply: ±10 V
- Stage capacitors: 68 nF
- BJT parameters: generic SPICE NPN defaults (`VT ≈ 26 mV` at 300 K)
- Feedback: `E_out = V(s1_r) − V(s1_l)`, `Efb gain = +resonance_k`, forming
  negative feedback equivalent to the digital convention `y = filter(x − k·y)`

The resonance parameter `k` is injected as a voltage-controlled source.
Self-oscillation onset occurs near `k ≈ 4`, consistent with the testbench
convention.

## Limitations

The BJT parameters are generic SPICE defaults, not measurements from a specific
physical unit. Temperature dependence of the thermal voltage, component
tolerances, and higher-order device effects (e.g., Early effect) are not
modelled. The SPICE reference should be understood as a simulation-based
reference rather than a ground truth derived from a real instrument.
