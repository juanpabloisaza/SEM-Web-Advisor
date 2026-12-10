"""API interna del sistema multiagente para el Gateway HTTP."""
import asyncio
import concurrent.futures
import logging
import os
import threading
from flask import Flask, jsonify, request
from pymongo.errors import PyMongoError
from requests import RequestException
from werkzeug.serving import make_server
from analisis.descarga import normalizar_url
from agentes.sistema import ErrorAuditoria, SistemaMultiagente
from persistencia.repositorio import Repositorio

def crear_app(repo, sistema, loop):
    app = Flask(__name__)
    app.json.ensure_ascii = False
    app.config["MAX_CONTENT_LENGTH"] = 16384

    @app.get("/salud")
    def salud():
        try:
            repo.cliente.admin.command("ping")
            agentes = sistema.salud()
            listo = len(agentes) == 3 and all(agentes.values()) and repo.reglas.count_documents({}) >= 2
            return jsonify({"mongodb": True, "coleccion": "Auditorias",
                            "agentes": agentes, "listo": listo}), (200 if listo else 503)
        except PyMongoError:
            return jsonify({"mongodb": False, "listo": False}), 503

    @app.post("/auditar")
    def auditar():
        datos = request.get_json(silent=True)
        if not isinstance(datos, dict) or not isinstance(datos.get("tematica"), str):
            return jsonify(error="Envíe un objeto JSON con url y tematica"), 400
        try:
            url = normalizar_url(datos.get("url"))
            repo.obtener_regla(datos["tematica"])
        except (ValueError, TypeError) as exc:
            return jsonify(error=str(exc)), 400
        except PyMongoError:
            return jsonify(error="MongoDB no está disponible"), 503
        futuro = asyncio.run_coroutine_threadsafe(sistema.auditar(url, datos["tematica"]), loop)
        try:
            documento = futuro.result(timeout=95)
            return jsonify(documento), 201
        except concurrent.futures.TimeoutError:
            futuro.cancel()
            return jsonify(error="Tiempo total de auditoría agotado"), 504
        except ErrorAuditoria as exc:
            return jsonify(error=str(exc)), exc.codigo
        except RequestException:
            return jsonify(error="No se pudo descargar la página solicitada"), 502
        except ValueError as exc:
            return jsonify(error=str(exc)), 422
        except PyMongoError:
            return jsonify(error="No se pudo persistir la auditoría en MongoDB"), 503
        except Exception:
            app.logger.exception("Auditoría fallida")
            return jsonify(error="Error interno de auditoría"), 500

    @app.get("/auditorias/<id_auditoria>")
    def obtener(id_auditoria):
        try:
            doc = repo.obtener(id_auditoria)
        except PyMongoError:
            return jsonify(error="MongoDB no está disponible"), 503
        return (jsonify(doc), 200) if doc else (jsonify(error="Auditoría no encontrada"), 404)

    @app.get("/auditorias")
    def listar():
        try:
            limit = int(request.args.get("limit", "20"))
        except ValueError:
            return jsonify(error="limit debe ser un entero entre 1 y 100"), 400
        if not 1 <= limit <= 100:
            return jsonify(error="limit debe ser un entero entre 1 y 100"), 400
        try:
            return jsonify(repo.listar(limit)), 200
        except PyMongoError:
            return jsonify(error="MongoDB no está disponible"), 503

    return app

async def main():
    repo = Repositorio()
    sistema = None
    servidor = None
    try:
        repo.verificar()
        for tema in ("salud", "educacion"):
            repo.obtener_regla(tema)
        sistema = SistemaMultiagente(repo)
        await sistema.iniciar()
        app = crear_app(repo, sistema, asyncio.get_running_loop())
        servidor = make_server("0.0.0.0", int(os.getenv("PORT", "8000")), app, threaded=True)
        threading.Thread(target=servidor.serve_forever, daemon=True).start()
        logging.getLogger("sem").info("Gateway listo en puerto %s", servidor.server_port)
        await asyncio.Event().wait()
    finally:
        if servidor:
            await asyncio.to_thread(servidor.shutdown)
        if sistema:
            await sistema.detener()
        repo.cerrar()

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(message)s")
    asyncio.run(main())
