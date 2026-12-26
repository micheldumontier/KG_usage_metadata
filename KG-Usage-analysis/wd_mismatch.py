"""Class size vs. class usage for Wikidata (Figure fig:mismatch, section sec:Qdemandsec).
Class size  = instances per class (P31), from generated-usage-metadata/wikidata-supply/.
Class usage = unique queries per class, from a usage file given as second argument. The paper
uses class-position usage (wd_classvalue.py -> wd_classpos_<src>_used.csv); any-position files
from wd_coverage.py also work. (In the code, "supply" = class size and "demand" = class usage.)
Output = quadrants, share of never-used classes and their instances, Spearman correlation,
example classes, scatter PNG out/wd_mismatch_<year>.png.
Usage: python KG-Usage-analysis/wd_mismatch.py 2017 analysis-results/wikidata-mismatch/wd_classpos_organic2017_used.csv"""
import csv, os, sys, json, urllib.parse, urllib.request
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt

SUP = "generated-usage-metadata/wikidata-supply"
year = sys.argv[1] if len(sys.argv) > 1 else "2017"
demand_file = sys.argv[2] if len(sys.argv) > 2 else "out/wd_allorganic2017_used.csv"

def load(path, kcol, vcol):
    d = {}
    for r in csv.DictReader(open(path)):
        try: d[r[kcol]] = int(r[vcol])
        except: pass
    return d

inst = load(f"{SUP}/instances_per_class_{year}.csv", "class", "instances")   # Q -> #instances
# demand: element -> query count; split wd:Q (types) vs wdt:P (preds)
dem_type = {}; dem_pred = {}
for r in csv.DictReader(open(demand_file)):
    e, c = r["element"], int(r["count"])
    if e.startswith("wd:Q"): dem_type[e[3:]] = c
    elif e.startswith("wdt:P"): dem_pred[e[4:]] = c

# ---- classes: supply (instances) vs demand (query freq) ----
classes = set(inst) | set(dem_type)
import statistics as st
sup_vals = [inst.get(q,0) for q in classes]
hi_sup = st.quantiles([v for v in sup_vals if v>0], n=4)[2]   # top quartile of supply
dem_vals = [dem_type.get(q,0) for q in classes]
hi_dem = st.quantiles([v for v in dem_vals if v>0], n=4)[2] if any(dem_vals) else 1

def quad(q):
    s, d = inst.get(q,0), dem_type.get(q,0)
    return ("HIdem_LOsup" if d>=hi_dem and s<hi_sup else
            "LOdem_HIsup" if d< max(1,hi_dem*0.1) and s>=hi_sup else
            "HIdem_HIsup" if d>=hi_dem and s>=hi_sup else "tail")
from collections import Counter
qc = Counter(quad(q) for q in classes)
print(f"=== Wikidata {year} classes: supply×demand quadrants (hi_sup={hi_sup:,.0f}, hi_dem={hi_dem:,.0f}) ===")
for k,v in qc.most_common(): print(f"  {k}: {v:,}")

# Are the unused classes the large ones? Share of all instances held by instantiated classes
# that are never used in the queries, and the rank correlation between class size and usage.
from scipy.stats import spearmanr
inst_cls = [q for q in classes if inst.get(q,0) > 0]
unused = [q for q in inst_cls if dem_type.get(q,0) == 0]
tot_inst = sum(inst.get(q,0) for q in inst_cls)
print(f"\n=== class size vs. usage ===")
print(f"  instantiated classes never used: {len(unused):,} of {len(inst_cls):,} "
      f"({100*len(unused)/len(inst_cls):.1f}%), holding {100*sum(inst[q] for q in unused)/tot_inst:.1f}% of all instances")
# same over all schema types (the denominator of schema coverage)
schema_types = set(open(f"generated-usage-metadata/wikidata-schema/types_{year}.txt").read().split())
unused_all = [q for q in schema_types if dem_type.get(q,0) == 0]
small = sum(1 for q in unused_all if inst.get(q,0) <= 10)
print(f"  schema types never used: {len(unused_all):,} of {len(schema_types):,} "
      f"({100*len(unused_all)/len(schema_types):.1f}%), holding {100*sum(inst.get(q,0) for q in unused_all)/tot_inst:.1f}% "
      f"of all instances; {100*small/len(unused_all):.1f}% of them have at most 10 instances")
used_cls = [q for q in classes if dem_type.get(q,0) > 0]
r_used = spearmanr([inst.get(q,0) for q in used_cls], [dem_type[q] for q in used_cls])
r_all = spearmanr([inst.get(q,0) for q in classes], [dem_type.get(q,0) for q in classes])
print(f"  Spearman rho (size vs. usage), used classes ({len(used_cls):,}): {r_used.statistic:.2f} (p={r_used.pvalue:.1e})")
print(f"  Spearman rho (size vs. usage), all classes ({len(classes):,}): {r_all.statistic:.2f} (p={r_all.pvalue:.1e})")

def labels(qids):
    out={}
    for i in range(0,len(qids),50):
        batch=qids[i:i+50]
        q="SELECT ?x ?xLabel WHERE { VALUES ?x {%s} SERVICE wikibase:label {bd:serviceParam wikibase:language 'en'.}}"%" ".join(f"wd:{x}" for x in batch)
        try:
            req=urllib.request.Request("https://query.wikidata.org/sparql?"+urllib.parse.urlencode({"query":q,"format":"json"}),headers={"User-Agent":"kg-usage-audit/1.0"})
            for b in json.load(urllib.request.urlopen(req,timeout=60))["results"]["bindings"]:
                out[b["x"]["value"].split("/")[-1]]=b.get("xLabel",{}).get("value","")
        except Exception as e: pass
    return out

# enrichment candidates: high demand, low supply (users want it, KG thin)
enr=sorted([q for q in classes if quad(q)=="HIdem_LOsup"], key=lambda q:-dem_type.get(q,0))[:15]
# rich-but-ignored: high supply, ~no demand (deprecation/doc-deprioritize candidates)
ign=sorted([q for q in classes if quad(q)=="LOdem_HIsup"], key=lambda q:-inst.get(q,0))[:15]
lab=labels(enr+ign)
print("\nENRICHMENT candidates (high query demand, low instance supply):")
for q in enr: print(f"  {q:<11} demand={dem_type.get(q,0):>7,} instances={inst.get(q,0):>9,}  {lab.get(q,'')}")
print("\nRICH-BUT-IGNORED (high instance supply, ~zero query demand):")
for q in ign: print(f"  {q:<11} demand={dem_type.get(q,0):>7,} instances={inst.get(q,0):>9,}  {lab.get(q,'')}")

# ---- scatter ----
xs=[inst.get(q,0)+1 for q in classes]; ys=[dem_type.get(q,0)+1 for q in classes]
plt.figure(figsize=(7,6)); plt.scatter(xs,ys,s=4,alpha=0.25,color="#2c63b8")
plt.xscale("log"); plt.yscale("log")
# the axes plot value+1, so the thresholds are drawn at threshold+1
plt.axvline(hi_sup+1,ls=":",c="gray"); plt.axhline(max(1,hi_dem)+1,ls=":",c="gray")
# class-position usage files (wd_classvalue.py) vs any-position files (wd_coverage.py)
ylab = ("unique queries using the class in class position (+1, log)" if "classpos" in demand_file
        else "unique queries referencing the type (+1, log)")
plt.xlabel("instances per class (+1, log)"); plt.ylabel(ylab)
plt.title(f"Wikidata {year}: class size vs. class usage")
plt.tight_layout(); plt.savefig(f"out/wd_mismatch_{year}.png",dpi=200)
print(f"\nscatter -> out/wd_mismatch_{year}.png")
print(f"predicates: {len(dem_pred)} queried of {len(load(f'{SUP}/triples_per_pred_{year}.csv','pred','triples'))} with triples")
