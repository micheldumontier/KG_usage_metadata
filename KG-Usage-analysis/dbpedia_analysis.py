"""DBpedia (OWL-style, 3rd KG): coverage + class-vs-value + supply/demand.
Tests whether the value-position inflation seen in Wikidata is item-based-KG-specific.
Inputs: data/logs/dbpedia/dbpedia_texts.txt (one line per query execution: the LSQ extract
returns one row per remote execution, so a text repeated n times was executed n times),
analysis-results/dbpedia-schema/{classes,predicates,instances_per_class}.txt/csv.
Class usage is counted two ways: once per unique query (as for Wikidata) and per execution.
Output: out/dbpedia_classpos_used.csv (class, unique_queries, executions, instances), and the
parse results out/dbpedia_parsed.jsonl.gz: one line per unique cleaned query text with its
number of executions ("n") and the parser output ("v" valid, "cls" class-position IRIs, "ents"
entity IRIs, "preds" predicate IRIs). If that file exists, a rerun reads it instead of parsing
again (minutes instead of hours); delete it to force a new parse.
Usage: python KG-Usage-analysis/dbpedia_analysis.py [path/to/dbpedia_texts.txt]"""
import csv, sys, json, os, gzip, subprocess, tempfile, importlib.util
csv.field_size_limit(min(sys.maxsize, 2**31 - 1))  # Windows 32-bit C long overflow guard
spec=importlib.util.spec_from_file_location("pv","Schema-coverage-method/sparql_log_preprocess.py")
pv=importlib.util.module_from_spec(spec); spec.loader.exec_module(pv)
NODE=os.path.expanduser("~/.local/bin/node"); CVW=os.path.expanduser("~/.local/sparqljs-worker/classvalue_worker_dbo.js")
DBO="http://dbpedia.org/ontology/"
B="analysis-results/dbpedia-schema"
classes={DBO+l.strip() for l in open(f"{B}/classes.txt") if l.strip()}
preds_set={DBO+l.strip() for l in open(f"{B}/predicates.txt") if l.strip()}
inst={}
if os.path.exists(f"{B}/instances_per_class.csv"):
    for r in csv.DictReader(open(f"{B}/instances_per_class.csv")):
        try: inst[DBO+r["class"]]=int(r["instances"])
        except: pass
TSE=len(classes)+len(preds_set)

def parallel(prepped,nw=14):
    chunks=[prepped[i::nw] for i in range(nw)]; procs=[]
    for ch in chunks:
        ti=tempfile.NamedTemporaryFile('w',suffix='.nd',delete=False)
        for x in ch: ti.write(json.dumps(x)+"\n")
        ti.close(); to=ti.name+".o"
        procs.append((subprocess.Popen([NODE,CVW],stdin=open(ti.name),stdout=open(to,'w')),ti.name,to))
    # Results must be returned in the SAME order as `prepped`. Chunks are strided
    # (prepped[i::nw]), so chunk i holds original positions i, i+nw, i+2nw, ...; concatenating
    # the chunks would scramble the mapping and silently misalign any later zip(queries, results).
    out=[None]*len(prepped)
    for i,(p,ti,to) in enumerate(procs):
        p.wait()
        rs=[json.loads(l) for l in open(to, encoding='utf-8', errors='replace')]
        for j,r in enumerate(rs): out[i+j*nw]=r
        os.remove(ti); os.remove(to)
    return out

# dedup query texts (clean: LSQ texts are raw, not URL-encoded)
TEXTS=sys.argv[1] if len(sys.argv)>1 else "data/logs/dbpedia/dbpedia_texts.txt"
PARSED="out/dbpedia_parsed.jsonl.gz"
os.makedirs("out",exist_ok=True)
seen={}; qs=[]; res=[]
if os.path.exists(PARSED):
    # reuse the saved parse results (no parsing needed)
    for line in gzip.open(PARSED,"rt",encoding="utf-8"):
        d=json.loads(line); q=d.pop("q"); seen[q]=d.pop("n"); qs.append(q); res.append(d)
    print(f"read saved parse results {PARSED}: {len(qs):,} unique texts",flush=True)
else:
    for line in open(TEXTS,encoding="utf-8",errors="replace"):
        k=pv.clean(line.rstrip("\n")); seen[k]=seen.get(k,0)+1
    qs=list(seen); print(f"DBpedia unique cleaned texts: {len(qs):,}; parsing...",flush=True)
    res=parallel([pv.add_prefixes(q,False) for q in qs])
    # save the parse results so later runs can skip parsing
    with gzip.open(PARSED+".tmp","wt",encoding="utf-8") as f:
        for q,r in zip(qs,res):
            f.write(json.dumps({"q":q,"n":seen[q],**(r or {})})+"\n")
    os.replace(PARSED+".tmp",PARSED)
    print(f"saved parse results -> {PARSED}",flush=True)

valid=sum(1 for r in res if r.get("v"))
used_cls=set(); ref_cls=set(); used_pred=set(); cls_dem={}; cls_uq={}
for q,r in zip(qs,res):
    if not r.get("v"): continue
    c=seen[q]
    for e in r["cls"]:
        if e in classes:
            used_cls.add(e); cls_dem[e]=cls_dem.get(e,0)+c   # per execution
            cls_uq[e]=cls_uq.get(e,0)+1                                 # per unique query
    for e in r["ents"]:
        if e in classes: ref_cls.add(e)
    for p in r["preds"]:
        if p in preds_set: used_pred.add(p)
value_only=ref_cls-used_cls
USE=len(used_cls)+len(used_pred)
print(f"valid={valid:,}  TSE={TSE} (classes {len(classes)}, preds {len(preds_set)})")
print(f"coverage: USE={USE} (used classes {len(used_cls)}, used preds {len(used_pred)}) = {100*USE/TSE:.2f}%")
print(f"--- class vs value (dbo classes referenced in queries) ---")
print(f"  dbo classes referenced anywhere:        {len(ref_cls)}")
print(f"  used in class position:                 {len(used_cls)} ({100*len(used_cls)/max(1,len(ref_cls)):.1f}%)")
print(f"  value-only (never class position):      {len(value_only)} ({100*len(value_only)/max(1,len(ref_cls)):.1f}%)")
print(f"lines (executions): {sum(seen.values()):,}; unique texts: {len(qs):,}")
if inst:
    lab=lambda e: e.split('/')[-1]
    for name,d in [("unique queries",cls_uq),("executions",cls_dem)]:
        qd=sorted(used_cls,key=lambda e:-d.get(e,0))[:10]
        print(f"  top class usage ({name}):", [(lab(e),d.get(e,0),inst.get(e,0)) for e in qd])
    ign=sorted([c for c in classes if inst.get(c,0)>0 and c not in used_cls],key=lambda c:-inst.get(c,0))[:8]
    print("  largest classes never used in class position:", [(lab(c),inst.get(c,0)) for c in ign])

    # ---- class size vs. class usage (unique queries), same checks as wd_mismatch.py ----
    from scipy.stats import spearmanr
    inst_cls=[c for c in classes if inst.get(c,0)>0]
    tot=sum(inst[c] for c in inst_cls)
    unused=[c for c in classes if c not in used_cls]
    print("--- class size vs. class usage (unique queries) ---")
    print(f"  dbo classes never used in class position: {len(unused):,} of {len(classes):,} "
          f"({100*len(unused)/len(classes):.1f}%), holding {100*sum(inst.get(c,0) for c in unused)/tot:.1f}% of all instances")
    big=sorted(inst_cls,key=lambda c:-inst[c])
    rank={e:i+1 for i,e in enumerate(sorted(used_cls,key=lambda e:-cls_uq.get(e,0)))}
    for k in (10,25,100):
        t=big[:k]
        print(f"  {k} largest classes: {sum(c in used_cls for c in t)} used; "
              f"{100*sum(cls_uq.get(c,0) for c in t)/max(1,sum(cls_uq.values())):.1f}% of class usage")
    print("  10 largest (instances, usage, usage rank):", [(lab(c),inst[c],cls_uq.get(c,0),rank.get(c,'-')) for c in big[:10]])
    r=spearmanr([inst.get(c,0) for c in used_cls],[cls_uq[c] for c in used_cls])
    print(f"  Spearman rho (size vs. usage), used classes ({len(used_cls)}): {r[0]:.2f} (p={r[1]:.1e})")
    ra=spearmanr([inst.get(c,0) for c in classes],[cls_uq.get(c,0) for c in classes])
    print(f"  Spearman rho, all classes ({len(classes)}): {ra[0]:.2f} (p={ra[1]:.1e})")

with open("out/dbpedia_classpos_used.csv","w",newline="",encoding="utf-8") as f:
    w=csv.writer(f); w.writerow(["class","unique_queries","executions","instances"])
    for e in sorted(used_cls,key=lambda e:-cls_uq.get(e,0)):
        w.writerow([e.split('/')[-1],cls_uq.get(e,0),cls_dem.get(e,0),inst.get(e,0)])
print("wrote out/dbpedia_classpos_used.csv")
