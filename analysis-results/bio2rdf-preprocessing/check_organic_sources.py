"""Who sends the schema-bearing organic queries of the Bio2RDF 2019 log? (Diagnostic for the
composition paragraph of sec:bio2rdfresults; not used to reclassify any query.)

Bio2RDF queries are classified as organic when their user agent looks like a browser
(classify_agent in sparql_log_preprocess.py). A browser user agent does not prove that a person
sent the query. This script describes the organic queries that reference at least one schema
element (the 764 "schema-bearing" queries that produce every organic result in the paper) and
compares them with the schema-less organic queries, to see whether they come from many senders
or from a few automated sources. The log has no IP address or host, so a "source" can only be
seen through the user-agent string, the timestamps and the query text.

Parsing and schema matching are exactly those of sparql_log_preprocess.py (sparqljs worker,
clean() before deduplication, canonical 26-subgraph schema), so the counts equal
analysis-results/bio2rdf-preprocessing/bio2rdf2019_organic_summary.json
(12,579 unique, 8,140 valid, 764 schema-bearing).

Reported for schema-bearing and schema-less valid queries separately:
  1. user agents: number of distinct agent strings, and the share of unique queries and of log
     entries sent by the top 1, 5 and 10 agents (a query sent by several agents counts for each)
  2. repetition: log entries per unique query (median, share sent once, top queries)
  3. timing: per agent, log entries per minute; share of entries sent in a minute in which the
     same agent sent >= 10 entries (a rough burst indicator); number of distinct days
  4. query patterns: queries abstracted by replacing IRIs, prefixed names, literals and numbers
     with placeholders and renaming variables; distinct patterns and the share of the top 10
A table with one row per schema-bearing query (agents, entries, first and last timestamp,
pattern id, schema elements, query text) is written for manual inspection.

Run from the repository root (server; needs Node and the sparqljs worker):
  python3 analysis-results/bio2rdf-preprocessing/check_organic_sources.py <bio2rdf 2019 log.csv>
Output: console (save as analysis-results/bio2rdf-preprocessing/check_organic_sources.log) and
  out/bio2rdf2019_organic_schema_bearing_sources.csv
"""
import csv, re, sys, statistics, importlib.util
from collections import Counter, defaultdict
from datetime import datetime

spec = importlib.util.spec_from_file_location("pv", "Schema-coverage-method/sparql_log_preprocess.py")
pv = importlib.util.module_from_spec(spec); spec.loader.exec_module(pv)
SCHEMA = "generated-usage-metadata/bio2rdf-schema/schema_elements_26subgraphs.csv"
OUT_CSV = "out/bio2rdf2019_organic_schema_bearing_sources.csv"
LOG = sys.argv[1]

# ---- 1. organic queries, exactly as the main pipeline sees them -----------------------------
counts, stats = pv.stream_unique(LOG, "organic", False)
items = list(counts.items())
print(f"organic log entries {stats['agent_organic']:,}, unique queries {len(items):,}")

# ---- 2. second pass: agent, timestamp and domain of every organic entry ---------------------
entries = defaultdict(list)                      # cleaned query -> [(agent, timestamp, domain)]
with open(LOG, newline='', encoding='utf-8', errors='replace') as f:
    reader = csv.reader(line.replace('\x00', '') for line in f)
    next(reader)
    for row in reader:
        if len(row) != 4:
            continue
        q, domain, agent, ts = row
        if pv.classify_agent(agent, False) == "organic":
            entries[pv.clean(q)].append((agent.strip(), ts.strip(), domain.strip()))
print("sample timestamps:", [e[1] for e in list(entries.values())[0][:3]])
print("domains (all organic entries):", Counter(e[2] for v in entries.values() for e in v).most_common(5))

# ---- 3. parse and match the schema ----------------------------------------------------------
classes, predicates = pv.load_schema(SCHEMA)
res = pv.parse_batch_sparqljs(items, "out")
groups = {"schema-bearing": [], "schema-less": []}
elements = {}
for (q, _n), (ok, iris, preds, _path, _c) in zip(items, res):
    if not ok:
        continue
    used = (iris & classes) | (preds & predicates)
    groups["schema-bearing" if used else "schema-less"].append(q)
    if used:
        elements[q] = used
print(f"valid {sum(len(v) for v in groups.values()):,}: schema-bearing {len(groups['schema-bearing']):,}, "
      f"schema-less {len(groups['schema-less']):,}\n")

# ---- helpers --------------------------------------------------------------------------------
def parse_ts(s):
    s = s[:-1] + "+00:00" if s.endswith("Z") else s    # Python < 3.11 fromisoformat rejects "Z"
    for fmt in (None, "%d/%b/%Y:%H:%M:%S %z", "%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S"):
        try:
            return datetime.fromisoformat(s) if fmt is None else datetime.strptime(s, fmt)
        except ValueError:
            continue
    return None

IRI = re.compile(r'<[^>\s]*>')
LIT = re.compile(r'"(?:[^"\\]|\\.)*"|\'(?:[^\'\\]|\\.)*\'')
PNAME = re.compile(r'(?<![\w?$])[A-Za-z][\w\-]*:[\w\-.]*[\w\-]')
NUM = re.compile(r'(?<![\w?$])\d+(?:\.\d+)?\b')
VAR = re.compile(r'[?$]\w+')
PREFIX_LINE = re.compile(r'(?i)\bPREFIX\s+[\w\-]*:\s*<[^>]*>')
def pattern(q):
    """Abstract query pattern: constants and variable names removed (approximate)."""
    p = PREFIX_LINE.sub('', q)
    p = LIT.sub('"L"', p)
    p = IRI.sub('<I>', p)
    p = PNAME.sub('<I>', p)
    p = NUM.sub('N', p)
    names = {}
    p = VAR.sub(lambda m: names.setdefault(m.group(0).lower(), f"?v{len(names)}"), p)
    return re.sub(r'\s+', ' ', p).strip().lower()

def pct(a, b):
    return f"{100.0 * a / b:.1f}%" if b else "-"

# ---- 4. report per group --------------------------------------------------------------------
pattern_id = {}
for name, qs in groups.items():
    ents = [e for q in qs for e in entries[q]]
    n_q, n_e = len(qs), len(ents)
    print(f"=== {name}: {n_q:,} unique queries, {n_e:,} log entries")

    # 1. user agents
    q_by_agent, e_by_agent = Counter(), Counter(e[0] for e in ents)
    for q in qs:
        for a in {e[0] for e in entries[q]}:
            q_by_agent[a] += 1
    multi = sum(1 for q in qs if len({e[0] for e in entries[q]}) > 1)
    print(f"  distinct user agents {len(e_by_agent):,}; queries sent by more than one agent {multi:,} ({pct(multi, n_q)})")
    for k in (1, 5, 10):
        tq = sum(c for _a, c in q_by_agent.most_common(k))
        te = sum(c for _a, c in e_by_agent.most_common(k))
        print(f"  top {k:>2} agents: {pct(tq, n_q)} of unique queries, {pct(te, n_e)} of log entries")
    print("  top 10 agents by unique queries (queries, entries):")
    for a, c in q_by_agent.most_common(10):
        print(f"    {c:>6,} {e_by_agent[a]:>7,}  {a[:150]}")

    # 2. repetition
    per_q = sorted((len(entries[q]) for q in qs), reverse=True)
    if per_q:
        once = sum(1 for x in per_q if x == 1)
        print(f"  entries per unique query: median {statistics.median(per_q):g}, max {per_q[0]:,}; "
              f"sent once {once:,} ({pct(once, n_q)}); top 10 queries {pct(sum(per_q[:10]), n_e)} of entries")

    # 3. timing
    minute, days, unparsed = Counter(), set(), 0
    for a, ts, _d in ents:
        t = parse_ts(ts)
        if t is None:
            unparsed += 1; continue
        minute[(a, t.strftime("%Y-%m-%d %H:%M"))] += 1
        days.add(t.date())
    burst = sum(c for c in minute.values() if c >= 10)
    print(f"  distinct days {len(days):,}; entries in an agent-minute with >= 10 entries {burst:,} "
          f"({pct(burst, n_e - unparsed)}); max entries by one agent in one minute "
          f"{max(minute.values()) if minute else 0:,}; unparsed timestamps {unparsed:,}")

    # 4. abstract patterns
    pq = Counter(pattern(q) for q in qs)
    top = sum(c for _p, c in pq.most_common(10))
    print(f"  distinct abstract patterns {len(pq):,}; top 10 patterns {pct(top, n_q)} of unique queries")
    for i, (p, c) in enumerate(pq.most_common(5), 1):
        print(f"    #{i} {c:>6,}  {p[:200]}")
    if name == "schema-bearing":
        for i, (p, _c) in enumerate(pq.most_common(), 1):
            pattern_id[p] = i
    print()

# ---- 5. one row per schema-bearing query ---------------------------------------------------
with open(OUT_CSV, "w", newline='', encoding='utf-8') as f:
    w = csv.writer(f)
    w.writerow(["entries", "n_agents", "agents", "first_ts", "last_ts", "pattern_id",
                "schema_elements", "query"])
    for q in sorted(groups["schema-bearing"], key=lambda q: -len(entries[q])):
        es = entries[q]
        tss = sorted(t for t in (parse_ts(e[1]) for e in es) if t is not None)
        ags = Counter(e[0] for e in es)
        w.writerow([len(es), len(ags), " | ".join(a for a, _c in ags.most_common()),
                    tss[0].isoformat() if tss else "", tss[-1].isoformat() if tss else "",
                    pattern_id[pattern(q)], " ".join(sorted(elements[q])), q])
print(f"wrote {OUT_CSV}")
