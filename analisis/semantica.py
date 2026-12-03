"""Extracción local de tipos JSON-LD, Open Graph y RDFa; cruce con el OWL."""
import json
import re
from bs4 import BeautifulSoup
from ontologia.consultas import entidades_requeridas, validar_regla_ontologia

SCHEMA = "https://schema.org/"

def _tipo(valor, vocab=SCHEMA, prefijos=None):
    """Solo tipos del vocabulario schema.org; no confundir example.org/Hospital."""
    if not isinstance(valor, str):
        return None
    valor = valor.strip()
    if valor.startswith(("https://schema.org/", "http://schema.org/")):
        return valor.rsplit("/", 1)[-1]
    if ":" in valor:
        prefijo, local = valor.split(":", 1)
        namespace = (prefijos or {}).get(prefijo, "")
        return local if namespace.rstrip("/") in ("https://schema.org", "http://schema.org") else None
    if vocab.rstrip("/") in ("https://schema.org", "http://schema.org"):
        return valor
    return None

def extraer_metadatos(html):
    soup = BeautifulSoup(html, "html.parser")
    hallazgos, errores = [], []
    def agregar(tipo, fuente):
        if tipo and re.fullmatch(r"[A-Za-z][A-Za-z0-9]*", tipo):
            hallazgos.append({"tipo": tipo, "fuente": fuente})
    def recorrer(nodo, vocab=SCHEMA, prefijos=None, alias_tipo=("@type",)):
        if isinstance(nodo, list):
            for elem in nodo:
                recorrer(elem, vocab, prefijos, alias_tipo)
        elif isinstance(nodo, dict):
            prefijos = dict(prefijos or {"schema": SCHEMA})
            ctx = nodo.get("@context")
            if isinstance(ctx, str):
                vocab = ctx if ctx.rstrip("/") in ("https://schema.org", "http://schema.org") else ""
            for contexto in (ctx if isinstance(ctx, list) else [ctx]):
                if isinstance(contexto, dict):
                    vocab = contexto.get("@vocab", vocab)
                    for clave, valor in contexto.items():
                        if isinstance(valor, str):
                            prefijos[clave] = valor
                            if valor == "@type":
                                alias_tipo = (*alias_tipo, clave)
            for clave in alias_tipo:
                tipos = nodo.get(clave, [])
                for tipo in tipos if isinstance(tipos, list) else [tipos]:
                    agregar(_tipo(tipo, vocab, prefijos), "JSON-LD")
            for clave, valor in nodo.items():
                if clave != "@context" and isinstance(valor, (dict, list)):
                    recorrer(valor, vocab, prefijos, alias_tipo)
    for script in soup.find_all("script"):
        if script.get("type", "").split(";")[0].strip().lower() == "application/ld+json":
            try:
                recorrer(json.loads(script.string or script.get_text()))
            except (ValueError, TypeError):
                errores.append("Bloque JSON-LD inválido")
    og = {}
    for meta in soup.find_all("meta"):
        propiedad = meta.get("property", "")
        if propiedad.startswith("og:"):
            og.setdefault(propiedad, []).append(meta.get("content", ""))
        if propiedad == "og:type":
            valor = meta.get("content", "")
            # og:type=website es válido, pero no prueba entidades Hospital/Curso.
            mapa = {"website": "WebSite", "article": "Article", "profile": "Person"}
            agregar(mapa.get(valor, _tipo(valor)), "Open Graph")
    for elem in soup.find_all(attrs={"typeof": True}):
        vocab, prefijos = "", {"schema": SCHEMA}
        for ancestro in [*reversed(list(elem.parents)), elem]:
            if not getattr(ancestro, "attrs", None):
                continue
            vocab = ancestro.get("vocab", vocab)
            pares = ancestro.get("prefix", "").split()
            prefijos.update({pares[i].rstrip(":"): pares[i+1]
                             for i in range(0, len(pares)-1, 2)})
            for attr, value in ancestro.attrs.items():
                if attr.startswith("xmlns:"):
                    prefijos[attr[6:]] = value
        for tipo in elem["typeof"].split():
            agregar(_tipo(tipo, vocab, prefijos), "RDFa")
    unicos = {(h["tipo"], h["fuente"]) for h in hallazgos}
    return {"entidades": [{"tipo": t, "fuente": f} for t, f in sorted(unicos)],
            "open_graph": og, "errores": errores}

def analizar_semantica(html, regla):
    validar_regla_ontologia(regla)
    metadatos = extraer_metadatos(html)
    tipos = {e["tipo"] for e in metadatos["entidades"]}
    requeridas = set(entidades_requeridas(regla["tematica"]))
    return {**metadatos, "tematica": regla["tematica"],
            "requeridas": sorted(requeridas), "presentes": sorted(requeridas & tipos),
            "faltantes": sorted(requeridas - tipos),
            "cumple": not (requeridas - tipos) and not metadatos["errores"],
            "ontologia": "ontologia/tematicas.owl"}
