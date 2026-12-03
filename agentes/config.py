"""JID lógico separado del destino TCP: localhost es el dominio XMPP del taller."""
import os

XMPP_HOST = os.getenv("XMPP_HOST", "localhost")
XMPP_DOMAIN = os.getenv("XMPP_DOMAIN", "localhost")
XMPP_PORT = int(os.getenv("XMPP_PORT", "5222"))
XMPP_PASSWORD = os.getenv("XMPP_PASSWORD", "sem-web-pruebas")
JID_GATEWAY = f"coordinador@{XMPP_DOMAIN}"
JID_SEMANTICO = f"semantico@{XMPP_DOMAIN}"
JID_DISENO = f"diseno@{XMPP_DOMAIN}"
TIMEOUT_ANALISIS = float(os.getenv("TIMEOUT_ANALISIS", "25"))
TIMEOUT_HTTP = float(os.getenv("TIMEOUT_HTTP", "8"))
ONTOLOGIA = "auditoria-tematica"
