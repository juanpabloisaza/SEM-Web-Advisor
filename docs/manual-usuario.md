# SEM-Web-Advisor — Manual de usuario

Web Semántica y Agentes Inteligentes · Politécnico Colombiano Jaime Isaza Cadavid · Proyecto final, entrega 3

## Control de versiones

| Versión | Fecha | Autores | Descripción |
| --- | --- | --- | --- |
| 1.0 | 10/12/2026 | Sebastián Quiceno Muñoz<br>Mateo Correa<br>Juan Pablo Isaza | Versión para la entrega final: uso del dashboard, lectura del informe, historial y errores. |

## 1. Introducción

SEM-Web-Advisor es una herramienta que revisa páginas web según su temática. El usuario escribe la dirección (URL) de una página, elige si es de **salud** o de **educación universitaria**, y el sistema entrega un informe con dos tipos de revisión:

- **Revisión semántica:** comprueba si la página declara las entidades que su temática exige. Por ejemplo, una página de salud debería declarar un hospital y un médico.
- **Revisión de diseño:** compara los colores y las tipografías de la página con los recomendados para su temática y entrega una puntuación de 0 a 100.

El informe incluye recomendaciones para corregir lo que falte y se guarda automáticamente. Así puede consultarse después sin repetir el análisis.

### 1.1 A quién va dirigido

Este manual es para el **webmaster** o responsable de un sitio web que quiere saber si su página cumple los criterios de su temática. No se necesitan conocimientos de programación para usar el dashboard.

### 1.2 Qué revisa y qué no

| Sí revisa | No revisa |
| --- | --- |
| Datos estructurados declarados en la página (JSON-LD, Open Graph y RDFa). | Contenido que la página carga con JavaScript después de abrirse. |
| Colores declarados en el CSS de la página. | Velocidad de carga, accesibilidad ni experiencia de usuario completa. |
| Familias tipográficas principales. | Textos, imágenes u ortografía. |
| Dos temáticas: salud y educación universitaria. | Otras temáticas distintas a esas dos. |

## 2. Antes de empezar

### 2.1 Requisitos

- Un navegador web actualizado (Chrome, Edge, Firefox o similar).
- El sistema debe estar encendido. Si eres el responsable de encenderlo, sigue el punto 2.2. Si alguien más lo administra, pídele la dirección del dashboard.

### 2.2 Encender el sistema

El sistema funciona con Docker. En el equipo donde está el proyecto, con Docker Desktop abierto, se ejecuta este comando en la carpeta del proyecto:

```
docker compose up --build -d --wait
```

La primera vez puede tardar varios minutos porque se construye todo. Cuando termina, se abre el navegador en:

```
http://localhost:4200
```

Para apagar el sistema sin perder las auditorías guardadas:

```
docker compose down
```

> **Importante:** no agregues `-v` a ese comando. La opción `-v` borra la base de datos con todas las auditorías guardadas.

## 3. La pantalla principal

Al abrir el dashboard se ven tres zonas:

![Pantalla principal del dashboard antes de la primera auditoría.](img/01-inicio.png)

*Figura 1. Pantalla principal del dashboard antes de la primera auditoría.*

| Zona | Ubicación | Para qué sirve |
| --- | --- | --- |
| Encabezado | Arriba | Muestra el nombre de la aplicación y el estado de los servicios. |
| Panel lateral | Izquierda | Contiene el formulario «Nueva auditoría» y el «Historial» de auditorías guardadas. |
| Zona de resultados | Derecha | Muestra el informe de la auditoría actual o abierta desde el historial. Mientras no haya ninguno, dice «Tu informe aparecerá aquí». |

### 3.1 Indicador de estado de los servicios

En la esquina superior derecha hay un indicador que avisa si el sistema está listo:

| Mensaje | Significado |
| --- | --- |
| Comprobando servicios | La página acaba de abrir y está verificando la conexión. |
| Servicios disponibles | Todo funciona. Se pueden hacer auditorías. |
| Servidor no disponible | No hay conexión con el sistema. Ver la sección 7. |

## 4. Hacer una auditoría

### 4.1 Pasos

1. En el panel **Nueva auditoría**, escribe la dirección completa de la página en el campo **URL de la página**. Debe empezar por `http://` o `https://`.
2. En **Temática**, elige **Salud** o **Educación universitaria**, según el tema de la página.
3. Pulsa **Iniciar auditoría**.
4. Espera. El botón cambia a «Analizando página...» y en la zona de resultados aparece el aviso «Los agentes están analizando la página». Normalmente tarda pocos segundos.
5. Cuando termina, el informe aparece en la zona de resultados y la auditoría se agrega al historial.

![Formulario «Nueva auditoría» completado con el ejemplo adecuado.](img/03-formulario.png)

*Figura 2. Formulario «Nueva auditoría» completado con el ejemplo adecuado.*

![Indicador de carga mientras los agentes analizan la página.](img/04-cargando.png)

*Figura 3. Indicador de carga mientras los agentes analizan la página.*

> **Nota:** mientras una auditoría está en curso, el formulario queda bloqueado. No hace falta pulsar el botón otra vez.

### 4.2 Qué dirección escribir

El análisis no lo hace tu navegador sino el servidor. Por eso:

- Para una página publicada en internet, escribe su dirección normal, por ejemplo `https://www.ejemplo.com`.
- Para las páginas de prueba incluidas en el sistema, usa las direcciones de la tabla 4.3. **No** escribas `localhost:4200`, porque desde el servidor esa dirección no apunta al dashboard.
- La página no debe pesar más de 300 KB y debe devolver HTML.

### 4.3 Páginas de prueba incluidas

El sistema trae cuatro páginas de ejemplo: una que cumple y otra con fallos para cada temática.

| Dirección a escribir | Temática | Resultado esperado |
| --- | --- | --- |
| http://frontend/demo/salud-bien.html | Salud | Cumple |
| http://frontend/demo/salud-mal.html | Salud | Requiere ajustes |
| http://frontend/demo/educacion-bien.html | Educación universitaria | Cumple |
| http://frontend/demo/educacion-mal.html | Educación universitaria | Requiere ajustes |

Para las dos de salud hay atajos: debajo del formulario, en «Prueba rápida con páginas locales», los botones **Ejemplo adecuado** y **Ejemplo con ajustes** llenan el formulario automáticamente. Después hay que pulsar **Iniciar auditoría**.

Si quieres ver cómo lucen esas páginas en tu navegador, ábrelas en `http://localhost:4200/demo/salud-bien.html` (cambiando el nombre del archivo). Esa dirección sirve para verlas, no para auditarlas.

## 5. Leer el informe

El informe se lee de arriba hacia abajo: primero el resultado general y luego el detalle.

### 5.1 Resultado general

La franja superior muestra el **estado**, la **prioridad**, la dirección auditada (con un enlace para abrirla), la temática, la fecha y, a la derecha, la puntuación de diseño sobre 100.

![Resultado general de una página que cumple: estado «Cumple» y prioridad baja.](img/06-banner-cumple.png)

*Figura 4. Resultado general de una página que cumple: estado «Cumple» y prioridad baja.*

![Resultado general de una página con fallos: estado «Requiere ajustes» y prioridad alta.](img/10-banner-ajustes.png)

*Figura 5. Resultado general de una página con fallos: estado «Requiere ajustes» y prioridad alta.*

| Estado | Cuándo aparece |
| --- | --- |
| Cumple | Están todas las entidades requeridas, el diseño es «Apropiado» y los estilos se pudieron leer completos. |
| Requiere ajustes | Falta alguna entidad o el diseño no es «Apropiado». |
| Parcial | No se pudieron leer todos los estilos de la página (por ejemplo, una hoja CSS no cargó). El resultado no es definitivo. |

| Prioridad | Cuándo aparece |
| --- | --- |
| Alta | Falta al menos una entidad o el diseño es «Inadecuado». |
| Media | No cumple, pero tampoco tiene fallos graves. |
| Baja | La página cumple. |

### 5.2 Tarjetas de resumen

Debajo hay tres tarjetas:

- **Semántica:** «Completa» o «Con hallazgos», con cuántas entidades se encontraron de las requeridas (por ejemplo, 2/2).
- **Diseño UI/UX:** la clasificación del diseño y su puntuación.
- **Entidades faltantes:** cuántas entidades hay que agregar.

### 5.3 Puntuación difusa

Muestra tres barras de 0 a 100:

- **Adecuación general:** la puntuación final del diseño.
- **Afinidad de color:** qué tan parecidos son los colores de la página a la paleta de la temática.
- **Afinidad tipográfica:** qué parte del texto usa una tipografía permitida.

![Panel de puntuación difusa de una página que cumple.](img/07-puntuacion.png)

*Figura 6. Panel de puntuación difusa de una página que cumple.*

Al final aparece la **clasificación**, que funciona como un semáforo:

| Clasificación | Interpretación |
| --- | --- |
| Apropiado | Colores y tipografías acordes con la temática. |
| Aceptable | Se acerca, pero hay diferencias. |
| Inadecuado | Los colores o la tipografía no corresponden a la temática. |

> **¿Por qué una página correcta no saca 100?** La puntuación se calcula con lógica difusa, que trabaja con grados y no con «sí o no». Una página muy buena queda alrededor de 80 a 85. No es un porcentaje de calidad, sino qué tan cerca está de los criterios de su temática.

### 5.4 Cobertura semántica y entidades requeridas

![Cobertura semántica: 2 de 2 entidades detectadas.](img/08-cobertura.png)

*Figura 7. Cobertura semántica: 2 de 2 entidades detectadas.*

El círculo de **cobertura semántica** muestra cuántas de las entidades requeridas se detectaron. La lista **Entidades requeridas** marca cada una con ✓ (detectada) o × (faltante).

| Temática | Entidades requeridas |
| --- | --- |
| Salud | Hospital y Physician (médico) |
| Educación universitaria | CollegeOrUniversity (universidad) y Course (curso) |

Para que el sistema las detecte, la página debe declararlas como datos estructurados con el vocabulario de schema.org, en formato JSON-LD, Open Graph o RDFa. Mencionarlas solo en el texto no es suficiente.

### 5.5 Colores y tipografías

![Entidades requeridas faltantes y estilos detectados en la página con fallos.](img/11-entidades-estilos.png)

*Figura 8. Entidades requeridas faltantes y estilos detectados en la página con fallos.*

Muestra hasta ocho colores encontrados en la página (al pasar el ratón se ve su afinidad) y las tipografías usadas, marcadas con ✓ si están permitidas para la temática o × si no.

| Temática | Paleta de referencia | Tipografías permitidas |
| --- | --- | --- |
| Salud | #FFFFFF, #0077B6, #90E0EF (blanco y azules) | Arial, Roboto, sans-serif |
| Educación universitaria | #FFFFFF, #003366, #FFD700 (blanco, azul oscuro y dorado) | Arial, Georgia, serif |

### 5.6 Alertas y recomendaciones

Es la última sección y dice qué hacer. Cada alerta tiene un color:

![Alertas y recomendaciones de la página con fallos.](img/12-recomendaciones.png)

*Figura 9. Alertas y recomendaciones de la página con fallos.*

| Color | Significado | Ejemplos |
| --- | --- | --- |
| Rojo (×) | Problema que hay que corregir. | «Agregar Hospital», «Corregir metadatos» (un bloque JSON-LD con errores). |
| Amarillo (!) | Aspecto por revisar. | «Revisar la adecuación visual», «Revisar análisis de estilos» (un CSS que no se pudo leer). |
| Verde (✓) | Todo está bien. | «Sin ajustes detectados». |

## 6. Historial de auditorías

Todas las auditorías quedan guardadas. El panel **Historial**, debajo del formulario, muestra las más recientes con un punto de color según su estado (verde: Cumple; amarillo: Parcial; rojo: Requiere ajustes), el nombre del sitio, la temática y la fecha. El número junto al título es el total de auditorías guardadas. Para las páginas de prueba, el nombre del sitio aparece como «frontend».

1. Pulsa una auditoría de la lista.
2. Aparece «Abriendo informe guardado...» y luego el informe completo en la zona de resultados.

Abrir una auditoría del historial **no vuelve a analizar la página**: muestra el informe tal como se guardó ese día. Si la página cambió y quieres un resultado nuevo, haz una auditoría nueva.

![Historial con cuatro auditorías guardadas.](img/13-historial.png)

*Figura 10. Historial con cuatro auditorías guardadas.*

El botón **↻** actualiza la lista. Al abrir el dashboard, se carga automáticamente la auditoría más reciente.

## 7. Mensajes de error

Si algo falla, aparece un mensaje en rojo sobre la zona de resultados o debajo del campo URL.

![Mensaje de validación cuando la URL está incompleta.](img/02-error-url.png)

*Figura 11. Mensaje de validación cuando la URL está incompleta.*

| Mensaje o situación | Causa probable | Qué hacer |
| --- | --- | --- |
| «Escribe una URL completa que comience por http:// o https://.» | La dirección está incompleta o mal escrita. | Escribe la dirección completa, incluyendo http:// o https://. |
| «Servidor no disponible» o «No hay conexión con el servidor de auditorías.» | El sistema está apagado o aún está arrancando. | Espera un momento y recarga. Si sigue, pide que revisen que Docker esté encendido. |
| «No se pudo descargar la página solicitada.» | La página no existe, está caída o no se puede alcanzar desde el servidor. | Comprueba la dirección. Si es una página de prueba, usa las de la tabla 4.3. |
| «La URL no devuelve HTML» o «El recurso supera el límite de 300 KB» | La dirección no es una página web o es demasiado grande. | Usa la dirección de una página HTML más liviana. |
| Mensaje de tiempo agotado | El análisis tardó más de lo permitido. | Intenta de nuevo. Si se repite, avisa al administrador. |
| «MongoDB no está disponible» | La base de datos no responde. | Avisa al administrador. No se guardó la auditoría. |
| «No se pudo cargar el historial.» | Falló la consulta de auditorías guardadas. | Pulsa ↻ para reintentar. |

## 8. Preguntas frecuentes

#### ¿Puedo auditar cualquier página de internet?

Sí, siempre que sea pública, devuelva HTML y pese menos de 300 KB. Ten en cuenta que muchas páginas reales no declaran las entidades exigidas, así que es normal que salgan con ajustes.

#### ¿Por qué mi página sale con entidades faltantes si sí habla de hospitales?

El sistema no lee el texto: busca datos estructurados declarados en el código de la página (JSON-LD, Open Graph o RDFa).

#### ¿Puedo agregar otra temática?

No desde el dashboard. Agregar una temática requiere cambios del equipo de desarrollo, descritos en el manual de programador.

#### ¿Se guarda la página que audité?

No. Se guardan los resultados, los criterios aplicados y la fecha, pero no el contenido de la página.

## 9. Glosario

| Término | Significado |
| --- | --- |
| Auditoría | Revisión de una página según los criterios de su temática. |
| Temática | Tema de la página: salud o educación universitaria. Define qué se exige. |
| Entidad | Algo que la página declara que existe, como un hospital, un médico o un curso. |
| Datos estructurados | Información escondida en el código de la página que describe su contenido para las máquinas. |
| JSON-LD, Open Graph, RDFa | Tres formatos para declarar datos estructurados. |
| Ontología | Base de conocimiento que define qué entidades exige cada temática. |
| Lógica difusa | Forma de calcular con grados intermedios, no solo «sí» o «no». |
| Afinidad | Qué tan parecido es algo de la página al criterio de referencia, de 0 a 100. |
| Historial | Lista de auditorías guardadas que se pueden abrir sin repetir el análisis. |
