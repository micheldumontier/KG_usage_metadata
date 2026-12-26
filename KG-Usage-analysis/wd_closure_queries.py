"""Publish the queries behind the closure-bound claim, and report the bound against the
class universe rather than TSE.

Addresses two reproducibility gaps raised in review:

  (a) The manuscript says a single query anchored at a very general class would, under a
      closure-based notion of usage, mark most of the ontology as used. This script ranks the
      anchors greedily by how many new classes each adds (one query per anchor suffices) and
      writes one example query for each step, so the claim can be checked.

  (b) The manuscript states the closure would mark ~62% of Wikidata *classes* as used, but
      wd_closure_bound.py reported the closure-derived additions as a percentage of TSE,
      whose denominator mixes classes and predicates. This script reports both denominators
      explicitly so the quoted figure is unambiguous.

Outputs:
  out/wd_closure_anchor_queries.tsv   greedy anchor steps with one example query each
  out/wd_closure_bound_summary.txt    the bound against class-universe and TSE denominators
"""
import csv, gzip, os, urllib.parse, json, subprocess, tempfile, importlib.util
from collections import deque
csv.field_size_limit(1 << 30)
spec = importlib.util.spec_from_file_location("pv", "Schema-coverage-method/sparql_log_preprocess.py")
pv = importlib.util.module_from_spec(spec); spec.loader.exec_module(pv)
NODE = os.path.expanduser("~/.local/bin/node")
PAW  = os.path.expanduser("~/.local/sparqljs-worker/pathanchor_worker.js")
WD = "data/logs/wikidata"
# Default scope is the 2017 organic log (interval 1), which is the scope of the closure-bound
# claim in Section 3.4. Pass "pooled" as argv[1] to use the three early-2017 windows instead.
import sys
FILES = ([f"{WD}/int1_2017_organic.tsv.gz",
          f"{WD}/2017-07-10_2017-08-06_organic.tsv.gz",
          f"{WD}/2017-08-07_2017-09-03_organic.tsv.gz"]
         if len(sys.argv) > 1 and sys.argv[1] == "pooled"
         else [f"{WD}/int1_2017_organic.tsv.gz"])

def wclean(q): return pv.normalize_ws(pv.HTTP_TAIL.sub('', urllib.parse.unquote_plus(q)))

def parallel(prepped, nw=14):
    chunks = [prepped[i::nw] for i in range(nw)]; procs = []
    for ch in chunks:
        ti = tempfile.NamedTemporaryFile('w', suffix='.nd', delete=False)
        for x in ch: ti.write(json.dumps(x) + "\n")
        ti.close(); to = ti.name + ".o"
        procs.append((subprocess.Popen([NODE, PAW], stdin=open(ti.name), stdout=open(to, 'w')), ti.name, to))
    # Results must be returned in the SAME order as `prepped`. Chunks are strided
    # (prepped[i::nw]), so chunk i holds original positions i, i+nw, i+2nw, ...; concatenating
    # the chunks would scramble the mapping and silently misalign any later zip(queries, results).
    out=[None]*len(prepped)
    for i,(p,ti,to) in enumerate(procs):
        p.wait()
        rs=[json.loads(l) for l in open(to, encoding='utf-8', errors='replace')]
        for j,r in enumerate(rs): out[i+j*nw]=r
        os.remove(ti); os.remove(to)
    return out

seen = set()
for path in FILES:
    with gzip.open(path, 'rt', encoding='utf-8', errors='replace') as f:
        r = csv.reader(f, delimiter='\t'); h = next(r); qi = h.index('anonymizedQuery')
        for row in r:
            if len(row) > qi: seen.add(wclean(row[qi]))
qs = list(seen)
print("unique organic queries: %d" % len(qs), flush=True)
res = parallel([pv.add_prefixes(q, False) for q in qs])

# --- (b) the bound, against both denominators --------------------------------------------
children = {}
for line in open("generated-usage-metadata/wikidata-schema/p279_edges_2017.tsv"):
    c, p = line.rstrip("\n").split("\t"); children.setdefault(p, []).append(c)
types_universe = set(open("generated-usage-metadata/wikidata-schema/types_2017.txt").read().split())
preds_universe = set(open("generated-usage-metadata/wikidata-schema/preds_2017.txt").read().split())
TSE = len(types_universe) + len(preds_universe)

anchors_all = set()
for r in res:
    if r.get("v"): anchors_all.update(r.get("anchors", []))
closure = set()
dq = deque(anchors_all); closure |= anchors_all
while dq:
    x = dq.popleft()
    for c in children.get(x, ()):
        if c not in closure: closure.add(c); dq.append(c)
closure_types = closure & types_universe
# Same subtraction with the paper's "used types" (any subject/object position, from
# wd_coverage.py organic2017, interval 1): closure classes not used anywhere in the log.
USED_CSV = "analysis-results/wikidata-closure/wd_organic_int1_2017_used.csv"
_rows = [r["element"] for r in csv.DictReader(open(USED_CSV))]
used_any = {e[3:] for e in _rows if e.startswith("wd:")}
n_used_preds = sum(1 for e in _rows if e.startswith("wdt:"))
extra_any = closure_types - used_any

lines = [
 "Closure-based ('effective usage') bound, Wikidata organic 2017",
 "",
 "  distinct P279*/P31-P279* anchors in queries : %d" % len(anchors_all),
 "  subclass closure of those anchors (classes) : %d" % len(closure_types),
 "",
 "  used types, any position (wd_coverage, int1)  : %d" % len(used_any),
 "  closure classes used anywhere in the log      : %d" % len(closure_types & used_any),
 "  closure classes NOT used anywhere in the log  : %d" % len(extra_any),
 "  coverage, explicit used elements             : %.2f%%" % (100*(len(used_any)+n_used_preds)/TSE),
 "  coverage, + closure classes not used         : %.2f%%" % (100*(len(used_any)+n_used_preds+len(extra_any))/TSE),
 "",
 "  class universe (types_2017)                 : %d" % len(types_universe),
 "  predicate universe (preds_2017)             : %d" % len(preds_universe),
 "  TSE (classes + predicates)                  : %d" % TSE,
 "",
 "  closure as %% of CLASS universe              : %.1f%%   <- the figure the manuscript quotes" % (100*len(closure_types)/len(types_universe)),
 "  closure as %% of TSE                         : %.1f%%" % (100*len(closure_types)/TSE),
 "",
 "The manuscript's ~62%% refers to the class universe. Reporting it against TSE would give",
 "the smaller second figure, because TSE's denominator also contains the ~1k predicates.",
]
# --- (c) how few queries reach that closure ----------------------------------------------
# One query per anchor is enough to credit the anchor's whole subclass closure, so the
# number of queries needed to reach a given closure is the number of anchors chosen.
# Greedy set cover: repeatedly take the anchor that adds the most new classes.
def closure_of(a):
    s = {a}; dq = deque([a])
    while dq:
        x = dq.popleft()
        for c in children.get(x, ()):
            if c not in s: s.add(c); dq.append(c)
    return s & types_universe
example = {}  # shortest query using each anchor, as a readable example
for q, r in zip(qs, res):
    if r.get("v"):
        for a in set(r.get("anchors", [])):
            if a not in example or len(q) < len(example[a]): example[a] = q
cl = {a: closure_of(a) for a in anchors_all}
labels = {"Q35120": "entity"}  # fallback; the labels file lacks some anchors
lab_path = "generated-usage-metadata/wikidata-schema/qid_labels_en.tsv"
if os.path.exists(lab_path):
    for line in open(lab_path, encoding="utf-8"):
        p = line.rstrip("\n").split("\t")
        if len(p) >= 2: labels[p[0]] = p[1]
covered = set(); remaining = dict(cl); steps = []
while remaining and len(steps) < 20:
    a = max(remaining, key=lambda x: len(remaining[x] - covered))
    gain = len(remaining.pop(a) - covered)
    if gain == 0: break
    covered |= cl[a]; steps.append((a, gain, len(covered)))
lines += [
 "",
 "How few queries reach the closure (greedy: anchor adding most new classes first;",
 "one query per anchor suffices)",
 "",
 "  used types (any position), all %d valid queries: %d" % (sum(1 for r in res if r.get("v")), len(used_any)),
 "",
 "  k  anchor       label                         +classes  cumulative  %class-univ  x used types",
]
for k, (a, gain, cum) in enumerate(steps, 1):
    lines.append("  %-2d %-12s %-29s %8d  %10d  %10.1f%%  %9.1f" % (
        k, a, labels.get(a, "")[:29], gain, cum,
        100*cum/len(types_universe), cum/max(1, len(used_any))))
lines.append("  all %d anchors: %d classes (%.1f%% of class universe)" % (
    len(anchors_all), len(closure_types), 100*len(closure_types)/len(types_universe)))
lines.append("  remaining %d anchors add %d classes" % (len(anchors_all) - 1, len(closure_types) - len(cl[steps[0][0]]) if steps else 0))
os.makedirs("out", exist_ok=True)
with open("out/wd_closure_anchor_queries.tsv", "w", newline='', encoding="utf-8") as f:
    w = csv.writer(f, delimiter='\t')
    w.writerow(["k", "anchor_qid", "anchor_label", "added_classes", "cumulative_classes", "example_query"])
    for k, (a, gain, cum) in enumerate(steps, 1):
        w.writerow([k, a, labels.get(a, ""), gain, cum, example[a]])
txt = "\n".join(lines)
open("out/wd_closure_bound_summary.txt", "w", encoding="utf-8").write(txt + "\n")
print("\n" + txt)
