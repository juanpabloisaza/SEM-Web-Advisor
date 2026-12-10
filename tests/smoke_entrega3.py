"""Prueba HTTP de Nginx, Express, agentes y MongoDB de la entrega 3.

Se ejecuta desde el contenedor de agentes, que puede resolver los nombres de la
red Docker. El frontend proporciona las dos páginas locales usadas como casos.
"""
import argparse
import json
import requests
from persistencia.repositorio import Repositorio


def ejecutar(api, paginas):
    respuesta = requests.get(api + "/api/salud", timeout=10)
    assert respuesta.status_code == 200, respuesta.text
    repo = Repositorio()
    try:
        ids = []
        for caso, estado, diseno, faltantes in (
            ("bien", "Cumple", "Apropiado", False),
            ("mal", "Requiere ajustes", "Inadecuado", True),
        ):
            respuesta = requests.post(api + "/api/auditar", json={
                "url": f"{paginas}/salud-{caso}.html", "tematica": "salud"
            }, timeout=120)
            assert respuesta.status_code == 201, respuesta.text
            doc = respuesta.json()
            assert doc["result"]["status"] == estado, doc["result"]
            assert doc["diseno"]["clasificacion"] == diseno, doc["diseno"]
            assert bool(doc["semantica"]["faltantes"]) == faltantes, doc["semantica"]
            assert repo.obtener(doc["id"]) == doc, "Express cambió el JSON persistido"
            detalle = requests.get(api + "/api/auditorias/" + doc["id"], timeout=10)
            assert detalle.status_code == 200 and detalle.json() == doc, detalle.text
            ids.append(doc["id"])

        total_antes = repo.auditorias.count_documents({})
        historial = requests.get(api + "/api/auditorias?limit=100", timeout=10)
        assert historial.status_code == 200, historial.text
        listado = historial.json()
        assert listado["total"] == total_antes, listado
        assert set(ids).issubset({doc["id"] for doc in listado["auditorias"]}), listado
        assert repo.auditorias.count_documents({}) == total_antes, "GET volvió a escanear"

        invalida = requests.post(api + "/api/auditar", json={
            "url": "ftp://sitio", "tematica": "salud"
        }, timeout=10)
        assert invalida.status_code == 400, invalida.text
        return {"resultado": "OK", "casos": 2, "ids": ids,
                "historial_total": listado["total"], "sin_reescaneo": True}
    finally:
        repo.cerrar()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--api", default="http://backend:3000")
    parser.add_argument("--paginas", default="http://frontend/demo")
    args = parser.parse_args()
    print(json.dumps(ejecutar(args.api, args.paginas), ensure_ascii=False, indent=2))
