"""Schema-version check for Bio2RDF All log2013 (LSQ): coverage against the 2024 endpoint schema and
against the schemas of Bio2RDF Release 2 and Release 3, for the whole log and split by release period.

The LSQ log (columns text,timeStamp) has one row per execution and no user agent, so this check uses
all queries. Parsing and element counting are those of the main pipeline
(Schema-coverage-method/sparql_log_preprocess.py: clean() before deduplication, sparqljs worker,
no Virtuoso rewrite; a type counts when its IRI occurs as subject or object, a predicate when it
occurs in predicate position). The whole-log rows against the 2024 schemas must therefore equal the
main pipeline (run 21: 1,519,680 unique, 1,517,160 valid; 313 elements, 79.24% of the 17-subgraph
schema).

Periods (by execution timestamp; a unique query counts in every period in which it was executed):
  all        2013-05-05 to 2014-09-28, the whole log
  release2   before 2014-07-01  (Release 3 was published in July 2014; the exact day is not known)
  release3   from 2014-08-01    (July 2014 is left out as the transition month)

Schemas (distinct IRIs; an IRI listed both as type and as predicate counts once in the total):
  2024-17    generated-usage-metadata/bio2rdf-schema/schema_elements_17subgraphs.csv (paper's schema
             for All log2013)
  2024-26    generated-usage-metadata/bio2rdf-schema/schema_elements_26subgraphs.csv
  release2   generated-usage-metadata/bio2rdf-schema-release2/r2_{types,predicates}.txt
  release3   generated-usage-metadata/bio2rdf-schema-release3/r3_{types,predicates}.txt
The release schemas come from the per-dataset statistics files (has_type, has_predicate) and use a
broader definition than the 2024 schemas (all predicates, not only predicates that link two
vocabulary types), so their coverage percentages are not directly comparable with the 2024 ones.

Reported per period and schema:
  used types, used predicates, used elements (distinct), coverage = used / schema size
  referenced vocabulary present = share of the distinct Bio2RDF vocabulary IRIs referenced by valid
  queries (http://bio2rdf.org/<dataset>_vocabulary:..., excluding :Resource and dataset_vocabulary)
  that are elements of the schema. This share does not depend on schema size and shows how well a
  schema version matches the vocabulary the queries use.

Run from the repository root (server; needs Node and the sparqljs worker; about as long as run 21):
  python3 KG-Usage-analysis/bio2rdf2013_release_check.py <bio2rdf_23_lsq.csv>
Output: console (save as analysis-results/bio2rdf-release-check/bio2rdf2013_release_check.log)
"""
import csv, re, sys, importlib.util
from collections import defaultdict

spec = importlib.util.spec_from_file_location("pv", "Schema-coverage-method/sparql_log_preprocess.py")
pv = importlib.util.module_from_spec(spec); spec.loader.exec_module(pv)
csv.field_size_limit(min(sys.maxsize, 2**31 - 1))

LOG = sys.argv[1]
R2_END, R3_START = "2014-07-01", "2014-08-01"
G = "generated-usage-metadata/"
VOC = re.compile(r'^http://bio2rdf\.org/([A-Za-z0-9_.\-]+)_vocabulary:(.+)$')

def txt(path):
    return {l.strip() for l in open(path, encoding="utf-8") if l.strip()}

SCHEMAS = {}
for name, path in (("2024-17", G + "bio2rdf-schema/schema_elements_17subgraphs.csv"),
                   ("2024-26", G + "bio2rdf-schema/schema_elements_26subgraphs.csv")):
    SCHEMAS[name] = pv.load_schema(path)
SCHEMAS["release2"] = (txt(G + "bio2rdf-schema-release2/r2_types.txt"),
                       txt(G + "bio2rdf-schema-release2/r2_predicates.txt"))
SCHEMAS["release3"] = (txt(G + "bio2rdf-schema-release3/r3_types.txt"),
                       txt(G + "bio2rdf-schema-release3/r3_predicates.txt"))

# ---- 1. read the log: unique cleaned queries and the periods in which each was executed --------
periods = defaultdict(set)              # cleaned query -> {"all", "release2", "release3"}
entries = defaultdict(int)              # period -> executions
rows = malformed = 0
with open(LOG, newline='', encoding='utf-8', errors='replace') as f:
    reader = csv.reader(line.replace('\x00', '') for line in f)
    header = [h.strip() for h in next(reader)]
    assert header == ["text", "timeStamp"], header
    for row in reader:
        if len(row) != 2:
            malformed += 1; continue
        rows += 1
        q, day = pv.clean(row[0]), row[1][:10]
        p = periods[q]
        p.add("all"); entries["all"] += 1
        if day < R2_END:
            p.add("release2"); entries["release2"] += 1
        elif day >= R3_START:
            p.add("release3"); entries["release3"] += 1
print(f"rows {rows:,}, malformed {malformed:,}, unique {len(periods):,}")

# ---- 2. parse once ----------------------------------------------------------------------------
items = [(q, 1) for q in periods]
res = pv.parse_batch_sparqljs(items, "out")

# ---- 3. per period and schema -----------------------------------------------------------------
PER = ("all", "release2", "release3")
uniq = {p: 0 for p in PER}; valid = {p: 0 for p in PER}
iris_by = {p: set() for p in PER}; preds_by = {p: set() for p in PER}
for (q, _n), (ok, iris, preds, _path, _c) in zip(items, res):
    for p in periods[q]:
        uniq[p] += 1
        if ok:
            valid[p] += 1
            iris_by[p] |= iris; preds_by[p] |= preds

for p in PER:
    ref = {i for i in iris_by[p] | preds_by[p]
           if (m := VOC.match(i)) and m.group(1) != "dataset" and m.group(2) != "Resource"}
    print(f"\n=== period {p}: {entries[p]:,} entries, {uniq[p]:,} unique, {valid[p]:,} valid; "
          f"{len(ref):,} distinct vocabulary IRIs referenced")
    print(f"  {'schema':9s} {'types':>6s} {'preds':>6s} {'size':>6s} | {'used T':>6s} {'used P':>6s} "
          f"{'used':>6s} {'coverage':>8s} | ref. vocabulary present")
    for name, (T, P) in SCHEMAS.items():
        S = T | P
        ut, up = iris_by[p] & T, preds_by[p] & P
        used = ut | up
        present = len(ref & S)
        print(f"  {name:9s} {len(T):>6,} {len(P):>6,} {len(S):>6,} | {len(ut):>6,} {len(up):>6,} "
              f"{len(used):>6,} {100*len(used)/len(S):>7.2f}% | {present:,}/{len(ref):,} "
              f"({100*present/len(ref):.1f}%)" if ref else "")
