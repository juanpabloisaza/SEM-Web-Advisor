"""Descarga acotada: HTML y CSS de la página solicitada, sin rastrear enlaces."""
from urllib.parse import urljoin, urlsplit
from bs4 import BeautifulSoup
import requests
from agentes.config import TIMEOUT_HTTP

MAX_BYTES = 300_000
HEADERS = {"User-Agent": "SEM-Web-Advisor/2.0 (auditoria academica)"}

def normalizar_url(url):
    if not isinstance(url, str):
        raise ValueError("url debe ser un texto")
    partes = urlsplit(url.strip())
    try:
        puerto = partes.port
    except ValueError as exc:
        raise ValueError("Puerto inválido") from exc
    if partes.scheme not in ("http", "https") or not partes.hostname or partes.username or partes.password:
        raise ValueError("Se requiere una URL HTTP/HTTPS sin credenciales")
    if puerto is not None and not 1 <= puerto <= 65535:
        raise ValueError("Puerto inválido")
    return partes.geturl()

def leer_recurso(url):
    with requests.get(normalizar_url(url), headers=HEADERS, timeout=TIMEOUT_HTTP,
                      stream=True) as respuesta:
        respuesta.raise_for_status()
        bloques, tamano = [], 0
        for bloque in respuesta.iter_content(65536):
            tamano += len(bloque)
            if tamano > MAX_BYTES:
                raise ValueError("El recurso supera el límite de 300 KB")
            bloques.append(bloque)
        texto = b"".join(bloques).decode(respuesta.encoding or "utf-8", errors="replace")
        return respuesta.url, texto, respuesta.headers.get("Content-Type", "")

def descargar(url):
    final, html, tipo = leer_recurso(url)
    if "html" not in tipo.lower():
        raise ValueError("La URL no devuelve HTML")
    soup = BeautifulSoup(html, "html.parser")
    hojas, avisos, cantidad = [], [], 0
    for elem in soup.find_all(["style", "link"]):
        if elem.name == "style":
            hojas.append({"origen": "style", "css": elem.get_text()})
        elif "stylesheet" in [r.lower() for r in elem.get("rel", [])] and elem.get("href"):
            destino = urljoin(final, elem["href"])
            if cantidad >= 8:
                avisos.append("Se omitieron hojas adicionales al límite de 8")
                continue
            cantidad += 1
            try:
                _, css, tipo_css = leer_recurso(destino)
                if "css" not in tipo_css:
                    raise ValueError("El recurso no devuelve CSS")
                hojas.append({"origen": destino, "css": css})
            except (requests.RequestException, ValueError) as exc:
                avisos.append(f"No se pudo leer CSS {destino}: {type(exc).__name__}")
    return {"url": url, "url_final": final, "html": html, "hojas": hojas, "avisos": avisos}
