# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Hiroyuki OYAMA
# Implementation and ablation model variants.
#
# These are research / paper-reproduction models, not part of the canonical
# comparison set. They are registered only when the top-level CMake build is
# configured with -DTESTBENCH_VARIANTS=ON (see REPRODUCING.md), so that the
# default `testbench --list` stays focused on the canonical models.
#
# Groups:
#   *_float / *_lut            precision and lookup-table implementations
#   *_atan / *_softclip / *_hardclip   saturator substitutions (DAFx Fig. 8)
#   *_boundary_in / *_boundary_in_fb   boundary-saturation placement (DAFx Fig. 8)
#   *_linear_in_stageN         single-stage linearization
#   *_ablate_stageNN           partial stage-linearization (DAFx Fig. 9, Table 4)

# Precision / lookup-table variants.
testbench_register_model(huovilainen2004_float DIRECTORY models/huovilainen2004/variants/huovilainen2004_float)
testbench_register_model(huovilainen2004_lut DIRECTORY models/huovilainen2004/variants/huovilainen2004_lut)
testbench_register_model(zavalishin2012_float DIRECTORY models/zavalishin2012/variants/zavalishin2012_float)
testbench_register_model(zavalishin2012_lut DIRECTORY models/zavalishin2012/variants/zavalishin2012_lut)
testbench_register_model(dangelo2014_lut DIRECTORY models/dangelo2014/variants/dangelo2014_lut)
testbench_register_model(mystran2012_float DIRECTORY models/mystran2012/variants/mystran2012_float)

# Saturator substitutions and boundary placement (Zavalishin core).
testbench_register_model(zavalishin2012_atan DIRECTORY models/zavalishin2012/variants/zavalishin2012_atan)
testbench_register_model(zavalishin2012_softclip DIRECTORY models/zavalishin2012/variants/zavalishin2012_softclip)
testbench_register_model(zavalishin2012_hardclip DIRECTORY models/zavalishin2012/variants/zavalishin2012_hardclip)
testbench_register_model(zavalishin2012_boundary_in DIRECTORY models/zavalishin2012/variants/zavalishin2012_boundary_in)
testbench_register_model(zavalishin2012_boundary_in_fb DIRECTORY models/zavalishin2012/variants/zavalishin2012_boundary_in_fb)

# Single-stage linearization.
testbench_register_model(zavalishin2012_linear_in_stage1 DIRECTORY models/zavalishin2012/variants/zavalishin2012_linear_in_stage1)
testbench_register_model(zavalishin2012_linear_in_stage2 DIRECTORY models/zavalishin2012/variants/zavalishin2012_linear_in_stage2)
testbench_register_model(zavalishin2012_linear_in_stage3 DIRECTORY models/zavalishin2012/variants/zavalishin2012_linear_in_stage3)
testbench_register_model(zavalishin2012_linear_in_stage4 DIRECTORY models/zavalishin2012/variants/zavalishin2012_linear_in_stage4)

# Partial stage-linearization (ablation).
testbench_register_model(zavalishin2012_ablate_stage12 DIRECTORY models/zavalishin2012/variants/zavalishin2012_ablate_stage12)
testbench_register_model(zavalishin2012_ablate_stage13 DIRECTORY models/zavalishin2012/variants/zavalishin2012_ablate_stage13)
testbench_register_model(zavalishin2012_ablate_stage14 DIRECTORY models/zavalishin2012/variants/zavalishin2012_ablate_stage14)
testbench_register_model(zavalishin2012_ablate_stage23 DIRECTORY models/zavalishin2012/variants/zavalishin2012_ablate_stage23)
testbench_register_model(zavalishin2012_ablate_stage24 DIRECTORY models/zavalishin2012/variants/zavalishin2012_ablate_stage24)
testbench_register_model(zavalishin2012_ablate_stage34 DIRECTORY models/zavalishin2012/variants/zavalishin2012_ablate_stage34)
testbench_register_model(zavalishin2012_ablate_stage123 DIRECTORY models/zavalishin2012/variants/zavalishin2012_ablate_stage123)
testbench_register_model(zavalishin2012_ablate_stage124 DIRECTORY models/zavalishin2012/variants/zavalishin2012_ablate_stage124)
testbench_register_model(zavalishin2012_ablate_stage134 DIRECTORY models/zavalishin2012/variants/zavalishin2012_ablate_stage134)
testbench_register_model(zavalishin2012_ablate_stage234 DIRECTORY models/zavalishin2012/variants/zavalishin2012_ablate_stage234)
