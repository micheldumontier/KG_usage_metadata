"""Top-10 frequent schema types per log (Tables tab:top10bio / tab:top10wd) and the top-50
type overlaps between paired logs (Section 4.8.3, "24% to 46%").

Counts are the unique-query counts of the released per-element files; ranking within a
single log is unaffected by time normalization, so no durations are needed here.

Usage:  python KG-Usage-analysis/top_types_tables.py
Writes: analysis-results/usage-patterns/{top10_bio2rdf.tex, top10_wikidata.tex, top50_overlap.txt}"""
import os, re, csv
import pandas as pd

G = "generated-usage-metadata"
OUT = "analysis-results/usage-patterns"
LOGS = {
 "A": "Bio2RDF log2013kg2024_combined_schema_elements.csv",
 "B": "Bio2RDF log2019kg2024_combined_schema_elements.csv",
 "C": "Bio2RDF robotic log2019_kg2024_combined_schema_elements.csv",
 "D": "Bio2RDF organic log2019KG2024_combined_schema_elements.csv",
 "E": "Wikidata log2017kg2017_combined_schema_elements.csv",
 "F": "Wikidata log2017kg2018_combined_schema_elements.csv",
 "G": "Wikidata robotic log2017_kg2017_combined_schema_elements.csv",
 "H": "Wikidata organic-int1 log2018_kg2018_combined_schema_elements.csv",  # int1 vs KG2017 (Table 4 row); filename is historical
 "L": "Wikidata robotic log2018_kg2018_combined_schema_elements.csv",
 "M": "Wikidata organic-int7 log2018_kg2018_combined_schema_elements.csv",
}
VOC = re.compile(r'_vocabulary:(.+)$'); QID = re.compile(r'/entity/(Q\d+)$')

# Bio2RDF type/predicate membership from the released schema (not guessed from capitalization)
KIND = {}
with open(os.path.join(G, "bio2rdf-schema", "schema_elements_26subgraphs.csv")) as f:
    r = csv.reader(f); next(r)
    for row in r:
        if len(row) > 1: KIND[row[0].strip()] = row[1].strip()
LABEL = {}
for line in open(os.path.join(G, "wikidata-schema", "qid_labels_en.tsv"), encoding="utf-8"):
    if "\t" in line:
        q, l = line.rstrip("\n").split("\t", 1); LABEL[q] = l

def is_type(e):
    if VOC.search(e): return KIND.get(e) == "type"
    return bool(QID.search(e))
def name(e):
    if "bio2rdf.org/" in e:
        return e.split("bio2rdf.org/")[1].replace("_vocabulary:", ":").replace("_", r"\_")
    q = QID.search(e).group(1)
    return f"{LABEL[q]} ({q})" if q in LABEL else q
def top(p, k):
    d = pd.read_csv(os.path.join(G, LOGS[p]))
    d.columns = ["element", "count"]
    d = d[d["element"].map(is_type)].nlargest(k, "count")
    return list(zip(d["element"], d["count"].astype(int)))

def latex_rows(cols, pairs):
    T = {p: top(p, 10) for p in cols}; shared = {}
    for a, b in pairs:
        c = {e for e, _ in T[a]} & {e for e, _ in T[b]}; shared[a] = shared[b] = c
    rows = []
    for i in range(10):
        cells = []
        for p in cols:
            e, n = T[p][i]; t = name(e)
            cells.append((r"\textbf{%s}" % t if e in shared[p] else t) + f" ({n:,})")
        rows.append(f"{i + 1} & " + " & ".join(cells) + r" \\")
    return "\n".join(rows) + "\n"

os.makedirs(OUT, exist_ok=True)
open(f"{OUT}/top10_bio2rdf.tex", "w", encoding="utf-8").write(latex_rows("ABCD", [("A", "B"), ("C", "D")]))
open(f"{OUT}/top10_wikidata.tex", "w", encoding="utf-8").write(latex_rows("GHLM", [("G", "H"), ("L", "M")]))

PAIRS = [("A", "B", "Bio2RDF all 2013 vs 2019"), ("C", "D", "Bio2RDF robotic vs organic 2019"),
         ("G", "H", "Wikidata robotic vs organic 2017 (int1)"), ("L", "M", "Wikidata robotic vs organic 2018 (int7)"),
         ("H", "M", "Wikidata organic 2017 vs 2018 (int1 vs int7)"), ("G", "L", "Wikidata robotic 2017 vs 2018 (int1 vs int7)")]
lines = []
for a, b, lab in PAIRS:
    sa, sb = {e for e, _ in top(a, 50)}, {e for e, _ in top(b, 50)}
    lines.append(f"{lab:46s} common {len(sa & sb):2d}/50 = {100 * len(sa & sb) / len(sa):.0f}%")
open(f"{OUT}/top50_overlap.txt", "w", encoding="utf-8").write("\n".join(lines) + "\n")
print("\n".join(lines))
