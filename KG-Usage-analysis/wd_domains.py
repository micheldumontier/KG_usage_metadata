"""Domain-level grouping of the content-demand inversion (R2-2: 'natural groups of schema
elements'). Assign each Wikidata class to a top-level domain via its P279 ancestors, then
compare KG SUPPLY (instances) against organic/robotic query DEMAND per domain. Shows the
inversion is a domain phenomenon: bulk-imported scientific/bibliographic/geographic-feature
domains hold most of the content but attract little human demand; person/creative-work/
settlement domains attract most demand from a small content base."""
import csv, os
from collections import deque, defaultdict
csv.field_size_limit(1<<30)
B="generated-usage-metadata"
# parent map (child -> [parents]) from P279 edges
parents=defaultdict(list)
for line in open(f"{B}/wikidata-schema/p279_edges_2017.tsv"):
    c,p=line.rstrip("\n").split("\t"); parents[c].append(p)
inst={}
for r in csv.DictReader(open(f"{B}/wikidata-supply/instances_per_class_2017.csv")):
    try: inst[r["class"]]=int(r["instances"])
    except: pass

# Top-level domain anchors, selected manually as general classes for each domain, with their
# English labels in the 2017 KG (also written to analysis-results/wikidata-domains/domain_anchors.csv). Each class is assigned to the domain
# of its NEAREST anchor in the P279 hierarchy (fewest subclass-of steps). When anchors of
# several domains are equally near, the class is split equally between those domains. The
# order of this list therefore does not matter.
DOMAINS=[  # anchor QID: English label in the 2017 KG
 ("Taxon / species",      {"Q16521": "taxon", "Q713623": "clade", "Q427626": "taxonomic rank"}),
 ("Gene / protein / biomedical", {"Q7187": "Gene", "Q8054": "protein", "Q11173": "chemical compound",
     "Q12136": "disease", "Q12140": "pharmaceutical drug", "Q417841": "protein family"}),
 ("Astronomical object",  {"Q6999": "astronomical object"}),
 ("Scholarly / publication", {"Q591041": "scientific publication", "Q13442814": "scientific article",
     "Q732577": "publication", "Q11032": "newspaper", "Q571": "book"}),
 ("Person (human/occupation)", {"Q5": "human", "Q215627": "person", "Q28640": "profession",
     "Q12737077": "occupation"}),
 ("Wikimedia maintenance",{"Q17442446": "Wikimedia internal stuff", "Q4167836": "Wikimedia category",
     "Q4167410": "Wikimedia disambiguation page", "Q11266439": "Wikimedia template",
     "Q15184295": "Wikimedia module"}),
 ("Structure / building", {"Q811979": "architectural structure", "Q41176": "building",
     "Q811430": "construction", "Q83620": "thoroughfare"}),
 ("Creative work",        {"Q17537576": "creative work", "Q386724": "work", "Q2188189": "musical work",
     "Q11424": "film", "Q7889": "video game", "Q482994": "album", "Q3305213": "painting"}),
 ("Organization / company", {"Q43229": "organization", "Q4830453": "business enterprise",
     "Q783794": "company", "Q3918": "university"}),
 ("Event",                {"Q1656682": "event", "Q1190554": "event"}),
 ("Geographic feature",   {"Q27096213": "geographic entity", "Q2221906": "geographical point",
     "Q618123": "geographical object", "Q271669": "landform", "Q486972": "human settlement",
     "Q56061": "administrative territorial entity"}),
]
ANCHOR2DOM={}
for name,qs in DOMAINS:
    for q in qs: ANCHOR2DOM[q]=name
ANCHORS=set(ANCHOR2DOM)
DOMORD=[d[0] for d in DOMAINS]+["Other / unclassified"]

def domain_of(c):
    """Walk up P279 from c level by level; return the domains of the nearest anchors
    (more than one only when anchors of different domains are equally near)."""
    level={c}; seen={c}
    while level:
        hit={ANCHOR2DOM[x] for x in level if x in ANCHORS}
        if hit: return sorted(hit)
        nxt=set()
        for x in level:
            for p in parents.get(x,()):
                if p not in seen: seen.add(p); nxt.add(p)
        level=nxt
    return ["Other / unclassified"]

# precompute domain for all classes we care about: universe ∩ (supply ∪ queried)
def used(path):
    d={}
    if os.path.exists(path):
        for r in csv.reader(open(path)):
            if r and r[0].startswith("wd:"):
                try: d[r[0][3:]]=int(r[1])
                except: pass
    return d
# Optional arguments: organic and robotic usage files (default: any-position counts from
# wd_coverage.py). For class-position usage pass out/wd_classpos_organic2017_used.csv and
# out/wd_classpos_robotic2017_used.csv, written by wd_classvalue.py.
import sys
if len(sys.argv) > 2:
    org=used(sys.argv[1]); rob=used(sys.argv[2])
else:
    org=used("out/wd_allorganic2017_used.csv") or used("out/wd_organic2017_used.csv")
    rob=used("out/wd_robotic2017_used.csv")
classes=set(inst)|set(org)|set(rob)
print(f"classifying {len(classes):,} classes (with instances or queried) into domains...",flush=True)
dom={c:domain_of(c) for c in classes}

ties=sum(1 for c in classes if len(dom[c])>1)
print(f"classes with a tie between domains (split equally): {ties:,} "
      f"({100*ties/len(classes):.2f}%)",flush=True)
agg=defaultdict(lambda:[0,0,0,0])  # domain -> [#classes, instances, organic usage, robotic usage]
for c in classes:
    w=1/len(dom[c])
    for d in dom[c]:
        a=agg[d]; a[0]+=w; a[1]+=w*inst.get(c,0); a[2]+=w*org.get(c,0); a[3]+=w*rob.get(c,0)
agg={d:[round(x) for x in a] for d,a in agg.items()}
SUP=sum(a[1] for a in agg.values()); OD=sum(a[2] for a in agg.values()); RD=sum(a[3] for a in agg.values())
print(f"\n{'domain':30s} {'#cls':>7} {'supply':>13} {'supply%':>8} {'org.dem':>9} {'org%':>7} {'rob.dem':>9} {'rob%':>7}")
for d in DOMORD:
    if d not in agg: continue
    n,s,o,r=agg[d]
    print(f"{d:30s} {n:>7,} {s:>13,} {100*s/max(1,SUP):>7.1f}% {o:>9,} {100*o/max(1,OD):>6.1f}% {r:>9,} {100*r/max(1,RD):>6.1f}%")
print(f"{'TOTAL':30s} {sum(a[0] for a in agg.values()):>7,} {SUP:>13,} {'100%':>8} {OD:>9,} {'100%':>7} {RD:>9,} {'100%':>7}")
