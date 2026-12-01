"""Plot AAJ+PartTC / HashTC runtime against measured TC iteration counts."""

import argparse
import os
from pathlib import Path

os.environ.setdefault("MPLCONFIGDIR", "/tmp/mpl-timings")
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter
import numpy as np
import pandas as pd


def main():
    root = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--timings", type=Path, default=root / "timingsHashTC.csv")
    parser.add_argument("--metadata", type=Path, default=Path(
        "/home/olaf/PhD/research/benchmark/benchmark_runner/dataset_metadata/tc_datasets_measured.csv"))
    parser.add_argument("--output-dir", type=Path,
                        default=root / "charts/hashtc_to_aaj_parttc")
    args = parser.parse_args()
    numerator = "datafusion-Base-Edge-AAJ-PartTC"
    denominator = "datafusion-Base-Edge-HashTC"
    raw = pd.read_csv(args.timings)
    raw["dataset"] = raw.Benchmarks.str.removeprefix("TC on ")
    for column in (numerator, denominator):
        raw[column] = pd.to_numeric(
            raw[column].astype(str).str.strip().str.replace(r"\s*s$", "", regex=True),
            errors="coerce")
    valid = (np.isfinite(raw[[numerator, denominator]]).all(axis=1)
             & (raw[[numerator, denominator]] > 0).all(axis=1))
    metadata = pd.read_csv(args.metadata, usecols=["name", "iterations"])
    data = raw.loc[valid, ["dataset", "Run", numerator, denominator]].merge(
        metadata, left_on="dataset", right_on="name", how="left", validate="many_to_one")
    data["iterations"] = pd.to_numeric(data.iterations, errors="coerce")
    missing = (~np.isfinite(data.iterations)) | (data.iterations <= 0)
    if missing.any():
        raise ValueError(f"Missing/invalid iteration counts: {data.loc[missing, 'dataset'].tolist()}")
    if data.empty:
        raise ValueError("No valid runtime pairs")
    data["runtime_ratio_aaj_parttc_over_hashtc"] = data[numerator] / data[denominator]
    data = data.drop(columns="name").sort_values(["iterations", "dataset"])
    args.output_dir.mkdir(parents=True, exist_ok=True)
    stem = "runtime_ratio_vs_tc_iterations"
    data.to_csv(args.output_dir / f"{stem}.csv", index=False)
    ratio = data.runtime_ratio_aaj_parttc_over_hashtc
    with plt.rc_context({
        "text.usetex": True, "font.family": "sans-serif",
        "font.sans-serif": ["Computer Modern Sans Serif"],
        "text.latex.preamble": r"\usepackage{sfmath}",
        "text.color": "#1c1d1a", "axes.labelcolor": "#1c1d1a", "pdf.fonttype": 42,
    }):
        fig, ax = plt.subplots(figsize=(8, 6.5), facecolor="white")
        for spine in ax.spines.values():
            spine.set_visible(False)
        ax.set_xscale("log")
        ax.grid(which="major", color="#e8e8e8", linewidth=0.6)
        ax.set_axisbelow(True)
        ax.axhline(1, color="#777875", linestyle="--", linewidth=1, label="Equal runtime")
        for mask, color, label in (
            (ratio > 1, "#e03c31", "HashTC faster"),
            (ratio < 1, "#6b6c6a", "AAJ+PartTC faster"),
            (ratio == 1, "#6b6c6a", "Equal measured runtime"),
        ):
            if mask.any():
                ax.scatter(data.loc[mask, "iterations"], ratio[mask], s=40,
                           color=color, edgecolors="white", linewidths=0.5,
                           alpha=0.85, label=label, zorder=3)
        ax.set_xlabel("TC iterations (log scale)", fontsize=13, labelpad=10)
        ax.set_ylabel("Runtime ratio\n(Base+Edge+AAJ+PartTC / Base+Edge+HashTC)",
                      fontsize=12, labelpad=10)
        ax.yaxis.set_major_formatter(FuncFormatter(lambda value, _: f"{value:.2f}x"))
        ax.xaxis.set_major_formatter(FuncFormatter(lambda value, _: f"{value:g}"))
        ax.tick_params(axis="both", which="both", length=0, labelsize=11)
        ax.legend(loc="upper left", frameon=False, fontsize=11)
        fig.tight_layout()
        fig.savefig(args.output_dir / f"{stem}.pdf", bbox_inches="tight", pad_inches=0.04,
                    metadata={
                        "Title": "AAJ+PartTC / HashTC runtime versus TC iterations",
                        "Creator": "plot_hash_tc_iterations.py (Matplotlib)",
                        "Subject": (
                            f"Timings: {args.timings}. Iterations: {args.metadata}. "
                            f"{len(data)} datasets matched by dataset name; "
                            f"{len(raw) - len(data)} invalid/unavailable runtime pairs excluded. "
                            f"Y = {numerator} / {denominator}, paired in the same Run. "
                            "X = measured dataset TC iteration count, on a logarithmic scale. "
                            "Iteration metadata comes from separate dataset measurements, "
                            "not the timing Run. Red above 1 favors HashTC; grey below 1 "
                            "favors AAJ+PartTC. No aggregation, jitter, or repeat-level uncertainty. "
                            f"Individual plotted values and Run IDs: {stem}.csv."
                        ),
                    })
        plt.close(fig)
    print(f"Created {args.output_dir / (stem + '.pdf')}")
    print(f"{len(data)} datasets; {(ratio > 1).sum()} favor HashTC; "
          f"{(ratio < 1).sum()} favor AAJ+PartTC; "
          f"iterations {data.iterations.min()}--{data.iterations.max()}")


if __name__ == "__main__":
    main()
