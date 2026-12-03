"""AgenteGateway coordina Semántico y Diseño en paralelo y persiste el consolidado."""
import asyncio
import copy
import uuid
from datetime import datetime, timezone
from spade.behaviour import CyclicBehaviour, OneShotBehaviour
from agentes.base import AgenteRed
from agentes.config import (JID_GATEWAY, JID_SEMANTICO, JID_DISENO, XMPP_PASSWORD,
                            TIMEOUT_ANALISIS, ONTOLOGIA)
from agentes.mensajes import crear_mensaje, enviar, leer, registro_acl
from agentes.trabajador import AgenteSemantico, AgenteDiseno
from analisis.descarga import descargar
from persistencia.reglas import validar_regla
from ontologia.consultas import validar_regla_ontologia

class ErrorAuditoria(Exception):
    def __init__(self, mensaje, codigo=502):
        super().__init__(mensaje)
        self.codigo = codigo

def consolidar(url, tematica, regla, pagina, semantica, diseno, conversacion):
    completo = diseno["completo"]
    cumple = semantica["cumple"] and diseno["clasificacion"] == "Apropiado" and completo
    estado = "Cumple" if cumple else ("Requiere ajustes" if completo else "Parcial")
    prioridad = "Alta" if semantica["faltantes"] or diseno["clasificacion"] == "Inadecuado" else ("Baja" if cumple else "Media")
    return {
        "@context": {
            "@vocab": "https://schema.org/", "mw": "https://sem-web-advisor.local/ontologia#",
            "site": {"@id": "mw:sitio", "@type": "@id"},
            "result": "mw:resultado", "status": "mw:estado", "priority": "mw:prioridad",
            "tags": "keywords",
            **{k: {"@id": "mw:" + k, "@type": "@json"}
               for k in ("semantica", "diseno", "regla", "mensajes_acl")},
        },
        "@type": ["Report", "mw:Auditoria"], "@id": "urn:uuid:" + conversacion,
        "id": conversacion, "conversacion": conversacion,
        "fecha": datetime.now(timezone.utc).isoformat(),
        "site": pagina["url_final"], "url_solicitada": url, "tematica": tematica,
        "result": {"status": estado, "priority": prioridad,
                   "tags": [tematica, "Semántica", "UI/UX"]},
        "semantica": semantica, "diseno": diseno, "regla": copy.deepcopy(regla),
        "mensajes_acl": [dict(m) for m in registro_acl if m["conversacion"] == conversacion],
    }

class AgenteGateway(AgenteRed):
    class EnviarSolicitudes(OneShotBehaviour):
        def __init__(self, contenido, conversacion):
            super().__init__()
            self.contenido, self.conversacion = contenido, conversacion
        async def run(self):
            for jid in (JID_SEMANTICO, JID_DISENO):
                await enviar(self, crear_mensaje(jid, "request", self.contenido, self.conversacion))

    class RecibirRespuestas(CyclicBehaviour):
        async def run(self):
            msg = await self.receive(timeout=1)
            if not msg:
                return
            remitente = str(msg.sender).split("/")[0]
            esperados = self.agent.pendientes.get(msg.thread, {})
            futuro = esperados.get(remitente)
            if futuro is None or futuro.done():
                return
            try:
                datos = leer(msg)
                if msg.get_metadata("performative") == "inform" and "resultado" in datos:
                    futuro.set_result(datos["resultado"])
                else:
                    futuro.set_exception(ErrorAuditoria(datos.get("error", "Fallo del trabajador")))
            except (ValueError, TypeError) as exc:
                futuro.set_exception(ErrorAuditoria(f"Respuesta inválida: {exc}"))

    async def setup(self):
        from spade.template import Template
        self.pendientes = {}
        filtro = Template()
        filtro.set_metadata("ontology", ONTOLOGIA)
        self.add_behaviour(self.RecibirRespuestas(), filtro)

    async def auditar(self, url, tematica, repo, timeout=TIMEOUT_ANALISIS):
        regla = await asyncio.to_thread(repo.obtener_regla, tematica)
        validar_regla(regla)
        validar_regla_ontologia(regla)
        pagina = await asyncio.to_thread(descargar, url)
        conversacion = str(uuid.uuid4())
        pendientes = {jid: asyncio.get_running_loop().create_future()
                      for jid in (JID_SEMANTICO, JID_DISENO)}
        self.pendientes[conversacion] = pendientes
        self.add_behaviour(self.EnviarSolicitudes({"pagina": pagina, "regla": regla}, conversacion))
        try:
            semantica, diseno = await asyncio.wait_for(
                asyncio.gather(*pendientes.values()), timeout)
            doc = consolidar(url, tematica, regla, pagina, semantica, diseno, conversacion)
            await asyncio.to_thread(repo.guardar, doc)
            return doc
        except asyncio.TimeoutError as exc:
            raise ErrorAuditoria("Tiempo agotado esperando Semántico y Diseño", 504) from exc
        finally:
            self.pendientes.pop(conversacion, None)
            for futuro in pendientes.values():
                if not futuro.done():
                    futuro.cancel()

class SistemaMultiagente:
    def __init__(self, repo):
        self.repo = repo
        self.gateway = AgenteGateway(JID_GATEWAY, XMPP_PASSWORD)
        self.semantico = AgenteSemantico(JID_SEMANTICO, XMPP_PASSWORD)
        self.diseno = AgenteDiseno(JID_DISENO, XMPP_PASSWORD)
        self.agentes = [self.semantico, self.diseno, self.gateway]

    async def iniciar(self, auto_register=False):
        try:
            for agente in self.agentes:
                await asyncio.wait_for(agente.start(auto_register=auto_register), 20)
        except BaseException:
            await self.detener()
            raise

    async def detener(self):
        for agente in reversed(self.agentes):
            await agente.stop()

    async def auditar(self, url, tematica):
        try:
            return await asyncio.wait_for(self.gateway.auditar(url, tematica, self.repo), 90)
        except asyncio.TimeoutError as exc:
            raise ErrorAuditoria("Se agotó el tiempo total de auditoría", 504) from exc

    def salud(self):
        return {str(a.jid): a.is_alive() for a in self.agentes}
