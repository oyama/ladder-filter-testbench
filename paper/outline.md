# Working Title

Nonlinear Structure Matters More Than Linear Matching in Open-Source Digital Ladder Filters

# Core Claims

1. Linear agreement with the SPICE reference ladder filter circuit is necessary but not sufficient.
2. The largest audible and measurable differences appear in nonlinear behaviour.
3. Within the nonlinear domain, saturator operating level and structural placement matter more than the exact saturator function.
4. Many open-source "ladder filter" implementations do not preserve the nonlinear structure that appears to matter most for ladder-like behaviour.

# Scope

This paper is not a proposal of a new ladder filter algorithm.
It is a comparative study of existing open-source digital ladder-filter implementations
against a common SPICE-simulated reference ladder filter circuit.

The focus is:

- linear frequency behaviour
- resonance peak position and Q
- self-oscillation sustain
- large-signal cutoff shift
- harmonic structure under nonlinear drive

Out of scope:

- CPU benchmarking
- UI behaviour
- host integration details
- zipper noise caused only by control-rate parameter updates
- product-specific smoothing policies

# Candidate Story

## 1. Introduction

- The Moog ladder filter is a canonical virtual-analog target.
- Many digital implementations are described or marketed as ladder filters.
- Linear matching alone does not explain audible differences between implementations.
- We need a common comparison framework spanning linear and nonlinear behaviour.

## 2. Related Work

- Huovilainen: classic nonlinear digital Moog ladder formulation
- Zavalishin: TPT/ZDF framework and virtual-analog filter design
- D'Angelo and Valimaki: improved ladder model and SPICE-based comparison
- Helie / other nonlinear-analysis work
- implementation collections exist, but unified cross-implementation benchmarking is limited

## 3. Method

### 3.1 Reference

- SPICE-simulated ladder filter circuit used as the comparison reference
- note limits: generic device models, no hardware validation, simulation-based reference only

### 3.2 Compared Implementations

- huovilainen2004
- zavalishin2012
- dangelo2014
- plus selected implementation variants when needed

### 3.3 Wrapper Fairness

- common cutoff parameter in Hz
- common resonance convention in k
- analog-domain I/O scaling where required
- objective is equal operating point, not empirical fitting to SPICE output

### 3.4 Test Cases

- linear frequency response
- cutoff accuracy
- resonance-Q accuracy
- self-oscillation sustain
- nonlinear cutoff shift
- nonlinear harmonic spectra
- nonlinear cutoff sweep
- nonlinear harmonic evolution

## 4. Results

### 4.1 Linear Matching

- linear response is broadly similar for several models
- cutoff and Q alone do not explain larger behavioural differences

Figures:

- Figure 1: linear frequency response
- Figure 2: cutoff tuning accuracy
- Figure 3: resonance-Q accuracy

### 4.2 Nonlinear Behaviour Separates Models

- self-oscillation sustain diverges more than linear plots suggest
- large-signal cutoff shift and harmonic behaviour show stronger spread

Figures:

- Figure 4: self-oscillation sustain
- Figure 5: large-signal cutoff shift
- Figure 6: nonlinear harmonic spectra
- Figure 7: nonlinear cutoff sweep
- Figure 8: nonlinear harmonic evolution

### 4.3 Saturator Structure vs Saturator Function

- distributed tanh baseline
- atan variant
- stage1-only tanh variant
- result: function matters, but structural placement matters more

Candidate focused figures:

- Figure 6 with `spice`, `zavalishin2012`, `zavalishin2012_atan`, `zavalishin2012_stage1`
- Figure 7 with the same subset
- Figure 8 with the same subset

## 5. Discussion

- why linear closeness is not enough
- why saturator operating point matters
- why one-stage or feedback-only nonlinear placement is insufficient
- why the term "ladder filter" is too broad when nonlinear structure differs

## 6. Limitations

- SPICE is not hardware ground truth
- wrapper mappings influence fairness and must be documented
- only selected operating conditions are explored
- time-varying modulation robustness is not addressed here

## 7. Conclusion

- nonlinear structure should be treated as a primary comparison axis
- saturator level management and placement dominate over function choice in many cases
- future ladder-filter evaluations should go beyond linear frequency response

# Figure Logic

## Main narrative order

1. Figure 1: linear frequency response
2. Figure 2: cutoff tuning accuracy
3. Figure 3: resonance-Q accuracy
4. Figure 4: self-oscillation sustain
5. Figure 5: large-signal cutoff shift
6. Figure 6: harmonic structure vs output frequency
7. Figure 7: harmonic structure vs swept cutoff
8. Figure 8: harmonic structure vs input level

## Saturator-focused subset

Use:

- `spice`
- `zavalishin2012`
- `zavalishin2012_atan`
- `zavalishin2012_stage1`

Interpretation:

- `atan` tests saturator function
- `stage1` tests saturator placement
- larger degradation in `stage1` than `atan` supports the claim that structure matters more than function

# Immediate Writing Tasks

1. Turn the four core claims into an abstract.
2. Write a one-page Introduction from the current outline.
3. Expand Related Work with exact citations.
4. Decide whether the paper targets a workshop, conference, or preprint-first release.

# Draft Abstract

Digital implementations of the Moog ladder filter are often compared through
their linear frequency response, but audible differences between
implementations typically emerge more strongly in the nonlinear domain. This
work presents a unified testbench for comparing open-source digital ladder
filters against a common reference ladder filter circuit simulated in SPICE.
The comparison spans linear frequency response, cutoff tuning accuracy,
resonance-Q accuracy, self-oscillation sustain, large-signal cutoff shift, and
harmonic structure under nonlinear drive. Across several representative
open-source implementations, the results show that linear agreement with the
SPICE reference is necessary but not sufficient: models with similar linear
behaviour can still differ substantially in self-oscillation, harmonic
evolution, and large-signal resonance behaviour. Focused variant comparisons
further show that nonlinear behaviour depends more strongly on saturator
operating level and structural placement than on the precise saturator
function alone. These findings suggest that many implementations described as
ladder filters preserve the broad linear topology of the ladder while failing
to preserve the nonlinear structure that most strongly determines ladder-like
behaviour. The testbench, figures, and comparison workflow are released as a
reproducible open repository.

# Draft Introduction

The Moog ladder filter remains one of the canonical targets of virtual-analog
audio DSP. Its combination of resonant low-pass behaviour, self-oscillation,
and input-dependent nonlinear coloration makes it both musically important and
technically difficult to emulate well. As a result, a large number of digital
filters in open-source libraries, audio toolkits, and modular synthesis
ecosystems are described as ladder filters or Moog-style filters. However,
these implementations differ substantially in their internal structure: some
approximate a transistor ladder directly, some use topology-preserving
transforms with distributed nonlinearities, and others implement only a
four-pole resonant low-pass structure with limited relation to the nonlinear
ladder behaviour of the original circuit.

In practice, digital ladder filters are often judged first through linear
frequency-response plots. This is understandable, because linear response is
easy to measure and easy to compare. Yet linear agreement alone does not
guarantee similar sound. Two filters can exhibit similar passband shape,
resonance position, and nominal cutoff tuning while diverging markedly in
large-signal cutoff shift, self-oscillation sustain, or harmonic growth under
drive. For virtual-analog filter design, these nonlinear effects are not minor
details; they are central to the audible identity of the instrument.

This paper studies that gap between linear agreement and nonlinear behaviour.
Rather than proposing a new ladder-filter algorithm, it introduces a common
benchmarking framework for comparing existing open-source implementations
against a reference ladder filter circuit simulated in SPICE. The framework
combines linear-domain measurements with self-oscillation and nonlinear
harmonic analyses, and it adapts each wrapped implementation only as needed to
place it on a comparable operating-point basis. This makes it possible to ask
not only which implementations match the reference most closely, but also
which internal design choices matter most.

Two findings motivate the present study. First, the largest differences
between implementations do not appear in the linear domain but in nonlinear
behaviour and timbre. Second, among the nonlinear design choices, saturator
operating level and structural placement appear to matter more than the exact
instantaneous saturator function. This is shown by variant comparisons built on
the same digital ladder core: replacing a distributed nonlinearity with a
different soft saturator changes the result, but concentrating the nonlinearity
into a single stage changes it more. In other words, the arrangement of the
nonlinear structure matters at least as much as the function used to implement
each individual nonlinearity.

These results also motivate a broader claim about terminology. In open-source
practice, the label ladder filter is often applied to implementations that
share a broad four-pole resonant low-pass character but differ substantially
in the nonlinear structure that produces ladder-like behaviour under drive.
This paper therefore treats ladder-ness not as a binary category, but as a
measurable relation to a nonlinear reference structure.

The remainder of the paper is organized as follows. Section 2 reviews prior
work on virtual-analog ladder-filter modelling. Section 3 describes the SPICE
reference, compared implementations, wrapper fairness conventions, and test
cases. Section 4 presents the measured results in both linear and nonlinear
domains. Section 5 discusses what these results imply for virtual-analog
filter design and for the interpretation of the term ladder filter in current
open-source DSP practice. Section 6 summarizes limitations and future work.

# Draft Related Work

Digital models of the Moog ladder filter have been studied for more than two
decades, with most prior work focusing on improved algorithm design rather
than on cross-implementation benchmarking. Huovilainen's nonlinear digital
ladder filter formulation established a practical reference point for
transistor-inspired virtual-analog ladder design, showing that a computationally
efficient nonlinear structure could still reproduce key behaviours of the
analog ladder. Zavalishin's later treatment of topology-preserving transforms
and zero-delay feedback provided a widely adopted conceptual and practical
framework for virtual-analog filter design, including ladder-like structures
with distributed nonlinearities. D'Angelo and Valimaki further refined this
line of work by improving the nonlinear ladder formulation and explicitly
comparing it against a SPICE reference. Earlier foundational work by Stilson
and Smith framed the Moog VCF as a digital implementation problem in its own
right, helping establish the ladder filter as a canonical target for virtual-
analog DSP.

Alongside these algorithmic studies, other work has examined nonlinear analog
audio models through more formal system-theoretic tools. For example, Helie
applied Volterra-series analysis to the Moog ladder filter to derive efficient
discrete-time approximations of the nonlinear analog system. Such work is
important because it clarifies that the ladder filter is not only a linear
four-pole topology with resonance, but a structured nonlinear dynamical
system whose audible behaviour depends on how and where nonlinearities enter
the feedback loop.

In parallel with the academic literature, a substantial body of open-source
audio DSP code has accumulated in frameworks, plugin SDKs, embedded
synthesizer libraries, and modular synthesis environments. These
implementations often carry the label ladder filter or Moog-style filter, but
they are rarely evaluated under a common experimental protocol. Existing code
collections such as MoogLadders are useful for implementation access, yet they
typically do not
provide a unified methodology for comparing linear response, self-oscillation,
large-signal cutoff shift, and harmonic structure against a common reference.

The present work differs from prior studies in two ways. First, it does not
propose a new ladder-filter algorithm. Instead, it treats representative
open-source implementations as the research object and compares them in a
single reproducible harness. Second, it emphasizes nonlinear comparison
criteria that are directly connected to timbral behaviour, including harmonic
evolution under drive and cutoff-dependent nonlinear spectra. This allows the
study to move beyond the question of which formulation is mathematically more
refined, toward the more practical question of which implementation choices
actually determine ladder-like behaviour in use.

# Draft Method

## 3.1 Reference Circuit

The comparison reference is a ladder filter circuit simulated in SPICE. This
reference is treated as a simulation-based analog baseline rather than as a
ground-truth hardware measurement. The transistor and circuit parameters are
therefore sufficient for controlled cross-model comparison, but they do not
claim to reproduce a specific measured instrument. This distinction matters:
the purpose of the reference is consistency, not historical reconstruction.

## 3.2 Compared Digital Models

The compared digital filters include representative open-source ladder-filter
implementations drawn from papers, DSP libraries, and audio frameworks. The
baseline comparison set consists of the SPICE reference, Huovilainen 2004,
Zavalishin 2012, and D'Angelo 2014. Additional models are available in the
repository and can be integrated into the same harness, but the main paper
focuses on a small subset at a time so that each figure isolates one
comparison question.

To study nonlinear design choices more directly, the benchmark also includes
selected variants derived from the same ladder core. In particular, the
Zavalishin 2012 implementation is used as a controlled base for comparing
different saturator functions and different nonlinear placements. These
variants allow the study to separate the effect of saturator function from the
effect of nonlinear structure.

## 3.3 Wrapper Fairness and Common Interface

All digital models are adapted to a common per-sample interface with cutoff in
Hz, resonance parameter k, and scalar sample-by-sample processing. When a
wrapped implementation assumes a different internal signal scale from the
analog reference, the wrapper applies analog-domain I/O scaling so that the
nonlinear stages operate at a comparable level. Likewise, when an
implementation uses a different resonance range, the wrapper maps it to the
shared testbench convention in which self-oscillation begins near k ≈ 4.

These wrapper adjustments are not empirical fits to match the SPICE output.
They are operating-point corrections that align units and control ranges while
leaving the internal DSP structure unchanged. This distinction is essential to
the fairness of the comparison, because otherwise differences in nominal
parameter scaling would dominate the observed nonlinear behaviour.

## 3.4 Test Cases

The benchmark uses eight plot-producing test cases. Three cases address the
linear or near-linear domain: frequency response, cutoff tuning accuracy, and
resonance-Q accuracy. One case measures self-oscillation sustain after strong
excitation. The remaining four cases target nonlinear behaviour: large-signal
cutoff shift, harmonic structure versus output frequency, harmonic structure
under cutoff sweep, and harmonic structure versus input level.

Together, these cases span three levels of interpretation. The linear cases
show whether a model is approximately aligned with the reference in the usual
small-signal sense. The self-oscillation case shows whether resonance control
and nonlinear stabilization behave similarly near the oscillatory regime. The
harmonic and cutoff-shift cases show how the nonlinear structure manifests
under conditions that are more directly related to audible timbre.

## 3.5 Metrics

Each figure is accompanied by a compact quantitative metric reported relative
to SPICE. Linear frequency response is summarized by bias and standard
deviation in dB. Cutoff accuracy is measured in cents relative to the SPICE
reference. Resonance-Q accuracy is measured by RMSE of the estimated Q factor.
Large-signal cutoff shift is reported as resonance-peak frequency error in
cents. Harmonic-structure cases report per-harmonic RMSE in dB. These metrics
do not replace the plots; rather, they support the qualitative claim that the
largest implementation differences lie in the nonlinear domain. Several of the
measurement ideas, particularly the use of SPICE as a reference and the focus
on harmonic distortion, self-oscillation, and nonlinear frequency behaviour,
follow the general analytical direction established by D'Angelo and Valimaki,
while extending it to a broader cross-implementation benchmark.

# References to Cite in Related Work

- Stilson, T., and Smith, J. O., "Analyzing the Moog VCF for Digital Implementation," ICMC 1996.
- Huovilainen, A., "Non-Linear Digital Implementation of the Moog Ladder Filter," DAFx-04.
- D'Angelo, S., and Valimaki, V., "An Improved Virtual Analog Model of the Moog Ladder Filter," ICASSP 2013.
- Helie, T., "On the Use of Volterra Series for Efficient Real-Time Simulations of Weakly Nonlinear Analog Audio Devices: Application to the Moog Ladder Filter," DAFx-06.
- Zavalishin, V., *The Art of VA Filter Design*.
- ddiakopoulos, *MoogLadders* repository.

# Draft Results

## 4.1 Linear Matching Is Broadly Achievable

The first three figures show that several digital ladder-filter
implementations can approximate the SPICE reference reasonably well in the
linear domain. Figure 1 compares linear-region frequency response over the
musically relevant cutoff range, and shows that the major passband and
high-frequency trends are broadly similar for the best-performing digital
models. Figures 2 and 3 refine this comparison by separating cutoff tuning
accuracy from resonance-Q accuracy. These two supplementary views are
important because they show that a model may align well in one linear measure
without necessarily aligning equally well in another.

Taken together, Figures 1-3 support a limited but important conclusion:
matching the linear domain is not especially rare among competent digital
implementations. Some models track the SPICE reference closely in frequency
response, cutoff position, and resonance strength. This means that the linear
domain alone has relatively weak discriminative power once a model reaches a
moderate level of engineering quality. Linear agreement is therefore better
understood as a baseline requirement than as a sufficient explanation of
ladder-like behaviour.

## 4.2 Nonlinear Behaviour Separates the Models More Clearly

The separation between implementations becomes much more pronounced once the
testbench moves into the nonlinear regime. Figure 4 compares self-oscillation
sustain after strong excitation, showing whether each model stabilizes near
the oscillatory regime in the same way as the SPICE reference. Figure 5 then
examines large-signal cutoff shift and resonance compression under steady-state
drive. In both cases, the spread between models is visibly larger than in the
linear-domain plots.

This result is central to the paper. A model that appears close to the
reference in Figure 1 can still diverge under stronger excitation. In other
words, the nonlinear domain is not merely a refinement of the linear domain;
it is where many of the practically relevant differences become visible. Since
these nonlinear differences are directly connected to resonance suppression,
self-oscillation behaviour, and harmonic growth, they are also more tightly
connected to audible timbre.

## 4.3 Harmonic Structure Reveals the Main Differences

Figures 6-8 focus on harmonic structure in three complementary ways. Figure 6
shows harmonic distribution versus output frequency. Figure 7 shows how the
same harmonic structure evolves when the cutoff is swept under high resonance.
Figure 8 shows how harmonics grow with input level. These views expose a level
of divergence that is largely absent from the linear-domain measurements.

The comparison is especially revealing because the three figures show similar
ordering relationships across different nonlinear conditions. Models that are
close in one harmonic view tend also to be close in the others, while models
with different nonlinear structure remain visibly separated. This consistency
strengthens the interpretation that the benchmark is capturing structural
properties of the models rather than artefacts of any single test case.

## 4.4 Saturator Placement Matters More Than Saturator Function

To isolate which nonlinear design choices matter most, the benchmark includes
variants derived from the same Zavalishin 2012 ladder core. The baseline uses
distributed tanh nonlinearities. One variant replaces the saturator function
with an atan-based form while preserving the structural placement of the
nonlinearities. Another variant keeps the tanh function but concentrates the
nonlinearity into a single stage.

The resulting comparison shows that both changes matter, but not equally. The
atan variant departs from the SPICE reference more than the baseline, yet it
still preserves a substantial part of the harmonic structure. By contrast, the
single-stage variant degrades more strongly across the nonlinear harmonic
plots. This supports the claim that nonlinear structural placement is more
important than the exact saturator function, at least within the family of
bounded soft-saturation functions studied here.

This finding helps explain why implementations that are all described as
ladder filters may still sound substantially different. The most important
difference is not always whether the saturator is tanh, atan, or some other
soft clipper. More often, it is whether the nonlinear behaviour is distributed
through the structure in a way that preserves ladder-like feedback dynamics.

## 4.5 Implication for the Meaning of "Ladder Filter"

The combined evidence from the linear and nonlinear figures suggests that the
term ladder filter is too broad to be fully informative when applied to modern
open-source DSP implementations. A filter may match the broad four-pole
resonant low-pass character of the ladder while failing to reproduce the
nonlinear structure that governs self-oscillation, resonance compression, and
harmonic behaviour under drive.

This does not mean that such implementations are poor designs. On the
contrary, many of them are musically useful and technically effective. It does
mean, however, that the label ladder filter should not be taken as evidence
that nonlinear ladder behaviour has been preserved in a strong sense. The
present results suggest that a more precise language is needed when discussing
virtual-analog filter models: linear ladder topology, nonlinear operating
point, and nonlinear placement should be treated as distinct comparison axes.

# Draft Discussion

## 5.1 Why Linear Success Is Not Enough

One of the clearest outcomes of the benchmark is that linear success does not
predict nonlinear success. This is important because linear evaluation is
often the most accessible and most commonly reported form of filter
comparison. In the present study, however, implementations that track the
SPICE reference well in frequency response, cutoff tuning, and resonance-Q can
still diverge meaningfully in self-oscillation sustain, resonance compression,
and harmonic growth. For virtual-analog ladder filters, this means that
small-signal alignment should be understood as a prerequisite rather than as a
final quality criterion.

## 5.2 Operating Point Is Part of the Model

The benchmark wrappers apply analog-domain I/O scaling where necessary so that
the nonlinear stages of different implementations operate at comparable signal
levels. This design choice is not merely an integration convenience; it is a
substantive methodological point. If one implementation is evaluated at a much
weaker or stronger internal operating point than another, the resulting
nonlinear comparison becomes dominated by wrapper mismatch rather than by the
model itself.

This has a broader implication for virtual-analog DSP practice. Signal scale
is often treated as an implementation detail, especially in floating-point DSP
environments where nominal level conventions are loose. The present results
suggest that this is an underestimation. In nonlinear ladder filters, the
operating point is part of the behaviour. A model cannot be meaningfully
understood apart from the level at which its saturators are driven.

## 5.3 Structure Matters More Than Function Choice

The saturator-variant comparison supports a hierarchy of importance among
nonlinear design decisions. The exact soft-saturation function matters, but it
does not appear to be the dominant factor. The larger effect comes from where
nonlinearity is placed and how it interacts with the recursive structure of
the ladder. Concentrating the nonlinearity into a single stage alters the
observed behaviour more strongly than replacing one bounded soft saturator
with another while keeping the distributed structure intact.

This does not imply that the saturator function is irrelevant. Rather, it
suggests that function choice is best treated after the nonlinear structure
and operating point have already been designed coherently. In practical terms,
this is a useful engineering prioritization: it is likely more productive to
first place the nonlinearities correctly and manage their levels correctly
than to spend most of the design effort on choosing among similar soft-clipping
curves.

## 5.4 Consequences for Open-Source Audio DSP

The open-source ecosystem contains many valuable and musically useful filter
implementations, but it also encourages broad and sometimes ambiguous naming.
The results here suggest that two filters may both be described as ladder
filters while sharing only part of the behaviour that makes the analog ladder
distinctive. For researchers, this means that implementation labels should not
be treated as a proxy for structural equivalence. For developers, it means
that adopting a ladder-branded implementation from a library does not
automatically imply ladder-like nonlinear behaviour in a demanding musical
context.

More positively, the same result suggests a productive path for future work.
Once nonlinear structure, operating point, and measurement conditions are made
explicit, open-source implementations become easier to compare, improve, and
adapt. The present repository is intended as one contribution in that
direction.

# Draft Limitations

## 6.1 SPICE Is a Reference, Not Hardware Ground Truth

The benchmark uses a ladder filter circuit simulated in SPICE as its analog
reference. This gives a consistent baseline, but it is not equivalent to a
measured hardware instrument. Device parameters, temperature dependence,
component tolerances, and higher-order transistor effects are only represented
to the extent that they are captured by the chosen circuit and model set. The
paper should therefore avoid claiming hardware-validated accuracy and instead
describe the results as agreement or disagreement relative to a simulation
reference.

## 6.2 Wrapper Fairness Is Necessary but Not Neutral

The wrapper layer is designed to make the comparison fair by aligning cutoff
units, resonance conventions, and nonlinear operating levels. However, this
layer is still part of the experimental method and therefore part of the
interpretation. A different wrapper policy could produce different absolute
results, especially for implementations that were not originally designed for
sample-by-sample analog-domain comparison. For this reason, wrapper behaviour
must remain documented and reproducible.

## 6.3 The Study Covers Static and Quasi-Static Conditions

The current benchmark focuses on static or quasi-static operating conditions:
fixed cutoff, fixed resonance, strong excitation, stepped input amplitude, and
controlled cutoff sweeps. It does not attempt to evaluate audio-rate parameter
modulation, host-control update artefacts, or product-level smoothing
behaviour. Those questions are meaningful, but they belong to a partially
different evaluation axis because they depend not only on the filter core but
also on integration policy and control-rate design.

## 6.4 The Compared Set Is Representative, Not Exhaustive

The repository includes multiple open-source ladder-filter implementations, but
the paper focuses on a selected subset in order to keep the figures legible
and the comparisons interpretable. The results therefore support claims about
important structural trends rather than a complete taxonomy of all ladder
filters in current use. Additional models may reinforce, refine, or challenge
these trends.

## 6.5 Metrics Do Not Replace Listening

The benchmark is motivated in part by audible timbre, yet the results are
reported primarily through plots and numerical metrics. This is necessary for
reproducibility, but it also means that the paper captures only the measurable
projection of a broader listening experience. Future work could connect the
present measurements more directly to controlled listening tests or curated
audio demonstrations.
