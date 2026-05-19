# 🛡️ Nexus AI Gateway - Distributed Rate Limiting Shield

🛡️ **El escudo definitivo para tus APIs de Inteligencia Artificial.**

![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white)
![Redis](https://img.shields.io/badge/redis-%23DD0031.svg?style=for-the-badge&logo=redis&logoColor=white)
![Docker](https://img.shields.io/badge/docker-%230db7ed.svg?style=for-the-badge&logo=docker&logoColor=white)
![Python](https://img.shields.io/badge/python-3670A0?style=for-the-badge&logo=python&logoColor=ffdd54)
![uv](https://img.shields.io/badge/uv-de5fe9?style=for-the-badge)

---

## 💡 ¿Qué hace este proyecto?

Imagina que creas una aplicación web donde tus usuarios pueden usar Inteligencia Artificial (como chatear con GPT-4 o generar imágenes). El gran problema es que **cada vez que un usuario usa la IA, a ti te cobran dinero real de tu tarjeta de crédito**.

Si un usuario malintencionado o un robot (bot) automatizado empieza a enviar **10,000 peticiones por segundo**, ¡te va a costar miles de dólares y te dejará en la quiebra en cuestión de minutos!

**`nexus-ai-gateway` es el "guardaespaldas" o escudo de seguridad que se pone enfrente de la Inteligencia Artificial.** Su trabajo consiste en:

1. **Controlar el tráfico:** Monitorea quién está llamando (usando su dirección IP) y, si intentan hacer más de 10 peticiones por minuto, el escudo les bloquea el paso con un error `429 Too Many Requests` diciéndoles: *"Espera un minuto antes de volver a preguntar"*.
2. **Cobrar según el costo:** Sabe que chatear con texto es barato, así que solo te descuenta **1 punto** de tu límite. Pero generar imágenes con IA es sumamente caro, así que te descuenta **4 puntos** de golpe de tu cuota.
3. **Compartir memoria en equipo:** Aunque tengas tu aplicación corriendo en 5 servidores diferentes al mismo tiempo para soportar el tráfico, todos los servidores comparten un cerebro centralizado (**Redis**) para saber exactamente cuántos puntos le quedan a cada usuario en tiempo real sin que puedan hacer trampa.

---

## 🏗️ Arquitectura del Sistema

```mermaid
flowchart TD
    Client[Petición del Cliente] -->|HTTP / POST| Gateway[Nexus AI Gateway]
    Gateway -->|Verificación Atómica - Script Lua| Redis[(Centralizado de Redis)]
    
    Redis -->|Permitido & Tokens Restantes| Gateway
    Gateway -->|Proxy Request| LLM[Proveedor de LLM Descendente]
    LLM -->|Respuesta| Gateway
    Gateway -->|Respuesta + Cabeceras X-RateLimit| Client

    Redis -->|Bloqueado / Límite Superado| Gateway
    Gateway -->|HTTP 429 Too Many Requests| Client
```

---

## ⚡ Características Principales

*   **🪙 Costo Dinámico de Operación:** Las acciones se tarifan según su costo real y el impacto de ejecución en la infraestructura. Las peticiones ligeras de texto (`/chat/gpt3`) consumen **1 token**, mientras que las solicitudes pesadas de generación de imágenes (`/images/dall-e`) consumen **4 tokens** de la cuota del cliente.
*   **⏱️ Sliding Window Log de Alta Precisión:** Encamina un control de tráfico continuo y justo. A diferencia de los algoritmos de ventana fija (Fixed Window), evita el clásico exploit de "ráfaga de doble límite" (double-limit burst), garantizando una cobertura de ventana fluida por IP de cliente.
*   **⚡ Motor de Ejecución Lua Atómico:** Para evitar problemas de concurrencia distribuida (Condiciones de Carrera) bajo alto tráfico, todo el proceso de validación del límite—limpiar registros expirados, evaluar la capacidad actual y registrar nuevos eventos—se ejecuta en una única transacción atómica dentro de Redis.
*   **🛡️ Resiliencia Fail-Open:** El diseño del sistema prioriza la disponibilidad de la plataforma. Si el servidor centralizado de Redis experimenta una caída o latencia extrema, el gateway entra en modo *fail-open* de forma segura, permitiendo el paso del tráfico y registrando las alertas en los logs.
*   **📊 Cabeceras de Observabilidad Estándar (RFC):** Cada respuesta inyectada por el gateway devuelve cabeceras estándar de límite de tráfico para mantener informados a los clientes sobre su cuota disponible en tiempo real:
    *   `X-RateLimit-Limit`: Cantidad máxima de tokens asignados por ventana de tiempo.
    *   `X-RateLimit-Remaining`: Balance de tokens activos disponibles para el cliente.
    *   `Retry-After`: Período de enfriamiento recomendado en segundos antes de realizar una nueva petición si fue bloqueado.

---

## 🛠️ Stack Tecnológico

- **Framework principal:** FastAPI (Python 3.13)
- **Base de datos:** Redis (Pool de conexiones asíncronas)
- **Contenedores:** Docker & Docker Compose
- **Gestor de dependencias:** `uv` por Astral (Optimización de caché de capas en compilación multi-etapa)
- **Consola de Observabilidad:** Redis Commander (Interfaz Web UI)

---

## 📊 Especificación de la API y Costo de Cuotas

Todos los endpoints están protegidos bajo una política unificada de límite de tráfico por cliente (ej: máximo **10 tokens por ventana de 60 segundos** por IP de cliente):

| Método HTTP | Ruta | Costo | Destino Descendente | Comportamiento |
| :--- | :--- | :--- | :--- | :--- |
| `GET` | `/` | `0` | Landing Page | Landing pública / Check de salud del sistema |
| `POST` | `/api/v1/chat/gpt3` | `1 token` | `gpt-3.5-turbo` | Generación de texto estándar (Ligero) |
| `POST` | `/api/v1/images/dall-e` | `4 tokens` | `dall-e-3` | Generación de imágenes de alto costo (Pesado) |

---

## 🚀 Despliegue y Operación

### 1. Levantar la Infraestructura
Orquesta la API Gateway, el motor de Redis y la consola de Redis Commander dentro de una red virtual aislada en Docker:
```bash
docker compose up -d --build
```

### 2. Validar el Control de Tráfico (Simulando Ráfagas)

Realiza pruebas de consumo de clientes usando cualquier cliente HTTP (ej: `curl`):

#### Probar Endpoint Ligero (Costo = 1)
```bash
curl -i -X POST http://localhost:8000/api/v1/chat/gpt3
```
*La respuesta contendrá las cabeceras `X-RateLimit-Remaining` disminuyendo de 1 en 1 (9, 8, 7...)*

#### Probar Endpoint Pesado (Costo = 4)
```bash
curl -i -X POST http://localhost:8000/api/v1/images/dall-e
```
*El cupo disponible caerá por 4 de forma instantánea. Ráfagas sucesivas que superen el umbral de 10 tokens en menos de 60 segundos recibirán inmediatamente una respuesta `HTTP/1.1 429 Too Many Requests`.*

### 3. Inspección de Caché en Tiempo Real
Monitorea los Sorted Sets (`ZSET`) activos en Redis y las llaves de los clientes ingresando a la consola web de Redis Commander en tu navegador:
```text
http://localhost:8081
```

---

## 🌟 Apoya el Proyecto

Este es un proyecto educativo de nivel avanzado diseñado para comprender y dominar arquitecturas de alta concurrencia, resiliencia y el algoritmo de **Rate Limiting Distribuido (Sliding Window Log)**.

Si este repositorio te ha sido de utilidad, te ha servido de inspiración o lo has usado para tu aprendizaje:
*   Dale una **Estrella (⭐)** a este repositorio para ayudarnos a ganar visibilidad.
*   Hazle un **Fork (🍴)** para experimentar, proponer mejoras o usarlo en tus propios proyectos.
*   ¡Comparte tus ideas abriendo un **Issue** o enviando un **Pull Request**!
