"""Sensitivity of the Wikidata domain table (wd_domains.py) to its manual choices, plus a
readable list of the domain anchors.

wd_domains.py assigns each class to the domain of its nearest anchor in the P279 hierarchy and
splits ties equally. This script recomputes the domain shares under:
  nearest, ties split       the rule used in wd_domains.py
  nearest, without Q386724  the same without the very broad anchor "work" (Q386724)
  nearest, ties to first    ties given to one domain instead of split: the first or the last
  nearest, ties to last     in list order (bounds the effect of how ties are handled)
  priority rule             the earlier rule: every domain reached at any distance, first one
                            in list order wins (shown for comparison)
  leave-one-out             each anchor removed in turn: the largest change per domain, and
                            every anchor whose removal moves a share by more than 1 point

The anchors are read from wd_domains.py itself, so the two scripts cannot disagree.

Usage (from the repo root):
  python KG-Usage-analysis/wd_domains_sensitivity.py ORGANIC_USAGE.csv ROBOTIC_USAGE.csv
e.g. the class-position, unique-query files written by wd_classvalue.py:
  out/wd_classpos_organic2017_used.csv out/wd_classpos_robotic2017_used.csv

Outputs (analysis-results/wikidata-domains/):
  domain_anchors.csv        domain, anchor QID, English label in the 2017 KG
  domain_sensitivity.txt    the domain shares under every scenario above
"""
import ast, csv, os, sys
from collections import deque, defaultdict

B = "generated-usage-metadata"
OUT = "analysis-results/wikidata-domains"

# --- anchors and order, taken from wd_domains.py ---------------------------------------
src = open("KG-Usage-analysis/wd_domains.py", encoding="utf-8").read()
DOMAINS = None
for node in ast.parse(src).body:
    if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", "") == "DOMAINS":
        LABELS = {q: l for _, qs in ast.literal_eval(node.value) for q, l in qs.items()}
        DOMAINS = [(name, sorted(qs)) for name, qs in ast.literal_eval(node.value)]
assert DOMAINS, "DOMAINS list not found in wd_domains.py"
NAMES = [d for d, _ in DOMAINS]
OTHER = "Other / unclassified"

# --- inputs ------------------------------------------------------------------------------
parents = defaultdict(list)
for line in open(f"{B}/wikidata-schema/p279_edges_2017.tsv"):
    c, p = line.rstrip("\n").split("\t"); parents[c].append(p)
inst = {}
for r in csv.DictReader(open(f"{B}/wikidata-supply/instances_per_class_2017.csv")):
    try: inst[r["class"]] = int(r["instances"])
    except ValueError: pass

def used(path):
    d = {}
    for r in csv.reader(open(path)):
        if r and r[0].startswith("wd:"):
            try: d[r[0][3:]] = int(r[1])
            except ValueError: pass
    return d
org = used(sys.argv[1]); rob = used(sys.argv[2])
classes = set(inst) | set(org) | set(rob)

# --- anchors reached by each class, with their P279 distance (computed once) ------------
ALL_ANCHORS = {q for _, qs in DOMAINS for q in qs}
reach = {}   # class -> {anchor: distance}
for c in classes:
    level = {c}; seen = {c}; dist = 0; hit = {}
    while level:
        for x in level:
            if x in ALL_ANCHORS: hit[x] = dist
        nxt = set()
        for x in level:
            for p in parents.get(x, ()):
                if p not in seen: seen.add(p); nxt.add(p)
        level = nxt; dist += 1
    reach[c] = hit

def shares(rule, drop=(), ties="split"):
    """Domain shares (instances, organic, robotic, in %)."""
    a2d = {q: d for d, qs in DOMAINS for q in qs if q not in drop}
    rank = {d: i for i, d in enumerate(NAMES)}
    agg = defaultdict(lambda: [0.0, 0.0, 0.0])
    for c in classes:
        hit = {a: k for a, k in reach[c].items() if a in a2d}
        if not hit: doms = [OTHER]
        elif rule == "priority": doms = [min({a2d[a] for a in hit}, key=rank.get)]
        else:
            m = min(hit.values()); doms = sorted({a2d[a] for a, k in hit.items() if k == m}, key=rank.get)
            if ties == "first": doms = doms[:1]
            elif ties == "last": doms = doms[-1:]
        w = 1 / len(doms)
        for d in doms:
            x = agg[d]; x[0] += w*inst.get(c, 0); x[1] += w*org.get(c, 0); x[2] += w*rob.get(c, 0)
    tot = [sum(v[i] for v in agg.values()) for i in range(3)]
    return {d: [100 * agg[d][i] / max(1, tot[i]) for i in range(3)] for d in NAMES + [OTHER]}

scen = [("nearest anchor, ties split (wd_domains.py)", shares("nearest")),
        ("nearest anchor, without Q386724", shares("nearest", drop={"Q386724"})),
        ("nearest anchor, ties to first domain in list", shares("nearest", ties="first")),
        ("nearest anchor, ties to last domain in list", shares("nearest", ties="last")),
        ("priority rule (earlier method, for comparison)", shares("priority"))]
n_ties = sum(1 for c in classes
             if reach[c] and len({d for d, qs in DOMAINS for q in qs
                                  if q in reach[c] and reach[c][q] == min(reach[c].values())}) > 1)

# --- report ------------------------------------------------------------------------------
L = [f"Wikidata 2017 domain shares (%): instances / organic usage / robotic usage",
     f"usage files: {sys.argv[1]} , {sys.argv[2]}",
     f"classes classified: {len(classes):,}; ties between domains: {n_ties:,}", ""]
for name, s in scen:
    L.append(f"== {name}")
    L.append(f"  {'domain':30s} {'inst%':>6} {'org%':>6} {'rob%':>6}")
    for d in NAMES + [OTHER]:
        L.append(f"  {d:30s} {s[d][0]:6.1f} {s[d][1]:6.1f} {s[d][2]:6.1f}")
    L.append("")

# Leave-one-out: drop each anchor in turn (nearest rule, ties split) and record, per domain,
# the largest change in share caused by any single anchor, and which anchor caused it.
base = scen[0][1]
loo = {q: shares("nearest", drop={q}) for q in sorted(ALL_ANCHORS)}
L.append(f"== leave-one-out: each of the {len(loo)} anchors removed in turn (nearest, ties split)")
L.append("  largest change in share (percentage points) caused by removing a single anchor")
L.append(f"  {'domain':30s} {'inst':>6} {'by':>10} {'org':>6} {'by':>10} {'rob':>6} {'by':>10}")
for d in NAMES + [OTHER]:
    cells = []
    for i in range(3):
        q = max(loo, key=lambda a: abs(loo[a][d][i] - base[d][i]))
        cells.append(f"{loo[q][d][i] - base[d][i]:+6.1f} {q:>10}")
    L.append(f"  {d:30s} " + " ".join(cells))
L.append("")
L.append("  anchors whose removal changes any share by more than 1 point:")
for q in sorted(loo):
    big = [(d, i, loo[q][d][i] - base[d][i]) for d in NAMES + [OTHER] for i in range(3)
           if abs(loo[q][d][i] - base[d][i]) > 1]
    if big:
        L.append(f"    {q} ({LABELS[q]}): " + "; ".join(
            f"{d} {['inst', 'org', 'rob'][i]} {v:+.1f}" for d, i, v in big))
txt = "\n".join(L)
os.makedirs(OUT, exist_ok=True)
open(f"{OUT}/domain_sensitivity.txt", "w", encoding="utf-8").write(txt + "\n")
print(txt)

# --- anchor list with the 2017 labels from wd_domains.py -------------------------------
with open(f"{OUT}/domain_anchors.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f); w.writerow(["domain", "anchor_qid", "anchor_label"])
    for d, qs_ in DOMAINS:
        for q in qs_: w.writerow([d, q, LABELS[q]])
print(f"\nwrote {OUT}/domain_anchors.csv and {OUT}/domain_sensitivity.txt")
