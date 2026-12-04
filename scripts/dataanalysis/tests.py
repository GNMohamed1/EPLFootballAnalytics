import numpy as np
import pandas as pd
from scipy import stats

TESTS = {}

def register(name):
    def wrap(func):
        TESTS[name] = func
        return func
    return wrap

def strength(value, cuts):
    labels = ["negligible", "small", "medium", "large"]
    return labels[sum(abs(value) >= c for c in cuts)]

def result(test, p, effect_name, effect, cuts, n, **details):
    return {"test": test, "p": float(p), "effect_name": effect_name,
            "effect": float(effect), "strength": strength(effect, cuts),
            "n": int(n), "details": details, "warnings": []}

@register("compare_groups")
def compare_groups(df, q):
    data = df[[q["value"], q["group"]]].dropna()
    grouped = data.groupby(q["group"], observed=True)[q["value"]]
    names, groups = zip(*[(name, g.to_numpy()) for name, g in grouped])
    if len(groups) < 2 or min(map(len, groups)) < 3:
        raise ValueError("need at least 2 groups with 3+ rows each")

    n = len(data)
    skewed = any(abs(stats.skew(g)) > 1 for g in groups)
    medians = {str(k): float(np.median(g)) for k, g in zip(names, groups)}

    if len(groups) == 2:
        a, b = groups
        if skewed:
            u, p = stats.mannwhitneyu(a, b)
            effect = 2 * u / (len(a) * len(b)) - 1
            return result("Mann-Whitney U", p, "rank-biserial r", effect,
                          (.1, .3, .5), n, medians=medians)
        _, p = stats.ttest_ind(a, b, equal_var=False)
        pooled = np.sqrt(((len(a)-1)*a.var(ddof=1) + (len(b)-1)*b.var(ddof=1))
                         / (len(a) + len(b) - 2))
        return result("Welch t-test", p, "Cohen's d", (a.mean()-b.mean()) / pooled,
                      (.2, .5, .8), n, medians=medians)

    unequal_var = stats.levene(*groups).pvalue < .05
    if skewed or unequal_var:
        h, p = stats.kruskal(*groups)
        return result("Kruskal-Wallis", p, "epsilon²", h / (n - 1),
                      (.01, .06, .14), n, medians=medians)
    _, p = stats.f_oneway(*groups)
    grand = data[q["value"]].mean()
    between = sum(len(g) * (g.mean() - grand) ** 2 for g in groups)
    total = ((data[q["value"]] - grand) ** 2).sum()
    return result("One-way ANOVA", p, "eta²", between / total,
                  (.01, .06, .14), n, medians=medians)

@register("correlation")
def correlation(df, q):
    data = df[[q["x"], q["y"]]].dropna()
    x, y = data[q["x"]], data[q["y"]]
    if abs(x.skew()) > 1 or abs(y.skew()) > 1:
        name, res = "Spearman", stats.spearmanr(x, y)
    else:
        name, res = "Pearson", stats.pearsonr(x, y)
    r, p = res
    return result(f"{name} correlation", p, "r", r, (.1, .3, .5), len(data),
                  direction="positive" if r > 0 else "negative")

@register("association")
def association(df, q):
    table = pd.crosstab(df[q["x"]], df[q["y"]])
    chi2, p, _, expected = stats.chi2_contingency(table, correction=False)
    n = table.to_numpy().sum()
    v = np.sqrt(chi2 / (n * (min(table.shape) - 1)))
    test, low = "Chi-square", (expected < 5).any()
    if low and table.shape == (2, 2):
        test, p, low = "Fisher exact", stats.fisher_exact(table)[1], False
    out = result(test, p, "Cramér's V", v, (.1, .3, .5), n)
    if low:
        out["warnings"].append("Some expected counts are below 5; interpret with caution.")
    return out

@register("summary")
def summary(df, q):
    t = df.groupby(q["group"])[q["value"]].agg(["count", "mean", "median", "std"])
    return {"test": "Descriptive summary", "table": t.round(2).reset_index().to_dict("records")}

@register("kruskal")
def kruskal(df, q):
    data = df[[q["value"], q["group"]]].dropna()
    sizes = data[q["group"]].value_counts()
    data = data[data[q["group"]].isin(sizes[sizes >= q["min_group_size"]].index)]
    groups = [g[q["value"]].to_numpy() for _, g in data.groupby(q["group"])]
    h, p = stats.kruskal(*groups)
    return result("Kruskal-Wallis", p, "epsilon²", h / (len(data) - 1),
                  (.01, .06, .14), len(data))

@register("poisson_fit")
def poisson_fit(df, q, top=6):
    x = df[q["value"]].dropna().astype(int)
    lam = x.mean()
    observed = np.bincount(np.minimum(x, top), minlength=top + 1)
    probs = np.append(stats.poisson.pmf(range(top), lam), stats.poisson.sf(top - 1, lam))
    chi2, p = stats.chisquare(observed, probs * len(x), ddof=1)
    w = np.sqrt(chi2 / len(x))
    return result("Poisson goodness-of-fit", p, "Cohen's w", w,
                  (.1, .3, .5), len(x), mean_goals=float(lam))


@register("paired")
def paired(df, q):
    """Two numbers from the same row, e.g. home and away goals in one match."""
    data = df[[q["x"], q["y"]]].dropna()
    diff = data[q["x"]] - data[q["y"]]
    nonzero = diff[diff != 0]
    ranks = stats.rankdata(nonzero.abs())
    effect = (ranks[nonzero > 0].sum() - ranks[nonzero < 0].sum()) / ranks.sum()
    p = stats.wilcoxon(nonzero).pvalue
    return result("Wilcoxon signed-rank", p, "rank-biserial r", effect, (.1, .3, .5), len(data),
                  means={q["x"]: float(data[q["x"]].mean()), q["y"]: float(data[q["y"]].mean())})


@register("ranking")
def ranking(df, q):
    """Top N by a total, or by a ratio of two totals."""
    group = df.groupby(q["id_column"])
    cols = [q["value"]] + ([q["per"]] if "per" in q else [])
    t = group[cols].sum()
    t["name"] = group[q["name"]].first()
    if "min_column" in q:
        t = t[group[q["min_column"]].sum() >= q["min_value"]]
    score = q["value"]
    if "per" in q:
        score = "ratio"
        t[score] = t[q["value"]] / t[q["per"]]
    t = t.nlargest(q.get("top", 10), score)
    if t.empty:
        raise ValueError("no rows pass the minimum rule")
    rows = [{"name": r["name"], **{c: int(r[c]) for c in cols},
             **({"ratio": round(float(r[score]), 3)} if "per" in q else {})}
            for _, r in t.iterrows()]
    return {"test": "Ranking", "table": rows, "score": score}
