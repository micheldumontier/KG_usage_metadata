"""Bio2RDF-2013 ORGANIC coverage from the raw server log's browser-UA queries
(Option A: lift the 'cannot split 2013' limitation). Parse organic queries, extract
referenced bio2rdf vocabulary elements, intersect with the canonical 541-element TSE,
report coverage. Mirrors the 2019 organic method (extract_worker, TSE intersection).

Counts per element: `count` = query executions (each unique query weighted by how often it
was sent); `unique_queries` = number of valid unique queries referencing the element, the
unit used by sparql_log_preprocess.py for the 2019 logs and by bio2rdf_organic_2013_vs_2019.py.

Input: analysis-results/bio2rdf-2013-organic/organic_2013_queries.txt.gz (default; written by
bio2rdf2013_log_compose.py from the raw server log), or a path given as first argument.
Output: analysis-results/bio2rdf-2013-organic/bio2rdf2013_organic_used.csv

Run from the repository root:
  python KG-Usage-analysis/bio2rdf2013_organic_coverage.py [queries.txt[.gz]]"""
import gzip
import csv, sys, json, os, subprocess, tempfile, importlib.util, re
# sys.maxsize overflows the C `long` the csv module uses internally on Windows (32-bit long
# even under 64-bit Python) -- see Schema-coverage-method/sparql_log_preprocess.py and CLAUDE.md.
csv.field_size_limit(min(sys.maxsize, 2**31 - 1))
spec=importlib.util.spec_from_file_location("pv","Schema-coverage-method/sparql_log_preprocess.py")
pv=importlib.util.module_from_spec(spec); spec.loader.exec_module(pv)
NODE=os.path.expanduser("~/.local/bin/node"); EXW=os.path.expanduser("~/.local/sparqljs-worker/extract_worker.js")
OUTDIR="analysis-results/bio2rdf-2013-organic"
ORG=sys.argv[1] if len(sys.argv)>1 else f"{OUTDIR}/organic_2013_queries.txt.gz"
B="generated-usage-metadata/bio2rdf-schema"
TYPES=set(l.strip() for l in open(f"{B}/types_26subgraphs.txt") if l.strip())
PREDS=set(l.strip() for l in open(f"{B}/predicates_26subgraphs.txt") if l.strip())
TSE=len(TYPES)+len(PREDS)
def parallel(prepped,nw=14):
    chunks=[prepped[i::nw] for i in range(nw)]; procs=[]
    for ch in chunks:
        ti=tempfile.NamedTemporaryFile('w',suffix='.nd',delete=False)
        for x in ch: ti.write(json.dumps(x)+"\n")
        ti.close(); to=ti.name+".o"
        procs.append((subprocess.Popen([NODE,EXW],stdin=open(ti.name),stdout=open(to,'w')),ti.name,to))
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
# already URL-decoded during extraction; just normalize whitespace + dedup
seen={}
opener=gzip.open if ORG.endswith(".gz") else open
for line in opener(ORG,"rt",encoding="utf-8",errors="replace"):
    k=pv.normalize_ws(line.rstrip("\n"))
    if k: seen[k]=seen.get(k,0)+1
qs=list(seen); occ=sum(seen.values())
print(f"organic occurrences: {occ:,}   unique: {len(qs):,}",flush=True)
res=parallel([pv.add_prefixes(q,True) for q in qs])
valid=sum(1 for r in res if r.get("v"))
# Failed queries by category (same rule as analysis-results/bio2rdf-preprocessing/
# check_organic_invalid.py; first word only, so approximate): "/sparql" only; text that does not
# start with a SPARQL form (plain text such as web spam); Virtuoso queries starting with a
# DEFINE pragma (not SPARQL 1.1); otherwise a SPARQL syntax error.
START=re.compile(r"^\s*(?:#[^\n]*\n\s*)*(prefix|base|define|select|ask|construct|describe|insert|"
                 r"delete|with|load|clear|drop|create|add|move|copy)\b", re.I)
fail_u={}; fail_e={}; fail_ex={}
for q,r in zip(qs,res):
    if r.get("v"): continue
    m=START.search(q)
    cat=("sparql_path" if q.strip()=="/sparql" else "no_sparql" if not m else
         "virtuoso_define" if m.group(1).lower()=="define" else "syntax")
    fail_u[cat]=fail_u.get(cat,0)+1; fail_e[cat]=fail_e.get(cat,0)+seen[q]
    if len(fail_ex.setdefault(cat,[]))<6: fail_ex[cat].append(" ".join(q.split())[:160])
ut={}; up={}; uq={}   # executions per type / per predicate; unique queries per element
for q,r in zip(qs,res):
    if not r.get("v"): continue
    c=seen[q]
    ts=set(r.get("iris",[]))&TYPES; ps=set(r.get("preds",[]))&PREDS
    for iri in ts: ut[iri]=ut.get(iri,0)+c
    for p in ps: up[p]=up.get(p,0)+c
    for e in ts|ps: uq[e]=uq.get(e,0)+1
USE=len(ut)+len(up)
print(f"valid: {valid:,} ({100*valid/len(qs):.1f}% of unique)")
for c in ["sparql_path","no_sparql","virtuoso_define","syntax"]:
    print(f"  failed {c:12s} unique {fail_u.get(c,0):6,}  entries {fail_e.get(c,0):7,}")
for c in ["sparql_path","no_sparql","virtuoso_define","syntax"]:
    print(f"  [{c}] examples"); [print("    ",e) for e in fail_ex.get(c,[])]
print(f"used types: {len(ut)}/{len(TYPES)}   used preds: {len(up)}/{len(PREDS)}")
print(f"COVERAGE (organic 2013): {USE}/{TSE} = {100*USE/TSE:.2f}%")
print(f"unique-query occurrences (sum over elements): {sum(uq.values()):,}")
with open(f"{OUTDIR}/bio2rdf2013_organic_used.csv","w",newline='') as f:
    w=csv.writer(f); w.writerow(["element","kind","count","unique_queries"])
    for e,c in sorted(ut.items(),key=lambda x:-x[1]): w.writerow([e,"type",c,uq[e]])
    for e,c in sorted(up.items(),key=lambda x:-x[1]): w.writerow([e,"predicate",c,uq[e]])
print("top used types:", [e.split('/')[-1] for e,_ in sorted(ut.items(),key=lambda x:-x[1])[:10]])
