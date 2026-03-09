Testbench for evaluating digital implementations of the Moog Ladder Filter.
Compares SPICE simulation (reference) with various digital implementations and visualizes them using a common CSV output format and common analysis scripts.

## Requirements

- CMake 3.20 or later
- C++20 compiler (Clang or GCC)
- Python 3.11 or later
- [ngspice](https://ngspice.sourceforge.io/) — required for SPICE simulation

## Setup

```bash
git clone --recurse-submodules <repo>
cmake -S . -B build
```

A Python virtual environment is created automatically at `.venv/` during CMake configuration.
It persists across build directory cleanups.

## Usage

List available test cases and models:

```bash
build/testbench --list
```

Run all models for a test case (C++ and SPICE):

```bash
cmake --build build --target case_linear_response_shape
```

Generate a comparison plot:

```bash
cmake --build build --target case_linear_response_shape_plot
```

Output: `build/out/linear_response_shape/comparison.png`
