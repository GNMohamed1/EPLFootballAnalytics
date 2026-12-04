def interpret(r, alpha):
    if r["p_adj"] >= alpha:
        return "There is **not enough evidence** of a difference or relationship."
    text = f"The result is **statistically significant**, with a **{r['strength']}** effect."
    if "direction" in r["details"]:
        text += f" The relationship is {r['details']['direction']}."
    if r["strength"] == "negligible":
        text += " It is unlikely to matter in practice."
    return text
