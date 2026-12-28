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
  release3-rule  Release 3 built with the rule of the 2024 schema: r3_types.txt and
             r3_predicates_linking_types.txt (only predicates that link two Release 3 types)
The release schemas come from the per-dataset statistics files (KG-Schema-extractors/
bio2rdf_release_schema.py). release2 and release3 contain all predicates, not only predicates that
link two vocabulary types, so their coverage is not comparable with the 2024 schemas. release3-rule
is built with the same rule as the 2024 schemas; for the release3 period it gives the coverage
against the schema served at the time (the robustness check in the paper). Release 2 cannot be
built with that rule: its statistics files list too few class-predicate-class patterns.

Reported per period and schema:
  used types, used predicates, used elements (distinct), coverage = used / schema size
  referenced vocabulary present, by role (the measure used in the text):
    types  = distinct Bio2RDF vocabulary IRIs (http://bio2rdf.org/<dataset>_vocabulary:..., excluding
             :Resource and the dataset/bio2rdf.dataset vocabularies) that occur as subject or object
             in valid queries, and the share of them that are types of the schema;
    preds  = the same for IRIs in predicate position and the predicates of the schema.
  any role = the earlier role-free measure (IRI in any position, present as type or predicate);
             kept only to check that a rerun from the saved parse results reproduces run 44.
Missing vocabulary (release2 period vs. release2 schema, release3 period vs. release3 schema):
  per dataset, the referenced vocabulary IRIs that are not in the schema of that release, the
  number of valid unique queries that reference at least one of them, and whether the release
  has any element of that dataset at all. Full list in out/bio2rdf2013_release_missing.csv.

Parse results are saved in out/bio2rdf2013_lsq_parsed.jsonl.gz, one line per unique cleaned query:
  "q" query text, "n" executions per period {"release2", "july", "release3"}, "v" valid,
  "iris" subject/object IRIs, "preds" predicate IRIs (sparqljs worker output).
If that file exists, the script reads it instead of the log and does not parse again (minutes
instead of hours; the log argument is then not needed). Delete it to force a new parse.

Run from the repository root (server; the first run needs Node and the sparqljs worker and takes
about as long as run 21):
  python3 KG-Usage-analysis/bio2rdf2013_release_check.py <bio2rdf_23_lsq.csv>
Output: console (save as analysis-results/bio2rdf-release-check/bio2rdf2013_release_check.log),
out/bio2rdf2013_release_missing.csv, out/bio2rdf2013_lsq_parsed.jsonl.gz (kept on the server).
"""
import csv, re, sys, os, gzip, json, importlib.util
from collections import defaultdict

spec = importlib.util.spec_from_file_location("pv", "Schema-coverage-method/sparql_log_preprocess.py")
pv = importlib.util.module_from_spec(spec); spec.loader.exec_module(pv)
csv.field_size_limit(min(sys.maxsize, 2**31 - 1))

R2_END, R3_START = "2014-07-01", "2014-08-01"
G = "generated-usage-metadata/"
CACHE = "out/bio2rdf2013_lsq_parsed.jsonl.gz"
MISSING = "out/bio2rdf2013_release_missing.csv"
VOC = re.compile(r'^http://bio2rdf\.org/([A-Za-z0-9_.\-]+)_vocabulary:(.+)$')

def txt(path):
    return {l.strip() for l in open(path, encoding="utf-8") if l.strip()}

def vocab(iris):
    """Bio2RDF vocabulary IRIs, without :Resource and the dataset description vocabularies."""
    out = set()
    for i in iris:
        m = VOC.match(i)
        if m and m.group(1) not in ("dataset", "bio2rdf.dataset") and m.group(2) != "Resource":
            out.add(i)
    return out

def ds(iri):
    return VOC.match(iri).group(1)

SCHEMAS = {}
for name, path in (("2024-17", G + "bio2rdf-schema/schema_elements_17subgraphs.csv"),
                   ("2024-26", G + "bio2rdf-schema/schema_elements_26subgraphs.csv")):
    SCHEMAS[name] = pv.load_schema(path)
SCHEMAS["release2"] = (txt(G + "bio2rdf-schema-release2/r2_types.txt"),
                       txt(G + "bio2rdf-schema-release2/r2_predicates.txt"))
SCHEMAS["release3"] = (txt(G + "bio2rdf-schema-release3/r3_types.txt"),
                       txt(G + "bio2rdf-schema-release3/r3_predicates.txt"))
SCHEMAS["release3-rule"] = (SCHEMAS["release3"][0],
                            txt(G + "bio2rdf-schema-release3/r3_predicates_linking_types.txt"))

# ---- 1. parse results: from the saved file, or read the log and parse once -------------------
os.makedirs("out", exist_ok=True)
qs, n_by, res = [], [], []
if os.path.exists(CACHE):
    for line in gzip.open(CACHE, "rt", encoding="utf-8"):
        d = json.loads(line)
        qs.append(d["q"]); n_by.append(d["n"])
        res.append((d["v"], set(d["iris"]), set(d["preds"])))
    print(f"read saved parse results {CACHE}: {len(qs):,} unique queries (log not read)")
else:
    if len(sys.argv) < 2:
        sys.exit(f"{CACHE} not found: give the LSQ log (bio2rdf_23_lsq.csv) as argument")
    counts = defaultdict(lambda: {"release2": 0, "july": 0, "release3": 0})
    rows = malformed = 0
    with open(sys.argv[1], newline='', encoding='utf-8', errors='replace') as f:
        reader = csv.reader(line.replace('\x00', '') for line in f)
        header = [h.strip() for h in next(reader)]
        assert header == ["text", "timeStamp"], header
        for row in reader:
            if len(row) != 2:
                malformed += 1; continue
            rows += 1
            day = row[1][:10]
            key = "release2" if day < R2_END else ("release3" if day >= R3_START else "july")
            counts[pv.clean(row[0])][key] += 1
    print(f"rows {rows:,}, malformed {malformed:,}, unique {len(counts):,}")
    qs = list(counts); n_by = [counts[q] for q in qs]
    parsed = pv.parse_batch_sparqljs([(q, 1) for q in qs], "out")
    res = [(ok, iris, preds) for ok, iris, preds, _path, _c in parsed]
    with gzip.open(CACHE + ".tmp", "wt", encoding="utf-8") as f:
        for q, n, (ok, iris, preds) in zip(qs, n_by, res):
            f.write(json.dumps({"q": q, "n": n, "v": ok,
                                "iris": sorted(iris), "preds": sorted(preds)}) + "\n")
    os.replace(CACHE + ".tmp", CACHE)
    print(f"saved parse results -> {CACHE}")

# ---- 2. per period: unique and valid queries, referenced IRIs by role ------------------------
PER = ("all", "release2", "release3")
def in_period(n, p):
    return sum(n.values()) > 0 if p == "all" else n[p] > 0

entries = {p: 0 for p in PER}; uniq = {p: 0 for p in PER}; valid = {p: 0 for p in PER}
iris_by = {p: set() for p in PER}; preds_by = {p: set() for p in PER}
# vocabulary IRI -> number of valid unique queries referencing it, per period and role
qcount = {p: {"type": defaultdict(int), "pred": defaultdict(int)} for p in PER}
for n, (ok, iris, preds) in zip(n_by, res):
    vt, vp = (vocab(iris), vocab(preds)) if ok else (set(), set())
    for p in PER:
        if not in_period(n, p):
            continue
        entries[p] += sum(n.values()) if p == "all" else n[p]
        uniq[p] += 1
        if ok:
            valid[p] += 1
            iris_by[p] |= iris; preds_by[p] |= preds
            for i in vt: qcount[p]["type"][i] += 1
            for i in vp: qcount[p]["pred"][i] += 1

def share(a, b):
    return f"{a:,}/{b:,} ({100*a/b:.1f}%)" if b else "-"

for p in PER:
    rt, rp = set(qcount[p]["type"]), set(qcount[p]["pred"])
    ref_any = rt | rp
    print(f"\n=== period {p}: {entries[p]:,} entries, {uniq[p]:,} unique, {valid[p]:,} valid; "
          f"vocabulary IRIs referenced: {len(rt):,} as subject/object, {len(rp):,} as predicate, "
          f"{len(ref_any):,} in any role")
    print(f"  {'schema':13s} {'types':>6s} {'preds':>6s} {'size':>6s} | {'used T':>6s} {'used P':>6s} "
          f"{'used':>6s} {'coverage':>8s} | referenced present: {'types':>18s} {'preds':>18s} "
          f"{'any role':>18s}")
    for name, (T, P) in SCHEMAS.items():
        S = T | P
        ut, up = iris_by[p] & T, preds_by[p] & P
        used = ut | up
        print(f"  {name:13s} {len(T):>6,} {len(P):>6,} {len(S):>6,} | {len(ut):>6,} {len(up):>6,} "
              f"{len(used):>6,} {100*len(used)/len(S):>7.2f}% |                     "
              f"{share(len(rt & T), len(rt)):>18s} {share(len(rp & P), len(rp)):>18s} "
              f"{share(len(ref_any & S), len(ref_any)):>18s}")

# ---- 3. missing vocabulary per dataset (each release period against its own release) ---------
with open(MISSING, "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["period", "schema", "dataset", "iri", "role", "valid_unique_queries"])
    for p, name in (("release2", "release2"), ("release3", "release3")):
        T, P = SCHEMAS[name]
        S = T | P
        in_schema = {ds(i) for i in S if VOC.match(i)}
        miss = [(i, r, c) for r, el in (("type", T), ("pred", P))
                for i, c in qcount[p][r].items() if i not in el]
        for i, r, c in sorted(miss, key=lambda x: (ds(x[0]), -x[2], x[0])):
            w.writerow([p, name, ds(i), i, r, c])
        # valid unique queries per dataset that reference at least one missing IRI
        missing_set = {(i, r) for i, r, _ in miss}
        qs_by_ds = defaultdict(int); qs_any = 0
        for n, (ok, iris, preds) in zip(n_by, res):
            if not ok or not in_period(n, p):
                continue
            hit = {ds(i) for i in vocab(iris) if (i, "type") in missing_set} | \
                  {ds(i) for i in vocab(preds) if (i, "pred") in missing_set}
            for d in hit: qs_by_ds[d] += 1
            qs_any += bool(hit)
        iris_by_ds = defaultdict(int)
        for i, _r, _c in miss: iris_by_ds[ds(i)] += 1
        print(f"\n=== missing vocabulary: period {p} vs. schema {name}: {len(miss):,} referenced "
              f"(IRI, role) pairs not in the schema, used by {qs_any:,} of {valid[p]:,} valid unique "
              f"queries ({100*qs_any/max(1, valid[p]):.1f}%)")
        print(f"  {'dataset':22s} {'in release':>10s} {'missing IRIs':>12s} {'queries':>9s}  "
              f"most used missing IRIs (queries)")
        for d in sorted(iris_by_ds, key=lambda d: -qs_by_ds[d]):
            top = sorted(((i, c) for i, _r, c in miss if ds(i) == d), key=lambda x: -x[1])[:3]
            tops = "; ".join(f"{i.split('_vocabulary:', 1)[1]} ({c:,})" for i, c in top)
            print(f"  {d:22s} {'yes' if d in in_schema else 'no':>10s} {iris_by_ds[d]:>12,} "
                  f"{qs_by_ds[d]:>9,}  {tops}")
print(f"\nmissing IRIs per period, role and dataset -> {MISSING}")
