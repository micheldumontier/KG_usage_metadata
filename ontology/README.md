# KG Usage Metadata vocabulary (KGUmeta)

Terms for describing how the schema elements (types and predicates) of a knowledge graph are used
in the queries of a SPARQL query log. The vocabulary reuses DCAT, Dublin Core, PROV and VoID and
adds only what they do not cover:

| Term | Meaning |
|---|---|
| `kgumeta:KGUsageMetadata` | a `dcat:Dataset` describing the usage of one schema snapshot in one query log |
| `kgumeta:QueryLog`, `kgumeta:SchemaSnapshot` | the inputs (`dcat:Dataset` subclasses) |
| `kgumeta:queryLog`, `kgumeta:schemaSnapshot` | links to the inputs (subproperties of `prov:wasDerivedFrom`) |
| `kgumeta:agentType` | `kgumeta:Organic`, `Robotic`, `OrganicAndRobotic`, `AllAgents` |
| `kgumeta:elementUsage` → `kgumeta:TypeUsage` / `PredicateUsage` | usage of one element: `kgumeta:schemaElement`, `kgumeta:queryCount` |
| `kgumeta:logEntries`, `uniqueQueries`, `validUniqueQueries` | query counts of the log |
| `kgumeta:usedSchemaTypes`, `usedSchemaPredicates`, `usedSchemaElements`, `schemaCoverage` | usage summary |
| `kgumeta:schemaTypeCount`, `schemaPredicateCount`, `schemaElementCount` | size of a schema snapshot |

Namespace: `https://w3id.org/kgumeta#`; data IRIs: `https://w3id.org/kgumeta/data/<name>`.

Files:
- `kgumeta.ttl` — the vocabulary (OWL/RDFS, Turtle)
- `w3id/.htaccess` — redirect rules for w3id.org; to register the namespace, add this file as
  `kgumeta/.htaccess` to a fork of <https://github.com/perma-id/w3id.org> and open a pull request

The data that uses the vocabulary is in `generated-usage-metadata/*.ttl`, written by
`generated-usage-metadata/csv_to_rdf.py`.
