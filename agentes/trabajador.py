"""Trabajadores cíclicos: reciben tareas y ejecutan cada trabajo sin bloquear XMPP."""
import asyncio
import logging
from spade.behaviour import CyclicBehaviour, OneShotBehaviour
from agentes.base import AgenteRed
from agentes.config import JID_GATEWAY
from agentes.mensajes import crear_mensaje, enviar, leer, plantilla
from analisis.semantica import analizar_semantica
from analisis.diseno import analizar_diseno

class AgenteTrabajador(AgenteRed):
    analizador = None

    class Ejecutar(OneShotBehaviour):
        def __init__(self, msg):
            super().__init__()
            self.msg = msg

        async def run(self):
            try:
                datos = leer(self.msg)
                if str(self.msg.sender).split("/")[0] != JID_GATEWAY:
                    return
                self.agent.en_curso += 1
                resultado = await asyncio.to_thread(self.agent.analizador, datos["pagina"], datos["regla"])
                contenido, performativa = {"resultado": resultado}, "inform"
            except Exception as exc:
                logging.getLogger("sem").exception("Error del trabajador")
                contenido, performativa = {"error": str(exc)}, "failure"
            finally:
                self.agent.en_curso = max(0, self.agent.en_curso - 1)
            await enviar(self, crear_mensaje(JID_GATEWAY, performativa, contenido, self.msg.thread))

    class Recibir(CyclicBehaviour):
        async def run(self):
            msg = await self.receive(timeout=1)
            if msg:
                self.agent.add_behaviour(self.agent.Ejecutar(msg))

    async def setup(self):
        self.en_curso = 0
        self.add_behaviour(self.Recibir(), plantilla("request"))

class AgenteSemantico(AgenteTrabajador):
    @staticmethod
    def analizador(pagina, regla):
        return analizar_semantica(pagina["html"], regla)

class AgenteDiseno(AgenteTrabajador):
    analizador = staticmethod(analizar_diseno)
