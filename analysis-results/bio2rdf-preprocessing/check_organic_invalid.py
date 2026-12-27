"""Why do unique organic queries of the Bio2RDF 2019 log fail to parse? (§4.2 paragraph on
invalid queries, tab:2 organic row: 4,439 failed of 12,579 unique.)

Parses the unique organic queries with sparqljs exactly as sparql_log_preprocess.py does and
sorts each failed query into one category:
  sparql_path  the text is only "/sparql"
  no_sparql    does not start with a SPARQL form (PREFIX, BASE, DEFINE (Virtuoso pragma), SELECT, ASK, CONSTRUCT,
               DESCRIBE, INSERT, DELETE, WITH, LOAD, CLEAR, DROP, CREATE, ADD, MOVE, COPY,
               after leading comments), i.e. plain text such as web spam
  virtuoso_define  starts with a Virtuoso DEFINE pragma (not SPARQL 1.1)
  syntax       starts like SPARQL otherwise: a SPARQL query with a syntax error
The categories use the first word only, so they are approximate (e.g. spam text that begins
with "With" counts as syntax). Counts are unique queries and log entries, with examples.

Run from the repository root (server; needs Node and the sparqljs worker):
  python3 analysis-results/bio2rdf-preprocessing/check_organic_invalid.py <bio2rdf 2019 log.csv>
Output: console (saved as analysis-results/bio2rdf-preprocessing/check_organic_invalid.log)
"""
import sys, re, importlib.util
from collections import Counter, defaultdict
spec = importlib.util.spec_from_file_location("pv", "Schema-coverage-method/sparql_log_preprocess.py")
pv = importlib.util.module_from_spec(spec); spec.loader.exec_module(pv)

START = re.compile(r"^\s*(?:#[^\n]*\n\s*)*(prefix|base|define|select|ask|construct|describe|insert|"
                   r"delete|with|load|clear|drop|create|add|move|copy)\b", re.I)

counts, stats = pv.stream_unique(sys.argv[1], "organic", False)
items = list(counts.items())
res = pv.parse_batch_sparqljs(items, "out")
uq, ent, ex = Counter(), Counter(), defaultdict(list)
for (q, n), (ok, *_r) in zip(items, res):
    if ok:
        cat = "valid"
    elif q.strip() == "/sparql":
        cat = "sparql_path"
    elif not START.search(q):
        cat = "no_sparql"
    elif START.search(q).group(1).lower() == "define":
        cat = "virtuoso_define"
    else:
        cat = "syntax"
    uq[cat] += 1; ent[cat] += n
    if cat != "valid" and len(ex[cat]) < 6:
        ex[cat].append(" ".join(q.split())[:160])
print(f"organic unique {len(items):,}, entries {sum(counts.values()):,}")
for c in ["valid", "sparql_path", "no_sparql", "virtuoso_define", "syntax"]:
    print(f"{c:16s} unique {uq[c]:6,}  entries {ent[c]:7,}")
print(f"failed total unique {len(items) - uq['valid']:,} (tab:2: 4,439)")
for c in ["sparql_path", "no_sparql", "virtuoso_define", "syntax"]:
    print(f"\n[{c}] examples")
    for e in ex[c]: print("  ", e)
