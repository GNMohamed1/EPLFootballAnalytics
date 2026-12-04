from pathlib import Path

import matplotlib
matplotlib.use("Agg")  # save images without opening windows
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats

TEAL, GOLD, NAVY = "#1799A8", "#D4A21F", "#0A303B"
plt.rcParams.update({
    "font.size": 13,
    "axes.prop_cycle": matplotlib.cycler(color=[TEAL, GOLD, NAVY]),
    "text.color": NAVY, "axes.labelcolor": NAVY,
    "xtick.color": NAVY, "ytick.color": NAVY, "axes.edgecolor": "#9AAAB0",
    "axes.spines.top": False, "axes.spines.right": False,
})
SIZE = (7.5, 6)  # inches; the PDF keeps this shape


def label(name):
    return name.replace("_pct", " %").replace("_", " ").capitalize()


def make_chart(df, q, r, folder=Path(__file__).resolve().parent / "figures"):
    Path(folder).mkdir(exist_ok=True)
    fig, ax = plt.subplots(figsize=SIZE)
    kind = q["type"]

    if kind == "kruskal":
        data = df[[q["value"], q["group"]]].dropna()
        sizes = data[q["group"]].value_counts()  # same filter as the test
        data = data[data[q["group"]].isin(sizes[sizes >= q["min_group_size"]].index)]
        groups = data.groupby(q["group"])[q["value"]]
        ax.boxplot([g.to_numpy() for _, g in groups], patch_artist=True,
                   boxprops={"facecolor": "#BFE3E7", "edgecolor": TEAL},
                   medianprops={"color": GOLD, "linewidth": 2.5})
        ax.set_xticklabels([str(name) for name, _ in groups], rotation=60, ha="right")
        ax.set(ylabel=label(q["value"]))
    elif kind == "summary":
        means = df.groupby(q["group"])[q["value"]].mean()
        bars = ax.bar(means.index.astype(str), means.to_numpy())
        ax.bar_label(bars, fmt="%.2f")
        ax.set(ylabel=f"Average {label(q['value']).lower()}")
        ax.tick_params(axis="x", labelrotation=30)
    elif kind == "ranking":
        rows = r["table"][::-1]
        ax.barh([row["name"] for row in rows], [row[r["score"]] for row in rows])
        ax.tick_params(labelsize=16)
        ax.set(xlabel=f"{label(q['value'])} / {label(q['per']).lower()}" if "per" in q
               else label(q["value"]))
    elif kind == "correlation":
        data = df[[q["x"], q["y"]]].dropna()
        x, y = data[q["x"]], data[q["y"]]
        ax.scatter(x, y, s=22, alpha=0.5)
        if r["test"].startswith("Pearson"):
            slope, start = np.polyfit(x, y, 1)
            ends = np.array([x.min(), x.max()])
            ax.plot(ends, slope * ends + start, color=GOLD, linewidth=2.5)
        ax.set(xlabel=label(q["x"]), ylabel=label(q["y"]))
    elif kind == "paired":
        for column, shift in ((q["x"], -0.2), (q["y"], 0.2)):
            counts = df[column].value_counts().sort_index()
            ax.bar(counts.index + shift, counts.to_numpy(), width=0.4, label=label(column))
        ax.set(xlabel="Goals", ylabel="Matches")
        ax.legend()
    elif kind == "poisson_fit":
        x = df[q["value"]].dropna().astype(int)
        k = np.arange(x.max() + 1)
        ax.bar(k, np.bincount(x, minlength=len(k)), label="Observed")
        ax.plot(k, stats.poisson.pmf(k, x.mean()) * len(x), "o-", color=GOLD, label="Poisson")
        ax.set(xlabel=label(q["value"]), ylabel="Matches")
        ax.legend()
    else:
        table = pd.crosstab(df[q["x"]], df[q["y"]], normalize="index")
        table.plot(kind="bar", stacked=True, ax=ax)
        ax.set(xlabel=label(q["x"]), ylabel="Proportion")
        ax.tick_params(axis="x", labelrotation=0)
        ax.legend(title=label(q["y"]), bbox_to_anchor=(1.01, 1), loc="upper left")

    path = Path(folder) / f"{q['id']}.png"
    fig.tight_layout()
    fig.savefig(path, dpi=200)
    plt.close(fig)
    return path
