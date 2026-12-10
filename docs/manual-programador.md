# SEM-Web-Advisor — Manual de programador

Web Semántica y Agentes Inteligentes · Politécnico Colombiano Jaime Isaza Cadavid · Proyecto final, entrega 3

## Control de versiones

| Versión | Fecha | Autores | Descripción |
| --- | --- | --- | --- |
| 1.0 | 10/12/2026 | Sebastián Quiceno Muñoz<br>Mateo Correa<br>Juan Pablo Isaza | Versión para la entrega final: arquitectura, API, agentes, datos, pruebas y extensión. |

## 1. Introducción

Este manual describe cómo está construido SEM-Web-Advisor, cómo ejecutarlo en un entorno de desarrollo, cómo se comunican sus componentes y cómo modificarlo o extenderlo. Está dirigido a desarrolladores que vayan a mantener el proyecto.

El sistema audita una página web según una temática (salud o educación universitaria). Tres agentes SPADE se comunican por XMPP con mensajes FIPA-ACL: un coordinador reparte el trabajo y dos trabajadores analizan, en paralelo, los metadatos semánticos contra una ontología OWL y el diseño visual con un motor de lógica difusa. El resultado consolidado se guarda en MongoDB y se presenta en un dashboard Angular a través de una API Express.

Repositorio: `github.com/juanpabloisaza/SEM-Web-Advisor`, rama `main`. Este manual corresponde al commit `8f241b8` (merge del PR #7, entrega 3).

## 2. Arquitectura

### 2.1 Contenedores

El sistema se compone de cinco servicios definidos en `docker-compose.yml`, más un sexto opcional para pruebas. Todos comparten la red interna de Compose y se llaman entre sí por nombre de servicio.

| Servicio | Tecnología | Puerto local | Función |
| --- | --- | --- | --- |
| frontend | Angular 22 compilado, servido por Nginx 1.28 | 4200 → 80 | Dashboard. Nginx reenvía `/api/` al backend y sirve las páginas de prueba en `/demo/`. |
| backend | Node.js 24 + Express 5 | 3000 | API Gateway pública: valida y delega a la API interna Python. |
| agentes | Python 3.12 + SPADE 4.1 + Flask 3.1 | 8000 | API interna y los tres agentes en un mismo proceso. |
| xmpp | Prosody | 5222 | Servidor de mensajería; autentica los tres JID. |
| mongodb | MongoDB 7.0 | No publicado | Colecciones `ReglasTematicas` y `Auditorias`. |
| paginas (opcional) | Nginx, perfil `pruebas` | 8088 | Sirve `tests/fixtures` para las pruebas de las entregas 1 y 2. |

Todos los puertos se publican solo en `127.0.0.1`. El orden de arranque se controla con `depends_on` y `condition: service_healthy`: mongodb y xmpp → agentes → backend → frontend.

### 2.2 Flujo de una auditoría

```
Navegador ─► Nginx (/api) ─► Express POST /api/auditar ─► Flask POST /auditar
                                                              │
                                                     AgenteGateway
                     ┌────── request (XMPP) ──────┬───────────┘
                     ▼                            ▼
              AgenteSemantico               AgenteDiseno
                     └────── inform (XMPP) ───────┘
                                     ▼
                consolidar ─► MongoDB.Auditorias ─► HTTP 201
```

1. Angular envía `{url, tematica}` a `/api/auditar`. Nginx lo reenvía a Express.
2. Express valida la URL y la temática y llama a `POST http://agentes:8000/auditar`.
3. Flask normaliza la URL, comprueba que exista la regla de la temática y entrega la tarea al bucle asíncrono de los agentes.
4. El AgenteGateway lee la regla de MongoDB, la valida contra su esquema y contra el OWL, y descarga el HTML y hasta 8 hojas CSS.
5. Envía dos mensajes `request` (uno a cada trabajador) con la página y la regla, antes de esperar ninguna respuesta.
6. Cada trabajador analiza y responde con `inform` (o `failure` si hay error).
7. El Gateway espera ambas respuestas con `asyncio.gather` dentro de `asyncio.wait_for`, consolida el informe, lo inserta en `Auditorias` y solo entonces lo devuelve. Flask responde 201.

El historial (`GET /api/auditorias`) y el detalle (`GET /api/auditorias/:id`) siguen el mismo camino hasta Flask, que lee directamente de MongoDB sin activar a los agentes.

## 3. Estructura del repositorio

| Ruta | Contenido |
| --- | --- |
| `agentes/` | `sistema.py` (AgenteGateway, consolidación, SistemaMultiagente), `trabajador.py` (AgenteSemantico y AgenteDiseno), `mensajes.py` (FIPA-ACL sobre XMPP), `config.py` (JID y tiempos), `base.py` (conexión al host XMPP). |
| `analisis/` | `descarga.py` (HTML y CSS), `semantica.py` (JSON-LD, Open Graph, RDFa), `diseno.py` (cascada CSS y afinidades). |
| `fuzzy/motor.py` | Motor Mamdani con scikit-fuzzy. |
| `ontologia/` | `tematicas.owl`, `consultas.py` (SPARQL con RDFLib), `comprobar.py` (HermiT con Owlready2). |
| `persistencia/` | `repositorio.py` (MongoDB), `reglas.py` (validación y seed idempotente). |
| `datos/` | `reglas.json` (reglas iniciales) y `reglas.schema.json` (contrato JSON Schema). |
| `web/app.py` | API interna Flask y arranque del sistema. |
| `backend/` | API Express: `src/app.js`, `src/server.js`, pruebas en `test/`, Dockerfile. |
| `frontend/` | Aplicación Angular (`src/app/`), `nginx.conf`, páginas de prueba en `public/demo/`, Dockerfile. |
| `infra/` | `mongo/init-db.js` (seed al crear el volumen) y `xmpp/` (imagen de Prosody y registro de cuentas). |
| `tests/` | Pruebas unitarias, de API y de extremo a extremo (`smoke.py`, `smoke_entrega3.py`), con fixtures HTML. |
| `docs/` | Colecciones de Postman y guía de sustentación de la entrega 3. |
| `.github/workflows/entregas.yml` | Integración continua en GitHub Actions. |

## 4. Entorno de desarrollo

### 4.1 Requisitos

- Docker Engine o Docker Desktop con contenedores Linux y Docker Compose v2.
- Puertos libres en el equipo: 4200, 3000, 8000 y 5222 (y 8088 si se usa el perfil de pruebas).
- Git. No hace falta instalar Node, Python, Java, MongoDB ni Prosody en el equipo: todo va dentro de las imágenes.
- Opcional: Protégé para abrir la ontología y Postman para probar la API.

### 4.2 Puesta en marcha

```
git clone https://github.com/juanpabloisaza/SEM-Web-Advisor.git
cd SEM-Web-Advisor
docker compose up --build -d --wait
docker compose ps
```

Los cinco servicios deben aparecer como `healthy`. Luego se abre `http://localhost:4200`. Para incluir el servidor de fixtures se agrega `--profile pruebas`.

### 4.3 Variables de entorno

| Variable | Valor por defecto | Uso |
| --- | --- | --- |
| XMPP_PASSWORD | sem-web-pruebas | Contraseña de las tres cuentas XMPP. Se aplica al crear el volumen de Prosody. |
| API_PORT / BACKEND_PORT / FRONTEND_PORT | 8000 / 3000 / 4200 | Puertos publicados en el equipo. |
| MONGO_URI, MONGO_DB | mongodb://mongodb:27017, sem_web_advisor | Conexión a MongoDB desde agentes. |
| XMPP_HOST, XMPP_DOMAIN, XMPP_PORT | xmpp, localhost, 5222 | Destino TCP y dominio lógico de los JID. |
| TIMEOUT_ANALISIS | 25 | Segundos que el Gateway espera a los trabajadores. |
| TIMEOUT_HTTP | 8 | Segundos para descargar cada recurso. |
| AGENTES_URL | http://agentes:8000 | Dirección de la API interna usada por Express. |

Se pueden definir en un archivo `.env` en la raíz (hay un `.env.example`). No se debe subir `.env` al repositorio.

### 4.4 Comandos útiles

| Acción | Comando |
| --- | --- |
| Ver logs | `docker compose logs --tail 50 backend agentes xmpp` |
| Reconstruir un servicio | `docker compose up --build -d frontend` |
| Detener conservando datos | `docker compose down` |
| Detener y borrar datos | `docker compose down -v` (borra reglas editadas y auditorías) |
| Reponer reglas en un volumen existente | `docker compose exec -T agentes python -m persistencia.reglas` |
| Validar la ontología | `docker compose exec -T agentes python -m ontologia.comprobar` |
| Ver cuentas XMPP | `docker compose exec -T xmpp sh -c 'ls /var/lib/prosody/localhost/accounts'` |

## 5. API Gateway (Express)

Código en `backend/src/app.js`. `createApp()` recibe `agentesUrl`, `timeoutMs` y `fetchImpl` como parámetros, lo que permite probarla sin red.

### 5.1 Rutas

| Método y ruta | Validación | Respuesta |
| --- | --- | --- |
| POST /api/auditar | Cuerpo JSON (máx. 16 KB) con `url` http/https sin credenciales (máx. 2048 caracteres) y `tematica` igual a `salud` o `educacion`. | 201 con el informe guardado. 400 si la entrada es inválida (no llama a los agentes). |
| GET /api/auditorias?limit=N | `limit` entero de 1 a 100; por defecto 20. | 200 con `{auditorias, total, limit}`. |
| GET /api/auditorias/:id | `id` no vacío, máx. 128 caracteres. | 200 con el informe; 404 si no existe. |
| GET /api/salud | Ninguna. | 200 si el sistema está listo; 503 si no. |

### 5.2 Manejo de errores

Todas las respuestas de error tienen la forma `{"error": "mensaje"}`. Express reenvía el código y el mensaje de Flask cuando este responde con error. Además genera los suyos:

| Código | Origen |
| --- | --- |
| 400 | Entrada inválida, JSON mal formado o `limit` fuera de rango. |
| 404 | Ruta inexistente. |
| 413 | Cuerpo de más de 16 KB. |
| 502 | No se pudo conectar con los agentes o devolvieron algo que no es un objeto JSON. |
| 504 | Los agentes no respondieron en 110 segundos (`AbortController`). |
| 500 | Error inesperado; se registra en consola. |

## 6. API interna (Flask)

Código en `web/app.py`. Flask corre en un hilo con `werkzeug`; los agentes corren en el bucle `asyncio` principal. Cada petición de auditoría se pasa al bucle con `asyncio.run_coroutine_threadsafe`.

| Ruta | Comportamiento |
| --- | --- |
| GET /salud | Hace ping a MongoDB, revisa que los tres agentes estén vivos y que haya al menos 2 reglas. Devuelve `listo` y el estado de cada JID. |
| POST /auditar | Normaliza la URL, obtiene la regla y ejecuta la auditoría con límite de 95 s. |
| GET /auditorias | Lista ordenada por `fecha` descendente, con `limit` de 1 a 100. |
| GET /auditorias/<id> | Busca por el campo `id`. |

| Código | Causa en POST /auditar |
| --- | --- |
| 201 | Informe consolidado y guardado en MongoDB. |
| 400 | JSON inválido, URL inválida o temática sin regla. |
| 422 | La URL no devuelve HTML o supera 300 KB. |
| 502 | No se pudo descargar la página, o un trabajador respondió `failure`. |
| 503 | MongoDB no disponible al leer la regla o al guardar. |
| 504 | Se agotó el tiempo de los trabajadores o el total de la auditoría. |

Nunca se responde 201 si el documento no quedó guardado: no existe un resultado de respaldo en memoria.

## 7. Sistema multiagente

### 7.1 Agentes

| Agente | JID | Comportamientos |
| --- | --- | --- |
| AgenteGateway (coordinador) | coordinador@localhost | `RecibirRespuestas` (cíclico) correlaciona respuestas; `EnviarSolicitudes` (OneShot) envía los dos request. |
| AgenteSemantico | semantico@localhost | `Recibir` (cíclico) espera request; `Ejecutar` (OneShot) analiza sin bloquear la recepción. |
| AgenteDiseno | diseno@localhost | Igual que el semántico, con el analizador de diseño. |

Los tres corren en el contenedor `agentes`. `AgenteRed` (en `base.py`) separa el dominio del JID (`localhost`) del destino TCP (`xmpp`), necesario porque SPADE usa el dominio como host. Los trabajadores ignoran mensajes que no vengan de `coordinador@localhost`.

### 7.2 Mensajes FIPA-ACL

`mensajes.crear_mensaje` arma cada mensaje con el cuerpo en JSON y estos metadatos:

| Metadato | Valor |
| --- | --- |
| performative | `request`, `inform` o `failure` |
| ontology | `auditoria-tematica` |
| language | `json` |
| protocol | `fipa-request` |
| thread | UUID único de la auditoría |

El envío usa `Message.prepare(client).send()`, que escribe una stanza XMPP real. **No se usa** `Behaviour.send`, porque SPADE entrega en memoria cuando los agentes comparten proceso. Cada envío se registra en el logger `sem.acl` y se guarda en `mensajes_acl` del informe, con `transporte: xmpp`. Una auditoría correcta tiene cuatro mensajes: dos request y dos inform.

### 7.3 Correlación y concurrencia

El Gateway crea un `Future` por trabajador en `self.pendientes[conversacion]`. Al llegar una respuesta se resuelve el futuro según el `thread` **y** el remitente, así que el orden de llegada no importa y dos auditorías simultáneas no se mezclan. El bloque `finally` elimina la conversación y cancela futuros pendientes.

### 7.4 Tiempos límite

Los límites están escalonados para que el nivel interno falle antes que el externo y el error llegue con un mensaje claro:

| Límite | Valor | Ubicación |
| --- | --- | --- |
| Descarga de cada recurso | 8 s | `TIMEOUT_HTTP`, `analisis/descarga.py` |
| Respuesta de los dos trabajadores | 25 s | `TIMEOUT_ANALISIS`, `AgenteGateway.auditar` |
| Auditoría completa en el Gateway | 90 s | `SistemaMultiagente.auditar` |
| Petición en Flask | 95 s | `web/app.py` |
| Petición en Express | 110 s | `DEFAULT_TIMEOUT_MS`, `backend/src/app.js` |
| Proxy en Nginx | 120 s | `proxy_read_timeout`, `frontend/nginx.conf` |
| Arranque de cada agente | 20 s | `SistemaMultiagente.iniciar` |

## 8. Análisis semántico

Código en `analisis/semantica.py`. `extraer_metadatos(html)` recoge tipos de tres fuentes:

- **JSON-LD:** bloques `<script type="application/ld+json">`, incluyendo objetos anidados, listas, `@graph`, `@context` con `@vocab`, prefijos y alias de `@type`. Un bloque que no se puede leer se reporta en `errores`.
- **Open Graph:** etiquetas `og:*`. `og:type` se traduce (`website` → WebSite, `article` → Article, `profile` → Person); no prueba la existencia de un Hospital.
- **RDFa:** atributos `typeof`, resolviendo `vocab`, `prefix` y `xmlns:` de los ancestros.

Solo se aceptan tipos de schema.org. Luego `analizar_semantica` obtiene las entidades requeridas con SPARQL y calcula `presentes` (intersección), `faltantes` (diferencia) y `cumple` (no faltan entidades y no hay errores).

## 9. Análisis de diseño y motor difuso

### 9.1 Extracción de estilos

`analisis/diseno.py` aplica una cascada CSS estática con html5lib, tinycss2 y cssselect2: hojas externas, bloques `style` y atributos `style`, con especificidad, `!important`, herencia y variables `var()`. No ejecuta JavaScript. `@media`, `@supports` e `@import` no se evalúan y generan avisos.

### 9.2 Entradas

- **Afinidad de color:** para cada color, `100 × (1 − d / dmáx)`, donde `d` es la distancia RGB euclidiana al color más cercano de la paleta y `dmáx = √(3·255²)`. Se promedia ponderando por frecuencia.
- **Afinidad tipográfica:** porcentaje de elementos cuya primera familia está en la lista permitida (sin distinguir mayúsculas).

Si no hay colores o fuentes, o falló un CSS, se agregan `avisos` y `completo` queda en falso, lo que pone el estado en «Parcial».

### 9.3 Motor Mamdani

`fuzzy/motor.evaluar(color, tipografia, umbrales)` define tres conjuntos por variable en el universo 0–100. Los de color dependen de los umbrales de la regla (`colorAceptable` = 55 y `colorApropiado` = 85 en las reglas actuales):

| Variable | Baja | Media | Alta |
| --- | --- | --- | --- |
| afinidad_color | trapecio [0, 0, A−20, A] | triángulo [A−20, A, P] | trapecio [A, P, 100, 100] |
| afinidad_tipografica | trapecio [0, 0, 25, 50] | triángulo [25, 50, 85] | trapecio [50, 85, 100, 100] |

A = colorAceptable, P = colorApropiado. Salida `adecuacion`: Inadecuado trapecio [0, 0, 20, 40], Aceptable triángulo [30, 50, 70], Apropiado trapecio [60, 80, 100, 100].

Hay nueve reglas (3 × 3). El consecuente lo decide la peor de las dos entradas:

| Color \ Tipografía | baja | media | alta |
| --- | --- | --- | --- |
| baja | Inadecuado | Inadecuado | Inadecuado |
| media | Inadecuado | Aceptable | Aceptable |
| alta | Inadecuado | Aceptable | Apropiado |

Inferencia: AND por mínimo, agregación por máximo y defuzzificación por centroide. La clasificación es el conjunto de salida con mayor pertenencia en el puntaje obtenido. Por el centroide, un caso ideal queda cerca de 84 y no en 100. El `compute()` va protegido con un `threading.Lock` porque scikit-fuzzy comparte estado interno.

## 10. Persistencia y datos

### 10.1 Colecciones

| Colección | Contenido | Índices |
| --- | --- | --- |
| ReglasTematicas | Una regla por temática. Se lee antes de auditar. | `tematica` único |
| Auditorias | Un informe consolidado por auditoría. Se escribe después. | `fecha`; `conversacion` único |

### 10.2 Regla temática

Contrato en `datos/reglas.schema.json`, validado con jsonschema al leer cada regla. Además se exige `colorAceptable < colorApropiado` y que `entidadesRequeridas` coincida exactamente con lo que devuelve el OWL.

| Campo | Descripción |
| --- | --- |
| tematica | Clave (`salud`, `educacion`). |
| nombre, version | Etiqueta visible y versión del criterio. |
| paleta | Colores HEX de referencia. |
| tipografias | Familias permitidas. |
| entidadesRequeridas | Tipos schema.org exigidos; deben coincidir con el OWL. |
| umbrales.colorAceptable / colorApropiado | Puntos de transición de la afinidad de color. |

### 10.3 Seed

`infra/mongo/init-db.js` se monta en `/docker-entrypoint-initdb.d`, así que MongoDB lo ejecuta **solo al crear un volumen nuevo**. Usa `updateOne` con `$setOnInsert` y `upsert`, por lo que no duplica ni sobrescribe reglas editadas. `persistencia/reglas.py` hace lo mismo desde Python para volúmenes existentes.

### 10.4 Documento de auditoría

Lo arma `consolidar()` en `agentes/sistema.py`. Es JSON-LD con `@context` (vocabulario schema.org y prefijo `mw:`) y `@type` `["Report", "mw:Auditoria"]`.

| Campo | Contenido |
| --- | --- |
| id, conversacion, @id | UUID de la auditoría (`urn:uuid:` en `@id`). |
| fecha | ISO 8601 en UTC. |
| site, url_solicitada | URL final tras redirecciones y URL pedida. |
| tematica | Temática evaluada. |
| result.status | `Cumple` si cumple la semántica, el diseño es Apropiado y `completo`; si no, `Requiere ajustes` cuando `completo`, o `Parcial`. |
| result.priority | `Alta` si hay faltantes o diseño Inadecuado; `Baja` si cumple; `Media` en otro caso. |
| result.tags | Temática, «Semántica», «UI/UX». |
| semantica | Entidades, Open Graph, errores, requeridas, presentes, faltantes, cumple. |
| diseno | Puntaje, clasificación, entradas, reglas activadas, colores, tipografías, avisos, completo y referencias. |
| regla | Copia de la regla aplicada, para reproducir el diagnóstico. |
| mensajes_acl | Los mensajes FIPA-ACL de esa conversación. |

No se guarda el HTML de la página.

## 11. Ontología

`ontologia/tematicas.owl` (RDF/XML, espacio de nombres `https://sem-web-advisor.local/ontologia#`).

- **Clases:** `Tematica` con subclases disjuntas `Salud` y `EducacionUniversitaria`; `EntidadSemantica` con `EntidadSalud` (CentroHospitalario, ProfesionalMedico) y `EntidadEducativa` (InstitucionUniversitaria, OfertaAcademica), también disjuntas; `Auditoria`.
- **Propiedades de objeto:** `requiereEntidad` (Tematica → EntidadSemantica) y `evaluaTematica` (Auditoria → Tematica).
- **Propiedades de datos:** `codigo`, `tipoSchema` y `nombre`.
- **Individuos:** `TemaSalud` (código `salud`, requiere Hospital y Physician) y `TemaEducacion` (código `educacion`, requiere CollegeOrUniversity y Course).

`consultas.entidades_requeridas(tematica)` ejecuta con RDFLib una consulta SPARQL que une el código de la temática con el `tipoSchema` de sus entidades. El grafo se carga una sola vez (`lru_cache`). `comprobar.py` ejecuta HermiT (Owlready2 con Java) y falla si hay inconsistencias; HermiT no se ejecuta en cada auditoría.

## 12. Frontend (Angular)

Aplicación standalone (sin módulos) en `frontend/src/app/`, con signals para el estado.

| Archivo | Responsabilidad |
| --- | --- |
| `audit.model.ts` | Interfaces TypeScript del contrato: `SolicitudAuditoria`, `Auditoria`, `AnalisisSemantico`, `AnalisisDiseno`, `RespuestaHistorial` y los tipos `Tematica`, `Estado`, `Prioridad`, `Clasificacion`. |
| `audit.service.ts` | Servicio HTTP: `auditar`, `historial`, `detalle`, `salud`. Usa rutas relativas `/api/...`. |
| `app.component.ts` | Componente raíz: estado de la API, auditoría actual, historial, indicadores de carga y traducción de errores HTTP a mensajes. |
| `audit-form.component.ts` | Formulario con validación de URL y botones de ejemplo. Emite el evento `audit`. |
| `audit-history.component.ts` | Lista del historial. Emite `selectAudit` y `refresh`. |
| `audit-dashboard.component.ts` | Presenta el informe: cobertura, barras, entidades, colores, tipografías y genera las recomendaciones. |

Las recomendaciones se derivan en el cliente: una alerta roja por cada entidad faltante y por cada error de metadatos; una amarilla si el diseño no es Apropiado y por cada aviso de estilos; una verde si no hay hallazgos.

En producción, Nginx sirve el compilado y reenvía `/api/` a `backend:3000`, de modo que el navegador usa el mismo origen y no hace falta configurar CORS. Para trabajar el frontend fuera de Docker (`npm start`) habría que añadir un proxy de desarrollo hacia `localhost:3000`, que el repositorio no incluye.

## 13. Pruebas

| Prueba | Qué cubre | Cómo se ejecuta |
| --- | --- | --- |
| `tests/test_unitarios.py` | Extracción semántica, CSS, motor difuso (las tres clasificaciones), reglas, Gateway (paralelismo, orden invertido de respuestas, timeout sin persistencia). | `docker compose exec -T agentes python -m unittest discover tests -v` |
| `tests/test_api.py` | Rutas Flask y sus códigos, historial sin relanzar auditorías. | Incluido en el comando anterior. |
| `backend/test/app.test.js` | Validaciones de Express, reenvío, errores en JSON y timeout 504. | `docker build --target test -t backend-test ./backend` y `docker run --rm backend-test` |
| `tests/smoke.py` | Extremo a extremo de las entregas 1 y 2 con XMPP y MongoDB reales; requiere el perfil `pruebas`. | `docker compose exec -T agentes python -m tests.smoke` |
| `tests/smoke_entrega3.py` | Recorrido Nginx → Express → agentes → MongoDB con las páginas de `frontend/demo`. | `docker compose exec -T agentes python -m tests.smoke_entrega3` |
| `ontologia/comprobar.py` | Consistencia del OWL con HermiT. | `docker compose exec -T agentes python -m ontologia.comprobar` |

GitHub Actions (`.github/workflows/entregas.yml`) ejecuta todo lo anterior en cada push a `main`, `fix/**` y `feat/**`, y publica el artefacto `evidencias-entregas-1-2-3` con contenedores, logs, reglas, resultado de HermiT e informes.

## 14. Cómo extender el sistema

### 14.1 Agregar una temática

Las temáticas están declaradas en varios lugares que deben quedar coherentes, o la regla será rechazada al leerla:

1. En `ontologia/tematicas.owl`, crea la subclase de `Tematica` (declárala disjunta de las demás), las clases e individuos de sus entidades con `tipoSchema`, y el individuo de la temática con `codigo` y sus `requiereEntidad`.
2. Ejecuta `python -m ontologia.comprobar` para confirmar que el OWL sigue consistente.
3. Agrega la regla en `datos/reglas.json`, con las mismas entidades que el OWL.
4. Carga la regla: en un volumen nuevo, `init-db.js` lo hace solo; en uno existente, ejecuta `python -m persistencia.reglas`.
5. Agrega el código al conjunto `TEMATICAS` de `backend/src/app.js`.
6. En Angular, amplía el tipo `Tematica` en `audit.model.ts`, añade la opción al `select` de `audit-form.component.html` y ajusta los nombres mostrados en `audit-dashboard.component.ts` y `audit-history.component.html`, que hoy solo distinguen salud de educación.
7. Si `/salud` debe exigir más reglas, ajusta el umbral `>= 2` en `web/app.py` y en el healthcheck de mongodb.
8. Añade fixtures y pruebas para la temática nueva.

### 14.2 Cambiar criterios de diseño

Paleta, tipografías y umbrales están en MongoDB, no en el código. Se pueden editar directamente en `ReglasTematicas`; el seed no los sobrescribe. Si se cambia `datos/reglas.json`, la nueva versión solo entra en un volumen nuevo o en temáticas que aún no existan.

### 14.3 Convenciones del equipo

- `main` debe funcionar; los cambios entran por Pull Request.
- Commits en español con el formato `<modulo>: <cambio>`.
- Antes del PR, ejecutar las pruebas unitarias y revisar el resultado de GitHub Actions.
- No subir entornos virtuales, archivos `.env`, secretos ni datos de usuarios.

## 15. Solución de problemas

| Síntoma | Revisión |
| --- | --- |
| Un servicio queda `unhealthy` | `docker compose ps` y `docker compose logs --tail 80 <servicio>`. El orden de dependencias hace que un fallo en mongodb o xmpp bloquee a los demás. |
| `/salud` responde `listo=false` | Revisar en la respuesta qué JID está en `false` y buscar «Authenticated as» en los logs de xmpp. |
| «Temática no disponible» | Contar documentos en `ReglasTematicas` y ejecutar el seed de Python. |
| «Las entidades de ReglasTematicas no coinciden con la ontología» | La regla y el OWL quedaron desalineados tras una edición. |
| La auditoría de una página de prueba da 502 | Usar `http://frontend/demo/...` y no `localhost`: dentro de un contenedor, localhost es el propio contenedor. |
| Puerto ocupado | Cambiar `FRONTEND_PORT`, `BACKEND_PORT` o `API_PORT` en `.env`. |
| Cambió la contraseña XMPP y los agentes no se autentican | La contraseña se fija al crear el volumen de Prosody. Recrear ese volumen o mantener la original. |

## 16. Dependencias principales

| Componente | Dependencias (versión fijada) |
| --- | --- |
| Python 3.12 | spade 4.1.4, flask 3.1.3, pymongo 4.20.0, scikit-fuzzy 0.5.0, rdflib 7.6.0, owlready2 0.51, beautifulsoup4 4.15.0, html5lib 1.1, tinycss2 1.5.1, cssselect2 0.10.1, jsonschema 4.26.0, requests 2.34.2, numpy 2.5.5, scipy 1.18.1. Java (JRE) para HermiT. |
| Backend | Node.js 24, express 5.3.0. |
| Frontend | Angular 22.3, rxjs 7.8.2, TypeScript 6.0.3; Nginx 1.28 en ejecución. |
| Infraestructura | MongoDB 7.0, Prosody. |
