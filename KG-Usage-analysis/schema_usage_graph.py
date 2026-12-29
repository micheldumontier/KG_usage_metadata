"""Schema usage graph of Bio2RDF (fig:l5): the 2024 Bio2RDF schema as a graph, coloured by usage.

Nodes are the schema types of the canonical 26-subgraph schema, in one panel per dataset; two types
are connected when a schema predicate links instances of the first type to instances of the second. A used type's colour and size show how many unique organic queries reference
it (one blue hue, light = rarely used, dark = most used, log scale); an edge's colour and width
show how many queries reference its predicate (a predicate can label several edges). Unused types
and predicates are grey. The static figure has a panel only for the 14 datasets with at least one
used type and lists the other seven below it; the interactive version shows all 21 datasets.

Run (from the repo root): python3 KG-Usage-analysis/schema_usage_graph.py [usage csv]
Default usage file: generated-usage-metadata/Bio2RDF organic log2019_kg2024_combined_schema_elements.csv

Input: generated-usage-metadata/bio2rdf-schema/raw/schema_patterns_26subgraphs.csv (patterns),
generated-usage-metadata/bio2rdf-schema/schema_elements_26subgraphs.csv (canonical schema), the
usage file.
Output (analysis-results/schema-usage-graph/): schema_usage_graph.png (static figure),
index.html (interactive version: details on click, search, list of all elements with counts).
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
GAP = 0.45
TITLE_W = 0.0
def subgraph(ns):
    """Subgraph with a fixed node and edge order. g.subgraph() iterates its nodes in set order, which
    depends on Python's hash seed, so spring_layout would give a different layout on every run."""
    keep = set(ns); h = nx.Graph()
    h.add_nodes_from(sorted(ns))
    h.add_edges_from(sorted((a, b, g[a][b]) for a in sorted(ns) for b in sorted(g[a]) if b in keep and a < b))
    return h
def layout(groups, row_w):
    """Positions of all types of the given datasets, and one panel tuple per dataset."""
    order = sorted(groups, key=lambda d: (-len(groups[d]), d))
    pos, panels = {}, []
    x0 = y0 = row_h = 0.0
    for d in order:
        ns = sorted(groups[d]); side = 0.9 + 0.32 * math.sqrt(len(ns)); wide = max(side, TITLE_W * (len(d) + 7))
        if x0 + wide > row_w and x0 > 0: x0, y0, row_h = 0.0, y0 - row_h - GAP, 0.0
        sub = subgraph(ns)
        linked = sorted(n for n in ns if any(dataset(m) == d for m in sub.neighbors(n)))
        alone = [n for n in ns if n not in linked]          # types without a pattern inside the dataset
        inner = side - 0.4
        rows_alone = math.ceil(len(alone) / max(1, int(inner / 0.22) + 1)) if alone else 0
        h_alone = 0.22 * rows_alone if linked else inner - 0.2
        if linked:
            p = nx.spring_layout(subgraph(linked), seed=7, k=1.6 / math.sqrt(len(linked)), iterations=500) \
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
        x0 += wide + GAP; row_h = max(row_h, side)
    return pos, panels

groups = {}
for n in g: groups.setdefault(dataset(n), []).append(n)
pos, panels = layout(groups, 14.0)                      # interactive version: all 21 datasets
os.makedirs(OUT, exist_ok=True)

# ---------------------------------------------------------------- static figure
# Only the datasets with at least one used type get a panel; the others are listed below the figure.
unused_ds = sorted((d for d in groups if not any(use.get(n, 0) > 0 for n in groups[d])), key=lambda d: (-len(groups[d]), d))
used_groups = {d: ns for d, ns in groups.items() if d not in unused_ds}
TITLE_W = 0.16
spos, spanels = layout(used_groups, 15.0)
sg = subgraph([n for ns in used_groups.values() for n in ns])
W = 15.0; H = -min(y for _, y in spos.values()) + 0.3
FW = 7.0                                                # inches: drawn at about the printed width
fig, ax = plt.subplots(figsize=(FW, FW * H / W + 1.0), dpi=300)
ax.text(0.0, 1.0, "dataset  used/all types", ha="left", va="bottom", fontsize=7.5, color=INK, transform=ax.transAxes)
TITLES = []
for d, x, y, side, n, nu in spanels:
    TITLES.append(ax.text(x + 0.05, y - 0.05, "%s  %d/%d" % (d, nu, n), fontsize=8, color=INK, va="top", ha="left", fontweight="bold"))
# edges between datasets (few) would cross the figure: left out of the static figure only
cross = [(a, b) for a, b in sg.edges() if dataset(a) != dataset(b)]
print("edges between datasets (not drawn in the PNG): %d" % len(cross), ", ".join("%s-%s" % (short(a), short(b)) for a, b in cross))
E0 = [(a, b) for a, b, d in sg.edges(data=True) if d["use"] == 0 and dataset(a) == dataset(b)]
E1 = sorted([(a, b) for a, b, d in sg.edges(data=True) if d["use"] > 0 and dataset(a) == dataset(b)], key=lambda e: sg.edges[e]["use"])
nx.draw_networkx_edges(sg, spos, edgelist=E0, edge_color=UNUSED_EDGE, width=0.5, ax=ax)
nx.draw_networkx_edges(sg, spos, edgelist=E1, ax=ax, edge_color=[colour(sg.edges[e]["use"]) for e in E1],
                       width=[0.6 + 2.4 * math.log10(sg.edges[e]["use"]) / math.log10(vmax) for e in E1])
N0 = [n for n in sg if use.get(n, 0) == 0]
N1 = sorted([n for n in sg if use.get(n, 0) > 0], key=lambda n: use[n])
nx.draw_networkx_nodes(sg, spos, nodelist=N0, node_color=UNUSED_NODE, node_size=10, linewidths=0, ax=ax)
nx.draw_networkx_nodes(sg, spos, nodelist=N1, node_color=[colour(use[n]) for n in N1], edgecolors="white", linewidths=0.8,
                       node_size=[(node_size(use[n]) * 2.0) ** 2 / 4 for n in N1], ax=ax)
ax.set_xlim(-0.1, W + 0.1); ax.set_ylim(-H, 0.1); ax.set_aspect("equal")
sm = plt.cm.ScalarMappable(cmap=cmap, norm=norm)
cb = fig.colorbar(sm, ax=ax, shrink=0.6, pad=0.015, location="bottom", aspect=40, fraction=0.025)
cb.set_label("unique organic queries referencing the type or predicate (log scale)", fontsize=9, color=INK)
cb.ax.tick_params(labelsize=8)
ax.set_axis_off()
fig.tight_layout()                                      # final geometry first, so labels are placed in it
# Labels: up to two per dataset (types used in at least 15 queries), each kept inside its own panel
# (up to the next panel of the row) and placed at the first offset that overlaps no other label.
renderer = fig.canvas.get_renderer(); placed = [t.get_window_extent(renderer) for t in TITLES]   # labels never cover a panel title
LAB = [n for d in used_groups for n in sorted((m for m in used_groups[d] if use.get(m, 0) >= 15), key=lambda m: -use[m])[:2]]
for n in sorted(LAB, key=lambda n: -use[n]):
    x, y = spos[n]
    pd = [p for p in spanels if p[0] == dataset(n)][0]
    nxt = [p[1] for p in spanels if p[2] == pd[2] and p[1] > pd[1]]
    lo = ax.transData.transform((pd[1] - GAP, 0))[0]; hi = ax.transData.transform(((min(nxt) if nxt else W) + GAP, 0))[0]
    name = short(n).split("_vocabulary:")[-1]
    SIDES = ((6, 4, "left"), (6, -11, "left"), (-6, 4, "right"), (-6, -11, "right"), (6, 14, "left"), (6, -21, "left"))
    # one line beside the node; else name and count on two lines beside it; else centred above or below
    for dx, dy, ha, txt in ([(dx, dy, ha, "%s (%d)" % (name, use[n])) for dx, dy, ha in SIDES]
                            + [(dx, dy - 4, ha, "%s\n(%d)" % (name, use[n])) for dx, dy, ha in SIDES]
                            + [(0, 9, "center", "%s (%d)" % (name, use[n])), (0, -16, "center", "%s (%d)" % (name, use[n]))]
                            # long names: break after the first or the last hyphen
                            + ([(dx, dy - 8, ha, "%s-\n%s (%d)" % (name.split("-", 1)[0], name.split("-", 1)[1], use[n])) for dx, dy, ha in SIDES]
                               if "-" in name else [])
                            + ([(dx, dy - 8, ha, "%s-\n%s (%d)" % (name.rsplit("-", 1)[0], name.rsplit("-", 1)[1], use[n])) for dx, dy, ha in SIDES]
                               if name.count("-") > 1 else [])):
        t = ax.annotate(txt, (x, y), xytext=(dx, dy), ha=ha,
                        textcoords="offset points", fontsize=7, color=INK,
                        bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.85))
        bb = t.get_window_extent(renderer)
        if bb.x0 >= lo and bb.x1 <= hi and not any(bb.overlaps(o) for o in placed):
            placed.append(bb); break
        t.remove()
    else:
        print("label not placed:", short(n))
cbp = cb.ax.get_position()
fig.legend(handles=[Line2D([], [], marker="o", ls="", color=UNUSED_NODE, label="type not used"),
                    Line2D([], [], color="#bdbdbd", lw=1.5, label="predicate not used")],
           loc="upper center", bbox_to_anchor=(0.5, cbp.y0 - 0.42 / fig.get_figheight()), ncol=2, fontsize=9, frameon=False)
fig.text(0.5, cbp.y0 - 0.70 / fig.get_figheight(), "Not referenced by any organic query: "
         + ", ".join("%s (0/%d)" % (d, len(groups[d])) for d in unused_ds), ha="center", va="top", fontsize=9, color=INK)
fig.savefig(f"{OUT}/schema_usage_graph.png", facecolor="white", bbox_inches="tight", pad_inches=0.1)
print("wrote %s/schema_usage_graph.png (%d of %d datasets drawn)" % (OUT, len(used_groups), len(groups)))

# ---------------------------------------------------------------- interactive version
# Side panel: details of the clicked type or edge, a search box, and a list of all schema elements
# with their counts. Panel titles are text nodes; labels are drawn at every zoom level.
def dataset_of(x): return dataset(x) if x in TYPES or x in PREDS else ""
nodes = []
for d, x, y, side, n, nu in panels:
    nodes.append(dict(id="panel:" + d, label="%s  %d/%d" % (d, nu, n), shape="text", x=round((x + 0.05) * 160, 1),
                      y=round(-(y - 0.12) * 160, 1), font=dict(size=16, color=INK, bold=True, align="left"),
                      fixed=True, chosen=False))
for n in sorted(g):
    c = use.get(n, 0)
    x, y = pos[n]
    nodes.append(dict(id=n, label=short(n).split("_vocabulary:")[-1] if c else "", x=round(x * 160, 1), y=round(-y * 160, 1),
                      color=colour(c) or UNUSED_NODE, size=node_size(c) * 1.6 if c else 5))
links = []
for a, b, d in sorted(g.edges(data=True)):
    c = d["use"]
    links.append(dict(**{"from": a, "to": b}, id="%s|%s" % (a, b), color=colour(c) or UNUSED_EDGE,
                      width=(1 + 4 * math.log10(c) / math.log10(vmax)) if c else 0.5, preds=d["preds"]))
elements = [dict(iri=e, name=short(e), kind=kind[e], count=use.get(e, 0)) for e in sorted(TYPES | PREDS)]
html = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>Bio2RDF schema usage graph</title>
<script src="https://cdnjs.cloudflare.com/ajax/libs/vis-network/9.1.2/dist/vis-network.min.js"></script>
<style>
body{font-family:system-ui,sans-serif;margin:0;color:#333;display:flex;flex-direction:column;height:100vh}
header{padding:10px 16px;border-bottom:1px solid #ddd}h1{font-size:18px;margin:0 0 4px}p{margin:2px 0;font-size:13px}
main{flex:1;display:flex;min-height:0}#net{flex:1}
aside{width:340px;border-left:1px solid #ddd;padding:10px 12px;overflow:auto;font-size:13px}
aside h2{font-size:14px;margin:12px 0 4px}#info{min-height:60px}code{font-size:12px;word-break:break-all}
input{width:100%%;box-sizing:border-box;padding:5px;font-size:13px}
table{border-collapse:collapse;width:100%%}td{padding:2px 4px;border-bottom:1px solid #eee;vertical-align:top}
td.n{text-align:right;white-space:nowrap}tr.el{cursor:pointer}tr.el:hover{background:#eef4fd}.muted{color:#888}
.key{display:inline-block;width:120px;height:10px;background:linear-gradient(90deg,%s);vertical-align:middle;margin:0 4px}
.dot{display:inline-block;width:10px;height:10px;border-radius:50%%;background:%s;vertical-align:middle;margin:0 4px 0 12px}
</style></head><body>
<header><h1>Bio2RDF schema usage: Bio2RDF organic log2019_kg2024</h1>
<p>One panel per Bio2RDF dataset (used/all types). Nodes are schema types; two types are connected when a schema
predicate links instances of the first type to instances of the second. Colour and size: number of distinct organic
queries referencing the type or predicate, log scale: 1 <span class="key"></span> %d <span class="dot"></span>not used.
Click a type or an edge for details, or search below.</p></header>
<main><div id="net"></div><aside>
<input id="q" placeholder="Search a type or predicate">
<div id="info"><p class="muted">Click a type or an edge.</p></div>
<h2>All schema elements</h2><table id="list"></table>
</aside></main>
<script>
const NODES = %s, EDGES = %s, ELEMENTS = %s, BASE = "%s";
const byIri = Object.fromEntries(ELEMENTS.map(e => [e.iri, e]));
const esc = s => String(s).replace(/[&<>"]/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
const cnt = c => c ? c.toLocaleString("en") + " queries" : '<span class="muted">not used</span>';
const elem = iri => { const e = byIri[iri];
  return '<b>' + esc(e.name) + '</b> (' + e.kind + ')<br><code><a href="' + esc(iri) + '" target="_blank">' + esc(iri) + '</a></code><br>' + cnt(e.count); };
const nodes = new vis.DataSet(NODES), edges = new vis.DataSet(EDGES);
const net = new vis.Network(document.getElementById("net"), {nodes, edges}, {
  physics: false, interaction: {hover: true},
  nodes: {shape: "dot", borderWidth: 1, color: {border: "#ffffff"},
          font: {size: 13, color: "#333", strokeWidth: 3, strokeColor: "#fff"}, scaling: {label: {drawThreshold: 1}}},
  edges: {smooth: false, hoverWidth: 1.5}});
const info = document.getElementById("info");
function showType(id) {
  const linked = net.getConnectedEdges(id).map(i => edges.get(i));
  let h = elem(id) + '<h2>Predicates linking it to other types</h2>';
  if (!linked.length) h += '<p class="muted">None: no schema predicate links this type to another schema type.</p>';
  else { h += '<table>'; for (const e of linked) { const other = e.from === id ? e.to : e.from;
    for (const p of e.preds) h += '<tr><td>' + esc(byIri[p].name) + ' &rarr; ' + esc(byIri[other].name) + '</td><td class="n">' + (byIri[p].count || '-') + '</td></tr>'; }
    h += '</table>'; }
  info.innerHTML = h; }
function showEdge(id) { const e = edges.get(id);
  let h = '<b>' + esc(byIri[e.from].name) + '</b> &ndash; <b>' + esc(byIri[e.to].name) + '</b><h2>Predicates</h2>';
  for (const p of e.preds) h += '<p>' + elem(p) + '</p>';
  info.innerHTML = h; }
function showPred(iri) { let h = elem(iri) + '<h2>Edges</h2>'; let k = 0;
  for (const e of edges.get()) if (e.preds.includes(iri)) { k++; h += '<p>' + esc(byIri[e.from].name) + ' &ndash; ' + esc(byIri[e.to].name) + '</p>'; }
  if (!k) h += '<p class="muted">Not drawn: this predicate links a type only to itself.</p>';
  info.innerHTML = h; }
function select(iri) {
  if (byIri[iri].kind === "type") { net.selectNodes([iri]); net.focus(iri, {scale: 1.2, animation: true}); showType(iri); }
  else { const ids = edges.get().filter(e => e.preds.includes(iri)).map(e => e.id); net.selectEdges(ids); showPred(iri); } }
net.on("click", p => { if (p.nodes.length && !p.nodes[0].startsWith("panel:")) showType(p.nodes[0]);
  else if (p.edges.length) showEdge(p.edges[0]); });
const list = document.getElementById("list");
function render(f) { f = f.toLowerCase();
  list.innerHTML = ELEMENTS.filter(e => e.name.toLowerCase().includes(f))
    .sort((a, b) => b.count - a.count || a.name.localeCompare(b.name))
    .map(e => '<tr class="el" data-iri="' + esc(e.iri) + '"><td>' + esc(e.name) + ' <span class="muted">' + e.kind + '</span></td><td class="n">' + (e.count || '<span class="muted">0</span>') + '</td></tr>').join(""); }
list.addEventListener("click", ev => { const r = ev.target.closest("tr.el"); if (r) select(r.dataset.iri); });
document.getElementById("q").addEventListener("input", ev => render(ev.target.value));
render("");
</script></body></html>
""" % (",".join(RAMP), UNUSED_NODE, vmax, json.dumps(nodes), json.dumps(links), json.dumps(elements), BASE)
with open(f"{OUT}/index.html", "w", encoding="utf-8", newline="\n") as f:
    f.write(html)
print("wrote %s/index.html" % OUT)
