"""Contrato de ReglasTematicas y seed idempotente compartido por Mongo y pruebas."""
import json
from pathlib import Path
from jsonschema import Draft202012Validator

RAIZ = Path(__file__).resolve().parent.parent
SCHEMA = json.loads((RAIZ / "datos" / "reglas.schema.json").read_text(encoding="utf-8"))

def validar_regla(regla):
    Draft202012Validator(SCHEMA).validate({k: v for k, v in regla.items() if k != "_id"})
    if regla["umbrales"]["colorAceptable"] >= regla["umbrales"]["colorApropiado"]:
        raise ValueError("colorAceptable debe ser menor que colorApropiado")

def reglas_iniciales():
    reglas = json.loads((RAIZ / "datos" / "reglas.json").read_text(encoding="utf-8"))
    for regla in reglas:
        validar_regla(regla)
    return reglas

def inicializar(base):
    """No sobrescribe reglas editadas: cada temática se inserta solo si no existe."""
    col = base["ReglasTematicas"]
    col.create_index("tematica", unique=True)
    for regla in reglas_iniciales():
        col.update_one({"tematica": regla["tematica"]}, {"$setOnInsert": regla}, upsert=True)

if __name__ == "__main__":
    from persistencia.repositorio import Repositorio
    repo = Repositorio()
    inicializar(repo.base)
    print("ReglasTematicas:", repo.base.ReglasTematicas.count_documents({}))
    repo.cerrar()
