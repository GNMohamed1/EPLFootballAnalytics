import json
from pathlib import Path

import pandas as pd
import yaml
from statsmodels.stats.multitest import multipletests

from data import prepare
from pdf_report import build_pdf
from tests import TESTS

HERE = Path(__file__).resolve().parent


def run(tables, questions):
    results = []
    for q in questions:
        try:
            r = TESTS[q["type"]](tables[q["table"]], q)
        except Exception as e:
            r = {"error": f"{type(e).__name__}: {e}"}
        results.append({"id": q["id"], "question": q["text"], **r})

    # summaries have no p-value, so they are left out of the correction
    valid = [r for r in results if "p" in r and pd.notna(r["p"])]
    if valid:
        adjusted = multipletests([r["p"] for r in valid], method="holm")[1]
        for r, p in zip(valid, adjusted):
            r["p_adj"] = float(p)
    for r in results:
        if "p" in r and "p_adj" not in r:
            r["error"] = "test returned no p-value (check for constant columns)"
    return results


if __name__ == "__main__":
    with open(HERE / "questions.yaml", encoding="utf-8") as f:
        config = yaml.safe_load(f)
    tables = prepare()
    results = run(tables, config["questions"])

    with open(HERE / "results.json", "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)

    build_pdf(tables, config["questions"], results, config["alpha"], out=str(HERE / "report.pdf"))
    for r in results:
        print(r["id"], r.get("error", "ok"))
