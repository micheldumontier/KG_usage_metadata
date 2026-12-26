"""Does ignoring the subproperties of wdt:P279 (subclass of) affect the Wikidata results?
Reviewer 2 comment 2.1(iv); reported in the last paragraph of the manuscript's class/value section
(label sec:subproperty, inside sec:valuepos).

Step 1 (dump): scan the 2017 dump for properties declared `wdt:P1647 wd:P279` (subproperty
  of subclass of) and collect the objects of wdt:P171 (parent taxon), the only one found.
  Uses `gzip -dc | grep` (~12 min) rather than a Python line loop (~7 h).
Step 2 (log): in the organic interval-1 log, count unique queries using P31/P279/P171, and
  rerun the class/value split (classvalue_worker_p171.js) with and without P171 treated as P279.

Usage:  python KG-Usage-analysis/wd_p279_subproperty_check.py
Cache:  data/kg/p171_scan_2017.txt (step-1 grep output, gitignored; reused if present)
Writes: analysis-results/wikidata-subproperty/{p171_new_classes_2017.txt, results.txt}"""
import csv, gzip, sys, json, os, re, subprocess, tempfile, urllib.parse, importlib.util, statistics
csv.field_size_limit(min(sys.maxsize, 2**31 - 1))  # Windows 32-bit C long overflow guard
spec=importlib.util.spec_from_file_location("pv","Schema-coverage-method/sparql_log_preprocess.py")
pv=importlib.util.module_from_spec(spec); spec.loader.exec_module(pv)
NODE=os.path.expanduser("~/.local/bin/node")
WORKER="Schema-coverage-method/sparqljs-worker/classvalue_worker_p171.js"
NODE_PATH=os.path.expanduser("~/.local/sparqljs-worker/node_modules")
DUMP="data/kg/wikidata-20170821-all-BETA.ttl.gz"
LOG="data/logs/wikidata/int1_2017_organic.tsv.gz"
TYPES="generated-usage-metadata/wikidata-schema/types_2017.txt"
PREDS="generated-usage-metadata/wikidata-schema/preds_2017.txt"
OUT="analysis-results/wikidata-subproperty"
ENT=re.compile(r'wd:([PQ]\d+)')
out_lines=[]
def say(s): print(s,flush=True); out_lines.append(s)

# ---- step 1: dump scan ------------------------------------------------------------
os.makedirs(OUT,exist_ok=True)
scan="data/kg/p171_scan_2017.txt"
if not os.path.exists(scan):
    cmd=f"gzip -dc {DUMP} | LC_ALL=C grep -n -A4 -E $'^\\twdt:P(171|1647) |^wd:P[0-9]+ a wikibase:Property' > {scan}"
    subprocess.run(["bash","-c",cmd],check=True)
lines={}; order=[]
for raw in open(scan,encoding='utf-8',errors='replace'):
    m=re.match(r'^(\d+)([:-])(.*)$',raw.rstrip('\n'))
    if m: n=int(m.group(1)); lines[n]=m.group(3); order.append(n)
cur=None; sub1647={}; p171_obj={}; p171_stmts=0
for n in order:
    s=lines[n]; hm=re.match(r'^wd:(P\d+) a wikibase:Property',s)
    if hm: cur=hm.group(1); continue
    st=s.strip()
    if not (st.startswith('wdt:P1647 ') or st.startswith('wdt:P171 ')): continue
    objs=ENT.findall(st); k=n
    while lines.get(k,'').rstrip().endswith(',') and (k+1) in lines:   # multi-valued continuation
        k+=1; objs+=ENT.findall(lines[k])
    if st.startswith('wdt:P1647 '): sub1647.setdefault(cur,set()).update(objs)
    else:
        p171_stmts+=1
        for o in objs: p171_obj[o]=p171_obj.get(o,0)+1
types=set(open(TYPES).read().split()); npred=len(open(PREDS).read().split())
new=sorted(set(p171_obj)-types)
open(f"{OUT}/p171_new_classes_2017.txt","w").write("\n".join(new))
say(f"properties declared subproperty of P279 in 2017 dump: {[p for p,o in sub1647.items() if 'P279' in o]}")
say(f"P171 statements: {p171_stmts:,}; distinct P171 objects: {len(p171_obj):,}; already types: {len(set(p171_obj)&types):,}")
say(f"new candidate classes: {len(new):,} (median children {statistics.median(p171_obj[q] for q in new)}); "
    f"class universe {len(types):,} -> {len(types)+len(new):,}")

# ---- step 2: query log --------------------------------------------------------------
def wclean(q): return pv.normalize_ws(pv.HTTP_TAIL.sub('',urllib.parse.unquote_plus(q)))
counts={}
with gzip.open(LOG,'rt',encoding='utf-8',errors='replace') as f:
    r=csv.reader(f,delimiter='\t'); h=next(r); qi=h.index('anonymizedQuery')
    for row in r:
        if len(row)>qi: k=wclean(row[qi]); counts[k]=counts.get(k,0)+1
qs=list(counts)
for P in ("P31","P279","P171"):
    rx=re.compile(rf'(?:wdt:{P}|<http://www\.wikidata\.org/prop/direct/{P}>)(?![0-9])')
    n=sum(1 for q in qs if rx.search(q)); say(f"unique queries using {P}: {n:,} ({100*n/len(qs):.1f}%)")
prepped=[pv.add_prefixes(q,False) for q in qs]
def run(ext,nw=12):
    env=dict(os.environ,EXT='1' if ext else '0',NODE_PATH=NODE_PATH); procs=[]
    for i in range(nw):
        ti=tempfile.NamedTemporaryFile('w',suffix='.nd',delete=False,encoding='utf-8')
        for x in prepped[i::nw]: ti.write(json.dumps(x)+"\n")
        ti.close(); to=ti.name+'.o'
        procs.append((subprocess.Popen([NODE,WORKER],stdin=open(ti.name,encoding='utf-8'),stdout=open(to,'w'),env=env),ti.name,to))
    res=[None]*len(prepped)   # strided chunks: reinterleave to keep zip(qs,res) aligned
    for i,(p,ti,to) in enumerate(procs):
        p.wait()
        for j,l in enumerate(open(to,encoding='utf-8',errors='replace')): res[i+j*nw]=json.loads(l)
        os.remove(ti); os.remove(to)
    return res
def split(res,tse,label):
    cls=set(); ents=set()
    for r in res:
        if r and r.get('v'): ents|=set(r['ents']); cls|=set(r['cls'])
    used=ents&tse; cu=cls&tse
    say(f"{label}: used types {len(used):,} | class {len(cu):,} ({100*len(cu)/len(used):.1f}%) | "
        f"value-only {len(used-cu):,} ({100*len(used-cu)/len(used):.1f}%)")
    return used
say(f"organic int1: unique queries {len(qs):,}")
base=run(False); ext=run(True)
U0=split(base,types,"A published (P31/P279)            ")
split(ext,types,          "B + P171 class-position           ")
U2=split(ext,types|set(new),"C + P171 class-position and types ")
added=len(U2-U0); use0=len(U0)
# used predicates for int1 are unchanged by this check; take them from the published Table 4 run
USED_PREDS=482
say(f"added used types: {added}; coverage {100*(use0+USED_PREDS)/(len(types)+npred):.2f}% -> "
    f"{100*(len(U2)+USED_PREDS)/(len(types)+len(new)+npred):.2f}%")
open(f"{OUT}/results.txt","w").write("\n".join(out_lines)+"\n")
