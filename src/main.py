from fastapi import FastAPI
from .infrastructure.redis import redis_manager
# from .core.limiter import RateLimiter
from .api.middleware import RateLimitMiddleware
from .api.decorators import rate_limit

# PASO 1: Importaciones de Infraestructura y Middleware
# - Importa tu 'redis_manager' desde '.infrastructure.redis'.
# - Una vez creados el middleware y el decorador, deberás importarlos aquí:
#   from .api.middleware import RateLimitMiddleware
#   from .api.decorators import rate_limit

app = FastAPI(
    title="🛡️ Nexus AI Gateway",
    description="Gateway de Inteligencia Artificial protegido contra abuso de costos de API."
)

# PASO 2: Registro del Middleware de Control de Tráfico
# - Una vez creado tu 'RateLimitMiddleware', agrégalo globalmente a la aplicación con:
#   app.add_middleware(RateLimitMiddleware, limit=10, window=60)
app.add_middleware(RateLimitMiddleware, limit=10, window=60)


@app.on_event("startup")
async def startup():
    """
    PASO 3: Inicialización de dependencias al arranque.
    - Llama asíncronamente al método '.connect()' de tu redis_manager centralizado.
    """
    # --- TU CÓDIGO AQUÍ ---
    await redis_manager.connect()


@app.on_event("shutdown")
async def shutdown():
    """
    PASO 4: Cierre seguro de recursos al apagar.
    - Llama asíncronamente al método '.close()' de tu redis_manager centralizado.
    """
    # --- TU CÓDIGO AQUÍ ---
    await redis_manager.close()


@app.get("/")
async def welcome():
    """Ruta pública de bienvenida. No requiere Rate Limit (Costo = 0)."""
    return {
        "message": "Welcome to Nexus AI Gateway",
        "status": "online",
        "shield": "ready"
    }


# PASO 5: Proteger esta ruta ligera usando tu decorador @rate_limit.
# - Debe configurarse con: limit=10, window=60, cost=1 (Cuesta 1 token).
@app.post("/api/v1/chat/gpt3")
@rate_limit(limit=10, window=60, cost=1)
async def chat_gpt3(prompt: str = "Hello AI"):
    """Simulación de petición ligera a GPT-3.5 (Operación económica)."""
    return {
        "model": "gpt-3.5-turbo",
        "response": f"AI Response to: {prompt}",
        "usage": "lightweight"
    }


# PASO 6: Proteger esta ruta pesada usando tu decorador @rate_limit.
# - Debe configurarse con: limit=10, window=60, cost=4 (Cuesta 4 tokens de golpe).
@app.post("/api/v1/images/dall-e")
@rate_limit(limit=10, window=60, cost=4)
async def generate_image(prompt: str = "A cute kitten"):
    """Simulación de generación de imágenes con DALL-E (Operación de alto costo)."""
    return {
        "model": "dall-e-3",
        "image_url": f"https://nexus-ai.internal/images/{prompt.replace(' ', '_')}.png",
        "usage": "heavy_cost"
    }
