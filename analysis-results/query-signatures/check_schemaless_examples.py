"""Which kinds of query make up the schema-less part of Bio2RDF organic log2019?
(Composition paragraph in sec:bio2rdfresults.)

Uses template_linkage.py's definitions: valid unique organic queries; schema-less = no schema
predicate and no schema type in class position (2024 schema, 350 types + 191 predicates).
Counts the schema-less queries in each pattern the paper names, and prints the most frequent
schema-less query texts.

Run from the repository root (server; needs Node and template_worker.js):
  python3 analysis-results/query-signatures/check_schemaless_examples.py <bio2rdf 2019 log.csv>
Output: console (saved as analysis-results/query-signatures/check_schemaless_examples.log)
"""
import sys, re, importlib.util
from collections import Counter

spec = importlib.util.spec_from_file_location("tl", "KG-Usage-analysis/template_linkage.py")
tl = importlib.util.module_from_spec(spec); spec.loader.exec_module(tl)
tl.BIO2RDF_LOG = sys.argv[1]
cfg = tl.CONFIG["bio2rdf"]

PATTERNS = {
    "default sample ([] a ?Concept)": re.compile(r"\[\s*\]\s+a\s+\?Concept", re.I),
    "liveness (?s ?p ?o, LIMIT 1)": re.compile(r"\?s\s+\?p\s+\?o.*limit\s+1\b", re.I | re.S),
    "Virtuoso OPTION(RVR/BREAKUP)": re.compile(r"option\s*\(\s*(rvr|breakup)", re.I),
    "no-such-* IRIs": re.compile(r"no-such-", re.I),
    "label lookup (rdfs:label)": re.compile(r"rdfs:label|rdf-schema#label", re.I),
}

queries, _ = tl.load_queries("bio2rdf")
res = tl.extract([q for q, _ in queries], cfg["base"], cfg["typeprops"])
valid = schemaless = 0
pat_u, pat_e = Counter(), Counter()
texts = Counter()
for (q, n), r in zip(queries, res):
    if not r or not r.get("v"):
        continue
    valid += 1
    if any(cfg["pred_ok"](p) for p in r["preds"]) or any(cfg["class_ok"](c) for c in r["classes"]):
        continue
    schemaless += 1
    texts[" ".join(q.split())[:160]] += n
    for name, rx in PATTERNS.items():
        if rx.search(q):
            pat_u[name] += 1; pat_e[name] += n
print(f"valid unique organic: {valid:,}; schema-less: {schemaless:,} ({100 * schemaless / valid:.1f}%)")
print("schema-less queries matching each pattern (a query can match several):")
for name in PATTERNS:
    print(f"  {name:34s} unique {pat_u[name]:6,}  entries {pat_e[name]:7,}")
print("\n20 most frequent schema-less query texts (entries):")
for t, n in texts.most_common(20):
    print(f"  {n:6,}  {t}")
