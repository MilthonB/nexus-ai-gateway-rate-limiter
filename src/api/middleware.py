from starlette.middleware.base import BaseHTTPMiddleware
from fastapi import Request, Response
import json
from ..core.limiter import RateLimiter
from ..infrastructure.redis import redis_manager

class RateLimitMiddleware(BaseHTTPMiddleware):
    """
    Middleware global para interceptar peticiones y evaluar el Rate Limiting.
    Tu misión es completar el método `dispatch`.
    """
    def __init__(self, app, limit: int = 10, window: int = 60):
        super().__init__(app)
        self.limit = limit
        self.window = window
        self.limiter = None

    async def dispatch(self, request: Request, call_next):
        # PASO 2: Inicializa el RateLimiter de forma perezosa (lazy) con el cliente de redis_manager.client
        if self.limiter is None:
            self.limiter = RateLimiter(redis_manager.client)
        
        # PASO 3: Identifica al cliente.
        # Usa la IP del cliente (`request.client.host`) como identificador base.
        user_id = request.client.host if request.client else "unknown"
        
        # PASO 4: Extrae la metadata del endpoint actual (`request.scope.get("endpoint")`).
        # Si el endpoint contiene los atributos decorados de limit, window y cost, úsalos.
        # Si no, usa el límite y ventana globales de la clase (self.limit, self.window) y costo = 1.
        from starlette.routing import Match

        endpoint = None
        for route in request.app.routes:
            match, _ = route.matches(request.scope)
            if match == Match.FULL:
                endpoint = getattr(route, "endpoint", None)
                break

        # Por defecto
        limit = self.limit
        window = self.window
        cost = 1
        
        if endpoint and hasattr(endpoint, "__call__"):
            # Si el endpoint tiene decorador, extraemos sus valores personalizados
            limit = getattr(endpoint, "rate_limit_limit", limit)
            window = getattr(endpoint, "rate_limit_window", window)
            cost = getattr(endpoint, "rate_limit_cost", cost)
        
        # PASO 5: Llama al limitador (`self.limiter.is_allowed`) en un bloque try/except.
        # - Si ocurre un error de Redis, aplica la resiliencia STAFF: ESTRATEGIA FAIL-OPEN.
        #   Deja pasar la petición (`return await call_next(request)`) pero loguea el error en consola.
        try:
            is_allowed, remaining = await self.limiter.is_allowed(
                user_id=user_id,
                limit=limit,
                window_seconds=window,
                cost=cost
            )
        except Exception as e:
            # Estrategia Fail-Open: Log del error en consola y dejamos pasar la petición para mantener el servicio activo.
            print(f"⚠️ [FAIL-OPEN ACTIVE] Error de conexión con Redis: {e}. Permitiendo petición de forma segura.")
            return await call_next(request)
        
        # PASO 6: Si NO está permitido (`is_allowed == False`):
        # Retorna una respuesta `Response` con código HTTP 429 Too Many Requests.
        # Debe incluir cabeceras estándar como `Retry-After`.
        if not is_allowed:
            error_content = {
                "error": "Too Many Requests",
                "message": f"Has excedido tu límite de peticiones ({limit} tokens por {window} segundos).",
                "remaining_credits": 0
            }
            return Response(
                content=json.dumps(error_content),
                status_code=429,
                headers={
                    "Retry-After": str(window),
                    "Content-Type": "application/json"
                }
            )
        
        # PASO 7: Si SÍ está permitido, procesa la petición y añade cabeceras de observabilidad:
        # - `X-RateLimit-Limit` -> Límite actual de esta ruta.
        # - `X-RateLimit-Remaining` -> Créditos restantes.
        response = await call_next(request)
        response.headers["X-RateLimit-Limit"] = str(limit)
        response.headers["X-RateLimit-Remaining"] = str(remaining)
        
        return response
