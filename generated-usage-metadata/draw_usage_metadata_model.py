"""Draw the KG usage metadata model (fig:l9): what every generated-usage-metadata/*.ttl file contains.

Run (from the repo root): python3 generated-usage-metadata/draw_usage_metadata_model.py
Output: generated-usage-metadata/usage_metadata_model.png (and .pdf)
Drawn at 9 x 5 in; include it at \\textwidth so the fonts print at about 5.5-6 pt or larger.
The model follows csv_to_rdf.py and ontology/kgumeta.ttl; change the figure when they change.
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

INK, EDGE = "#333333", "#555555"
RES = dict(fc="#dce9f9", ec="#2370cd")       # resources described in the files
CLS = dict(fc="#ececec", ec="#8a8a8a")       # classes / vocabulary individuals
LIT = dict(fc="#ffffff", ec="#8a8a8a")       # literal values

# Drawn at its printed size (full text width, 9 x 5 in, scaled to about 7 in), so the font sizes
# below are close to the printed sizes.
fig, ax = plt.subplots(figsize=(9.0, 5.0), dpi=300)
ax.set_xlim(0, 20.8); ax.set_ylim(0, 11.3); ax.set_axis_off()
B = {}

def box(key, x, y, text, style, w=4.4, h=1.15, fs=7.4, rounded=True, ls="-"):
    p = FancyBboxPatch((x - w / 2, y - h / 2), w, h, boxstyle="round,pad=0.02,rounding_size=0.18" if rounded else "square,pad=0.02",
                       lw=1.0, ls=ls, **style)
    ax.add_patch(p)
    ax.text(x, y, text, ha="center", va="center", fontsize=fs, color=INK, linespacing=1.3)
    B[key] = (x, y, w, h)

def edge_pt(k, toward):
    x, y, w, h = B[k]; tx, ty = toward
    dx, dy = tx - x, ty - y
    if dx == 0 and dy == 0: return x, y
    s = min((w / 2 + 0.08) / abs(dx) if dx else 1e9, (h / 2 + 0.08) / abs(dy) if dy else 1e9)
    return x + dx * s, y + dy * s

def arrow(a, b, label, at=0.5, lx=0.0, ly=0.0, fs=6.8, pa=None, pb=None):
    p0 = pa or edge_pt(a, B[b][:2]); p1 = pb or edge_pt(b, B[a][:2])
    ax.annotate("", p1, p0, arrowprops=dict(arrowstyle="-|>", color=EDGE, lw=0.9, mutation_scale=9))
    ax.text(p0[0] + (p1[0] - p0[0]) * at + lx, p0[1] + (p1[1] - p0[1]) * at + ly, label, ha="center", va="center",
            fontsize=fs, color=INK, bbox=None if ly else dict(boxstyle="round,pad=0.1", fc="white", ec="none"))

LX, CX, RX = 2.6, 9.9, 17.9     # left, centre and right columns
TOP = 10.3

# centre: one usage-metadata dataset (one file per query log and KG version)
box("U", CX, 6.0, "KG usage metadata\n(a query log and its KG version)", RES, w=4.6, h=1.3, fs=7.8)
box("Ut", CX, TOP, "kgumeta:KGUsageMetadata\n(subclass of dcat:Dataset)", CLS, w=4.6)
arrow("U", "Ut", "a")

# left: where it comes from
box("P", LX, TOP, "Period (dct:PeriodOfTime)\ndcat:startDate, dcat:endDate", RES)
box("L", LX, 8.15, "Query log\n(kgumeta:QueryLog)", RES)
box("A", LX, 6.0, "kgumeta:Organic | Robotic |\nOrganicAndRobotic | AllAgents", CLS)
box("G", LX, 3.85, "prov:Activity\nprov:used <script>", RES)
arrow("L", "P", "dct:temporal")
arrow("U", "L", "kgumeta:queryLog", pa=(CX - 2.3 - 0.08, 6.45))
arrow("U", "A", "kgumeta:agentType", ly=0.3)
arrow("U", "G", "prov:wasGeneratedBy", pa=(CX - 2.3 - 0.08, 5.55))

# right: the KG and its schema
box("K", RX, TOP, "Knowledge graph version\n(dcat:Dataset)", RES)
box("S", RX, 8.15, "Schema snapshot\n(kgumeta:SchemaSnapshot)\nschemaTypeCount, schemaPredicateCount", RES, w=5.7, h=1.45)
box("E", RX, 6.0, "Element usage, one per used element\n(kgumeta:TypeUsage | PredicateUsage)", RES, w=5.1)
arrow("S", "K", "prov:wasDerivedFrom")
arrow("U", "K", "schema:about", pa=(CX + 1.6, 6.0 + 0.65 + 0.08), pb=(RX - 2.2 - 0.08, TOP - 0.2), at=0.42)
arrow("U", "S", "kgumeta:schemaSnapshot", pa=(CX + 2.3 + 0.08, 6.4), pb=(RX - 2.85 - 0.08, 7.8), at=0.5)
arrow("U", "E", "kgumeta:elementUsage", pa=(CX + 2.3 + 0.08, 6.0), pb=(RX - 2.55 - 0.08, 6.0), ly=0.3)

# per element
box("X", 16.2, 3.85, "schema element\n(type or predicate IRI)", RES, w=3.6)
box("N", 19.7, 3.85, "integer", LIT, w=1.6, h=0.8, rounded=False)
arrow("E", "X", "kgumeta:schemaElement", pa=(16.2, 6.0 - 0.575 - 0.08), pb=(16.2, 3.85 + 0.575 + 0.08))
arrow("E", "N", "kgumeta:queryCount", pa=(19.7, 6.0 - 0.575 - 0.08), pb=(19.7, 3.85 + 0.4 + 0.08))

# dataset-level values
box("V", CX, 3.25, "Properties of the dataset\n"
                  "dct:title, dct:license, dcat:distribution (CSV, Turtle)\n"
                  "kgumeta:logEntries, uniqueQueries, validUniqueQueries\n"
                  "kgumeta:usedSchemaTypes, usedSchemaPredicates,\nusedSchemaElements, schemaCoverage",
    LIT, w=7.0, h=2.0, rounded=False, fs=7.0)
ax.annotate("", (CX, 3.25 + 1.0 + 0.05), (CX, 6.0 - 0.65 - 0.05), arrowprops=dict(arrowstyle="-", color=EDGE, lw=0.9, ls=":"))

# key and prefixes
ky = 1.25
for i, (st, txt, rnd) in enumerate(((RES, "resource", True), (CLS, "class / vocabulary term", True), (LIT, "literal value", False))):
    ax.add_patch(FancyBboxPatch((0.45, ky - i * 0.5 - 0.15), 0.55, 0.3, lw=0.9, boxstyle="round,pad=0.01,rounding_size=0.06" if rnd else "square,pad=0.01", **st))
    ax.text(1.2, ky - i * 0.5, txt, va="center", fontsize=6.8, color=INK)
ax.text(6.3, 0.75, "kgumeta: <https://w3id.org/kgumeta#>   dcat: <http://www.w3.org/ns/dcat#>\n"
                   "dct: <http://purl.org/dc/terms/>   prov: <http://www.w3.org/ns/prov#>\n"
                   "schema: <http://schema.org/>",
        fontsize=6.3, color=INK, va="center", ha="left", family="monospace", linespacing=1.4)

fig.tight_layout()
for ext in ("png", "pdf"):
    fig.savefig(f"generated-usage-metadata/usage_metadata_model.{ext}", facecolor="white", bbox_inches="tight", pad_inches=0.08)
print("wrote generated-usage-metadata/usage_metadata_model.png and .pdf")
