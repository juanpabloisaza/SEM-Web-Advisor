# SEM-Web-Advisor — Entregas 1, 2 y 3

Auditoría temática de páginas web con dashboard Angular. El **Backend Express** recibe la solicitud, la valida y la delega al endpoint Python del **AgenteGateway** (`coordinador@localhost`). Este solicita en paralelo al **AgenteSemantico** y al **AgenteDiseno** que contrasten la página con la ontología OWL y las reglas de MongoDB. El consolidado se guarda en **Auditorias** antes de responder por HTTP. El historial se lee directamente de MongoDB mediante la API interna, sin repetir el análisis.

La implementación sigue el Word **Guía de entregas**, incluidas la entrega 1 (10%), la 2 (15%) y la 3 (25%).

## Ejecutar

Requisitos: Docker Engine / Docker Desktop con contenedores Linux y Docker Compose v2. Puertos locales 4200, 3000, 8000 y 5222 libres. Node, Angular, Python, MongoDB y Prosody se instalan **dentro de las imágenes**; no hay que instalarlos en el equipo.

```sh
docker compose up --build
```

Al estar listos los cinco servicios, abrir **http://localhost:4200**. Para iniciar en segundo plano y esperar la salud de los contenedores:

```sh
docker compose up --build -d --wait
docker compose ps
```

El comando crea cinco servicios: **frontend** (Angular servido por Nginx), **backend** (Node.js/Express), **agentes** (Python 3.12 + SPADE + Flask), **xmpp** (Prosody) y **mongodb**. Comparten una red interna de Compose. MongoDB no ocupa el puerto 27017 del equipo. Las API, el frontend y XMPP se publican solo en la interfaz local. Las cuentas de prueba se crean automáticamente: `coordinador@localhost`, `semantico@localhost`, `diseno@localhost`. Contraseña local predeterminada: `sem-web-pruebas` (se puede configurar con `XMPP_PASSWORD` antes de crear los volúmenes). Prosody usa STARTTLS y un certificado local; los clientes de este taller aceptan ese certificado.

Puertos: `4200` dashboard, `3000` Express, `8000` API interna Python y `5222` XMPP. Se pueden cambiar los tres puertos HTTP con `FRONTEND_PORT`, `BACKEND_PORT` y `API_PORT`. El navegador llama a `/api` en el mismo origen del frontend; Nginx reenvía esas solicitudes a Express dentro de Docker.

## Demostración reproducible

El frontend sirve dos páginas locales de ejemplo. En el formulario usar estas URL **tal como están**; `frontend` es el nombre del contenedor, resuelto por el agente Python dentro de la red Docker:

| Caso | URL para la auditoría | Resultado esperado |
|---|---|---|
| Salud correcta | `http://frontend/demo/salud-bien.html` | Entidades presentes y diseño apropiado; estado Cumple |
| Salud con fallos | `http://frontend/demo/salud-mal.html` | Metadatos faltantes y diseño inadecuado; estado Requiere ajustes |

Para ver las páginas desde el navegador del equipo: `http://localhost:4200/demo/salud-bien.html` y `http://localhost:4200/demo/salud-mal.html`. Su URL pública es distinta de la URL interna usada en la auditoría.

También sigue disponible el servidor opcional `paginas` con las fixtures de las entregas anteriores. Al activarlo se levanta un **sexto contenedor** solo para pruebas:

```sh
docker compose --profile pruebas up -d --wait
curl -X POST http://localhost:8000/auditar -H "Content-Type: application/json" -d '{"url":"http://paginas/salud-bien.html","tematica":"salud"}'
curl -X POST http://localhost:8000/auditar -H "Content-Type: application/json" -d '{"url":"http://paginas/salud-mal.html","tematica":"salud"}'
docker compose exec -T agentes python -m tests.smoke
```

En Windows PowerShell usar `curl.exe` o importar [la colección de Postman](docs/entregas.postman_collection.json). La URL `http://paginas` se resuelve **dentro de la red Docker**, desde donde se descarga la página; para verla en el navegador del equipo usar `http://localhost:8088/salud-bien.html`.

| Ruta pública (Express) | Resultado |
|---|---|
| GET /api/salud | Salud del backend y de los agentes |
| POST /api/auditar | JSON `{url, tematica}`; 201 con el documento ya persistido |
| GET /api/auditorias?limit=20 | Historial descendente por fecha, total y límite; sin escanear de nuevo |
| GET /api/auditorias/:id | Recupera el mismo documento desde MongoDB; 404 si no existe |

La API Python conserva las rutas equivalentes sin `/api` en el puerto 8000. Express valida URL HTTP/HTTPS, temática `salud` o `educacion` y límite del historial antes de delegar. Los errores de descarga, tiempo agotado y almacenamiento se traducen a respuestas JSON con códigos HTTP apropiados.

Temáticas incluidas: `salud` y `educacion`. URL completa HTTP/HTTPS obligatoria. Una temática desconocida devuelve 400; URL caída, 502; timeout de trabajador, 504; fallo de persistencia, 503. No se informa éxito si MongoDB no guarda el documento.

## Arquitectura y mensajes

```text
Navegador -> Nginx/Angular -> Express /api -> Flask -> AgenteGateway
                                                  | request -> AgenteSemantico -- inform --+
                                                  | request -> AgenteDiseno ---- inform --+
                                                  +--- consolida resultados <------------+
                                                  +--- MongoDB.Auditorias -> HTTP 201

Historial: Angular -> Express GET /api/auditorias -> Flask -> MongoDB.Auditorias
```

Los tres agentes se autentican en Prosody. Cada mensaje lleva `performative`, `ontology`, `language=json`, `protocol=fipa-request` y `thread` único. Los dos requests se envían antes de esperar las respuestas; los resultados se correlacionan por thread **y JID del remitente**. La espera tiene timeout y libera las solicitudes pendientes. Un trabajador responde `failure` si su análisis falla.

**El envío utiliza stanzas XMPP reales** (`Message.prepare(client).send()`). Se evita expresamente `Container.send`, que en SPADE puede entregar mensajes directamente en memoria cuando los agentes comparten proceso. El log `sem.acl` y cada auditoría incluyen los cuatro envíos con transporte `xmpp`, sin guardar el HTML en los logs.

## Entrega 1: datos y ontología

- [docker-compose.yml](docker-compose.yml): servicios, red interna, volúmenes, healthchecks y dependencias.
- [infra/xmpp](infra/xmpp): Prosody y registro automático de las tres cuentas.
- [infra/mongo/init-db.js](infra/mongo/init-db.js): creación de colecciones, índices y seed al crear el volumen Mongo.
- [datos/reglas.json](datos/reglas.json): dos reglas con paleta HEX, familias tipográficas, entidades y umbrales.
- [datos/reglas.schema.json](datos/reglas.schema.json): contrato JSON validado al leer cada regla.
- [ontologia/tematicas.owl](ontologia/tematicas.owl): jerarquías Salud/Educación, entidades especializadas, propiedades de objeto y de datos.

**Nota sobre el contrato:** el Word menciona un modelo JSON exacto pero no lo reproduce. El ejemplo `site/result/status/priority/tags` es un **informe de resultados**, no una regla temática. Este repositorio publica un contrato explícito basado en los campos exigidos. No se afirma que sea un esquema literal adicional entregado por el docente. Paletas, fuentes y umbrales son parámetros académicos editables, no reglas universales sobre los sectores.

El seed no sobrescribe reglas editadas ni duplica temáticas. Mongo ejecuta `init-db.js` solo en un volumen nuevo; para inicializar reglas que faltan en un volumen existente:

```sh
docker compose exec -T agentes python -m persistencia.reglas
```

La aplicación verifica que las entidades de cada regla coincidan con el OWL. No modifica colecciones anteriores llamadas `informes`.

### Validación con razonador

```sh
docker compose exec -T agentes python -m ontologia.comprobar
```

Ejecuta **HermiT real** usando Owlready2 y Java, falla ante inconsistencias y verifica la clasificación de las dos temáticas. Para la defensa en Protégé: abrir `ontologia/tematicas.owl`, seleccionar HermiT y ejecutar *Start reasoner*. Revisar `Salud / EducacionUniversitaria ⊑ Tematica`, las jerarquías de entidades y los individuos `TemaSalud`, `TemaEducacion`. El script y Protégé leen el mismo archivo.

## Entrega 2: análisis e inferencia

**Semántica:** BeautifulSoup extrae tipos de JSON-LD (incluidos `@graph`, anidación y prefijos), Open Graph y RDFa (`typeof`, `vocab`, `prefix`). RDFLib/SPARQL consulta las entidades requeridas por temática en el OWL. El informe distingue entidades detectadas, requeridas, presentes y faltantes, conserva su fuente y reporta JSON-LD inválido. `og:type=website` solo prueba un WebSite: no se confunde con un Hospital. Se reconocen tipos explícitos de schema.org; no se ejecutan contextos remotos arbitrarios.

**Diseño:** descarga el HTML y hasta ocho hojas CSS externas; procesa estilos `<style>` e inline. Usa tinycss2 y cssselect2 para selectores, especificidad, `!important`, herencia y variables CSS. Mide colores de texto/fondo y la **primera familia** tipográfica declarada por elemento del body. Un fallback permitido no oculta una fuente primaria inadecuada.

Afinidad cromática = promedio ponderado de `100 × (1 − distancia RGB mínima a la paleta / √(3×255²))`. Afinidad tipográfica = porcentaje de elementos medidos cuya familia primaria está permitida. Los umbrales de transición cromática salen de `ReglasTematicas.umbrales`.

**scikit-fuzzy:** inferencia Mamdani con nueve reglas (tres conjuntos por entrada), AND mínimo, agregación máximo y defuzzificación centroide. La peor dimensión determina el consecuente de cada regla: alta/alta → Apropiado; media/alta → Aceptable; baja/alta → Inadecuado. El informe incluye puntaje 0–100, clasificación **Apropiado / Aceptable / Inadecuado**, entradas y reglas activadas.

**Límites explícitos:** análisis estático, sin JavaScript ni renderizado visual, sin descarga de fuentes, sin `@import` ni consultas de viewport/`@supports`. Estas condiciones y fallos al descargar CSS se reportan como avisos y el consolidado queda **Parcial**, no “Cumple”. Cada recurso se limita a 300 KB y cada petición tiene timeout; no se rastrean enlaces de navegación. La auditoría de páginas reales requiere que HTML y CSS estén accesibles sin autenticación.

**Persistencia:** `Auditorias` contiene el consolidado semántico y de diseño, copia/version de la regla aplicada, conversación y mensajes ACL. Conserva `@context`, `site`, `result.status`, `result.priority` y `result.tags`. Usa el tipo schema.org `Report` junto con `mw:Auditoria`; los detalles se declaran como literales JSON en el contexto para obtener RDF válido.

## Entrega 3: API Gateway y dashboard

Para preparar la presentación, consulta la [guía corta de sustentación de la entrega 3](docs/guia-sustentacion-entrega-3.md).

- [backend](backend): API Express con validación de entrada, reenvío al AgenteGateway Python y respuestas JSON para 201, 400, 404, 502, 503 y 504. Su timeout de 110 segundos supera el límite interno de la auditoría.
- [frontend](frontend): aplicación Angular con modelos TypeScript, servicio HTTP y componentes separados para formulario, resultados e historial. Nginx sirve los archivos estáticos y envía `/api` a Express, de modo que el navegador usa el mismo origen.
- **Resultados:** estado y prioridad; puntuación difusa real de 0 a 100, clasificación y afinidades de color/tipografía; entidades ontológicas requeridas, presentes y faltantes; alertas y acciones de mantenimiento derivadas de la auditoría. No se inventan métricas en la interfaz.
- **Historial:** `GET /api/auditorias` consulta la colección `Auditorias` de MongoDB, ordenada por fecha descendente. La interfaz carga un documento guardado sin ejecutar `POST /api/auditar` de nuevo.

Para verificar el flujo completo con las dos páginas incluidas y confirmar que el historial no agrega auditorías:

```sh
docker compose exec -T agentes python -m tests.smoke_entrega3
```

En Postman importar [la colección de la entrega 3](docs/entrega3.postman_collection.json). La solicitud **«Auditar salud bien — 201»** ya contiene el cuerpo JSON y guarda automáticamente `idAuditoria` para consultar el detalle. `{{paginas}}` usa `http://frontend/demo`, que resuelve el contenedor Python; no sustituir por `localhost:4200` en la solicitud salvo que el agente corra fuera de Docker.

Si se quiere enviar el mismo ejemplo desde PowerShell:

```powershell
Invoke-RestMethod -Method Post -Uri 'http://localhost:3000/api/auditar' -ContentType 'application/json' -Body '{"url":"http://frontend/demo/salud-bien.html","tematica":"salud"}'
Invoke-RestMethod -Method Get -Uri 'http://localhost:3000/api/auditorias?limit=20'
```

## Pruebas y evidencias para sustentar

```sh
docker compose exec -T agentes python -m unittest discover tests -v
docker compose exec -T agentes python -m ontologia.comprobar
docker compose exec -T agentes python -m tests.smoke
docker compose exec -T agentes python -m tests.smoke_entrega3
docker compose logs agentes xmpp
docker compose exec -T mongodb mongosh --quiet --eval 'printjson(db.getSiblingDB("sem_web_advisor").ReglasTematicas.find({}, {_id:0}).toArray())'
docker compose exec -T mongodb mongosh --quiet --eval 'printjson(db.getSiblingDB("sem_web_advisor").Auditorias.findOne({}, {_id:0}))'
docker compose exec -T xmpp sh -c 'ls /var/lib/prosody/localhost/accounts'
```

[GitHub Actions](../../actions) construye y levanta el Compose en Linux, prueba Express, ejecuta HermiT y las auditorías de las tres entregas, comprueba solicitudes simultáneas, historial y persistencia real. Publica el artefacto **evidencias-entregas-1-2-3** con documentos de auditoría, reglas, resultado HermiT, estado de contenedores y logs XMPP. El resultado vigente se consulta en la ejecución del commit correspondiente.

Las pruebas unitarias no requieren MongoDB ni XMPP. El smoke sí requiere el ecosistema y agrega únicamente auditorías de las páginas ficticias. No elimina auditorías ni bases de datos existentes.

Para detener sin borrar datos: `docker compose --profile pruebas down`. Los volúmenes se conservan. Las eliminaciones de la interfaz y código anterior son reversibles desde Git; no se incluyó migración ni borrado de información de MongoDB.

## Correspondencia con el Word

| Entrega | Punto de la lista | Evidencia reproducible |
|---|---|---|
| 1 | Orquestación Docker | Compose saludable en Actions y /salud |
| 1 | Tres JID activos | Registro Prosody, logs de autenticación y /salud |
| 1 | Ontología válida y dos temáticas | OWL, HermiT automatizado y apertura en Protégé |
| 1 | ReglasTematicas con dos documentos | Seed, contrato, consulta Mongo y smoke idempotente |
| 1 | Script de inicialización | init-db.js en docker-entrypoint-initdb.d |
| 2 | Contenedor de agentes integrado | servicio agentes dependiente de MongoDB y XMPP |
| 2 | FIPA-ACL paralelo y timeouts | cuatro stanzas por auditoría y pruebas de timeout |
| 2 | Entidades presentes/faltantes | fixtures y consolidado semántico contra OWL |
| 2 | Inferencia difusa UI/UX | CSS, RGB/HEX, fuentes y tres clasificaciones |
| 2 | Persistencia desde endpoint | POST /auditar, smoke y consulta Auditorias |
| 3 | Cinco servicios integrados | Compose por defecto, healthchecks y puertos locales |
| 3 | Gateway Express | Validación, POST /api/auditar y GET /api/auditorias |
| 3 | Dashboard Angular | Formulario, indicador de carga, puntuación, faltantes y alertas |
| 3 | Historial y defensa en vivo | MongoDB sin reescaneo y dos páginas locales en frontend/demo |


## Documentación

- [Manual de instalación](docs/manual-instalacion.md): requisitos, instalación de Docker, puesta en marcha, verificación, operación y solución de problemas.
- [Manual de usuario](docs/manual-usuario.md): uso del dashboard, lectura del informe, historial y mensajes de error.
