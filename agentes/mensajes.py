"""FIPA-ACL sobre XMPP real, sin el atajo de entrega local de Container.send."""
import json
import logging
from collections import deque
from datetime import datetime, timezone
from spade.message import Message
from spade.template import Template
from agentes.config import ONTOLOGIA

registro_acl = deque(maxlen=2000)
log = logging.getLogger("sem.acl")

def crear_mensaje(para, performativa, contenido, conversacion):
    msg = Message(to=para, body=json.dumps(contenido, ensure_ascii=False))
    msg.thread = conversacion
    for clave, valor in {"performative": performativa, "ontology": ONTOLOGIA,
                         "language": "json", "protocol": "fipa-request"}.items():
        msg.set_metadata(clave, valor)
    return msg

def plantilla(performativa):
    t = Template()
    t.set_metadata("performative", performativa)
    t.set_metadata("ontology", ONTOLOGIA)
    return t

async def enviar(comportamiento, mensaje):
    mensaje.sender = str(comportamiento.agent.jid)
    # Message.prepare construye la stanza; send la escribe en el cliente slixmpp.
    # No llamar Behaviour.send: Container entrega en memoria a agentes del mismo proceso.
    mensaje.prepare(comportamiento.agent.client).send()
    mensaje.sent = True
    evento = {"fecha": datetime.now(timezone.utc).isoformat(),
              "conversacion": mensaje.thread, "de": str(mensaje.sender).split("/")[0],
              "para": str(mensaje.to).split("/")[0],
              "performative": mensaje.get_metadata("performative"), "transporte": "xmpp"}
    registro_acl.append(evento)
    log.info(json.dumps(evento))

def leer(mensaje):
    return json.loads(mensaje.body)
