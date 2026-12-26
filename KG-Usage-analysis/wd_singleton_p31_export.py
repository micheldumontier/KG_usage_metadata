"""Export the P31 values and English labels of the organic singleton classes from the 2017 KG.

Step 2 of the class-validation check (see analysis-results/wikidata-class-validation/README.md).
Reads the class list written by wd_class_validation.py and queries a SPARQL endpoint that holds
the 2017 Wikidata KG (wikidata-20170821 dump; we used a Blazegraph instance loaded with it).
The live Wikidata endpoint must NOT be used: it returns today's statements, not 2017's.

Usage (from the repo root):
    python KG-Usage-analysis/wd_singleton_p31_export.py <sparql-endpoint-url>

Input : analysis-results/wikidata-class-validation/organic_singletons_2017.csv  (column: class)
Output: analysis-results/wikidata-class-validation/organic_singletons_p31_2017.csv
        (columns: class, p31, label; one row per P31 value, an empty p31 if the class has none)
"""
import csv, sys
import requests

D = "analysis-results/wikidata-class-validation"
IN = f"{D}/organic_singletons_2017.csv"
OUT = f"{D}/organic_singletons_p31_2017.csv"
BATCH = 200

Q = """PREFIX wd:   <http://www.wikidata.org/entity/>
PREFIX wdt:  <http://www.wikidata.org/prop/direct/>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
SELECT ?c ?p31 ?label WHERE {
  VALUES ?c { %s }
  OPTIONAL { ?c wdt:P31 ?p31 }
  OPTIONAL { ?c rdfs:label ?label FILTER(lang(?label) = "en") }
}"""

if len(sys.argv) < 2:
    sys.exit(__doc__)
endpoint = sys.argv[1]

qids = [r["class"] for r in csv.DictReader(open(IN, encoding="utf-8"))]
s = requests.Session()
s.trust_env = False          # ignore system proxy settings (a local endpoint needs no proxy)

rows = []
for i in range(0, len(qids), BATCH):
    vals = " ".join("wd:" + q for q in qids[i:i + BATCH])
    r = s.post(endpoint, data={"query": Q % vals},
               headers={"Accept": "application/sparql-results+json"}, timeout=300)
    r.raise_for_status()
    for b in r.json()["results"]["bindings"]:
        rows.append({"class": b["c"]["value"].rsplit("/", 1)[-1],
                     "p31": b.get("p31", {}).get("value", "").rsplit("/", 1)[-1],
                     "label": b.get("label", {}).get("value", "")})
    print(f"{min(i + BATCH, len(qids)):,} of {len(qids):,} classes done")

with open(OUT, "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=["class", "p31", "label"])
    w.writeheader()
    w.writerows(rows)
print(f"classes with a P31 value: {len({r['class'] for r in rows if r['p31']}):,} of {len(qids):,}")
print(f"wrote {OUT}")
