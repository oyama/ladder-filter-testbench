"""Tests for model-spec-aware plot styles and metric ordering."""

from testbench.plot import print_metrics
from testbench.plot.styles import get_model_style


def test_get_model_style_reuses_base_style_for_sampling_rate_variant():
    style = get_model_style("zavalishin2012@96000")
    assert style["label"] == "Zavalishin 2012 @96000"


def test_print_metrics_includes_sampling_rate_variants(capsys):
    print_metrics(
        "case",
        "desc",
        {
            "zavalishin2012@96000": {"RMSE": 2.0},
            "zavalishin2012": {"RMSE": 1.0},
        },
    )
    out = capsys.readouterr().out
    assert "zavalishin2012" in out
    assert "zavalishin2012@96000" in out
    assert out.index(
        "zavalishin2012\n" if "zavalishin2012\n" in out else "zavalishin2012 "
    ) < out.index("zavalishin2012@")
