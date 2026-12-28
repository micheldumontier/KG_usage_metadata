"""Two checks on the Bio2RDF 2019 log for sec:s4.3 (organic and robotic unique queries).

1. Virtuoso-specific features: number and share of unique queries containing bif:contains,
   an OPTION(...) clause, or LIKE.
2. Parser agreement: validity of every unique query under sparqljs (the parser of tab:2),
   RDFLib and pyoxigraph, and the share of queries on which each pair of parsers agrees.
   pyoxigraph cannot assess queries with SERVICE (it would federate); those are left out of
   the pairs that involve pyoxigraph and counted separately.
Queries are cleaned and given prefixes as in sparql_log_preprocess.py (no --virtuoso), so the
sparqljs valid counts must equal tab:2 (organic 8,140; robotic 1,033,078).

Run (repo root, on the server; needs rdflib and pyoxigraph):
    python KG-Usage-analysis/bio2rdf_parser_checks.py <bio2rdf_sparql_logs_processed_01-2019_to_07-2021.csv> [processes]
Output: console (save as analysis-results/bio2rdf-preprocessing/bio2rdf_parser_checks.log).
"""
import sys, os, re, tempfile, importlib.util
from multiprocessing import Pool
spec = importlib.util.spec_from_file_location("pv", "Schema-coverage-method/sparql_log_preprocess.py")
pv = importlib.util.module_from_spec(spec); spec.loader.exec_module(pv)

FEATURES = {"bif:contains": re.compile(r"bif:contains", re.I),
            "OPTION(...)": re.compile(r"\bOPTION\s*\(", re.I),
            "LIKE": re.compile(r"\bLIKE\b", re.I)}

def rdflib_valid(q): return pv.extract_rdflib(pv.add_prefixes(q, False))[0]
def oxi_valid(q): return pv.extract_pyoxigraph(pv.add_prefixes(q, False))[0]

def sparqljs_valid(qs, chunk=50000):
    out = []
    with tempfile.TemporaryDirectory() as d:
        for i in range(0, len(qs), chunk):
            out += [r[0] for r in pv.parse_batch_sparqljs([(q, 1) for q in qs[i:i + chunk]], d)]
    return out

if __name__ == "__main__":
    log = sys.argv[1]
    nproc = int(sys.argv[2]) if len(sys.argv) > 2 else 14
    for agent in ("organic", "robotic"):
        counts, _ = pv.stream_unique(log, agent, False)
        qs = list(counts); n = len(qs)
        print(f"\n== {agent}: {n:,} unique queries", flush=True)
        for name, rx in FEATURES.items():
            k = sum(1 for q in qs if rx.search(q))
            print(f"  {name:13s}: {k:,} ({100 * k / n:.2f}% of unique)")
        sj = sparqljs_valid(qs)
        with Pool(nproc) as p:
            rl = p.map(rdflib_valid, qs, chunksize=200)
            ox = p.map(oxi_valid, qs, chunksize=200)
        print(f"  valid: sparqljs {sum(sj):,}, rdflib {sum(1 for v in rl if v):,}, "
              f"pyoxigraph {sum(1 for v in ox if v):,} (not assessed, SERVICE: {sum(1 for v in ox if v is None):,})")
        def agree(a, b):
            pairs = [(x, y) for x, y in zip(a, b) if x is not None and y is not None]
            return sum(1 for x, y in pairs if bool(x) == bool(y)), len(pairs)
        for lab, a, b in (("sparqljs-rdflib", sj, rl), ("sparqljs-pyoxigraph", sj, ox), ("rdflib-pyoxigraph", rl, ox)):
            k, m = agree(a, b)
            print(f"  agreement {lab:20s}: {k:,} of {m:,} ({100 * k / m:.2f}%)", flush=True)
