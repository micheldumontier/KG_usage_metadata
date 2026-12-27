"""Count entries of the Bio2RDF 2019 log that contain no SPARQL query (§3.1 text).

For every readable row (4 columns), the query is cleaned as in sparql_log_preprocess.py and
classified as empty, or as containing no SPARQL keyword (SELECT, ASK, CONSTRUCT, DESCRIBE,
INSERT, DELETE, LOAD, CLEAR, DROP, CREATE). Counts are per log entry, by agent class, with
up to 15 examples.

Run from the repository root (on the server, where the log is):
  python3 analysis-results/bio2rdf-preprocessing/check_non_sparql_rows.py <bio2rdf 2019 log.csv>
Output: console (saved as analysis-results/bio2rdf-preprocessing/check_non_sparql_rows.log)
"""
import sys, csv, re, importlib.util
from collections import Counter
spec = importlib.util.spec_from_file_location("pv", "Schema-coverage-method/sparql_log_preprocess.py")
pv = importlib.util.module_from_spec(spec); spec.loader.exec_module(pv)
csv.field_size_limit(2**31 - 1)
KW = re.compile(r"\b(select|ask|construct|describe|insert|delete|load|clear|drop|create)\b", re.I)
rows = mal = 0; empty = Counter(); nokw = Counter(); ex = []
with open(sys.argv[1], newline="", encoding="utf-8", errors="replace") as f:
    r = csv.reader(l.replace("\x00", "") for l in f); next(r)
    for row in r:
        if len(row) != 4: mal += 1; continue
        rows += 1
        q, _, agent, _ = row
        cls = pv.classify_agent(agent, False)
        c = pv.clean(q)
        if not c.strip(): empty[cls] += 1
        elif not KW.search(c):
            nokw[cls] += 1
            if len(ex) < 15: ex.append(q[:150])
print("rows", rows, "malformed", mal)
print("empty query after cleaning", sum(empty.values()), dict(empty))
print("no SPARQL keyword", sum(nokw.values()), dict(nokw))
print("both", sum(empty.values()) + sum(nokw.values()))
for e in ex: print("  EX:", e)
