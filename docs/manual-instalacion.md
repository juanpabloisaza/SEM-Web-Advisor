# SEM-Web-Advisor — Manual de instalación

Web Semántica y Agentes Inteligentes · Politécnico Colombiano Jaime Isaza Cadavid · Proyecto final, entrega 3

## Control de versiones

| Versión | Fecha | Autores | Descripción |
| --- | --- | --- | --- |
| 1.0 | 10/12/2026 | Sebastián Quiceno Muñoz<br>Mateo Correa<br>Juan Pablo Isaza | Versión para la entrega final: requisitos, instalación, verificación, operación y solución de problemas. |

## 1. Introducción

Este manual explica, paso a paso, cómo instalar y poner en marcha SEM-Web-Advisor en un equipo desde cero, cómo comprobar que quedó funcionando, cómo detenerlo y actualizarlo, y cómo resolver los problemas más comunes.

El sistema se ejecuta completo con **Docker**: no es necesario instalar Python, Node.js, Angular, MongoDB ni el servidor XMPP en el equipo, porque cada componente viaja dentro de su propio contenedor. Con un solo comando se levantan los cinco servicios:

| Servicio | Qué es | Dirección en el equipo |
| --- | --- | --- |
| frontend | Dashboard web (Angular servido por Nginx) | http://localhost:4200 |
| backend | API Gateway (Node.js + Express) | http://localhost:3000 |
| agentes | Agentes inteligentes y API interna (Python) | http://localhost:8000 |
| xmpp | Servidor de mensajería entre agentes (Prosody) | puerto 5222 |
| mongodb | Base de datos (MongoDB) | solo red interna de Docker |

Los comandos de este manual están escritos para **Windows con PowerShell**. En Linux o macOS son los mismos, salvo donde se indica.

## 2. Requisitos

### 2.1 Equipo

- Windows 10 u 11 de 64 bits con WSL 2, o una distribución Linux reciente, o macOS.
- Virtualización habilitada en la BIOS/UEFI (Docker Desktop lo necesita en Windows).
- Conexión a internet para la primera instalación: se descargan las imágenes y dependencias.
- Espacio libre en disco para las imágenes de Docker (varios GB).

### 2.2 Software

| Programa | Para qué | Obligatorio |
| --- | --- | --- |
| Docker Desktop (Windows/macOS) o Docker Engine con Compose v2 (Linux) | Ejecutar los contenedores. | Sí |
| Git | Descargar el repositorio. | Recomendado (también se puede descargar en ZIP) |
| Navegador web | Usar el dashboard. | Sí |
| Postman | Probar la API manualmente. | No |
| Protégé | Abrir y revisar la ontología. | No |

### 2.3 Puertos libres

Estos puertos del equipo deben estar libres: **4200**, **3000**, **8000** y **5222**. MongoDB no usa el puerto 27017 del equipo. Si alguno está ocupado, ver la sección 9.

## 3. Instalar Docker Desktop

Si Docker ya está instalado, pasa al punto 3.2 para verificarlo.

### 3.1 Instalación en Windows

1. Descarga Docker Desktop para Windows desde la página oficial: `https://www.docker.com/products/docker-desktop/`.
2. Ejecuta el instalador y deja marcada la opción **Use WSL 2** (recomendada).
3. Al terminar, reinicia el equipo si el instalador lo pide.
4. Abre **Docker Desktop** y espera a que indique que el motor está en ejecución (Engine running). La primera vez puede pedir aceptar términos o actualizar WSL; sigue sus indicaciones.

> **Importante:** Docker Desktop debe estar **abierto** cada vez que se use el sistema. Tenerlo instalado no basta: si está cerrado, los comandos fallan con un error de conexión al motor.

En Linux se instala Docker Engine y el complemento Docker Compose v2 según la documentación oficial de Docker para la distribución.

### 3.2 Verificar Docker

Abre PowerShell y ejecuta:

```
docker version
docker compose version
```

Ambos deben mostrar una versión, sin errores. El segundo debe indicar Compose **v2**.

## 4. Obtener el proyecto

### 4.1 Opción A: con Git (recomendada)

```
git clone https://github.com/juanpabloisaza/SEM-Web-Advisor.git
cd SEM-Web-Advisor
```

### 4.2 Opción B: descarga en ZIP

1. Abre `https://github.com/juanpabloisaza/SEM-Web-Advisor` en el navegador.
2. Pulsa **Code → Download ZIP**.
3. Descomprime el archivo y abre PowerShell dentro de la carpeta que contiene `docker-compose.yml`.

> **Comprobación:** todos los comandos siguientes se ejecutan desde la carpeta raíz del proyecto, la que contiene `docker-compose.yml`, `backend`, `frontend` y `agentes`.

## 5. Configuración (opcional)

El sistema funciona sin configurar nada. Solo hace falta este paso para cambiar la contraseña XMPP o los puertos. En ese caso, copia el archivo de ejemplo y edítalo:

```
Copy-Item .env.example .env
notepad .env
```

| Variable | Por defecto | Uso |
| --- | --- | --- |
| XMPP_PASSWORD | sem-web-pruebas | Contraseña de las tres cuentas de los agentes. |
| FRONTEND_PORT | 4200 | Puerto del dashboard. |
| BACKEND_PORT | 3000 | Puerto de la API Express. |
| API_PORT | 8000 | Puerto de la API interna Python. |

> **Atención:** la contraseña XMPP se fija la primera vez que se crean los datos de Prosody. Si se cambia después, los agentes no se autenticarán (ver sección 9). Configúrala antes del primer arranque o no la cambies.

## 6. Levantar el sistema

Con Docker Desktop abierto, desde la carpeta del proyecto:

```
docker compose up --build -d --wait
```

- `--build` construye las imágenes de los servicios.
- `-d` deja los servicios corriendo en segundo plano.
- `--wait` espera hasta que todos estén sanos antes de devolver el control.

La **primera vez** tarda varios minutos: descarga imágenes, instala dependencias de Python y Node, y compila Angular. Los arranques siguientes son mucho más rápidos.

Durante el arranque ocurre automáticamente lo siguiente:

- MongoDB crea la base `sem_web_advisor` y carga las dos reglas temáticas (salud y educación).
- Prosody crea las cuentas `coordinador@localhost`, `semantico@localhost` y `diseno@localhost`.
- Los servicios arrancan en orden: mongodb y xmpp, luego agentes, luego backend y por último frontend.

## 7. Verificar la instalación

### 7.1 Estado de los contenedores

```
docker compose ps
```

Deben aparecer los cinco servicios — **frontend**, **backend**, **agentes**, **xmpp** y **mongodb** — con estado **healthy**.

### 7.2 Estado de la API

```
Invoke-RestMethod http://localhost:3000/api/salud | ConvertTo-Json -Depth 5
```

La respuesta debe tener `"listo": true` y los tres agentes en `true`. En Linux o macOS: `curl http://localhost:3000/api/salud`.

### 7.3 Dashboard y auditoría de prueba

1. Abre `http://localhost:4200` en el navegador.
2. Comprueba que arriba a la derecha diga **Servicios disponibles**.
3. Pulsa **Ejemplo adecuado** y luego **Iniciar auditoría**. El informe debe mostrar el estado **Cumple** y el diseño **Apropiado**.
4. Pulsa **Ejemplo con ajustes** y luego **Iniciar auditoría**. El informe debe mostrar **Requiere ajustes**, diseño **Inadecuado** y entidades faltantes.
5. Recarga la página: las dos auditorías deben aparecer en el **Historial**.

![Dashboard en funcionamiento, con el indicador «Servicios disponibles».](img/01-inicio.png)

*Figura 1. Dashboard en funcionamiento, con el indicador «Servicios disponibles».*

![Resultado esperado al auditar el «Ejemplo adecuado».](img/06-banner-cumple.png)

*Figura 2. Resultado esperado al auditar el «Ejemplo adecuado».*

Si los cinco pasos funcionan, la instalación está completa. El uso detallado del dashboard está en el manual de usuario.

### 7.4 Pruebas automáticas (opcional)

```
docker compose exec -T agentes python -m unittest discover tests -v
docker compose exec -T agentes python -m ontologia.comprobar
docker compose exec -T agentes python -m tests.smoke_entrega3
```

El primero ejecuta las pruebas unitarias, el segundo valida la ontología con el razonador HermiT y el tercero recorre el sistema completo con las páginas de prueba.

## 8. Operación diaria

| Acción | Comando | Notas |
| --- | --- | --- |
| Detener | `docker compose down` | Conserva las reglas y las auditorías guardadas. |
| Volver a iniciar | `docker compose up -d --wait` | Sin `--build` es más rápido si no hubo cambios. |
| Ver el estado | `docker compose ps` |  |
| Ver los registros | `docker compose logs --tail 50 backend agentes xmpp` | Útil cuando algo falla. |
| Actualizar a la última versión | `git pull` y luego `docker compose up --build -d --wait` | Reconstruye lo que cambió. |
| Reponer reglas temáticas | `docker compose exec -T agentes python -m persistencia.reglas` | No duplica ni sobrescribe reglas existentes. |
| Desinstalar y borrar datos | `docker compose down -v` | **Borra** la base de datos y las cuentas XMPP. No tiene vuelta atrás. |

> **Cuidado:** la opción `-v` elimina los volúmenes de datos. Úsala solo si quieres empezar de cero.

## 9. Solución de problemas

| Síntoma | Causa probable | Solución |
| --- | --- | --- |
| «docker» no se reconoce como comando | Docker no está instalado o la terminal se abrió antes de instalarlo. | Instala Docker Desktop y abre una nueva ventana de PowerShell. |
| Error de conexión al motor de Docker (pipe o daemon) | Docker Desktop está cerrado o aún arrancando. | Abre Docker Desktop, espera a que el motor esté en ejecución y repite. |
| «port is already allocated» | Otro programa usa 4200, 3000, 8000 o 5222. | Cierra ese programa o cambia el puerto en `.env` (sección 5). |
| Un servicio queda `unhealthy` o el comando con `--wait` falla | Uno de los servicios no arrancó bien; los demás esperan por él. | Ejecuta `docker compose ps` para ver cuál, y `docker compose logs --tail 80 <servicio>` para ver el error. |
| El dashboard dice «Servidor no disponible» | El backend o los agentes no están listos. | Espera unos segundos y recarga. Revisa `docker compose ps`. |
| `/api/salud` responde `listo: false` | Algún agente no se conectó a XMPP o faltan reglas. | Mira qué agente está en `false`; revisa `docker compose logs xmpp` y ejecuta el seed de reglas (sección 8). |
| Los agentes no se autentican tras cambiar `XMPP_PASSWORD` | Las cuentas se crearon con la contraseña anterior. | Vuelve a la contraseña anterior, o recrea solo los datos XMPP: `docker compose down`, `docker volume ls` para ver el nombre del volumen que termina en `xmpp-data`, `docker volume rm <ese nombre>` y vuelve a levantar. |
| Al auditar una página de prueba sale error 502 | Se usó `localhost` en la URL; dentro de Docker apunta al propio contenedor. | Usa `http://frontend/demo/salud-bien.html` (o los botones de ejemplo). |
| La primera construcción falla al descargar paquetes | Problema de red o de proxy. | Comprueba la conexión y repite el comando; Docker reutiliza lo ya descargado. |

## 10. Referencia rápida

```
# Instalar y arrancar (primera vez)
git clone https://github.com/juanpabloisaza/SEM-Web-Advisor.git
cd SEM-Web-Advisor
docker compose up --build -d --wait

# Verificar
docker compose ps
Invoke-RestMethod http://localhost:3000/api/salud
# Abrir http://localhost:4200

# Detener sin borrar datos
docker compose down
```
