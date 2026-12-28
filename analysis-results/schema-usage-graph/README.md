# Bio2RDF schema usage graph (`fig:l5`)

The 2024 Bio2RDF schema (26 subgraphs) drawn as a graph, one panel per dataset: nodes are schema types; two types are connected when a schema predicate links
instances of the first type to instances of the second. Types without such a link are placed in a
row at the bottom of their panel. Colour and size of a used type show the number
of unique organic queries referencing it; colour and width of an edge show the number referencing
its predicate (when several predicates link the same two types, the most-used one). One blue hue, light = rarely used,
dark = most used, log scale; unused types and predicates are grey. The two edges between datasets
(goa GO-Annotation – sgd Protein / RNA) are left out of the static figure only.

The static figure (`schema_usage_graph.png`) has a panel only for the 14 datasets with at least one
used type; the seven datasets without any (ndc, mesh, hgnc, taxonomy, sider, lsr, obo) are listed
below it. It is drawn at its printed width (7 in), labels the most-used types (at most two per
dataset, each used in at least 15 queries), and is reproducible: the layout does not depend on
Python's hash seed. The interactive version (`index.html`) shows all 21 datasets.

Run (from the repo root): `python3 KG-Usage-analysis/schema_usage_graph.py [usage csv]`

Input: `generated-usage-metadata/Bio2RDF organic log2019_kg2024_combined_schema_elements.csv`
(default), `generated-usage-metadata/bio2rdf-schema/raw/schema_patterns_26subgraphs.csv`,
`generated-usage-metadata/bio2rdf-schema/schema_elements_26subgraphs.csv`.

Output (this folder): `schema_usage_graph.png` (figure for the paper), `index.html` (interactive
version, replaces the page at marmhm.github.io/Schema-usage-graph: click a type or an edge for its
IRI, count and predicates; search box and a list of all 541 schema elements with their counts).
