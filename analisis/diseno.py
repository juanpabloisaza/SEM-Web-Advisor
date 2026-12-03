"""Cascada CSS estática (selectores, especificidad, herencia, inline y variables)."""
import math
import re
from collections import Counter
import cssselect2
import html5lib
import tinycss2
from tinycss2.color3 import parse_color
from fuzzy.motor import evaluar

def _declaraciones(texto):
    return [d for d in tinycss2.parse_declaration_list(texto, skip_comments=True,
            skip_whitespace=True) if d.type == "declaration"]

def _resolver(valor, variables):
    patron = re.compile(r"var\((--[\w-]+)(?:,\s*([^()]*))?\)")
    for _ in range(12):
        nuevo = patron.sub(lambda m: variables.get(m[1], m[2] or ""), valor)
        if nuevo == valor:
            return nuevo.strip()
        valor = nuevo
    return ""

def _hex(valor):
    try:
        color = parse_color(valor)
    except (ValueError, TypeError):
        return None
    if color is None or color == "currentColor" or color.alpha == 0:
        return None
    return "#" + "".join(f"{round(max(0, min(1, c))*255):02X}" for c in color[:3])

def _color_fondo(valor):
    # background admite shorthand: conservar el token de color, no imágenes.
    for token in tinycss2.parse_component_value_list(valor):
        color = _hex(tinycss2.serialize([token]).strip())
        if color:
            return color
    return None

def extraer_estilos(html, hojas):
    matcher, avisos = cssselect2.Matcher(), []
    def agregar_reglas(reglas):
        for regla in reglas:
            if regla.type == "qualified-rule":
                selector = tinycss2.serialize(regla.prelude)
                try:
                    for compilado in cssselect2.compile_selector_list(selector):
                        if compilado.pseudo_element is None:
                            matcher.add_selector(compilado, _declaraciones(regla.content))
                except cssselect2.SelectorError:
                    avisos.append(f"Selector no soportado: {selector}")
            elif regla.type == "at-rule" and regla.lower_at_keyword in ("media", "supports", "import"):
                condicion = tinycss2.serialize(regla.prelude).strip()
                if regla.lower_at_keyword == "media" and condicion in ("all", "screen"):
                    agregar_reglas(tinycss2.parse_rule_list(regla.content))
                else:
                    avisos.append(f"CSS condicional/import no evaluado: @{regla.lower_at_keyword} {condicion}")
    for hoja in hojas:
        agregar_reglas(tinycss2.parse_stylesheet(hoja["css"], skip_comments=True, skip_whitespace=True))
    raiz = cssselect2.ElementWrapper.from_html_root(html5lib.parse(html, namespaceHTMLElements=False))
    estilos, colores, fuentes = {}, Counter(), Counter()
    for elem in raiz.iter_subtree():
        padre = estilos.get(elem.parent, {})
        calculado = {k: v for k, v in padre.items()
                     if k.startswith("--") or k in ("color", "font-family")}
        ganadores = {}
        def aplicar(declaraciones, especificidad, orden):
            for i, d in enumerate(declaraciones):
                nombre = d.name if d.name.startswith("--") else d.lower_name
                prioridad = (int(d.important), especificidad, orden, i)
                if nombre not in ganadores or prioridad >= ganadores[nombre][0]:
                    ganadores[nombre] = (prioridad, tinycss2.serialize(d.value).strip())
        for especificidad, orden, _, declaraciones in matcher.match(elem):
            aplicar(declaraciones, (0, *especificidad), orden)
        aplicar(_declaraciones(elem.etree_element.get("style", "")), (1, 0, 0, 0), 10**9)
        calculado.update({k: v for k, (_, v) in ganadores.items()})
        for k, v in list(calculado.items()):
            if not k.startswith("--"):
                calculado[k] = _resolver(v, calculado)
                if calculado[k] in ("inherit", "unset"):
                    calculado[k] = padre.get(k, "")
        estilos[elem] = calculado
        # Solo elementos del body: head/style/script no representan la interfaz.
        if not any(a.local_name == "body" for a in [*elem.ancestors, elem]):
            continue
        if elem.local_name in ("script", "style", "link", "meta"):
            continue
        for nombre in ("color", "background", "background-color"):
            color = (_color_fondo(calculado[nombre]) if nombre == "background" else _hex(calculado[nombre])) if calculado.get(nombre) else None
            if color:
                colores[color] += 1
        familia = calculado.get("font-family", "").split(",")[0].strip().strip("\"'")
        if familia and familia not in ("initial", "revert"):
            fuentes[familia] += 1
    return colores, fuentes, sorted(set(avisos))

def _rgb(hexadecimal):
    return tuple(int(hexadecimal[i:i+2], 16) for i in (1, 3, 5))

def afinidad_color(color, paleta):
    rgb = _rgb(color)
    distancia = min(math.dist(rgb, _rgb(p)) for p in paleta)
    return max(0.0, 100 * (1 - distancia / math.sqrt(3 * 255**2)))

def analizar_diseno(pagina, regla):
    colores, fuentes, avisos = extraer_estilos(pagina["html"], pagina["hojas"])
    colores_detalle = [{"hex": c, "frecuencia": n,
                       "afinidad": round(afinidad_color(c, regla["paleta"]), 2)}
                      for c, n in sorted(colores.items())]
    permitidas = {f.casefold() for f in regla["tipografias"]}
    fuentes_detalle = [{"familia": f, "frecuencia": n, "permitida": f.casefold() in permitidas}
                      for f, n in sorted(fuentes.items())]
    color = sum(c["afinidad"] * c["frecuencia"] for c in colores_detalle) / max(1, sum(colores.values()))
    tipografia = 100 * sum(f["frecuencia"] for f in fuentes_detalle if f["permitida"]) / max(1, sum(fuentes.values()))
    if not colores:
        avisos.append("No se detectaron colores CSS declarados")
    if not fuentes:
        avisos.append("No se detectó una familia tipográfica declarada")
    avisos = sorted(set([*pagina.get("avisos", []), *avisos]))
    return {**evaluar(color, tipografia, regla["umbrales"]), "colores": colores_detalle,
            "tipografias": fuentes_detalle, "avisos": avisos, "completo": not avisos,
            "paleta_referencia": regla["paleta"], "tipografias_referencia": regla["tipografias"]}
