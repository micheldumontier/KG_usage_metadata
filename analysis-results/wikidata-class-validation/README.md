# Wikidata class validation: are the extracted classes real classes?

**Purpose.** Produces the numbers in §4.7.2 ("Validity of the extracted classes"). Wikidata
classes are extracted as every object of `wdt:P31` or `wdt:P279` in the 2017 KG, so some may be
glitches. Each class gets a *support*: the number of times it is the object of `P31` or `P279`
(instances + subclasses); a *singleton* has support 1. Part 1 compares all 103,355 extracted
classes with the classes used and not used in Wikidata organic-full log2017_kg2017 (and, for
reference, the classes used in Wikidata robotic-int1 log2017_kg2017), and compares type coverage
over all extracted classes with type coverage over only the classes that have an instance.
Part 2 checks **every** singleton class used in organic queries (2,023, no sample) for two markers that it was modelled as a class, using 2017 data
only: its own `P279` (subclass of) statement, and being a direct instance of *metaclass*
(Q19478619), *second-order class* (Q24017414), *third-order class* (Q24017465) or
*variable-order class* (Q23958852). Subclasses of these four are not followed: in the 2017 KG
one class (Q20026787) is a subclass of *metaclass* and puts *chemical compound* and about
504,000 ordinary classes under it.

**Run** (from the repo root; `D=analysis-results/wikidata-class-validation`):
```
# 1. class profiles + singleton list (P279 marker only, metaclass columns still empty)
python KG-Usage-analysis/wd_class_validation.py $D/wd_allorganic2017_used.csv $D/wd_robotic2017_used.csv $D/wd_organic_int1_2017_used.csv > $D/class_validation.txt
# 2. P31 values and labels of the singletons, from a SPARQL endpoint holding the 2017 KG
#    (not the live Wikidata endpoint, which returns today's data)
python KG-Usage-analysis/wd_singleton_p31_export.py <sparql-endpoint-url>
# 3. rerun step 1: now adds the metaclass marker and the labels
python KG-Usage-analysis/wd_class_validation.py $D/wd_allorganic2017_used.csv $D/wd_robotic2017_used.csv $D/wd_organic_int1_2017_used.csv > $D/class_validation.txt
```
Step 2 is only needed once; its output is in this folder, so steps 1 and 3 can be rerun without
an endpoint.

**Input.**
- `wd_allorganic2017_used.csv`, `wd_robotic2017_used.csv` (this folder): types and predicates
  used in each log, with the number of unique queries; copies of the output of
  `KG-Usage-analysis/wd_coverage.py allorganic2017` and `robotic2017`.
- `wd_organic_int1_2017_used.csv` (this folder): the same for Wikidata organic-int1
  log2017_kg2017 (copy of `wd_coverage.py organic2017` output), used only for the coverage
  comparison.
- `generated-usage-metadata/wikidata-schema/types_2017.txt` (the 103,355 extracted classes).
- `generated-usage-metadata/wikidata-supply/instances_per_class_2017.csv` (instances per class).
- `generated-usage-metadata/wikidata-schema/p279_edges_2017.tsv` (not in git; produced by
  `KG-Schema-extractors/wd_p279_edges.py` from the 2017 dump).
- Step 2: a SPARQL endpoint loaded with the 2017 dump (`wikidata-20170821-all-BETA.ttl.gz`).

**Output.**
- `class_validation.txt`: share of classes with at least one instance, in the subclass
  hierarchy, singletons, and median support, for all extracted classes, classes used and not
  used in organic queries, and classes used in robotic queries; type coverage over all classes
  vs. over classes with instances; then the singleton check, including the effect on organic
  schema coverage of removing the singletons without a class marker.
- `organic_singletons_2017.csv`: one row per organic singleton class: QID, English label (2017),
  whether its support is one instance or one subclass, `has_p279_parent`, `metaclass_p31`, and
  its `P31` values.
- `organic_singletons_p31_2017.csv`: output of step 2 (class, P31 value, English label).
- `singleton_check.txt`: summary of the singleton check.
