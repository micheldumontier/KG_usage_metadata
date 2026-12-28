"""Class-position vs. value-position usage of Bio2RDF types (row of tab:generality).

A used type is a type of the canonical 26-subgraph schema (350 types) that a valid query
references as the subject or object of a triple pattern (as in the coverage pipeline). It is
used in class position when it is the object of rdf:type / rdfs:subClassOf (property paths
included), or the subject of rdfs:subClassOf when the path starts with it (definition in
sec:used); otherwise it is used only in value position. Counts are per unique query.

Run (repo root):
    python KG-Usage-analysis/bio2rdf_classvalue.py <bio2rdf 2019 log.csv> [organic|robotic]
Input: the Bio2RDF 2019 log; schema generated-usage-metadata/bio2rdf-schema/schema_elements_26subgraphs.csv;
worker ~/.local/sparqljs-worker/classvalue_worker_dbo.js (BASEIRI=http://bio2rdf.org/).
Output: console summary; out/bio2rdf_classpos_<agent>2019_used.csv
(type, unique queries referencing it, unique queries using it in class position).
"""
import csv, sys, json, os, subprocess, tempfile, importlib.util
csv.field_size_limit(min(sys.maxsize, 2**31 - 1))
spec = importlib.util.spec_from_file_location("pv", "Schema-coverage-method/sparql_log_preprocess.py")
pv = importlib.util.module_from_spec(spec); spec.loader.exec_module(pv)
NODE = os.path.expanduser("~/.local/bin/node")
CVW = os.path.expanduser("~/.local/sparqljs-worker/classvalue_worker_dbo.js")
SCHEMA = "generated-usage-metadata/bio2rdf-schema/schema_elements_26subgraphs.csv"

def parallel(prepped, nw=14):
    env = dict(os.environ, BASEIRI="http://bio2rdf.org/")
    chunks = [prepped[i::nw] for i in range(nw)]; procs = []
    for ch in chunks:
        ti = tempfile.NamedTemporaryFile('w', suffix='.nd', delete=False, encoding='utf-8')
        for x in ch: ti.write(json.dumps(x) + "\n")
        ti.close(); to = ti.name + ".o"
        procs.append((subprocess.Popen([NODE, CVW], stdin=open(ti.name), stdout=open(to, 'w'), env=env), ti.name, to))
    out = [None] * len(prepped)                     # restore the original order (strided chunks)
    for i, (p, ti, to) in enumerate(procs):
        p.wait()
        for j, l in enumerate(open(to, encoding='utf-8', errors='replace')):
            out[i + j * nw] = json.loads(l)
        os.remove(ti); os.remove(to)
    return out

log = sys.argv[1]
agent = sys.argv[2] if len(sys.argv) > 2 else "organic"
types, _preds = pv.load_schema(SCHEMA)
counts, stats = pv.stream_unique(log, agent, False)
qs = list(counts)
print(f"{agent}: {stats['records']:,} records, {len(qs):,} unique queries; parsing...", flush=True)
res = parallel([pv.add_prefixes(q, False) for q in qs])
valid = sum(1 for r in res if r and r.get("v"))
uq_any, uq_cls = {}, {}
for r in res:
    if not r or not r.get("v"): continue
    for e in set(r["ents"]) & types: uq_any[e] = uq_any.get(e, 0) + 1
    for e in set(r["cls"]) & types: uq_cls[e] = uq_cls.get(e, 0) + 1
used = set(uq_any) | set(uq_cls)
cls_used = set(uq_cls)
val_only = used - cls_used
print(f"valid unique queries: {valid:,} (failed {len(qs) - valid:,})")
print(f"used types: {len(used)} of {len(types)}")
print(f"class position at least once: {len(cls_used)} ({100 * len(cls_used) / len(used):.1f}%)")
print(f"value position only: {len(val_only)} ({100 * len(val_only) / len(used):.1f}%)")
for e in sorted(val_only, key=lambda e: -uq_any.get(e, 0)):
    print(f"  value-only: {e}  ({uq_any.get(e, 0)} queries)")
os.makedirs("out", exist_ok=True)
fn = f"out/bio2rdf_classpos_{agent}2019_used.csv"
with open(fn, "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f); w.writerow(["type", "unique_queries", "unique_queries_class_position"])
    for e in sorted(used): w.writerow([e, uq_any.get(e, 0), uq_cls.get(e, 0)])
print(f"wrote {fn}")
