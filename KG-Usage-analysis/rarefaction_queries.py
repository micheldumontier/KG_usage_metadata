"""Query-based rarefaction: organic vs. robotic schema coverage at an equal number of queries.

Complements the occurrence-based rarefaction (rarefaction_size_control.py, rarefaction_ci.py).
Here the sampling unit is a valid unique query: the robotic log is subsampled, without
replacement, to as many queries as the organic log has, and the number of distinct schema
elements in the subsample is compared with the organic log's.

Two variants per KG:
  all queries     m = organic valid unique queries, drawn from all robotic valid unique queries
                  (queries without any schema element are part of the sample);
  schema-bearing  m = organic schema-bearing queries, drawn from robotic schema-bearing queries
                  only (queries that reference at least one schema element, coverage definition).
For each variant: the exact expected number of distinct elements (hypergeometric formula over
queries) and a Monte Carlo sampling interval (R = 400 subsamples, median and 2.5/97.5
percentiles of the robotic-to-organic coverage ratio; seed as in rarefaction_ci.py).

Input: per-query element sets written with --dump-sets:
  Bio2RDF:  Schema-coverage-method/sparql_log_preprocess.py ... --dump-sets out/bio2rdf2019_<agent>_querysets.tsv.gz
  Wikidata: KG-Usage-analysis/wd_coverage.py organic2017|robotic2017 --dump-sets  -> out/wd_<src>_querysets.tsv.gz
The element counts in these files must equal the released *_combined_schema_elements.csv files
(checked below).

Run (repo root):  python KG-Usage-analysis/rarefaction_queries.py
Output: console (saved as analysis-results/rarefaction/rarefaction_queries.log).
"""
import gzip, math, sys, os
import numpy as np

R, SEED = 400, 20260612
G = "generated-usage-metadata/"
PAIRS = [
    ("Bio2RDF 2019", 541,
     "out/bio2rdf2019_organic_querysets.tsv.gz", "out/bio2rdf2019_robotic_querysets.tsv.gz",
     G + "Bio2RDF organic log2019_kg2024_combined_schema_elements.csv",
     G + "Bio2RDF robotic log2019_kg2024_combined_schema_elements.csv"),
    ("Wikidata int1 2017", 104286,
     "out/wd_organic2017_querysets.tsv.gz", "out/wd_robotic2017_querysets.tsv.gz",
     G + "Wikidata organic-int1 log2017_kg2017_combined_schema_elements.csv",
     G + "Wikidata robotic-int1 log2017_kg2017_combined_schema_elements.csv"),
]

def read_sets(path, ids):
    """CSR arrays of the schema-bearing queries' element ids, plus the number of valid queries."""
    indptr, idx, valid = [0], [], None
    with gzip.open(path, "rt", encoding="utf-8") as f:
        for line in f:
            line = line.rstrip("\n")
            if line.startswith("#valid\t"):
                valid = int(line.split("\t")[1]); continue
            for e in line.split("\t"):
                idx.append(ids.setdefault(e, len(ids)))
            indptr.append(len(idx))
    if valid is None: sys.exit(f"{path}: no '#valid' line (incomplete run?)")
    return np.array(indptr, dtype=np.int64), np.array(idx, dtype=np.int32), valid

def released_counts(path):
    out = {}
    with open(path, encoding="utf-8") as f:
        next(f)
        for line in f:
            e, c = line.rstrip("\n").rsplit(",", 1)
            out[e.strip('"')] = int(c)
    return out

def norm(e):                                   # released Wikidata files use full IRIs
    for full, short in (("http://www.wikidata.org/entity/", "wd:"), ("http://www.wikidata.org/prop/direct/", "wdt:")):
        if e.startswith(full): return short + e[len(full):]
    return e

def expected(counts, N, m):
    lc = lambda n, k: math.lgamma(n + 1) - math.lgamma(k + 1) - math.lgamma(n - k + 1)
    return sum(1.0 if N - c < m else 1.0 - math.exp(lc(N - c, m) - lc(N, m)) for c in counts)

def distinct_in_sample(indptr, idx, rows):
    if len(rows) == 0: return 0
    starts, ends = indptr[rows], indptr[rows + 1]
    sel = np.concatenate([idx[s:e] for s, e in zip(starts, ends)])
    return len(np.unique(sel))

rng = np.random.default_rng(SEED)
for name, tse, org_f, rob_f, org_rel, rob_rel in PAIRS:
    ids = {}
    op, oi, o_valid = read_sets(org_f, ids)
    rp, ri, r_valid = read_sets(rob_f, ids)
    names = {v: k for k, v in ids.items()}
    o_sb, r_sb = len(op) - 1, len(rp) - 1
    o_cnt = np.bincount(oi, minlength=len(ids)); r_cnt = np.bincount(ri, minlength=len(ids))
    o_used = int((o_cnt > 0).sum())
    # check against the released per-element counts
    for lab, cnt, rel in (("organic", o_cnt, org_rel), ("robotic", r_cnt, rob_rel)):
        relc = {norm(k): v for k, v in released_counts(rel).items()}
        mine = {names[i]: int(c) for i, c in enumerate(cnt) if c > 0}
        same = sum(1 for k in relc if mine.get(k) == relc[k])
        print(f"[{name}] {lab}: {len(mine)} elements, released {len(relc)}, equal counts {same}")
    print(f"[{name}] organic: {o_valid:,} valid, {o_sb:,} schema-bearing ({100*o_sb/o_valid:.1f}%), "
          f"{o_used} elements ({100*o_used/tse:.2f}%)")
    print(f"[{name}] robotic: {r_valid:,} valid, {r_sb:,} schema-bearing ({100*r_sb/r_valid:.1f}%), "
          f"{int((r_cnt > 0).sum())} elements")
    rc = r_cnt[r_cnt > 0].tolist()
    for variant, N, m in (("all queries", r_valid, o_valid), ("schema-bearing", r_sb, o_sb)):
        e = expected(rc, N, m)
        ratios = []
        for _ in range(R):
            rows = rng.choice(N, size=m, replace=False)
            rows = rows[rows < r_sb]               # rows >= r_sb are robotic queries without schema elements
            ratios.append(distinct_in_sample(rp, ri, rows) / o_used)
        lo, med, hi = np.percentile(ratios, [2.5, 50, 97.5])
        print(f"  {variant:15s} m={m:,} of N={N:,}: robotic expected {e:.1f} ({100*e/tse:.2f}%) "
              f"vs organic {o_used} ({100*o_used/tse:.2f}%); ratio expected {e/o_used:.2f}, "
              f"Monte Carlo median {med:.2f} [{lo:.2f}, {hi:.2f}]", flush=True)
