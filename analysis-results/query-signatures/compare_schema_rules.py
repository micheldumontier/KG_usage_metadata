"""Why do the sec:templates results change between the old and the new schema rule?

template_linkage.py used to call a query schema-bearing if it referenced any vocabulary IRI
(Bio2RDF: any "*_vocabulary:" IRI; Wikidata: any wdt:P predicate or any Q item in class
position). It now requires an element of the coverage schema (Bio2RDF 350 types + 191
predicates; Wikidata KG2017 103,355 types + 931 predicates). This script parses each query once
and applies both rules to the same parse, so every difference comes from the rule alone.

It reports, per KG:
  1. schema-bearing queries under each rule, and the queries that are schema-bearing only
     under the old rule;
  2. the IRIs that make those queries schema-bearing under the old rule (Bio2RDF: grouped as
     *_vocabulary:Resource, dataset outside the 26 subgraphs, or other non-schema term);
  3. the classes counted only under the old rule, and how many of the old rule's bottom-decile
     classes (by query frequency) are such non-schema classes.

Run from the repository root (server; needs Node and template_worker.js, as template_linkage.py):
  python3 analysis-results/query-signatures/compare_schema_rules.py bio2rdf <bio2rdf 2019 log.csv>
  python3 analysis-results/query-signatures/compare_schema_rules.py wikidata
Output: console (saved as analysis-results/query-signatures/compare_schema_rules_{bio2rdf,wikidata}.log)
"""
import sys, importlib.util
from collections import Counter

spec = importlib.util.spec_from_file_location("tl", "KG-Usage-analysis/template_linkage.py")
tl = importlib.util.module_from_spec(spec); spec.loader.exec_module(tl)

OLD = {
    "bio2rdf": {"class_ok": lambda i: "_vocabulary:" in i, "pred_ok": lambda i: "_vocabulary:" in i},
    "wikidata": {"class_ok": lambda i: "/entity/Q" in i, "pred_ok": lambda i: "/prop/direct/P" in i},
}

def dataset(iri):
    return iri.rsplit("/", 1)[-1].split("_vocabulary:")[0]

def b2r_group(iri, schema_datasets):
    if iri.endswith("_vocabulary:Resource"): return "Resource class"
    if dataset(iri) not in schema_datasets: return "dataset outside the 26 subgraphs"
    return "other non-schema term of a schema dataset"

def footprint(r, rule):
    preds = {p for p in r["preds"] if rule["pred_ok"](p)}
    classes = {c for c in r["classes"] if rule["class_ok"](c)}
    return preds, classes

def bottom_decile(cls_q):
    items = sorted(cls_q.items(), key=lambda x: x[1])
    return [c for c, _ in items[:max(len(items) // 10, 1)]]

def main(name):
    new = tl.CONFIG[name]; old = OLD[name]
    queries, label = tl.load_queries(name)
    res = tl.extract([q for q, _ in queries], new["base"], new["typeprops"])
    schema_ds = ({dataset(i) for i in tl.B_TYPES | tl.B_PREDS} if name == "bio2rdf" else set())
    valid = n_old = n_new = n_old_only = n_new_only = 0
    old_only_pred, old_only_cls, old_only_grp = Counter(), Counter(), Counter()
    cls_q_old, cls_q_new = Counter(), Counter()
    for (q, _), r in zip(queries, res):
        if not r or not r.get("v"): continue
        valid += 1
        po, co = footprint(r, old); pn, cn = footprint(r, new)
        bo, bn = bool(po or co), bool(pn or cn)
        n_old += bo; n_new += bn
        for c in co: cls_q_old[c] += 1
        for c in cn: cls_q_new[c] += 1
        if bn and not bo: n_new_only += 1
        if bo and not bn:
            n_old_only += 1
            groups = set()
            for p in po: old_only_pred[p] += 1
            for c in co: old_only_cls[c] += 1
            if name == "bio2rdf":
                groups = {b2r_group(i, schema_ds) for i in po | co}
                for g in groups: old_only_grp[g] += 1
    print(f"\n=== {label} ===")
    print(f"valid unique queries: {valid:,}")
    print(f"schema-bearing, old rule: {n_old:,}; new rule: {n_new:,}")
    print(f"schema-bearing only under the old rule: {n_old_only:,}; only under the new rule: {n_new_only:,}")
    if name == "bio2rdf":
        print("old-only queries by kind of non-schema IRI (a query can have several kinds):")
        for g, n in old_only_grp.most_common(): print(f"  {n:7,}  {g}")
    print("\n25 most frequent predicates in old-only queries (unique queries):")
    for p, n in old_only_pred.most_common(25): print(f"  {n:7,}  {p}")
    print("\n25 most frequent class-position IRIs in old-only queries (unique queries):")
    for c, n in old_only_cls.most_common(25): print(f"  {n:7,}  {c}")
    only_old_cls = set(cls_q_old) - set(cls_q_new)
    print(f"\nclasses (class position): old rule {len(cls_q_old):,}; new rule {len(cls_q_new):,}; "
          f"only under the old rule {len(only_old_cls):,}")
    bd = bottom_decile(cls_q_old)
    nonschema = sum(1 for c in bd if c in only_old_cls)
    print(f"old rule bottom-decile classes: {len(bd):,}, of which not in the schema: {nonschema:,} "
          f"({100 * nonschema / len(bd):.1f}%)")
    print(f"query frequency of old-only classes: median "
          f"{sorted(cls_q_old[c] for c in only_old_cls)[len(only_old_cls) // 2] if only_old_cls else 0}")

if __name__ == "__main__":
    which = sys.argv[1]
    if len(sys.argv) > 2: tl.BIO2RDF_LOG = sys.argv[2]
    main(which)
