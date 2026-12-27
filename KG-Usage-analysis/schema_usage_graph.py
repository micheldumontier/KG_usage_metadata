"""Schema usage graph of Bio2RDF (fig:l5): the 2024 Bio2RDF schema as a graph, coloured by usage.

Nodes are the schema types, edges the schema patterns (type - predicate - type) of the canonical
26-subgraph schema. A used type's colour and size show how many unique organic queries reference
it (one blue hue, light = rarely used, dark = most used, log scale); an edge's colour and width
show how many queries reference its predicate (a predicate can label several edges). Unused types
and predicates are grey.

Run (from the repo root): python3 KG-Usage-analysis/schema_usage_graph.py [usage csv]
Default usage file: generated-usage-metadata/Bio2RDF organic log2019_kg2024_combined_schema_elements.csv

Input: generated-usage-metadata/bio2rdf-schema/raw/schema_patterns_26subgraphs.csv (patterns),
generated-usage-metadata/bio2rdf-schema/schema_elements_26subgraphs.csv (canonical schema), the
usage file.
Output (analysis-results/schema-usage-graph/): schema_usage_graph.png (static figure),
index.html (interactive version with exact counts on hover).
"""
import csv, json, math, os, sys
import networkx as nx
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, LogNorm
from matplotlib.lines import Line2D

G_DIR = "generated-usage-metadata"
USAGE = sys.argv[1] if len(sys.argv) > 1 else f"{G_DIR}/Bio2RDF organic log2019_kg2024_combined_schema_elements.csv"
OUT = "analysis-results/schema-usage-graph"
BASE = "http://bio2rdf.org/"
RAMP = ["#84b9f3", "#519ced", "#257de0", "#1b64be", "#0f4a96", "#0e3d7e"]   # blue steps 250..700
UNUSED_NODE, UNUSED_EDGE, INK = "#d4d4d4", "#e3e3e3", "#333333"
N_LABELS = 15                                                              # labelled types in the PNG

kind = {r["Schema Element"]: r["kind"] for r in csv.DictReader(open(f"{G_DIR}/bio2rdf-schema/schema_elements_26subgraphs.csv", encoding="utf-8"))}
TYPES = {e for e, k in kind.items() if k == "type"}
PREDS = {e for e, k in kind.items() if k == "predicate"}
use = {r["Schema Element"]: int(r["TotalCount"]) for r in csv.DictReader(open(USAGE, encoding="utf-8"))}

edges = {}                                    # (class1, class2) -> set of predicates
for r in csv.DictReader(open(f"{G_DIR}/bio2rdf-schema/raw/schema_patterns_26subgraphs.csv", encoding="utf-8")):
    if r["Class1"] in TYPES and r["Class2"] in TYPES and r["Predicate"] in PREDS:
        edges.setdefault((r["Class1"], r["Class2"]), set()).add(r["Predicate"])
g = nx.Graph()
g.add_nodes_from(sorted(TYPES))
for (a, b), ps in sorted(edges.items()):
    if a != b:
        w = max(use.get(p, 0) for p in ps)
        if not g.has_edge(a, b) or w > g[a][b]["use"]:
            g.add_edge(a, b, use=w, preds=sorted(ps))

def short(x): return x[len(BASE):] if x.startswith(BASE) else x
cmap = LinearSegmentedColormap.from_list("blue", RAMP)
vmax = max([use.get(t, 0) for t in TYPES] + [use.get(p, 0) for p in PREDS])
norm = LogNorm(vmin=1, vmax=vmax)
def colour(n): return matplotlib.colors.to_hex(cmap(norm(n))) if n > 0 else None
def node_size(n): return 4 + 10 * math.log10(n) / math.log10(vmax) if n > 0 else 3      # radius in px (HTML)

used_types = [t for t in TYPES if use.get(t, 0) > 0]
used_preds = [p for p in PREDS if use.get(p, 0) > 0]
print("schema: %d types, %d predicates; graph: %d nodes, %d edges (%d isolated types)"
      % (len(TYPES), len(PREDS), g.number_of_nodes(), g.number_of_edges(), sum(1 for n in g if g.degree(n) == 0)))
print("used: %d types, %d predicates; max count %d" % (len(used_types), len(used_preds), vmax))
print("most used types:", ", ".join("%s (%d)" % (short(t), use[t]) for t in sorted(used_types, key=lambda t: -use[t])[:10]))

# Layout: one panel per dataset (the schema graph falls apart into per-dataset components),
# each laid out on its own and packed in rows by size.
def dataset(x): return short(x).split("_vocabulary")[0]
groups = {}
for n in g: groups.setdefault(dataset(n), []).append(n)
order = sorted(groups, key=lambda d: (-len(groups[d]), d))
pos, panels, ROW_W, GAP = {}, [], 14.0, 0.45
x0 = y0 = row_h = 0.0
for d in order:
    ns = sorted(groups[d]); side = 0.9 + 0.32 * math.sqrt(len(ns))
    if x0 + side > ROW_W and x0 > 0: x0, y0, row_h = 0.0, y0 - row_h - GAP, 0.0
    sub = g.subgraph(ns)
    linked = sorted(n for n in ns if any(dataset(m) == d for m in sub.neighbors(n)))
    alone = [n for n in ns if n not in linked]          # types without a pattern inside the dataset
    inner = side - 0.4
    rows_alone = math.ceil(len(alone) / max(1, int(inner / 0.22) + 1)) if alone else 0
    h_alone = 0.22 * rows_alone if linked else inner - 0.2
    if linked:
        p = nx.spring_layout(sub.subgraph(linked), seed=7, k=1.6 / math.sqrt(len(linked)), iterations=500) \
            if len(linked) > 1 else {linked[0]: (0.0, 0.0)}
        xs = [v[0] for v in p.values()]; ys = [v[1] for v in p.values()]
        sx = (max(xs) - min(xs)) or 1; sy = (max(ys) - min(ys)) or 1; h = inner - 0.2 - h_alone
        for n, (x, y) in p.items():
            pos[n] = (x0 + 0.2 + ((x - min(xs)) / sx * inner if len(linked) > 1 else inner / 2),
                      y0 - 0.45 - ((max(ys) - y) / sy * h if len(linked) > 1 else h / 2))
    per_row = max(1, int(inner / 0.22) + 1)
    for i, n in enumerate(alone):
        pos[n] = (x0 + 0.2 + (i % per_row) * 0.22, y0 - 0.45 - (inner - 0.2) + (rows_alone - 1 - i // per_row) * 0.22)
    panels.append((d, x0, y0, side, len(ns), sum(1 for n in ns if use.get(n, 0) > 0)))
    x0 += side + GAP; row_h = max(row_h, side)
os.makedirs(OUT, exist_ok=True)

# ---------------------------------------------------------------- static figure
W = ROW_W; H = -min(y for _, y in pos.values()) + 0.3
fig, ax = plt.subplots(figsize=(11, 11 * H / W + 0.6), dpi=200)
for d, x, y, side, n, nu in panels:
    ax.text(x + 0.05, y - 0.05, "%s  %d/%d" % (d, nu, n), fontsize=6.5, color=INK, va="top", ha="left", fontweight="bold")
# edges between datasets (few) would cross the figure: left out of the static figure only
cross = [(a, b) for a, b in g.edges() if dataset(a) != dataset(b)]
print("edges between datasets (not drawn in the PNG): %d" % len(cross), ", ".join("%s-%s" % (short(a), short(b)) for a, b in cross))
E0 = [(a, b) for a, b, d in g.edges(data=True) if d["use"] == 0 and dataset(a) == dataset(b)]
E1 = sorted([(a, b) for a, b, d in g.edges(data=True) if d["use"] > 0 and dataset(a) == dataset(b)], key=lambda e: g.edges[e]["use"])
nx.draw_networkx_edges(g, pos, edgelist=E0, edge_color=UNUSED_EDGE, width=0.5, ax=ax)
nx.draw_networkx_edges(g, pos, edgelist=E1, ax=ax, edge_color=[colour(g.edges[e]["use"]) for e in E1],
                       width=[0.6 + 2.4 * math.log10(g.edges[e]["use"]) / math.log10(vmax) for e in E1])
N0 = [n for n in g if use.get(n, 0) == 0]
N1 = sorted([n for n in g if use.get(n, 0) > 0], key=lambda n: use[n])
nx.draw_networkx_nodes(g, pos, nodelist=N0, node_color=UNUSED_NODE, node_size=14, linewidths=0, ax=ax)
nx.draw_networkx_nodes(g, pos, nodelist=N1, node_color=[colour(use[n]) for n in N1], edgecolors="white", linewidths=0.8,
                       node_size=[(node_size(use[n]) * 2.6) ** 2 / 4 for n in N1], ax=ax)
ax.set_xlim(-0.1, W + 0.1); ax.set_ylim(-H, 0.1); ax.set_aspect("equal")
renderer = fig.canvas.get_renderer(); placed = []
for n in sorted(N1, key=lambda n: -use[n])[:N_LABELS]:   # greedy: first offset that overlaps no placed label
    x, y = pos[n]
    for dx, dy, ha in ((6, 4, "left"), (6, -11, "left"), (-6, 4, "right"), (-6, -11, "right"), (6, 14, "left"), (6, -21, "left")):
        t = ax.annotate("%s (%d)" % (short(n).split("_vocabulary:")[-1], use[n]), (x, y), xytext=(dx, dy), ha=ha,
                        textcoords="offset points", fontsize=7, color=INK,
                        bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.85))
        bb = t.get_window_extent(renderer)
        if not any(bb.overlaps(o) for o in placed):
            placed.append(bb); break
        t.remove()
    else:
        print("label not placed:", short(n))
sm = plt.cm.ScalarMappable(cmap=cmap, norm=norm)
cb = fig.colorbar(sm, ax=ax, shrink=0.6, pad=0.01, location="bottom", aspect=40)
cb.set_label("unique organic queries referencing the type or predicate (log scale)", fontsize=8, color=INK)
cb.ax.tick_params(labelsize=7)
ax.legend(handles=[Line2D([], [], marker="o", ls="", color=UNUSED_NODE, label="type not used"),
                   Line2D([], [], color=UNUSED_EDGE, lw=1.5, label="predicate not used")],
          loc="upper right", fontsize=7, frameon=False, title="dataset  used/all types", title_fontsize=7)
ax.set_axis_off()
fig.tight_layout()
fig.savefig(f"{OUT}/schema_usage_graph.png", facecolor="white", bbox_inches="tight", pad_inches=0.1)
print("wrote %s/schema_usage_graph.png" % OUT)

# ---------------------------------------------------------------- interactive version
nodes = []
for n in sorted(g):
    c = use.get(n, 0)
    x, y = pos[n]
    nodes.append(dict(id=n, label=short(n).replace("_vocabulary", "") if c else "", x=round(x * 160, 1), y=round(-y * 160, 1),
                      title="%s\n%s" % (short(n), "%d unique queries" % c if c else "not used"),
                      color=colour(c) or UNUSED_NODE, size=node_size(c) * 1.6 if c else 5))
links = []
for a, b, d in sorted(g.edges(data=True)):
    c = d["use"]
    links.append(dict(**{"from": a, "to": b}, color=colour(c) or UNUSED_EDGE,
                      width=(1 + 4 * math.log10(c) / math.log10(vmax)) if c else 0.5,
                      title="\n".join("%s: %s" % (short(p), "%d unique queries" % use[p] if use.get(p) else "not used") for p in d["preds"])))
html = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>Bio2RDF schema usage graph</title>
<script src="https://cdnjs.cloudflare.com/ajax/libs/vis-network/9.1.2/dist/vis-network.min.js"></script>
<style>body{font-family:system-ui,sans-serif;margin:0;color:#333}header{padding:10px 16px}
h1{font-size:18px;margin:0 0 4px}p{margin:2px 0;font-size:13px}#net{width:100%%;height:calc(100vh - 92px);border-top:1px solid #ddd}
.key{display:inline-block;width:120px;height:10px;background:linear-gradient(90deg,%s);vertical-align:middle;margin:0 4px}
.dot{display:inline-block;width:10px;height:10px;border-radius:50%%;background:%s;vertical-align:middle;margin:0 4px 0 12px}</style>
</head><body><header><h1>Bio2RDF schema usage: Bio2RDF organic log2019_kg2024</h1>
<p>Nodes are schema types, edges schema patterns (type&ndash;predicate&ndash;type). Colour and size: number of unique
organic queries referencing the element, log scale: 1 <span class="key"></span> %d <span class="dot"></span>not used.
Hover for exact counts; an edge shows the usage of its predicate(s).</p></header>
<div id="net"></div>
<script>
const nodes = new vis.DataSet(%s);
const edges = new vis.DataSet(%s);
new vis.Network(document.getElementById("net"), {nodes, edges}, {
  physics: false, interaction: {hover: true, tooltipDelay: 80},
  nodes: {shape: "dot", font: {size: 12, color: "#333", strokeWidth: 3, strokeColor: "#fff"}, borderWidth: 1,
          color: {border: "#ffffff"}},
  edges: {smooth: false, hoverWidth: 1.5}});
</script></body></html>
""" % (",".join(RAMP), UNUSED_NODE, vmax, json.dumps(nodes), json.dumps(links))
with open(f"{OUT}/index.html", "w", encoding="utf-8", newline="\n") as f:
    f.write(html)
print("wrote %s/index.html" % OUT)
