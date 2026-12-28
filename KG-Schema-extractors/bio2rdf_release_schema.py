"""Extract the schema of a past Bio2RDF release (types and predicates) from the release's
per-dataset statistics files, published at https://download.bio2rdf.org/files/release/<n>/<dataset>/.
No SPARQL endpoint serves these releases any more, so the statistics files are the only source.

Two file formats are read, recognised by their name:
  Release 2  bio2rdf-<dataset>-statistics.nt.gz   (also sparqled-*-statistics.nt.gz; same result)
             types:      objects of dataset_vocabulary:has_type
             predicates: objects of dataset_vocabulary:has_predicate
  Release 3  bio2rdf-<dataset>-R3-statistics.nq   (VoID partitions)
             types:      void:class of the nodes typed bio2rdf.dataset_vocabulary:Dataset-Type-Count
                         (the class partitions of the dataset)
             predicates: void:property of the nodes typed
                         bio2rdf.dataset_vocabulary:Dataset-Property-Count (the property partitions)

In both formats only Bio2RDF vocabulary IRIs (http://bio2rdf.org/<dataset>_vocabulary:<name>) are
kept; the dataset-description vocabulary (dataset_vocabulary, bio2rdf.dataset_vocabulary) is left
out, *_vocabulary:Resource is left out of the types, and IRIs containing whitespace are left out
(two malformed predicate IRIs in the Release 3 files: 'kegg_vocabulary:statistic  n' and
'obo_vocabulary:xref; umls_cui'). Unlike the 2024 schema (schema_gnrator_Bio2RDF.py), these lists
contain all predicates and all instantiated types, not only predicates that link two vocabulary
types.

Reproduces the committed files exactly (checked 2026-12-28 against the files downloaded from the
URLs above):
  Release 2: 157 types, 628 predicates  (21 datasets; pubmed and wormbase have no statistics file)
  Release 3: 351 types, 1,744 predicates

Usage: python3 bio2rdf_release_schema.py <directory with the downloaded statistics files> <out_prefix>
  e.g. ... r2stats generated-usage-metadata/bio2rdf-schema-release2/r2
       ... r3stats generated-usage-metadata/bio2rdf-schema-release3/r3
Output: <out_prefix>_types.txt, <out_prefix>_predicates.txt (one IRI per line, sorted)"""
import sys, gzip, glob, os, re
from collections import defaultdict

HAS_TYPE = re.compile(rb'dataset_vocabulary:has_type>\s+<(http://bio2rdf\.org/[^>]+)>')
HAS_PRED = re.compile(rb'dataset_vocabulary:has_predicate>\s+<(http://bio2rdf\.org/[^>]+)>')
VOC = re.compile(r'^http://bio2rdf\.org/([A-Za-z0-9_.\-]+)_vocabulary:(.+)$')
NQ = re.compile(r'^<([^>]+)> <([^>]+)> <([^>]+)> <[^>]+> \.\s*$')      # IRI objects only
RDF_TYPE = "http://www.w3.org/1999/02/22-rdf-syntax-ns#type"
VOID_CLASS = "http://rdfs.org/ns/void#class"
VOID_PROP = "http://rdfs.org/ns/void#property"
TYPE_PART = "http://bio2rdf.org/bio2rdf.dataset_vocabulary:Dataset-Type-Count"
PROP_PART = "http://bio2rdf.org/bio2rdf.dataset_vocabulary:Dataset-Property-Count"
DESCRIPTION_VOCABULARIES = {"dataset", "bio2rdf.dataset"}

def keep(iri, is_type):
    v = VOC.match(iri)
    if not v or v.group(1) in DESCRIPTION_VOCABULARIES or re.search(r'\s', iri):
        return False
    return not (is_type and v.group(2) == "Resource")

stats_dir, out = sys.argv[1], sys.argv[2]
types, preds = set(), set()

# Release 2: has_type / has_predicate
for fp in sorted(glob.glob(os.path.join(stats_dir, "*statistics.nt.gz"))):
    with gzip.open(fp, 'rb') as f:
        for line in f:
            for m in HAS_TYPE.finditer(line):
                iri = m.group(1).decode('utf-8', 'ignore')
                if keep(iri, True): types.add(iri)
            for m in HAS_PRED.finditer(line):
                iri = m.group(1).decode('utf-8', 'ignore')
                if keep(iri, False): preds.add(iri)

# Release 3: VoID class and property partitions
for fp in sorted(glob.glob(os.path.join(stats_dir, "*-R3-statistics.nq"))):
    node_types, node_class, node_prop = defaultdict(set), defaultdict(set), defaultdict(set)
    with open(fp, encoding='utf-8', errors='replace') as f:
        for line in f:
            m = NQ.match(line)
            if not m:
                continue
            s, p, o = m.groups()
            if p == RDF_TYPE: node_types[s].add(o)
            elif p == VOID_CLASS: node_class[s].add(o)
            elif p == VOID_PROP: node_prop[s].add(o)
    for s, cs in node_class.items():
        if TYPE_PART in node_types[s]:
            types |= {c for c in cs if keep(c, True)}
    for s, ps in node_prop.items():
        if PROP_PART in node_types[s]:
            preds |= {q for q in ps if keep(q, False)}

ds = set(VOC.match(e).group(1) for e in types | preds)
with open(out + "_types.txt", "w", encoding="utf-8") as f:
    f.write("\n".join(sorted(types)))
with open(out + "_predicates.txt", "w", encoding="utf-8") as f:
    f.write("\n".join(sorted(preds)))
print(f"datasets: {len(ds)}  types: {len(types)}  predicates: {len(preds)}  TSE: {len(types)+len(preds)}")
print("datasets:", " ".join(sorted(ds)))
