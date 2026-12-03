"""Validación reproducible con HermiT (requiere Java). El mismo OWL abre en Protégé."""
import json
from owlready2 import World, sync_reasoner
from ontologia.consultas import RUTA_OWL

def comprobar():
    mundo = World()
    onto = mundo.get_ontology(RUTA_OWL.as_uri()).load()
    sync_reasoner(mundo, infer_property_values=True, debug=0)
    inconsistentes = [str(c) for c in mundo.inconsistent_classes()]
    if inconsistentes:
        raise RuntimeError(f"Clases inconsistentes: {inconsistentes}")
    assert onto.Tematica in onto.TemaSalud.INDIRECT_is_a
    assert onto.Tematica in onto.TemaEducacion.INDIRECT_is_a
    return {"razonador": "HermiT", "consistente": True,
            "tematicas": ["salud", "educacion"], "clases_inconsistentes": []}

if __name__ == "__main__":
    print(json.dumps(comprobar(), ensure_ascii=False, indent=2))
