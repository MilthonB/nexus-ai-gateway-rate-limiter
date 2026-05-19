import time
from typing import Tuple

# --- LUA SCRIPT SKELETON (Concepto Staff) ---
# PASO 1: Escribe tu Script de LUA para atomicidad distribuida.
# Debe recibir:
# KEYS[1] -> Llave del Sorted Set (ej: rate_limit:user_123)
# ARGV[1] -> Timestamp actual en milisegundos
# ARGV[2] -> Ventana de tiempo en milisegundos (ej: 60000 para 1 min)
# ARGV[3] -> Límite máximo de peticiones permitidas (ej: 10)
# ARGV[4] -> Costo de la operación actual en tokens (ej: 1 o 4)
#
# La lógica LUA debe:
# 1. Ejecutar ZREMRANGEBYSCORE para eliminar registros viejos.
# 2. Contar la cantidad de registros actuales con ZCARD.
# 3. Comprobar si `current + cost <= limit`.
# 4. Si se permite, añadir `cost` marcas de tiempo únicas usando ZADD y math.random() para evitar duplicados.
# 5. Configurar la expiración (PEXPIRE) de la llave según la ventana de tiempo.
# 6. Retornar {1, remaining_tokens} si se permite, o {0, 0} si se bloquea.
RATE_LIMIT_LUA = """
local key = KEYS[1]
local now = tonumber(ARGV[1]) 
local window = tonumber(ARGV[2]) 
local limit = tonumber(ARGV[3])
local cost = tonumber(ARGV[4])

local clear_before = now  - window

-- 1. Eliminamos los registros obsoletos que ya salieron de la ventana
redis.call('ZREMRANGEBYSCORE', key, 0, clear_before)

-- 2. Contamos cuántas marcas de tiempo activas quedan
local current = redis.call('ZCARD', key)


-- 3. Verificamos si agregar esta petición con su respectivo 'costo' excede el límite
if current + cost <= limit then

    for i=1, cost do
        local member = tostring(now) .. "-" .. tostring(i) .. "-" .. tostring(math.random())
        redis.call('ZADD', key, now, member)
    end

    redis.call('PEXPIRE', key, window)

    return {1, limit - (current+ cost)}
else
    return {0, 0}
end





"""

class RateLimiter:
    """
    Controlador de Rate Limiting distribuido con Sliding Window Log.
    Tu misión es programar el método asíncrono `is_allowed`.
    """
    def __init__(self, redis_client):
        self.redis = redis_client
        self._script = None

    async def is_allowed(self, user_id: str, limit: int, window_seconds: int, cost: int = 1) -> Tuple[bool, int]:
        """

        PASO 2: Completa el método.
        - Registra el script de LUA en Redis si es la primera vez (`self.redis.register_script`).
        - Calcula los valores en milisegundos para enviarle a LUA.
        - Genera la llave única `rate_limit:{user_id}`.
        - Llama al script atómico pasando las llaves y argumentos requeridos.
        - Retorna un Tuple con (is_allowed, remaining_credits).
        """
        # --- TU CÓDIGO AQUÍ ---

        if self._script is None:
            self._script = self.redis.register_script(RATE_LIMIT_LUA)

        now_ms = int(time.time() * 1000)
        window_ms = window_seconds * 1000
        key = f"rate_limit:{user_id}"

        result = await self._script(keys=[key], args=[now_ms, window_ms, limit, cost])

        is_allowed = bool(result[0])
        remaining_credits =  result[1]
        
        # Retorno temporal para que compile (deja pasar todo por defecto)
        return is_allowed, remaining_credits
