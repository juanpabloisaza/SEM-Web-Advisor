import asyncio
import threading
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock
from pymongo.errors import PyMongoError
from requests import ConnectionError
from agentes.sistema import ErrorAuditoria
from web.app import crear_app


class TestEndpoint(unittest.TestCase):
    def setUp(self):
        self.loop = asyncio.new_event_loop()
        self.hilo = threading.Thread(target=self.loop.run_forever)
        self.hilo.start()
        self.doc = {"id": "prueba", "result": {"status": "Cumple"}}
        self.repo = SimpleNamespace(
            cliente=SimpleNamespace(admin=SimpleNamespace(command=Mock())),
            reglas=SimpleNamespace(count_documents=Mock(return_value=2)),
            obtener_regla=Mock(return_value={"tematica": "salud"}),
            obtener=Mock(return_value=self.doc),
            listar=Mock(return_value={"auditorias": [self.doc], "total": 1, "limit": 20}))
        self.sistema = SimpleNamespace(auditar=AsyncMock(return_value=self.doc),
            salud=lambda: {"coordinador@localhost": True, "semantico@localhost": True,
                           "diseno@localhost": True})
        self.cliente = crear_app(self.repo, self.sistema, self.loop).test_client()

    def tearDown(self):
        self.loop.call_soon_threadsafe(self.loop.stop)
        self.hilo.join()
        self.loop.close()

    def post(self):
        return self.cliente.post("/auditar", json={"url": "https://example.com", "tematica": "salud"})

    def test_endpoint_retorna_documento_del_gateway(self):
        r = self.post()
        self.assertEqual(r.status_code, 201)
        self.assertEqual(r.json, self.doc)
        self.sistema.auditar.assert_awaited_once_with("https://example.com", "salud")

    def test_rechaza_cuerpos_y_urls_invalidos_sin_disparar_agentes(self):
        for cuerpo in ([], {}, {"url": None, "tematica": "salud"},
                       {"url": "ftp://x", "tematica": "salud"}):
            self.assertEqual(self.cliente.post("/auditar", json=cuerpo).status_code, 400)
        self.sistema.auditar.assert_not_awaited()

    def test_tematica_desconocida_devuelve_400(self):
        self.repo.obtener_regla.side_effect = ValueError("Temática no disponible")
        self.assertEqual(self.post().status_code, 400)
        self.sistema.auditar.assert_not_awaited()

    def test_timeout_del_trabajador_devuelve_504(self):
        self.sistema.auditar.side_effect = ErrorAuditoria("Tiempo agotado", 504)
        self.assertEqual(self.post().status_code, 504)

    def test_pagina_caida_devuelve_502(self):
        self.sistema.auditar.side_effect = ConnectionError("Sin conexión")
        self.assertEqual(self.post().status_code, 502)

    def test_fallo_de_persistencia_no_devuelve_exito(self):
        self.sistema.auditar.side_effect = PyMongoError("No se pudo guardar")
        self.assertEqual(self.post().status_code, 503)

    def test_salud_exige_mongo_y_tres_agentes(self):
        self.assertEqual(self.cliente.get("/salud").status_code, 200)
        self.repo.cliente.admin.command.side_effect = PyMongoError("No disponible")
        self.assertEqual(self.cliente.get("/salud").status_code, 503)

    def test_recupera_auditoria_y_404(self):
        self.assertEqual(self.cliente.get("/auditorias/prueba").json, self.doc)
        self.repo.obtener.return_value = None
        self.assertEqual(self.cliente.get("/auditorias/no-existe").status_code, 404)

    def test_lista_historial_sin_relanzar_auditoria(self):
        respuesta = self.cliente.get("/auditorias?limit=20")
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(respuesta.json["auditorias"], [self.doc])
        self.repo.listar.assert_called_once_with(20)
        self.sistema.auditar.assert_not_awaited()

    def test_lista_historial_valida_limite_y_error_de_mongo(self):
        for limit in ("0", "101", "ninguno"):
            self.assertEqual(self.cliente.get(f"/auditorias?limit={limit}").status_code, 400)
        self.repo.listar.assert_not_called()
        self.repo.listar.side_effect = PyMongoError("Sin MongoDB")
        self.assertEqual(self.cliente.get("/auditorias").status_code, 503)
