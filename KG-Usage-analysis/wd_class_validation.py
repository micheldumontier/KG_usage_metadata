"""Class-extraction validation (R2-1.1): quantify the data-glitch / uninstantiated-class
risk in the Wikidata 'class' universe, and show the QUERIED classes (which drive coverage)
are well-supported. 'Support' of a class = #times it is the object of P31 or P279 in the KG
(= #instances + #subclasses); support==1 is R2's glitch-prone 'used as a class only once'.
Inputs: types_2017.txt (universe), instances_per_class_2017.csv (P31), p279_edges_2017.tsv (P279),
and the used-type files given as arguments (organic, robotic).

Second part: checks ALL singleton classes used in organic queries (no sample) for markers that
they were modelled as classes (own P279 parent; direct instance of a metaclass). The metaclass
marker needs the classes' own P31 values, exported from the 2017 KG by
wd_singleton_p31_export.py. Full steps: analysis-results/wikidata-class-validation/README.md.

Usage: python KG-Usage-analysis/wd_class_validation.py <organic_full_used.csv> <robotic_int1_used.csv> [<organic_int1_used.csv>]"""
import csv, os, sys, json
csv.field_size_limit(1<<30)
B="generated-usage-metadata"
types=set(open(f"{B}/wikidata-schema/types_2017.txt").read().split())
inst={}
for r in csv.DictReader(open(f"{B}/wikidata-supply/instances_per_class_2017.csv")):
    try: inst[r["class"]]=int(r["instances"])
    except: pass
children={}; haschild=set(); haspar=set()
for line in open(f"{B}/wikidata-schema/p279_edges_2017.tsv"):
    c,p=line.rstrip("\n").split("\t")
    children[p]=children.get(p,0)+1; haschild.add(p); haspar.add(c)
def support(q): return inst.get(q,0)+children.get(q,0)   # P31-obj + P279-obj count

def profile(label, S):
    S=[q for q in S if q in types]
    n=len(S)
    instd=sum(1 for q in S if inst.get(q,0)>0)
    subp =sum(1 for q in S if children.get(q,0)>0)
    hier =sum(1 for q in S if q in haschild or q in haspar)   # embedded in subclass hierarchy
    sing =sum(1 for q in S if support(q)==1)                  # used as a class exactly once
    sups=sorted(support(q) for q in S)
    med=sups[n//2] if n else 0
    print(f"\n[{label}]  n={n:,}")
    print(f"  instantiated (>=1 instance):            {instd:,} ({100*instd/n:.1f}%)")
    print(f"  has >=1 subclass:                       {subp:,} ({100*subp/n:.1f}%)")
    print(f"  embedded in subclass hierarchy (P279):  {hier:,} ({100*hier/n:.1f}%)")
    print(f"  SINGLETON (support==1, glitch-prone):   {sing:,} ({100*sing/n:.1f}%)")
    print(f"  median support (instances+subclasses):  {med}")
    return S

print("=== full extracted class universe ===")
profile("universe 2017", types)
# queried classes: union of used-type sets
def used(path):
    s=set()
    if os.path.exists(path):
        for r in csv.reader(open(path)):
            e=r[0]
            if e.startswith("wd:"): s.add(e[3:])
    return s
# organic = Wikidata organic-full log2017_kg2017 (all 7 windows), from wd_coverage.py allorganic2017
# robotic = Wikidata robotic-int1 log2017_kg2017; optional third file: organic-int1 (for the
# coverage over classes with instances, compared on the same period as robotic-int1)
ORG=sys.argv[1] if len(sys.argv)>1 else "out/wd_allorganic2017_used.csv"
ROB=sys.argv[2] if len(sys.argv)>2 else "out/wd_robotic2017_used.csv"
ORG1=sys.argv[3] if len(sys.argv)>3 else None
org=used(ORG)
rob=used(ROB)
profile("queried: organic-full 2017", org)
profile("not queried: organic-full 2017 (extracted classes not used)", types-org)
profile("queried: robotic-int1 2017", rob)

# ---- type coverage over all extracted classes vs. only classes with >=1 instance ----
instd_types={q for q in types if inst.get(q,0)>0}
print(f"\n=== type coverage: all {len(types):,} classes vs. the {len(instd_types):,} with >=1 instance ===")
for lab,f in [("organic-full",ORG),("organic-int1",ORG1),("robotic-int1",ROB)]:
    if not f or not os.path.exists(f): continue
    U=used(f)&types
    print(f"  {lab:<13} used types {len(U):,}: {100*len(U)/len(types):.2f}% of all; "
          f"{100*len(U&instd_types)/len(instd_types):.2f}% of classes with instances")

# ---- Singleton check: all singleton classes used in organic queries (no sample) ----
# For every organic singleton we record, using only 2017 data:
#   has_p279_parent : the class has its own "subclass of" (P279) statement   (from p279_edges_2017.tsv)
#   metaclass_p31   : the class is a direct instance (P31) of metaclass (Q19478619) or of
#                     second-/third-/variable-order class (Q24017414, Q24017465, Q23958852).
#                     Subclasses of these are NOT followed: in 2017 one class (Q20026787) was
#                     declared a subclass of metaclass, which puts chemical compound and ~504,000
#                     ordinary classes under it.  Needs the classes' own P31 values, which are not in
#                     the repo's KG extracts: export them from the 2017 KG (Blazegraph query in the
#                     README) to OUT/organic_singletons_p31_2017.csv (columns: class,p31,label).
OUT="analysis-results/wikidata-class-validation"
os.makedirs(OUT, exist_ok=True)
META_ROOTS={"Q19478619","Q24017414","Q24017465","Q23958852"}
meta=META_ROOTS

osing=sorted(q for q in org if q in types and support(q)==1)
p31={}; label={}
P31_FILE=f"{OUT}/organic_singletons_p31_2017.csv"
if os.path.exists(P31_FILE):
    for r in csv.DictReader(open(P31_FILE, encoding="utf-8")):
        if r.get("p31"): p31.setdefault(r["class"],set()).add(r["p31"])
        if r.get("label"): label[r["class"]]=r["label"]
rows=[]
for q in osing:
    hp = q in haspar
    mc = bool(p31.get(q,set()) & meta)
    rows.append({"class":q, "label":label.get(q,""),
                 "support_from":"instance" if inst.get(q,0)==1 else "subclass",
                 "has_p279_parent":int(hp), "metaclass_p31":int(mc) if p31 else "",
                 "p31":" ".join(sorted(p31.get(q,set())))})
with open(f"{OUT}/organic_singletons_2017.csv","w",newline="",encoding="utf-8") as f:
    w=csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)

n=len(rows); hp=sum(r["has_p279_parent"] for r in rows)
lines=[f"organic singleton classes (support == 1): {n:,}",
       f"  support from one instance: {sum(r['support_from']=='instance' for r in rows):,}; from one subclass: {sum(r['support_from']=='subclass' for r in rows):,}",
       f"  with own P279 parent (2017):         {hp:,} ({100*hp/n:.1f}%)"]
if p31:
    mc=sum(1 for r in rows if r["metaclass_p31"]==1)
    ei=sum(1 for r in rows if r["has_p279_parent"] or r["metaclass_p31"]==1)
    lines+= [f"  instance of a metaclass (2017):      {mc:,} ({100*mc/n:.1f}%)",
             f"  either (modelled as a class):        {ei:,} ({100*ei/n:.1f}%)",
             f"  neither:                             {n-ei:,} ({100*(n-ei)/n:.1f}%)",
             f"  (P31 values found for {len(p31):,} of {n:,} classes)"]
else:
    lines.append(f"  metaclass check skipped: {P31_FILE} not found")
# effect on organic schema coverage of removing the singletons without a class marker
TSE=104286   # 2017 schema: 103,355 types + 931 predicates
n_pred=sum(1 for r in csv.reader(open(ORG)) if r[0].startswith("wdt:P"))
unmarked=sum(1 for r in rows if not r["has_p279_parent"] and r["metaclass_p31"]!=1)
used_all=len(org&types)+n_pred
lines+= [f"  unmarked singletons: {unmarked:,} = {100*unmarked/len(org&types):.1f}% of the {len(org&types):,} organic-used types",
         f"  organic-full schema coverage: {100*used_all/TSE:.2f}% -> {100*(used_all-unmarked)/TSE:.2f}% without them"]
print("\n=== organic singleton check ===\n"+"\n".join(lines))
open(f"{OUT}/singleton_check.txt","w",encoding="utf-8").write("\n".join(lines)+"\n")
print(f"wrote {OUT}/organic_singletons_2017.csv and {OUT}/singleton_check.txt")
