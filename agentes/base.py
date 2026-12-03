"""Conecta el JID @localhost al servicio TCP xmpp de Docker."""
from spade.agent import Agent
from agentes.config import XMPP_HOST, XMPP_PORT

class AgenteRed(Agent):
    async def _async_connect(self):
        # SPADE 4.1.4 toma jid.host como destino TCP. Separar ambos sin alterar el JID.
        conectar = self.client.connect
        self.client.connect = lambda host=None, port=None: conectar(host=XMPP_HOST, port=XMPP_PORT)
        try:
            await super()._async_connect()
        finally:
            self.client.connect = conectar
