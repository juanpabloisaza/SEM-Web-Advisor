"""La lista de entidades esperadas se consulta del OWL, no se codifica en el analizador."""
from functools import lru_cache
from pathlib import Path
from rdflib import Graph, Literal, Namespace

MW = Namespace("https://sem-web-advisor.local/ontologia#")
RUTA_OWL = Path(__file__).with_name("tematicas.owl")

@lru_cache(maxsize=1)
def cargar_grafo():
    return Graph().parse(RUTA_OWL, format="xml")

def entidades_requeridas(tematica):
    query = """
    PREFIX mw: <https://sem-web-advisor.local/ontologia#>
    SELECT ?tipo WHERE {
        ?tema mw:codigo ?codigo ; mw:requiereEntidad ?entidad .
        ?entidad mw:tipoSchema ?tipo .
    } ORDER BY ?tipo
    """
    return [str(row.tipo) for row in cargar_grafo().query(
        query, initBindings={"codigo": Literal(tematica)})]

def validar_regla_ontologia(regla):
    esperadas = entidades_requeridas(regla["tematica"])
    if not esperadas or set(esperadas) != set(regla["entidadesRequeridas"]):
        raise ValueError("Las entidades de ReglasTematicas no coinciden con la ontología")
