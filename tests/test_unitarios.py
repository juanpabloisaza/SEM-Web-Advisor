import asyncio
import copy
import json
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import AsyncMock, Mock, patch
from jsonschema import ValidationError
from rdflib import Graph
from agentes.mensajes import crear_mensaje, enviar, registro_acl
from agentes.sistema import AgenteGateway, ErrorAuditoria, consolidar
from analisis.descarga import normalizar_url
from analisis.diseno import analizar_diseno, extraer_estilos
from analisis.semantica import analizar_semantica, extraer_metadatos
from fuzzy.motor import evaluar
from ontologia.consultas import entidades_requeridas, validar_regla_ontologia
from persistencia.reglas import reglas_iniciales, validar_regla

FIXTURES = Path(__file__).with_name("fixtures")
REGLAS = {r["tematica"]: r for r in reglas_iniciales()}

class TestSemantica(unittest.TestCase):
    def test_dos_tematicas_owl_coinciden_con_reglas(self):
        for regla in REGLAS.values():
            validar_regla_ontologia(regla)
        self.assertEqual(entidades_requeridas("salud"), ["Hospital", "Physician"])

    def test_jsonld_anidado_y_alias_tipo(self):
        html = '<script type="application/ld+json">{"@context":{"schema":"https://schema.org/","tipo":"@type"},"@graph":[{"tipo":"schema:Hospital","employee":{"@type":"schema:Physician"}}]}</script>'
        resultado = analizar_semantica(html, REGLAS["salud"])
        self.assertEqual(resultado["faltantes"], [])
        self.assertTrue(resultado["cumple"])

    def test_rdfa_prefijos_y_vocab_heredados(self):
        html = '<html prefix="s: https://schema.org/"><body vocab="https://schema.org/"><div typeof="s:Hospital Physician"></div></body></html>'
        self.assertEqual(analizar_semantica(html, REGLAS["salud"])["faltantes"], [])

    def test_open_graph_no_inventa_entidades(self):
        r = extraer_metadatos('<meta property="og:type" content="website"><meta property="og:title" content="Mi clínica">')
        self.assertEqual(r["entidades"], [{"tipo": "WebSite", "fuente": "Open Graph"}])
        self.assertIn("og:title", r["open_graph"])

    def test_open_graph_tipo_schema_explicito(self):
        r = extraer_metadatos('<meta property="og:type" content="https://schema.org/Hospital">')
        self.assertEqual(r["entidades"][0]["tipo"], "Hospital")

    def test_rechaza_tipo_de_otro_namespace(self):
        html = '<script type="application/ld+json">{"@context":"https://example.org/","@type":"Hospital"}</script>'
        self.assertEqual(extraer_metadatos(html)["entidades"], [])

    def test_reporta_jsonld_invalido_y_entidades_faltantes(self):
        r = analizar_semantica('<script type="application/ld+json">{mal}</script>', REGLAS["salud"])
        self.assertFalse(r["cumple"])
        self.assertEqual(r["faltantes"], ["Hospital", "Physician"])
        self.assertTrue(r["errores"])

    def test_regla_incompatible_con_owl_falla(self):
        r = copy.deepcopy(REGLAS["salud"])
        r["entidadesRequeridas"] = ["Course"]
        with self.assertRaises(ValueError):
            analizar_semantica("", r)

class TestDiseno(unittest.TestCase):
    def test_cascada_especificidad_inline_e_importante(self):
        html = '<html><body style="font-family:Arial;color:#FF0000"><h1 id="x">Hola</h1></body></html>'
        hojas = [{"css": "body{color:#FFFFFF!important} #x{color:#0077B6} h1{color:#000000}"}]
        colores, fuentes, avisos = extraer_estilos(html, hojas)
        self.assertIn("#FFFFFF", colores)
        self.assertIn("#0077B6", colores)
        self.assertNotIn("#FF0000", colores)
        self.assertEqual(fuentes["Arial"], 2)
        self.assertFalse(avisos)

    def test_variables_herencia_y_rgb(self):
        colores, fuentes, _ = extraer_estilos('<body><p>Texto</p></body>', [{"css": ":root{--c:rgb(0,119,182)} body{color:var(--c);font-family:Arial}"}])
        self.assertEqual(colores["#0077B6"], 2)
        self.assertEqual(fuentes["Arial"], 2)

    def test_dos_paginas_buenas_y_dos_malas(self):
        for tema in REGLAS:
            for estado in ("bien", "mal"):
                html = (FIXTURES / f"{tema}-{estado}.html").read_text(encoding="utf-8")
                from bs4 import BeautifulSoup
                hojas = [{"css": e.get_text()} for e in BeautifulSoup(html, "html.parser").find_all("style")]
                if tema == "salud" and estado == "bien":
                    hojas.append({"css": (FIXTURES / "salud.css").read_text()})
                r = analizar_diseno({"html": html, "hojas": hojas}, REGLAS[tema])
                self.assertEqual(r["clasificacion"], "Apropiado" if estado == "bien" else "Inadecuado")
                self.assertEqual(analizar_semantica(html, REGLAS[tema])["cumple"], estado == "bien")

    def test_fuente_primaria_no_se_oculta_con_fallback_permitido(self):
        r = analizar_diseno({"html": '<body style="font-family:Comic Sans MS,Arial;color:#FFFFFF">X</body>', "hojas":[]}, REGLAS["salud"])
        self.assertEqual(r["entradas"]["afinidad_tipografica"], 0)

    def test_css_ausente_no_aprueba(self):
        r = analizar_diseno({"html":"<body>Texto</body>", "hojas":[]}, REGLAS["salud"])
        self.assertEqual(r["clasificacion"], "Inadecuado")
        self.assertFalse(r["completo"])

    def test_css_condicional_informa_limite(self):
        r = extraer_estilos("<body>X</body>", [{"css":"@media(max-width:600px){body{color:red}}"}])
        self.assertTrue(r[2])

class TestFuzzyReglas(unittest.TestCase):
    def test_tres_clasificaciones(self):
        for c, t, esperado in [(100,100,"Apropiado"), (55,50,"Aceptable"), (0,0,"Inadecuado")]:
            r = evaluar(c, t, REGLAS["salud"]["umbrales"])
            self.assertEqual(r["clasificacion"], esperado)
            self.assertTrue(r["reglas_activadas"])

    def test_cobertura_y_peor_dimension_no_se_compensa(self):
        for color in range(0,101,10):
            for fuente in (0,50,100):
                r = evaluar(color, fuente, REGLAS["salud"]["umbrales"])
                self.assertTrue(0 <= r["puntaje"] <= 100)
                if fuente == 0:
                    self.assertEqual(r["clasificacion"], "Inadecuado")

    def test_rechaza_nan_y_umbrales_invertidos(self):
        with self.assertRaises(ValueError):
            evaluar(float("nan"), 50, REGLAS["salud"]["umbrales"])
        with self.assertRaises(ValueError):
            evaluar(50,50,{"colorAceptable":90,"colorApropiado":80})

    def test_contrato_rechaza_reglas_incompletas_y_colores_invalidos(self):
        r = copy.deepcopy(REGLAS["salud"])
        del r["paleta"]
        with self.assertRaises(ValidationError):
            validar_regla(r)
        r = copy.deepcopy(REGLAS["salud"]); r["paleta"] = ["rojo"]
        with self.assertRaises(ValidationError):
            validar_regla(r)

    def test_url_obligatoria_http_sin_credenciales(self):
        self.assertEqual(normalizar_url(" https://example.com "), "https://example.com")
        for url in (None, "", "example.com", "ftp://x", "http://u:p@x", "http://x:abc"):
            with self.assertRaises(ValueError):
                normalizar_url(url)

class TestGateway(unittest.IsolatedAsyncioTestCase):
    async def test_envio_acl_usa_cliente_xmpp_sin_container(self):
        registro_acl.clear()
        msg = crear_mensaje("semantico@localhost", "request", {"x":1}, "conv")
        comportamiento = SimpleNamespace(agent=SimpleNamespace(jid="coordinador@localhost", client=Mock()))
        stanza = Mock()
        with patch.object(type(msg), "prepare", return_value=stanza):
            await enviar(comportamiento, msg)
        stanza.send.assert_called_once()
        self.assertEqual(registro_acl[-1]["transporte"], "xmpp")

    async def test_timeout_limpia_pendientes_y_no_persiste(self):
        gateway = SimpleNamespace(pendientes={}, add_behaviour=Mock(), EnviarSolicitudes=AgenteGateway.EnviarSolicitudes)
        repo = SimpleNamespace(obtener_regla=Mock(return_value=REGLAS["salud"]), guardar=Mock())
        with patch("agentes.sistema.descargar", return_value={"html":"", "hojas":[]}):
            with self.assertRaises(ErrorAuditoria) as error:
                await AgenteGateway.auditar(gateway, "http://x", "salud", repo, timeout=0.02)
        self.assertEqual(error.exception.codigo, 504)
        self.assertEqual(gateway.pendientes, {})
        repo.guardar.assert_not_called()

    async def test_respuestas_en_orden_inverso_consolidan_y_guardan(self):
        gateway = SimpleNamespace(pendientes={}, EnviarSolicitudes=AgenteGateway.EnviarSolicitudes)
        sem = {"cumple":True,"faltantes":[]}
        dis = {"clasificacion":"Apropiado","completo":True}
        def ejecutar(b):
            pendientes = gateway.pendientes[b.conversacion]
            pendientes["diseno@localhost"].set_result(dis)
            pendientes["semantico@localhost"].set_result(sem)
        gateway.add_behaviour = ejecutar
        repo = SimpleNamespace(obtener_regla=Mock(return_value=REGLAS["salud"]), guardar=Mock())
        with patch("agentes.sistema.descargar", return_value={"html":"","hojas":[],"url_final":"http://x"}):
            doc = await AgenteGateway.auditar(gateway, "http://x", "salud", repo)
        self.assertEqual(doc["result"]["status"], "Cumple")
        self.assertEqual(doc["semantica"], sem)
        repo.guardar.assert_called_once()
        Graph().parse(data=json.dumps(doc), format="json-ld")
