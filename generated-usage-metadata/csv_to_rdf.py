"""Write the KG usage metadata as RDF (Turtle), using the KGUmeta vocabulary.

For every dataset in DATASETS this writes one Turtle file next to its
`*_combined_schema_elements.csv`. The file describes:
  - the usage metadata as a kgumeta:KGUsageMetadata (a dcat:Dataset): title, the KG it is
    about, the query log and schema snapshot it was derived from (PROV), the agent type, the
    log period (dct:temporal), entries / unique / valid queries, used types and predicates,
    schema coverage, and its CSV and Turtle distributions;
  - one kgumeta:TypeUsage or kgumeta:PredicateUsage per used schema element, with the number of
    unique valid queries referencing it (kgumeta:queryCount);
  - the query log, the schema snapshot and the KG version it refers to.
It also writes `Wikidata_kg2017_content.ttl`: the number of direct instances (wdt:P31) of every
2017 schema class that has instances, as VoID class partitions of the 2017 Wikidata dump.

Vocabulary: ontology/kgumeta.ttl (namespace https://w3id.org/kgumeta#), plus DCAT, Dublin
Core, PROV, VoID and schema.org (schema:about only).

Run (from the repo root): python3 generated-usage-metadata/csv_to_rdf.py

Input: generated-usage-metadata/*_combined_schema_elements.csv (used elements and counts);
the run summaries in analysis-results/bio2rdf-preprocessing/ and analysis-results/wikidata-coverage/
(query counts); the schema files in generated-usage-metadata/{bio2rdf,wikidata}-schema/;
generated-usage-metadata/wikidata-supply/instances_per_class_2017.csv.

Output: generated-usage-metadata/<dataset name with _>.ttl, Wikidata_kg2017_content.ttl, and
sources.ttl (all query logs, schema snapshots and KG versions; the target of the src: IRIs).
The output is deterministic (sorted, no timestamps), so reruns give identical files.
"""
import csv, json, os

G = "generated-usage-metadata"
DATA = "https://w3id.org/kgumeta/data/"
SRC = DATA + "sources#"
REPO = "https://github.com/MaastrichtU-IDS/KG_usage_metadata"
RAW = "https://raw.githubusercontent.com/MaastrichtU-IDS/KG_usage_metadata/main/"
WD_ENT, WD_PROP = "http://www.wikidata.org/entity/", "http://www.wikidata.org/prop/direct/"
WDQS_LOGS = "https://iccl.inf.tu-dresden.de/web/Wikidata_SPARQL_Logs/en"

PREFIXES = """@prefix kgumeta: <https://w3id.org/kgumeta#> .
@prefix src:     <%s> .
@prefix dct:     <http://purl.org/dc/terms/> .
@prefix dcat:    <http://www.w3.org/ns/dcat#> .
@prefix prov:    <http://www.w3.org/ns/prov#> .
@prefix void:    <http://rdfs.org/ns/void#> .
@prefix schema:  <http://schema.org/> .
@prefix xsd:     <http://www.w3.org/2001/XMLSchema#> .
@prefix wd:      <%s> .
@prefix wdt:     <%s> .
""" % (SRC, WD_ENT, WD_PROP)

def lit(s):
    return '"' + s.replace('\\', '\\\\').replace('"', '\\"') + '"'
def date(d):                               # "2017-06-12" -> xsd:date, "2019-01" -> xsd:gYearMonth
    return '"%s"^^xsd:%s' % (d, "date" if len(d) == 10 else "gYearMonth")
def period(start, end):
    return "[ a dct:PeriodOfTime ; dcat:startDate %s ; dcat:endDate %s ]" % (date(start), date(end))
def media(kind):
    return "<https://www.iana.org/assignments/media-types/%s>" % kind
def dist(path, kind, title):
    return ("[ a dcat:Distribution ; dct:title %s ; dcat:downloadURL <%s> ; dcat:mediaType %s ]"
            % (lit(title), RAW + path.replace(" ", "%20"), media(kind)))
def iri(x):                                # compact IRI where a prefix fits, else <...>
    if x.startswith(WD_ENT) and x[len(WD_ENT):].isalnum(): return "wd:" + x[len(WD_ENT):]
    if x.startswith(WD_PROP) and x[len(WD_PROP):].isalnum(): return "wdt:" + x[len(WD_PROP):]
    return "<%s>" % x

# ------------------------------------------------------------------ sources (KGs, schemas, logs)
KGS = {
    "Bio2RDF_kg2024": dict(title="Bio2RDF, content of the public SPARQL endpoint in 2024",
                          page="https://bio2rdf.org/"),
    "Wikidata_kg2017": dict(title="Wikidata RDF dump of 2017-08-21", page="https://www.wikidata.org/",
                           version="2017-08-21",
                           download="https://archive.org/download/wikibase-wikidatawiki-20170821/wikidata-20170821-all-BETA.ttl.gz"),
    "Wikidata_kg2018": dict(title="Wikidata RDF dump of 2018-02-05", page="https://www.wikidata.org/",
                           version="2018-02-05",
                           download="https://archive.org/download/wikibase-wikidatawiki-20180205/wikidata-20180205-all-BETA.ttl.gz"),
}
SCHEMAS = {
    "Bio2RDF_schema_kg2024": dict(kg="Bio2RDF_kg2024", types=350, preds=191,
        title="Bio2RDF schema, 26 subgraphs of the 2024 endpoint",
        files=[f"{G}/bio2rdf-schema/schema_elements_26subgraphs.csv"]),
    "Bio2RDF_schema_kg2024_17subgraphs": dict(kg="Bio2RDF_kg2024", types=270, preds=125,
        title="Bio2RDF schema, the 17 subgraphs with 2013 query logs, from the 2024 endpoint",
        files=[f"{G}/bio2rdf-schema/schema_elements_17subgraphs.csv"]),
    "Wikidata_schema_kg2017": dict(kg="Wikidata_kg2017", types=103355, preds=931,
        title="Wikidata schema of 2017: classes (wdt:P31/wdt:P279) and item-valued wdt: properties",
        files=[f"{G}/wikidata-schema/types_2017.txt", f"{G}/wikidata-schema/preds_2017.txt"]),
    "Wikidata_schema_kg2018": dict(kg="Wikidata_kg2018", types=97445, preds=991,
        title="Wikidata schema of 2018: classes (wdt:P31/wdt:P279) and item-valued wdt: properties",
        files=[f"{G}/wikidata-schema/types_2018.txt", f"{G}/wikidata-schema/preds_2018.txt"]),
}
WD_INTERVALS = [("2017-06-12", "2017-07-09"), ("2017-07-10", "2017-08-06"), ("2017-08-07", "2017-09-03"),
                ("2017-12-03", "2017-12-30"), ("2018-01-01", "2018-01-28"), ("2018-01-29", "2018-02-25"),
                ("2018-02-26", "2018-03-25")]
LOGS = {
    "Bio2RDF_All_log2013": dict(title="Bio2RDF All log2013: Bio2RDF queries in LSQ 2.0",
        periods=[("2013-05-05", "2014-09-28")], page="https://lsq.data.dice-research.org/sparql"),
    "Bio2RDF_log2019": dict(title="Bio2RDF log 2019-2021 (all entries)",
        periods=[("2019-01", "2021-07")], page="https://download.dumontierlab.com/Bio2RDF/logs/",
        download="https://download.dumontierlab.com/Bio2RDF/logs/bio2rdf_sparql_logs_processed_01-2019_to_07-2021.csv"),
    "Bio2RDF_All_log2019": dict(title="Bio2RDF All log2019: organic and robotic queries",
        periods=[("2019-01", "2021-07")], part_of="Bio2RDF_log2019"),
    "Bio2RDF_organic_log2019": dict(title="Bio2RDF organic log2019", periods=[("2019-01", "2021-07")],
        part_of="Bio2RDF_log2019"),
    "Bio2RDF_robotic_log2019": dict(title="Bio2RDF robotic log2019", periods=[("2019-01", "2021-07")],
        part_of="Bio2RDF_log2019"),
    "Wikidata_organic-full_log2017": dict(title="Wikidata organic-full log2017: the seven 28-day organic intervals",
        periods=WD_INTERVALS, page=WDQS_LOGS),
    "Wikidata_organic-int1_log2017": dict(title="Wikidata organic-int1 log2017", periods=[WD_INTERVALS[0]], page=WDQS_LOGS),
    "Wikidata_robotic-int1_log2017": dict(title="Wikidata robotic-int1 log2017", periods=[WD_INTERVALS[0]], page=WDQS_LOGS),
    "Wikidata_organic-int7_log2018": dict(title="Wikidata organic-int7 log2018", periods=[WD_INTERVALS[6]], page=WDQS_LOGS),
    "Wikidata_robotic-int7_log2018": dict(title="Wikidata robotic-int7 log2018", periods=[WD_INTERVALS[6]], page=WDQS_LOGS),
}

# ------------------------------------------------------------------ datasets
B_SUM, W_SUM = "analysis-results/bio2rdf-preprocessing", "analysis-results/wikidata-coverage"
B_SCRIPT = REPO + "/blob/main/Schema-coverage-method/sparql_log_preprocess.py"
W_SCRIPT = REPO + "/blob/main/KG-Usage-analysis/wd_coverage.py"
DATASETS = [
    # name, log, schema, agent, summary, entries key in the summary
    ("Bio2RDF All log2013_kg2024", "Bio2RDF_All_log2013", "Bio2RDF_schema_kg2024_17subgraphs", "AllAgents",
     f"{B_SUM}/bio2rdf2013_all_summary.json", "records"),
    ("Bio2RDF All log2019_kg2024", "Bio2RDF_All_log2019", "Bio2RDF_schema_kg2024", "OrganicAndRobotic",
     f"{B_SUM}/bio2rdf2019_known_summary.json", "known"),
    ("Bio2RDF robotic log2019_kg2024", "Bio2RDF_robotic_log2019", "Bio2RDF_schema_kg2024", "Robotic",
     f"{B_SUM}/bio2rdf2019_robotic_summary.json", "robotic"),
    ("Bio2RDF organic log2019_kg2024", "Bio2RDF_organic_log2019", "Bio2RDF_schema_kg2024", "Organic",
     f"{B_SUM}/bio2rdf2019_organic_summary.json", "organic"),
    ("Wikidata organic-full log2017_kg2017", "Wikidata_organic-full_log2017", "Wikidata_schema_kg2017", "Organic",
     f"{W_SUM}/wd_allorganic2017_summary.json", "queries"),
    ("Wikidata organic-full log2017_kg2018", "Wikidata_organic-full_log2017", "Wikidata_schema_kg2018", "Organic",
     f"{W_SUM}/wd_allorganic2017_kg2018_summary.json", "queries"),
    ("Wikidata organic-int1 log2017_kg2017", "Wikidata_organic-int1_log2017", "Wikidata_schema_kg2017", "Organic",
     f"{W_SUM}/wd_organic2017_summary.json", "queries"),
    ("Wikidata organic-int7 log2018_kg2018", "Wikidata_organic-int7_log2018", "Wikidata_schema_kg2018", "Organic",
     f"{W_SUM}/wd_organic2018_summary.json", "queries"),
    ("Wikidata robotic-int1 log2017_kg2017", "Wikidata_robotic-int1_log2017", "Wikidata_schema_kg2017", "Robotic",
     f"{W_SUM}/wd_robotic2017_summary.json", "queries"),
    ("Wikidata robotic-int7 log2018_kg2018", "Wikidata_robotic-int7_log2018", "Wikidata_schema_kg2018", "Robotic",
     f"{W_SUM}/wd_robotic2018_summary.json", "queries"),
]

def counts(summary_path, entries_key):
    s = json.load(open(summary_path, encoding="utf-8"))
    if "agent_breakdown" in s:                                   # Bio2RDF (sparql_log_preprocess.py)
        ab = s["agent_breakdown"]
        entries = {"records": s["records"], "known": ab.get("organic", 0) + ab.get("robotic", 0)}.get(
            entries_key, ab.get(entries_key))
        return dict(entries=entries, unique=s["unique_queries"], valid=s["valid"],
                    types=s["used_types"], preds=s["used_predicates"])
    return dict(entries=s[entries_key], unique=s["unique"], valid=s["valid"],      # Wikidata (wd_coverage.py)
                types=s["used_types"], preds=s["used_preds"])

def bio2rdf_kinds():
    k = {}
    for f in ("schema_elements_26subgraphs.csv", "schema_elements_17subgraphs.csv"):
        for r in csv.DictReader(open(f"{G}/bio2rdf-schema/{f}", encoding="utf-8")):
            k[r["Schema Element"]] = r["kind"]
    return k
B_KIND = bio2rdf_kinds()

def kind(el):
    if el.startswith(WD_ENT): return "type"
    if el.startswith(WD_PROP): return "predicate"
    return B_KIND[el]

def source_block(kg_id=None, schema_id=None, log_id=None):
    out = []
    if log_id:
        L = LOGS[log_id]
        t = ["src:%s a kgumeta:QueryLog" % log_id, "dct:title %s" % lit(L["title"])]
        t += ["dct:temporal %s" % period(a, b) for a, b in L["periods"]]
        if "page" in L: t.append("dcat:landingPage <%s>" % L["page"])
        if "download" in L: t.append("dcat:distribution [ a dcat:Distribution ; dcat:downloadURL <%s> ]" % L["download"])
        if "part_of" in L:
            t.append("prov:wasDerivedFrom src:%s" % L["part_of"])
            out.append(source_block(log_id=L["part_of"]))
        out.append(" ;\n    ".join(t) + " .\n")
    if schema_id:
        S = SCHEMAS[schema_id]
        t = ["src:%s a kgumeta:SchemaSnapshot" % schema_id, "dct:title %s" % lit(S["title"]),
             "kgumeta:schemaTypeCount %d" % S["types"], "kgumeta:schemaPredicateCount %d" % S["preds"],
             "kgumeta:schemaElementCount %d" % (S["types"] + S["preds"]),
             "prov:wasDerivedFrom src:%s" % S["kg"]]
        t += ["dcat:distribution %s" % dist(f, "text/" + ("csv" if f.endswith(".csv") else "plain"),
                                             os.path.basename(f)) for f in S["files"]]
        out.append(" ;\n    ".join(t) + " .\n")
        out.append(source_block(kg_id=S["kg"]))
    if kg_id:
        K = KGS[kg_id]
        t = ["src:%s a dcat:Dataset" % kg_id, "dct:title %s" % lit(K["title"]), "dcat:landingPage <%s>" % K["page"]]
        if "version" in K: t.append("dcat:version %s" % lit(K["version"]))
        if "download" in K: t.append("dcat:distribution [ a dcat:Distribution ; dcat:downloadURL <%s> ]" % K["download"])
        out.append(" ;\n    ".join(t) + " .\n")
    return "\n".join(out)

def write_dataset(name, log_id, schema_id, agent, summary, entries_key):
    csv_path = f"{G}/{name}_combined_schema_elements.csv"
    rows = [(r["Schema Element"], int(r["TotalCount"])) for r in csv.DictReader(open(csv_path, encoding="utf-8"))]
    rows.sort()
    c = counts(summary, entries_key)
    n_types = sum(1 for e, _ in rows if kind(e) == "type")
    n_preds = len(rows) - n_types
    assert (n_types, n_preds) == (c["types"], c["preds"]), (name, n_types, n_preds, c)
    S = SCHEMAS[schema_id]
    tse = S["types"] + S["preds"]
    stem = name.replace(" ", "_")
    kg = SCHEMAS[schema_id]["kg"]
    script = B_SCRIPT if name.startswith("Bio2RDF") else W_SCRIPT
    head = [
        "<%s%s> a kgumeta:KGUsageMetadata" % (DATA, stem),
        "dct:title %s" % lit("KG usage metadata: " + name),
        "dct:description %s" % lit("Usage of the schema elements of %s in the queries of %s. "
                                   "kgumeta:queryCount gives the number of distinct valid queries referencing an element."
                                   % (S["title"], LOGS[log_id]["title"])),
        "schema:about <%s>" % KGS[kg]["page"],
        "dct:license <https://creativecommons.org/licenses/by/4.0/>",
        "kgumeta:queryLog src:%s" % log_id,
        "kgumeta:schemaSnapshot src:%s" % schema_id,
        "prov:wasGeneratedBy [ a prov:Activity ; prov:used <%s> ]" % script,
        "kgumeta:agentType kgumeta:%s" % agent,
    ]
    head += ["dct:temporal %s" % period(a, b) for a, b in LOGS[log_id]["periods"]]
    head += [
        "kgumeta:logEntries %d" % c["entries"],
        "kgumeta:uniqueQueries %d" % c["unique"],
        "kgumeta:validUniqueQueries %d" % c["valid"],
        "kgumeta:usedSchemaTypes %d" % n_types,
        "kgumeta:usedSchemaPredicates %d" % n_preds,
        "kgumeta:usedSchemaElements %d" % len(rows),
        "kgumeta:schemaCoverage %.2f" % (100 * len(rows) / tse),
        "dcat:distribution %s" % dist(f"{G}/{name}_combined_schema_elements.csv", "text/csv", "CSV"),
        "dcat:distribution %s" % dist(f"{G}/{stem}.ttl", "text/turtle", "Turtle"),
    ]
    usage = ["[ a kgumeta:%s ; kgumeta:schemaElement %s ; kgumeta:queryCount %d ]"
             % ("TypeUsage" if kind(e) == "type" else "PredicateUsage", iri(e), n) for e, n in rows]
    head.append("kgumeta:elementUsage\n        " + " ,\n        ".join(usage))
    with open(f"{G}/{stem}.ttl", "w", encoding="utf-8", newline="\n") as f:
        f.write(PREFIXES + "\n" + " ;\n    ".join(head) + " .\n\n" + source_block(schema_id=schema_id, log_id=log_id))
    print("%-40s %6d elements (%d types, %d predicates), coverage %.2f%%"
          % (name, len(rows), n_types, n_preds, 100 * len(rows) / tse))

def write_content_2017():
    types = set(l.strip() for l in open(f"{G}/wikidata-schema/types_2017.txt") if l.strip())
    inst = [(r["class"], int(r["instances"])) for r in csv.DictReader(open(f"{G}/wikidata-supply/instances_per_class_2017.csv"))
            if r["class"] in types]
    inst.sort()
    parts = ["[ void:class wd:%s ; void:entities %d ]" % (q, n) for q, n in inst]
    with open(f"{G}/Wikidata_kg2017_content.ttl", "w", encoding="utf-8", newline="\n") as f:
        f.write(PREFIXES + "\n")
        f.write("src:Wikidata_kg2017 a void:Dataset ;\n    dct:description %s ;\n    void:classPartition\n        %s .\n\n"
                % (lit("Class sizes in the 2017 Wikidata dump: for every class of the 2017 schema with at least one "
                       "instance, the number of entities that are direct instances of it (wdt:P31)."),
                   " ,\n        ".join(parts)))
        f.write(source_block(kg_id="Wikidata_kg2017"))
    print("Wikidata_kg2017_content.ttl: %d classes with instances" % len(inst))

def write_sources():
    """All query logs, schema snapshots and KG versions in one file (the target of src: IRIs)."""
    blocks = [source_block(log_id=k) for k in LOGS if "part_of" not in LOGS[k]]
    blocks += [source_block(log_id=k).split("\n\n")[-1] for k in LOGS if "part_of" in LOGS[k]]
    blocks += [source_block(schema_id=k).split("\n\n")[0] for k in SCHEMAS]
    blocks += [source_block(kg_id=k) for k in KGS]
    with open(f"{G}/sources.ttl", "w", encoding="utf-8", newline="\n") as f:
        f.write(PREFIXES + "\n" + "\n".join(b if b.endswith("\n") else b + "\n" for b in blocks))
    print("sources.ttl: %d logs, %d schema snapshots, %d KG versions" % (len(LOGS), len(SCHEMAS), len(KGS)))

if __name__ == "__main__":
    for d in DATASETS:
        write_dataset(*d)
    write_content_2017()
    write_sources()
