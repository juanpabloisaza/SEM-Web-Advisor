"""Prueba HTTP -> SPADE/XMPP -> MongoDB de los contenedores reales."""
import argparse
import json
import os
from pathlib import Path
import requests
from rdflib import Graph
from persistencia.repositorio import Repositorio
from persistencia.reglas import inicializar

def ejecutar(api, paginas):
    repo = Repositorio()
    try:
        assert requests.get(api + "/salud", timeout=10).json()["listo"]
        # Comprobar que volver a ejecutar el seed conserva las dos reglas sin duplicar.
        antes = repo.reglas.count_documents({})
        inicializar(repo.base)
        assert repo.reglas.count_documents({}) == antes == 2
        for tema in ("salud", "educacion"):
            repo.obtener_regla(tema)
        resultados = []
        for tema in ("salud", "educacion"):
            for estado in ("bien", "mal"):
                respuesta = requests.post(api + "/auditar",
                    json={"url": f"{paginas}/{tema}-{estado}.html", "tematica": tema}, timeout=95)
                assert respuesta.status_code == 201, respuesta.text
                doc = respuesta.json()
                assert doc["semantica"]["cumple"] == (estado == "bien"), doc
                assert doc["diseno"]["clasificacion"] == ("Apropiado" if estado == "bien" else "Inadecuado"), doc
                assert len(doc["mensajes_acl"]) == 4, doc["mensajes_acl"]
                assert [m["performative"] for m in doc["mensajes_acl"][:2]] == ["request", "request"]
                assert {m["de"] for m in doc["mensajes_acl"][2:]} == {"semantico@localhost","diseno@localhost"}
                assert all(m["transporte"] == "xmpp" for m in doc["mensajes_acl"])
                guardado = repo.obtener(doc["id"])
                assert guardado == doc, "Respuesta HTTP diferente del documento MongoDB"
                recuperado = requests.get(api + "/auditorias/" + doc["id"], timeout=5)
                assert recuperado.json() == doc
                assert len(Graph().parse(data=json.dumps(doc), format="json-ld")) > 5
                resultados.append(doc)
        # Peticiones HTTP simultáneas: cada thread recibe solo sus dos resultados.
        from concurrent.futures import ThreadPoolExecutor
        with ThreadPoolExecutor(max_workers=2) as pool:
            respuestas = list(pool.map(lambda tema: requests.post(api + "/auditar",
                json={"url": f"{paginas}/{tema}-bien.html", "tematica": tema}, timeout=95),
                ("salud", "educacion")))
        assert all(r.status_code == 201 for r in respuestas), [r.text for r in respuestas]
        assert len({r.json()["conversacion"] for r in respuestas}) == 2
        assert all(r.json()["result"]["status"] == "Cumple" for r in respuestas)
        for datos in (None, [], {}, {"url":"ftp://x","tematica":"salud"},
                      {"url":paginas,"tematica":"desconocida"}):
            r = requests.post(api + "/auditar", json=datos, timeout=10)
            assert r.status_code == 400, r.text
        fallo = requests.post(api + "/auditar",
            json={"url":paginas + "/no-existe.html", "tematica":"salud"}, timeout=95)
        assert fallo.status_code == 502, fallo.text
        # Evidencias contienen únicamente las páginas ficticias del repositorio.
        return {"resultado":"OK", "casos":4, "concurrencia":True,
                "coleccion":"Auditorias", "auditorias":resultados}
    finally:
        repo.cerrar()

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--api", default="http://localhost:8000")
    parser.add_argument("--paginas", default="http://paginas")
    args = parser.parse_args()
    print(json.dumps(ejecutar(args.api, args.paginas), ensure_ascii=False, indent=2))
