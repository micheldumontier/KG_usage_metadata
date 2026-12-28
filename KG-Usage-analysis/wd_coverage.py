"""Wikidata schema-coverage from real logs: parse queries, intersect referenced
entities/predicates with the TSE sets extracted from the KG dump. Validates Tables 4-5."""
import csv, gzip, sys, json, os, subprocess, tempfile, urllib.parse, re, glob, importlib.util
csv.field_size_limit(min(sys.maxsize, 2**31 - 1))  # Windows 32-bit C long overflow guard
spec=importlib.util.spec_from_file_location("pv","Schema-coverage-method/sparql_log_preprocess.py")
pv=importlib.util.module_from_spec(spec); spec.loader.exec_module(pv)
NODE=os.path.expanduser("~/.local/bin/node"); EXW=os.path.expanduser("~/.local/sparqljs-worker/extract_worker.js")
QID=re.compile(r'wikidata\.org/entity/(Q\d+)$'); PID=re.compile(r'wikidata\.org/prop/direct/(P\d+)$')
WD="data/logs/wikidata"
def first(*names):
    """First of several possible file names that exists (int1_... locally, date-named on the server)."""
    for n in names:
        if os.path.exists(f"{WD}/{n}"): return f"{WD}/{n}"
    return f"{WD}/{names[0]}"
def intervals():
    """The seven date-named organic interval logs (YYYY-MM-DD_YYYY-MM-DD_organic.tsv.gz). Aliases
    such as int1_2017_organic.tsv.gz point to the same files and are not read, so that no interval
    is counted twice."""
    ps = sorted(p for p in glob.glob(f"{WD}/*_organic.tsv.gz")
                if re.fullmatch(r"\d{4}-\d{2}-\d{2}_\d{4}-\d{2}-\d{2}_organic\.tsv\.gz", os.path.basename(p)))
    if len(ps) != 7: sys.exit(f"expected 7 date-named organic interval logs in {WD}, found {len(ps)}")
    return ps
# source -> (log files, sourceCategory filter, schema years). The first year names the
# main output files; each further year is counted from the same parse and written with a
# _kg<year> suffix (e.g. organic-full log2017 against KG2018 for Tables 4-5).
SRC={
 "organic2017":  ([first("int1_2017_organic.tsv.gz","2017-06-12_2017-07-09_organic.tsv.gz")], None, ["2017"]),
 "organic2018":  ([first("int7_2018_organic.tsv.gz","2018-02-26_2018-03-25_organic.tsv.gz")], None, ["2018"]),
 "allorganic2017":(intervals, None, ["2017","2018"]),
 "robotic2017":  ([f"{WD}/int1_2017_all.tsv.gz"], "robotic", ["2017"]),
 "robotic2018":  ([f"{WD}/int7_2018_all.tsv.gz"], "robotic", ["2018"]),
}
def wclean(q): return pv.normalize_ws(pv.HTTP_TAIL.sub('', urllib.parse.unquote_plus(q)))
def parallel_extract(prepped, nw=14):
    chunks=[prepped[i::nw] for i in range(nw)]; procs=[]; outs=[None]*nw
    for j,ch in enumerate(chunks):
        ti=tempfile.NamedTemporaryFile('w',suffix='.nd',delete=False)
        for x in ch: ti.write(json.dumps(x)+"\n")
        ti.close(); to=ti.name+".o"
        procs.append((subprocess.Popen([NODE,EXW],stdin=open(ti.name),stdout=open(to,'w')),ti.name,to,j))
    res=[None]*nw
    for p,ti,to,j in procs:
        p.wait(); res[j]=[json.loads(l) for l in open(to, encoding='utf-8', errors='replace')]; os.remove(ti); os.remove(to)
    # reinterleave to original order not needed (we only tally), just concat
    out=[]
    for j in range(nw): out.extend(res[j])
    return out  # NOTE order is round-robin-chunked; fine for tallying (we don't need counts alignment beyond per-query)

def main():
    # optional: --dump-sets writes out/wd_<src>_querysets.tsv.gz (first schema year only): one line
    # per valid query with >= 1 schema element, its elements tab-separated (wd:Q.../wdt:P...), last
    # line '#valid<TAB>N'. Input of KG-Usage-analysis/rarefaction_queries.py.
    src=sys.argv[1]; dump_sets="--dump-sets" in sys.argv[2:]
    files,filt,years=SRC[src]
    if callable(files): files=files()
    print(f"[{src}] logs:", ", ".join(os.path.basename(p) for p in files), flush=True)
    print(f"[{src}] files: {files}",flush=True)
    counts={}; nq=0
    for path in files:
        with gzip.open(path,'rt',encoding='utf-8',errors='replace') as f:
            r=csv.reader(f,delimiter='\t'); h=next(r); qi=h.index('anonymizedQuery')
            ci=h.index('sourceCategory') if filt else None
            for row in r:
                if len(row)<=qi: continue
                if filt and (len(row)<=ci or row[ci]!=filt): continue
                k=wclean(row[qi]); counts[k]=counts.get(k,0)+1; nq+=1
    qs=list(counts); print(f"[{src}] occ={nq:,} unique={len(qs):,}; extracting...",flush=True)
    results=parallel_extract([pv.add_prefixes(q,False) for q in qs])
    valid=sum(1 for r in results if r.get("v")); failed=len(results)-valid
    print(f"[{src}] failed to parse={failed:,} valid={valid:,}",flush=True)
    os.makedirs("out",exist_ok=True)
    for i,year in enumerate(years):
        tag=src if i==0 else f"{src}_kg{year}"
        types=set(open(f"generated-usage-metadata/wikidata-schema/types_{year}.txt").read().split())
        preds=set(open(f"generated-usage-metadata/wikidata-schema/preds_{year}.txt").read().split())
        TSE=len(types)+len(preds)
        type_occ={}; pred_occ={}
        dump=gzip.open(f"out/wd_{src}_querysets.tsv.gz","wt",encoding="utf-8") if dump_sets and i==0 else None
        for r in results:
            if not r.get("v"): continue
            qset=[]
            for iri in r["iris"]:
                m=QID.search(iri)
                if m and m.group(1) in types:
                    type_occ[m.group(1)]=type_occ.get(m.group(1),0)+1; qset.append(f"wd:{m.group(1)}")
            for p in r["preds"]:
                m=PID.search(p)
                if m and m.group(1) in preds:
                    pred_occ[m.group(1)]=pred_occ.get(m.group(1),0)+1; qset.append(f"wdt:{m.group(1)}")
            if dump and qset: dump.write("\t".join(sorted(set(qset)))+"\n")
        if dump:
            dump.write(f"#valid\t{valid}\n"); dump.close()
            print(f"[{tag}] wrote out/wd_{src}_querysets.tsv.gz",flush=True)
        USE=len(type_occ)+len(pred_occ)
        with open(f"out/wd_{tag}_used.csv","w",newline='') as f:
            w=csv.writer(f); w.writerow(["element","count"])
            for e,c in sorted(type_occ.items(),key=lambda x:-x[1]): w.writerow([f"wd:{e}",c])
            for e,c in sorted(pred_occ.items(),key=lambda x:-x[1]): w.writerow([f"wdt:{e}",c])
        print(f"[{tag}] KG{year}: USE={USE} (types {len(type_occ)}, preds {len(pred_occ)}) TSE={TSE} "
              f"coverage={100*USE/TSE:.2f}%",flush=True)
        # Keep the counts behind Tables 1-5 (queries, unique, failed, valid, used elements,
        # coverage) next to the used-element file, so they need not be read back from a log.
        summary={"source":src,"files":files,"filter":filt,"schema_year":year,
                 "queries":nq,"unique":len(qs),"failed_to_parse":failed,"valid":valid,
                 "used_types":len(type_occ),"used_preds":len(pred_occ),"used_total":USE,
                 "tse_types":len(types),"tse_preds":len(preds),"tse_total":TSE,
                 "coverage_pct":round(100*USE/TSE,4)}
        with open(f"out/wd_{tag}_summary.json","w") as f: json.dump(summary,f,indent=2)
        print(f"[{tag}] wrote out/wd_{tag}_used.csv and out/wd_{tag}_summary.json",flush=True)

if __name__=="__main__": main()
