ROOT := ..
PYTHON := $(ROOT)/.venv/bin/python
LATEXMK := latexmk
OUTPUT_PDF := digital-ladder-filter-evaluation.pdf
ARXIV_TARBALL := digital-ladder-filter-evaluation-arxiv.tar.gz
FIGURES_DIR := figures
FIGURES_TARGET := refresh-figures
ARXIV_DIR := arxiv

LINEAR_MODELS := spice csound faust juce vcvrack
CORE_MODELS := spice huovilainen2004 zavalishin2012 dangelo2014
OPEN_SOURCE_MODELS := spice csound faust juce vcvrack
STRUCTURE_MODELS := spice zavalishin2012 zavalishin2012_atan zavalishin2012_stage1

SOURCE_FIGURES := \
	$(ROOT)/build/results/linear_frequency_response/Figure_1_paper.png \
	$(ROOT)/build/results/linear_cutoff_accuracy/Figure_2_paper.png \
	$(ROOT)/build/results/linear_resonance_gain/Figure_3_paper.png \
	$(ROOT)/build/results/self_oscillation_sustain/Figure_4_paper.png \
	$(ROOT)/build/results/nonlinear_cutoff_shift/Figure_5_paper.png \
	$(ROOT)/build/results/nonlinear_harmonic_spectra/Figure_6_paper.png \
	$(ROOT)/build/results/nonlinear_cutoff_sweep/Figure_7_paper.png \
	$(ROOT)/build/results/nonlinear_harmonic_evolution/Figure_8_paper.png \
	$(ROOT)/build/results/nonlinear_harmonic_spectra/Figure_9_structure.png \
	$(ROOT)/build/results/nonlinear_cutoff_sweep/Figure_10_structure.png \
	$(ROOT)/build/results/nonlinear_harmonic_evolution/Figure_11_structure.png \
	$(ROOT)/build/results/nonlinear_harmonic_evolution/Figure_12_opensource.png \
	$(ROOT)/build/results/nonlinear_harmonic_spectra/Figure_13_opensource.png \
	$(ROOT)/build/results/linear_frequency_response/Figure_14_opensource_linear.png

PAPER_FIGURES := \
	$(FIGURES_DIR)/Figure_1_paper.png \
	$(FIGURES_DIR)/Figure_2_paper.png \
	$(FIGURES_DIR)/Figure_3_paper.png \
	$(FIGURES_DIR)/Figure_4_paper.png \
	$(FIGURES_DIR)/Figure_5_paper.png \
	$(FIGURES_DIR)/Figure_6_paper.png \
	$(FIGURES_DIR)/Figure_7_paper.png \
	$(FIGURES_DIR)/Figure_8_paper.png \
	$(FIGURES_DIR)/Figure_9_structure.png \
	$(FIGURES_DIR)/Figure_10_structure.png \
	$(FIGURES_DIR)/Figure_11_structure.png \
	$(FIGURES_DIR)/Figure_12_opensource.png \
	$(FIGURES_DIR)/Figure_13_opensource.png \
	$(FIGURES_DIR)/Figure_14_opensource_linear.png

EXISTING_PAPER_FIGURES := $(wildcard $(FIGURES_DIR)/*.png)

.PHONY: all $(FIGURES_TARGET) arxiv-bundle clean

all: $(OUTPUT_PDF)

$(FIGURES_TARGET): $(SOURCE_FIGURES) $(PAPER_FIGURES)

arxiv-bundle: $(ARXIV_TARBALL)

main.pdf: main.tex references.bib $(EXISTING_PAPER_FIGURES)
	$(LATEXMK) -pdf main.tex

$(OUTPUT_PDF): main.pdf
	cp main.pdf $(OUTPUT_PDF)

$(ARXIV_DIR):
	mkdir -p $(ARXIV_DIR)/figures

$(ARXIV_DIR)/main.tex: main.tex | $(ARXIV_DIR)
	cp $< $@

$(ARXIV_DIR)/references.bib: references.bib | $(ARXIV_DIR)
	cp $< $@

$(ARXIV_DIR)/main.bbl: main.bbl | $(ARXIV_DIR)
	cp $< $@

$(ARXIV_DIR)/README.txt: README.md | $(ARXIV_DIR)
	printf "Source bundle for arXiv submission.\nBuild with pdflatex/bibtex on main.tex.\n" > $@

$(ARXIV_DIR)/figures/%.png: $(FIGURES_DIR)/%.png | $(ARXIV_DIR)
	cp $< $@

ARXIV_FIGURES := $(patsubst $(FIGURES_DIR)/%,$(ARXIV_DIR)/figures/%,$(EXISTING_PAPER_FIGURES))

$(ARXIV_TARBALL): main.pdf $(ARXIV_DIR)/main.tex $(ARXIV_DIR)/references.bib $(ARXIV_DIR)/main.bbl $(ARXIV_DIR)/README.txt $(ARXIV_FIGURES)
	rm -f $(ARXIV_TARBALL)
	tar -czf $(ARXIV_TARBALL) -C $(ARXIV_DIR) .

$(FIGURES_DIR):
	mkdir -p $(FIGURES_DIR)

$(FIGURES_DIR)/Figure_1_paper.png: $(ROOT)/build/results/linear_frequency_response/Figure_1_paper.png | $(FIGURES_DIR)
	cp $< $@

$(FIGURES_DIR)/Figure_2_paper.png: $(ROOT)/build/results/linear_cutoff_accuracy/Figure_2_paper.png | $(FIGURES_DIR)
	cp $< $@

$(FIGURES_DIR)/Figure_3_paper.png: $(ROOT)/build/results/linear_resonance_gain/Figure_3_paper.png | $(FIGURES_DIR)
	cp $< $@

$(FIGURES_DIR)/Figure_4_paper.png: $(ROOT)/build/results/self_oscillation_sustain/Figure_4_paper.png | $(FIGURES_DIR)
	cp $< $@

$(FIGURES_DIR)/Figure_5_paper.png: $(ROOT)/build/results/nonlinear_cutoff_shift/Figure_5_paper.png | $(FIGURES_DIR)
	cp $< $@

$(FIGURES_DIR)/Figure_6_paper.png: $(ROOT)/build/results/nonlinear_harmonic_spectra/Figure_6_paper.png | $(FIGURES_DIR)
	cp $< $@

$(FIGURES_DIR)/Figure_7_paper.png: $(ROOT)/build/results/nonlinear_cutoff_sweep/Figure_7_paper.png | $(FIGURES_DIR)
	cp $< $@

$(FIGURES_DIR)/Figure_8_paper.png: $(ROOT)/build/results/nonlinear_harmonic_evolution/Figure_8_paper.png | $(FIGURES_DIR)
	cp $< $@

$(FIGURES_DIR)/Figure_9_structure.png: $(ROOT)/build/results/nonlinear_harmonic_spectra/Figure_9_structure.png | $(FIGURES_DIR)
	cp $< $@

$(FIGURES_DIR)/Figure_10_structure.png: $(ROOT)/build/results/nonlinear_cutoff_sweep/Figure_10_structure.png | $(FIGURES_DIR)
	cp $< $@

$(FIGURES_DIR)/Figure_11_structure.png: $(ROOT)/build/results/nonlinear_harmonic_evolution/Figure_11_structure.png | $(FIGURES_DIR)
	cp $< $@

$(FIGURES_DIR)/Figure_12_opensource.png: $(ROOT)/build/results/nonlinear_harmonic_evolution/Figure_12_opensource.png | $(FIGURES_DIR)
	cp $< $@

$(FIGURES_DIR)/Figure_13_opensource.png: $(ROOT)/build/results/nonlinear_harmonic_spectra/Figure_13_opensource.png | $(FIGURES_DIR)
	cp $< $@

$(FIGURES_DIR)/Figure_14_opensource_linear.png: $(ROOT)/build/results/linear_frequency_response/Figure_14_opensource_linear.png | $(FIGURES_DIR)
	cp $< $@

paper-figures: $(PAPER_FIGURES)

$(ROOT)/build/results/linear_frequency_response/Figure_1_paper.png:
	$(PYTHON) -m testbench.run linear_frequency_response --models $(CORE_MODELS) --sampling-rate 192000 --force --no-caption --plot-output $@

$(ROOT)/build/results/linear_cutoff_accuracy/Figure_2_paper.png:
	$(PYTHON) -m testbench.run linear_cutoff_accuracy --models $(CORE_MODELS) --sampling-rate 192000 --force --no-caption --plot-output $@

$(ROOT)/build/results/linear_resonance_gain/Figure_3_paper.png:
	$(PYTHON) -m testbench.run linear_resonance_gain --models $(CORE_MODELS) --sampling-rate 192000 --force --no-caption --plot-output $@

$(ROOT)/build/results/self_oscillation_sustain/Figure_4_paper.png:
	$(PYTHON) -m testbench.run self_oscillation_sustain --models $(CORE_MODELS) --sampling-rate 192000 --force --no-caption --plot-output $@

$(ROOT)/build/results/nonlinear_cutoff_shift/Figure_5_paper.png:
	$(PYTHON) -m testbench.run nonlinear_cutoff_shift --models $(CORE_MODELS) --sampling-rate 192000 --force --no-caption --plot-output $@

$(ROOT)/build/results/nonlinear_harmonic_spectra/Figure_6_paper.png:
	$(PYTHON) -m testbench.run nonlinear_harmonic_spectra --models $(CORE_MODELS) --force --no-caption --plot-output $@

$(ROOT)/build/results/nonlinear_cutoff_sweep/Figure_7_paper.png:
	$(PYTHON) -m testbench.run nonlinear_cutoff_sweep --models $(CORE_MODELS) --sampling-rate 192000 --force --no-caption --plot-output $@

$(ROOT)/build/results/nonlinear_harmonic_evolution/Figure_8_paper.png:
	$(PYTHON) -m testbench.run nonlinear_harmonic_evolution --models $(CORE_MODELS) --sampling-rate 192000 --force --no-caption --plot-output $@

$(ROOT)/build/results/nonlinear_harmonic_spectra/Figure_9_structure.png:
	$(PYTHON) -m testbench.run nonlinear_harmonic_spectra --models $(STRUCTURE_MODELS) --force --no-caption --plot-output $@

$(ROOT)/build/results/nonlinear_cutoff_sweep/Figure_10_structure.png:
	$(PYTHON) -m testbench.run nonlinear_cutoff_sweep --models $(STRUCTURE_MODELS) --force --no-caption --plot-output $@

$(ROOT)/build/results/nonlinear_harmonic_evolution/Figure_11_structure.png:
	$(PYTHON) -m testbench.run nonlinear_harmonic_evolution --models $(STRUCTURE_MODELS) --force --no-caption --plot-output $@

$(ROOT)/build/results/nonlinear_harmonic_evolution/Figure_12_opensource.png:
	$(PYTHON) -m testbench.run nonlinear_harmonic_evolution --models $(OPEN_SOURCE_MODELS) --sampling-rate 192000 --force --no-caption --plot-output $@

$(ROOT)/build/results/nonlinear_harmonic_spectra/Figure_13_opensource.png:
	$(PYTHON) -m testbench.run nonlinear_harmonic_spectra --models $(OPEN_SOURCE_MODELS) --force --no-caption --plot-output $@

$(ROOT)/build/results/linear_frequency_response/Figure_14_opensource_linear.png:
	$(PYTHON) -m testbench.run linear_frequency_response --models $(LINEAR_MODELS) --sampling-rate 192000 --force --no-caption --plot-output $@

clean:
	$(LATEXMK) -C
	rm -f $(OUTPUT_PDF)
	rm -rf $(ARXIV_DIR) $(ARXIV_TARBALL)
