from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import (Image, PageBreak, Paragraph, SimpleDocTemplate,
                                Spacer, Table)

from charts import SIZE, label, make_chart
from report import interpret

MARGIN = 2 * cm
WIDTH = A4[0] - 2 * MARGIN
TOP = 3.2 * cm  # room for the page header
HEIGHT = A4[1] - TOP - MARGIN - 12  # frame padding

ASSETS = Path(__file__).resolve().parent / "assets"
NAVY = colors.HexColor("#0A303B")
TEAL = colors.HexColor("#1799A8")
GOLD = colors.HexColor("#D4A21F")
STRIPE = colors.HexColor("#F1F7F8")


def style(name, size, bold=False, color=NAVY):
    return ParagraphStyle(name, fontName="Helvetica-Bold" if bold else "Helvetica",
                          fontSize=size, leading=size * 1.35, alignment=TA_CENTER,
                          textColor=color, spaceAfter=8)


TITLE = style("title", 28, bold=True)
SECTION = style("section", 13, color=TEAL)
HEADING = style("heading", 21, bold=True)
BODY = style("body", 15)
SMALL = style("small", 12, color=colors.HexColor("#555555"))


def para(text, s=BODY):
    return Paragraph(escape(text), s)


def used_height(items):
    return sum(f.wrap(WIDTH, HEIGHT)[1] + f.getSpaceBefore() + f.getSpaceAfter() for f in items)


def centred_page(items):
    """Push a page's content to the vertical middle."""
    return [Spacer(1, max(0, (HEIGHT - used_height(items)) / 2)), *items, PageBreak()]


def make_table(rows):
    """Full-width table with padded cells; the first column gets extra room."""
    data = [[label(c) for c in rows[0]]] + [list(row.values()) for row in rows]
    # wrap text so long names and headers stay inside their cells
    head = style("th", 10.5, bold=True, color=colors.white)
    cell = style("td", 10.5)
    head.spaceAfter = cell.spaceAfter = 0
    data = [[para(str(v), head if i == 0 else cell) for v in row] for i, row in enumerate(data)]
    first = 1.6 if len(data[0]) > 2 else 1
    unit = WIDTH / (first + len(data[0]) - 1)
    return Table(data, colWidths=[unit * first] + [unit] * (len(data[0]) - 1),
                 spaceBefore=6, spaceAfter=6, style=[
        ("BACKGROUND", (0, 0), (-1, 0), NAVY),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, STRIPE]),
        ("LINEBELOW", (0, 0), (-1, 0), 2, GOLD),
        ("LINEBELOW", (0, 1), (-1, -1), 0.4, colors.HexColor("#CFDEE2")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 10),
        ("RIGHTPADDING", (0, 0), (-1, -1), 10),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ])


def draw_cover(canvas, doc):
    width, height = A4
    canvas.saveState()
    canvas.setFillColor(NAVY)
    canvas.rect(0, 0, width, height, stroke=0, fill=1)
    logo_h = WIDTH * 230 / 1050
    canvas.drawImage(str(ASSETS / "logo_dark.png"), MARGIN, height * 0.62, WIDTH, logo_h)
    canvas.setFillColor(GOLD)
    canvas.rect(width / 2 - 2 * cm, height * 0.55, 4 * cm, 3, stroke=0, fill=1)
    canvas.restoreState()


def draw_page(canvas, doc):
    width, height = A4
    canvas.saveState()
    logo_w = 4.8 * cm
    canvas.drawImage(str(ASSETS / "logo_light.png"), MARGIN, height - 2.1 * cm,
                     logo_w, logo_w * 160 / 527)
    canvas.setStrokeColor(TEAL)
    canvas.setLineWidth(1.2)
    canvas.line(MARGIN, height - 2.35 * cm, width - MARGIN, height - 2.35 * cm)
    canvas.setFont("Helvetica", 9)
    canvas.setFillColor(NAVY)
    canvas.drawString(MARGIN, 1.1 * cm, "Soccer Statistical Report")
    canvas.drawRightString(width - MARGIN, 1.1 * cm, f"Page {doc.page}")
    canvas.restoreState()


def verdict(q, r, alpha):
    significant = r["p_adj"] < alpha
    if q["type"] == "poisson_fit":
        return ("The goals depart from a Poisson distribution." if significant
                else "No clear departure from a Poisson distribution was found.")
    text = interpret(r, alpha).replace("**", "")
    if q["type"] == "paired":
        means = ", ".join(f"{label(k).lower()} {v:.2f}" for k, v in r["details"]["means"].items())
        text += f" Averages: {means}."
    return text


def question_page(tables, q, r, alpha):
    items = [para(q.get("section", ""), SECTION), para(r["question"], HEADING)]
    if "error" in r:
        return items + [para(f"Could not be answered: {r['error']}")]

    if "p_adj" in r:
        name = r["effect_name"].replace("²", " squared")  # default font lacks it
        p = "< 0.001" if r["p_adj"] < 0.001 else f"= {r['p_adj']:.3f}"
        items += [para(verdict(q, r, alpha)),
                  para(f"{r['test']}  |  n = {r['n']:,}  |  adjusted p {p}"
                       f"  |  {name} = {r['effect']:.3f}", SMALL)]
        items += [para(f"Warning: {w}", SMALL) for w in r["warnings"]]
    if "min_value" in q:
        items.append(para(f"Minimum {q['min_value']:,} {q['min_column']} in total.", SMALL))

    path = make_chart(tables[q["table"]], q, r)
    after = []
    if "table" in r:
        rows = r["table"]
        if q.get("value", "").endswith("_pct"):  # median of yes/no data misleads
            rows = [{k: v for k, v in row.items() if k not in ("median", "std")} for row in rows]
        after += [Spacer(1, 0.4 * cm), make_table(rows)]
    if "caveat" in q:
        after += [Spacer(1, 0.4 * cm), para(f"Note: {q['caveat']}", SMALL)]

    # the chart takes whatever height the text and table leave free
    free = HEIGHT - used_height(items + after) - 0.8 * cm
    width = min(WIDTH, free * SIZE[0] / SIZE[1])
    items += [Spacer(1, 0.3 * cm), Image(str(path), width=width, height=width * SIZE[1] / SIZE[0])]
    items += after
    return items


def build_pdf(tables, questions, results, alpha, out="report.pdf"):
    lookup = {q["id"]: q for q in questions}
    answered = [r for r in results if "error" not in r]
    tested = [r for r in answered if "p_adj" in r]
    hits = sum(r["p_adj"] < alpha for r in tested)

    white = style("cover", 15, color=colors.white)
    story = [
        Spacer(1, HEIGHT * 0.5),
        para("Premier League Statistical Report", style("covertitle", 26, True, colors.white)),
        para(f"{len(answered)} of {len(results)} questions answered", white),
        para(f"{hits} of {len(tested)} statistical tests significant "
             f"(Holm-adjusted, alpha = {alpha})", white),
        PageBreak(),
    ]
    for r in results:
        story += centred_page(question_page(tables, lookup[r["id"]], r, alpha))

    SimpleDocTemplate(Path('../../reports') / out, pagesize=A4, leftMargin=MARGIN, rightMargin=MARGIN,
                      topMargin=TOP, bottomMargin=MARGIN,
                      title="Pitchside - Soccer Statistical Report"
                      ).build(story[:-1], onFirstPage=draw_cover, onLaterPages=draw_page)
