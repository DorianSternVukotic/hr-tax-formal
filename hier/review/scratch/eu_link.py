"""Which CDM relations link two EU acts (SPARQL; only CELEX numbers are sent). Uses hier/eurlex.py's cached client.
Usage: python -I -X utf8 hier/review/scratch/eu_link.py 32019R1020 32014L0090
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import eurlex  # noqa: E402

a, b = sys.argv[1], sys.argv[2]
q = f"""PREFIX cdm: <http://publications.europa.eu/ontology/cdm#>
PREFIX xsd: <http://www.w3.org/2001/XMLSchema#>
SELECT DISTINCT ?p ?dir WHERE {{
  ?w cdm:resource_legal_id_celex "{a}"^^xsd:string .
  ?v cdm:resource_legal_id_celex "{b}"^^xsd:string .
  {{ ?w ?p ?v . BIND("a->b" AS ?dir) }} UNION {{ ?v ?p ?w . BIND("b->a" AS ?dir) }}
}}"""
r = eurlex.sparql(q)
print(json.dumps([{k: v["value"] for k, v in row.items()} for row in r["results"]["bindings"]], indent=1))
