"""Draw the KG usage metadata model (fig:l9): what every generated-usage-metadata/*.ttl file contains.

Run (from the repo root): python3 generated-usage-metadata/draw_usage_metadata_model.py
Output: generated-usage-metadata/usage_metadata_model.png (and .pdf)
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

fig, ax = plt.subplots(figsize=(13, 7.6), dpi=200)
ax.set_xlim(0, 17.3); ax.set_ylim(0, 10); ax.set_axis_off()
B = {}

def box(key, x, y, text, style, w=3.2, h=0.9, fs=8.5, rounded=True, ls="-"):
    p = FancyBboxPatch((x - w / 2, y - h / 2), w, h, boxstyle="round,pad=0.02,rounding_size=0.15" if rounded else "square,pad=0.02",
                       lw=1.1, ls=ls, **style)
    ax.add_patch(p)
    ax.text(x, y, text, ha="center", va="center", fontsize=fs, color=INK, linespacing=1.35)
    B[key] = (x, y, w, h)

def edge_pt(k, toward):
    x, y, w, h = B[k]; tx, ty = toward
    dx, dy = tx - x, ty - y
    if dx == 0 and dy == 0: return x, y
    s = min((w / 2 + 0.05) / abs(dx) if dx else 1e9, (h / 2 + 0.05) / abs(dy) if dy else 1e9)
    return x + dx * s, y + dy * s

def arrow(a, b, label, lx=0.0, ly=0.0, fs=7.8):
    p0 = edge_pt(a, B[b][:2]); p1 = edge_pt(b, B[a][:2])
    ax.annotate("", p1, p0, arrowprops=dict(arrowstyle="-|>", color=EDGE, lw=1.0, mutation_scale=11))
    ax.text((p0[0] + p1[0]) / 2 + lx, (p0[1] + p1[1]) / 2 + ly, label, ha="center", va="center", fontsize=fs,
            color=INK, bbox=dict(boxstyle="round,pad=0.12", fc="white", ec="none"))

# centre: one usage-metadata dataset (one file per query log and KG version)
box("U", 8.5, 5.2, "KG usage metadata\n(one query log, one KG version)", RES, w=3.6, h=1.0, fs=9.5)
box("Ut", 8.5, 8.9, "kgumeta:KGUsageMetadata\n(subclass of dcat:Dataset)", CLS, w=3.4)
arrow("U", "Ut", "a")

# left: where it comes from
box("L", 2.4, 6.9, "Query log\n(kgumeta:QueryLog)", RES)
box("P", 2.4, 8.9, "Period (dct:PeriodOfTime)\ndcat:startDate, dcat:endDate", RES)
arrow("U", "L", "kgumeta:queryLog", ly=0.18)
arrow("L", "P", "dct:temporal")
box("A", 2.4, 4.9, "kgumeta:Organic | Robotic |\nOrganicAndRobotic | AllAgents", CLS, w=3.4)
arrow("U", "A", "kgumeta:agentType", ly=0.17)
box("G", 2.4, 2.9, "prov:Activity\nprov:used <script>", RES)
arrow("U", "G", "prov:wasGeneratedBy", lx=0.2, ly=0.1)

# right: the KG and its schema
box("S", 14.6, 6.9, "Schema snapshot\n(kgumeta:SchemaSnapshot)\nschemaTypeCount, schemaPredicateCount", RES, w=3.6, h=1.1)
box("K", 14.6, 8.9, "Knowledge graph version\n(dcat:Dataset)", RES)
arrow("U", "S", "kgumeta:schemaSnapshot", ly=0.18)
arrow("S", "K", "prov:wasDerivedFrom")
arrow("U", "K", "schema:about", lx=-0.3, ly=0.3)
box("C", 14.6, 4.6, "Class partition, where available\nvoid:class, void:entities\n(number of direct instances)", RES, w=3.6, h=1.1, ls="--")
ax.annotate("", (16.4 + 0.02, 4.6), (16.2 + 0.02, 8.9 - 0.25), arrowprops=dict(arrowstyle="-|>", color=EDGE, lw=1.0, ls="--",
            connectionstyle="arc3,rad=-0.35", mutation_scale=11))
ax.text(16.95, 6.75, "void:classPartition", rotation=90, ha="center", va="center", fontsize=7.6, color=INK,
        bbox=dict(boxstyle="round,pad=0.1", fc="white", ec="none"))

# dataset-level values
box("V", 8.5, 2.75, "Properties of the dataset\n"
                    "dct:title, dct:license, dcat:distribution (CSV, Turtle)\n"
                    "kgumeta:logEntries, uniqueQueries, validUniqueQueries\n"
                    "kgumeta:usedSchemaTypes, usedSchemaPredicates,\nusedSchemaElements, schemaCoverage",
    LIT, w=5.4, h=1.75, rounded=False, fs=8.2)
ax.annotate("", (8.5, 2.75 + 0.93), (8.5, 5.2 - 0.55), arrowprops=dict(arrowstyle="-", color=EDGE, lw=1.0, ls=":"))

# per element
box("E", 14.6, 2.15, "Element usage, one per used element\n(kgumeta:TypeUsage | PredicateUsage)", RES, w=3.9, h=1.0)
arrow("U", "E", "kgumeta:elementUsage", lx=0.55, ly=-0.2)
box("X", 12.6, 0.6, "schema element\n(type or predicate IRI)", RES, w=2.8, h=0.8)
box("N", 16.0, 0.6, "integer", LIT, w=1.4, h=0.6, rounded=False)
arrow("E", "X", "kgumeta:schemaElement", lx=-0.85, fs=7.4)
arrow("E", "N", "kgumeta:queryCount", lx=0.6, fs=7.4)

# key and prefixes
ky = 1.05
for i, (st, txt, rnd) in enumerate(((RES, "resource", True), (CLS, "class / vocabulary term", True), (LIT, "literal value", False))):
    ax.add_patch(FancyBboxPatch((0.5, ky - i * 0.42 - 0.13), 0.45, 0.26, lw=1, boxstyle="round,pad=0.01,rounding_size=0.06" if rnd else "square,pad=0.01", **st))
    ax.text(1.1, ky - i * 0.42, txt, va="center", fontsize=7.8, color=INK)
ax.text(4.2, 0.6, "kgumeta: <https://w3id.org/kgumeta#>   dcat: <http://www.w3.org/ns/dcat#>\n"
                  "dct: <http://purl.org/dc/terms/>   prov: <http://www.w3.org/ns/prov#>\n"
                  "void: <http://rdfs.org/ns/void#>   schema: <http://schema.org/>",
        fontsize=7.2, color=INK, va="center", ha="left", family="monospace", linespacing=1.4)

fig.tight_layout()
for ext in ("png", "pdf"):
    fig.savefig(f"generated-usage-metadata/usage_metadata_model.{ext}", facecolor="white", bbox_inches="tight", pad_inches=0.08)
print("wrote generated-usage-metadata/usage_metadata_model.png and .pdf")
