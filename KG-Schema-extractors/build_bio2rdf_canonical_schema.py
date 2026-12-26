"""Build the canonical Bio2RDF (26-subgraph) schema from the raw output of
schema_gnrator_Bio2RDF.py.

INPUTS (generated-usage-metadata/bio2rdf-schema/raw/, the original extraction against the
Bio2RDF endpoint)
- all_classes.csv                  Query 1 output, column "All Classes": every class that a
                                   resource in a Bio2RDF dataset graph is rdf:type /
                                   rdfs:subClassOf of (not deduplicated).
- schema_patterns_26subgraphs.csv  Query 2 output, columns Class1, Predicate, Class2: one row
                                   per pattern "instance of Class1 --Predicate--> instance of
                                   Class2".

CONSTRUCTION
- A Bio2RDF schema type is an IRI matching http://bio2rdf.org/DATASET_vocabulary:ELEMENT,
  excluding the generic *_vocabulary:Resource class.
- types      = distinct Bio2RDF schema types in all_classes.csv                      (350)
- predicates = distinct Bio2RDF vocabulary predicates in schema_patterns rows whose Class1
               AND Class2 are both Bio2RDF schema types                              (191)
  (predicates linking two typed Bio2RDF classes; W3C terms such as rdf:type and rows
  involving *_vocabulary:Resource are thereby excluded).

OUTPUTS (generated-usage-metadata/bio2rdf-schema/)
- types_26subgraphs.txt, predicates_26subgraphs.txt, one IRI per line, sorted
- schema_elements_26subgraphs.csv, "Schema Element,kind": types, then predicates (541)
- schema_elements_17subgraphs.csv, same format, 2013 subset (395; see below)
The script checks its output against the committed files and reports any difference.

17-SUBGRAPH SCHEMA (TSE of Bio2RDF All log2013, 395 elements)
- schema_elements_17subgraphs.csv: the 26-subgraph schema restricted to the 17 datasets with
  query logs in the 2013 log: sgd, taxonomy, homologene, bioportal, kegg, pharmgkb, hgnc, omim,
  ctd, drugbank, mgi, goa, wormbase, affymetrix, ncbigene, irefindex, sider (list from
  KG-Usage-analysis/Bio2RDF-federated-querying/2013KG-get_datasets_relationships_bio2rdf.ipynb,
  cell 3). bioportal contributes no element.
- One exception: ctd_vocabulary:Gene-Disease-Association is excluded. It is in the current
  ctd subgraph but not in the published 2013 schema (Bio2RDF most likely added the class after
  2013). Result: 270 types + 125 predicates, the same set as the earlier
  schema-Bio2RDF-17Subgraphs.csv, which this file replaces.
"""
import csv, os, re

DIR = "generated-usage-metadata/bio2rdf-schema"
RAW = f"{DIR}/raw"
VOCAB = re.compile(r"^http://[Bb]io2rdf\.org/\w+_vocabulary:")


DATASETS_2013 = ["sgd", "taxonomy", "homologene", "bioportal", "kegg", "pharmgkb", "hgnc",
                 "omim", "ctd", "drugbank", "mgi", "goa", "wormbase", "affymetrix", "ncbigene",
                 "irefindex", "sider"]
NOT_IN_2013 = {"http://bio2rdf.org/ctd_vocabulary:Gene-Disease-Association"}


def dataset(iri):
    return re.match(r"^http://bio2rdf\.org/(\w+?)_vocabulary:", iri).group(1)


def is_type(iri):
    return bool(VOCAB.match(iri)) and not iri.endswith(":Resource")


def build():
    with open(f"{RAW}/all_classes.csv", newline="", encoding="utf-8") as f:
        r = csv.reader(f); next(r)
        types = sorted({row[0].strip() for row in r if row and is_type(row[0].strip())})
    preds = set()
    with open(f"{RAW}/schema_patterns_26subgraphs.csv", newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            c1, p, c2 = row["Class1"].strip(), row["Predicate"].strip(), row["Class2"].strip()
            if VOCAB.match(p) and is_type(c1) and is_type(c2):
                preds.add(p)
    return types, sorted(preds)


def render(types, preds):
    elements = "Schema Element,kind\n" + "".join(f"{t},type\n" for t in types) \
               + "".join(f"{p},predicate\n" for p in preds)
    return {"types_26subgraphs.txt": "\n".join(types) + "\n",
            "predicates_26subgraphs.txt": "\n".join(preds) + "\n",
            "schema_elements_26subgraphs.csv": elements.replace("\n", "\r\n")}  # csv-module line ends


def render17(types, preds):
    keep = lambda e: dataset(e) in DATASETS_2013 and e not in NOT_IN_2013
    t17, p17 = [t for t in types if keep(t)], [p for p in preds if keep(p)]
    text = ("Schema Element,kind\n" + "".join(f"{t},type\n" for t in t17)
            + "".join(f"{p},predicate\n" for p in p17)).replace("\n", "\r\n")
    return t17, p17, text


def main():
    types, preds = build()
    print(f"types: {len(types)}  predicates: {len(preds)}  total: {len(types) + len(preds)}")
    for name, text in render(types, preds).items():
        path = f"{DIR}/{name}"
        if os.path.exists(path):
            with open(path, newline="", encoding="utf-8") as f:
                old = f.read()
            same = old.replace("\r\n", "\n") == text.replace("\r\n", "\n")
            print(f"{name}: {'identical to the committed file' if same else 'DIFFERS from the committed file'}")
        with open(path, "w", newline="", encoding="utf-8") as f:
            f.write(text)
    t17, p17, text17 = render17(types, preds)
    print(f"17 subgraphs: types: {len(t17)}  predicates: {len(p17)}  total: {len(t17) + len(p17)}")
    path17 = f"{DIR}/schema_elements_17subgraphs.csv"
    if os.path.exists(path17):
        with open(path17, newline="", encoding="utf-8") as f:
            same = f.read().replace("\r\n", "\n") == text17.replace("\r\n", "\n")
        print(f"schema_elements_17subgraphs.csv: {'identical to the committed file' if same else 'DIFFERS from the committed file'}")
    with open(path17, "w", newline="", encoding="utf-8") as f:
        f.write(text17)


if __name__ == "__main__":
    main()
