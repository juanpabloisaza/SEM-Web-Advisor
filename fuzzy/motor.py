"""Inferencia Mamdani de adecuación UI/UX. 0 = inadecuado, 100 = apropiado."""
import threading
import numpy as np
import skfuzzy as fuzz
from skfuzzy import control as ctrl

_LOCK = threading.Lock()

def evaluar(color, tipografia, umbrales):
    c, t = float(color), float(tipografia)
    if not np.isfinite(c) or not np.isfinite(t) or not (0 <= c <= 100 and 0 <= t <= 100):
        raise ValueError("Las entradas difusas deben estar entre 0 y 100")
    # Mongo define los puntos de transición de la afinidad cromática.
    bajo, alto = umbrales["colorAceptable"], umbrales["colorApropiado"]
    if not 0 < bajo < alto <= 100:
        raise ValueError("Umbrales cromáticos inválidos")
    universo = np.arange(101)
    colores = ctrl.Antecedent(universo, "afinidad_color")
    fuentes = ctrl.Antecedent(universo, "afinidad_tipografica")
    salida = ctrl.Consequent(universo, "adecuacion")
    colores["baja"] = fuzz.trapmf(universo, [0, 0, max(0, bajo-20), bajo])
    colores["media"] = fuzz.trimf(universo, [max(0, bajo-20), bajo, alto])
    colores["alta"] = fuzz.trapmf(universo, [bajo, alto, 100, 100])
    fuentes["baja"] = fuzz.trapmf(universo, [0, 0, 25, 50])
    fuentes["media"] = fuzz.trimf(universo, [25, 50, 85])
    fuentes["alta"] = fuzz.trapmf(universo, [50, 85, 100, 100])
    salida["Inadecuado"] = fuzz.trapmf(universo, [0, 0, 20, 40])
    salida["Aceptable"] = fuzz.trimf(universo, [30, 50, 70])
    salida["Apropiado"] = fuzz.trapmf(universo, [60, 80, 100, 100])
    nombres = ["baja", "media", "alta"]
    etiquetas = ["Inadecuado", "Aceptable", "Apropiado"]
    reglas, activadas = [], []
    for i, nc in enumerate(nombres):
        for j, nt in enumerate(nombres):
            etiqueta = etiquetas[min(i, j)]
            reglas.append(ctrl.Rule(colores[nc] & fuentes[nt], salida[etiqueta]))
            fuerza = min(float(fuzz.interp_membership(universo, colores[nc].mf, c)),
                         float(fuzz.interp_membership(universo, fuentes[nt].mf, t)))
            if fuerza:
                activadas.append({"color": nc, "tipografia": nt,
                                  "salida": etiqueta, "fuerza": round(fuerza, 4)})
    # scikit-fuzzy comparte estado interno; serializar solo compute, no los análisis.
    with _LOCK:
        sim = ctrl.ControlSystemSimulation(ctrl.ControlSystem(reglas))
        sim.input["afinidad_color"], sim.input["afinidad_tipografica"] = c, t
        sim.compute()
        puntaje = round(float(sim.output["adecuacion"]), 2)
    pertenencias = {n: float(fuzz.interp_membership(universo, salida[n].mf, puntaje))
                    for n in etiquetas}
    return {"puntaje": puntaje, "clasificacion": max(pertenencias, key=pertenencias.get),
            "entradas": {"afinidad_color": round(c, 2), "afinidad_tipografica": round(t, 2)},
            "reglas_activadas": activadas, "metodo": "Mamdani, min/max, centroide"}
