"""Share of valid unique Wikidata organic queries that use property paths (sec:Explicit_result).

For each log: unique cleaned queries, valid queries (sparqljs), queries with any property
path, and queries with a * or + path (transitive traversal). Same cleaning and prefixes as
wd_closure_bound.py, so the valid counts must equal tab:2 (int1 88,491; int7 185,443).

Run (repo root):
    python KG-Usage-analysis/wd_property_paths.py
Input: data/logs/wikidata/int1_2017_organic.tsv.gz (Wikidata organic-int1 log2017),
       data/logs/wikidata/int7_2018_organic.tsv.gz (Wikidata organic-int7 log2018);
       worker ~/.local/sparqljs-worker/pathcount_worker.js.
Output: console (save as analysis-results/wikidata-closure/wd_property_paths.log).
"""
import csv, sys, json, os, gzip, subprocess, tempfile, urllib.parse, importlib.util
csv.field_size_limit(min(sys.maxsize, 2**31 - 1))
spec = importlib.util.spec_from_file_location("pv", "Schema-coverage-method/sparql_log_preprocess.py")
pv = importlib.util.module_from_spec(spec); spec.loader.exec_module(pv)
NODE = os.path.expanduser("~/.local/bin/node")
PCW = os.path.expanduser("~/.local/sparqljs-worker/pathcount_worker.js")
WD = "data/logs/wikidata"
LOGS = [("Wikidata organic-int1 log2017", f"{WD}/int1_2017_organic.tsv.gz"),
        ("Wikidata organic-int7 log2018", f"{WD}/int7_2018_organic.tsv.gz")]

def wclean(q): return pv.normalize_ws(pv.HTTP_TAIL.sub('', urllib.parse.unquote_plus(q)))

def parallel(prepped, nw=14):
    chunks = [prepped[i::nw] for i in range(nw)]; procs = []
    for ch in chunks:
        ti = tempfile.NamedTemporaryFile('w', suffix='.nd', delete=False, encoding='utf-8')
        for x in ch: ti.write(json.dumps(x) + "\n")
        ti.close(); to = ti.name + ".o"
        procs.append((subprocess.Popen([NODE, PCW], stdin=open(ti.name), stdout=open(to, 'w')), ti.name, to))
    out = [None] * len(prepped)
    for i, (p, ti, to) in enumerate(procs):
        p.wait()
        for j, l in enumerate(open(to, encoding='utf-8', errors='replace')):
            out[i + j * nw] = json.loads(l)
        os.remove(ti); os.remove(to)
    return out

for name, path in LOGS:
    seen = set()
    with gzip.open(path, 'rt', encoding='utf-8', errors='replace') as f:
        r = csv.reader(f, delimiter='\t'); h = next(r); qi = h.index('anonymizedQuery')
        for row in r:
            if len(row) > qi: seen.add(wclean(row[qi]))
    qs = list(seen)
    res = parallel([pv.add_prefixes(q, False) for q in qs])
    valid = sum(1 for r in res if r and r["v"])
    anyp = sum(1 for r in res if r and r["v"] and r["any"])
    star = sum(1 for r in res if r and r["v"] and r["star"])
    print(f"{name}: unique {len(qs):,}, valid {valid:,}")
    print(f"  any property path : {anyp:,} ({100 * anyp / valid:.1f}% of valid)")
    print(f"  * or + path       : {star:,} ({100 * star / valid:.1f}% of valid)", flush=True)
