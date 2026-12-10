# Guía corta de sustentación — Entrega 3

La rúbrica pide demostrar el sistema completo con **cinco contenedores**, API Express, dashboard Angular, historial y dos páginas de prueba. `docker compose` local cumple la puesta en marcha solicitada; la guía del docente no exige publicarlo en internet.

## Antes de empezar

En la raíz del repositorio, con Docker Desktop abierto:

```powershell
docker compose up --build -d --wait
docker compose ps
```

Comprueba que `frontend`, `backend`, `agentes`, `xmpp` y `mongodb` figuren como **healthy**. Deja abiertos [el dashboard](http://localhost:4200/) y Postman con [la colección de la entrega 3](entrega3.postman_collection.json) importada. La colección ya trae `baseUrl=http://localhost:3000` y `paginas=http://frontend/demo`: el segundo nombre lo resuelve el agente **dentro de Docker**.

## Los cinco puntos que debes mostrar

| Punto de la rúbrica | Qué mostrar en vivo | Dónde está en el código y cómo explicarlo |
| --- | --- | --- |
| **1. Cinco contenedores integrados** | `docker compose ps` con los cinco servicios saludables. | [docker-compose.yml](../docker-compose.yml) define servicios, red, dependencias y comprobaciones de salud. [Nginx](../frontend/nginx.conf) entrega Angular y reenvía `/api` a Express. «El navegador habla con Express; los servicios internos se comunican por la red de Docker». |
| **2. API Gateway Express** | En Postman, envía **«Auditar salud bien — 201»** y luego **«Consultar historial sin escanear»**. | [backend/src/app.js](../backend/src/app.js) valida URL y temática, delega al agente y devuelve JSON con el estado HTTP. [web/app.py](../web/app.py) ejecuta la auditoría y responde **201 después de guardar**. «Express es la puerta de entrada; el análisis ocurre en Python». |
| **3. Dashboard Angular** | En `localhost:4200`, pulsa **Ejemplo adecuado** e **Iniciar auditoría**. Señala el indicador de carga, las barras de puntuación, la cobertura circular, entidades y alertas. | [Formulario](../frontend/src/app/audit-form.component.ts), [componente principal](../frontend/src/app/app.component.ts), [dashboard](../frontend/src/app/audit-dashboard.component.html), [recomendaciones](../frontend/src/app/audit-dashboard.component.ts), [servicio HTTP](../frontend/src/app/audit.service.ts) y [tipos TypeScript](../frontend/src/app/audit.model.ts). «La interfaz presenta los valores del informe; las recomendaciones se derivan de faltantes y avisos». |
| **4. Historial sin nuevo escaneo** | Recarga la página y abre una auditoría anterior desde la lista. En Postman, usa **«Leer auditoría guardada»** con el `idAuditoria` que guardó la solicitud 201. | [Historial Angular](../frontend/src/app/audit-history.component.html) llama al [servicio HTTP](../frontend/src/app/audit.service.ts); [Express](../backend/src/app.js) consulta a Python y [Repositorio](../persistencia/repositorio.py) lee `Auditorias` de MongoDB. «Los GET recuperan documentos ya guardados; solo el POST analiza de nuevo». |
| **5. Dos páginas contrastantes** | Audita **Ejemplo adecuado** y luego **Ejemplo con ajustes**. Compara estado, puntuación, entidades faltantes y recomendaciones. | [Página correcta](../frontend/public/demo/salud-bien.html), [página con fallos](../frontend/public/demo/salud-mal.html) y [prueba de extremo a extremo](../tests/smoke_entrega3.py). «La primera incluye metadatos y estilos compatibles; la segunda omite entidades y usa estilos inadecuados». |

## Recorrido recomendado (3 minutos)

1. **Arquitectura (30 s):** enseña `docker compose ps` y di: «Angular → Express → agentes Python; Prosody transporta los mensajes y MongoDB guarda el informe».
2. **Caso correcto (60 s):** en el dashboard pulsa **Ejemplo adecuado → Iniciar auditoría**. Mientras carga, explica que semántica y diseño se analizan por agentes. Señala **Cumple**, clasificación **Apropiado**, entidades y barras. El valor numérico se calcula en cada ejecución; no memorices una cifra.
3. **Caso con fallos (60 s):** pulsa **Ejemplo con ajustes → Iniciar auditoría**. Señala **Requiere ajustes**, clasificación **Inadecuado**, entidades faltantes y alertas rojas/amarillas. Muestra ambos HTML si preguntan por la diferencia.
4. **API e historial (30 s):** en Postman envía el POST preparado y muestra **HTTP 201**; ejecuta el GET de historial. Vuelve al dashboard, recarga y abre un informe anterior. Explica que ese GET no repite el análisis.

Si preguntan por errores, envía una temática distinta de `salud` o `educacion`: [Express](../backend/src/app.js) responde **400** antes de llamar a los agentes. Si falla la demostración, mira `docker compose ps` y `docker compose logs --tail=50 backend agentes xmpp`; no borres los volúmenes de MongoDB para intentar arreglarla.
