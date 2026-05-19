
from redis.asyncio import Redis # type: ignore

# import os

# STAFF ENGINEER TIP: Desde Python 3.10+, en lugar de usar 'Optional' del módulo typing,
# es el estándar moderno utilizar el operador de unión '| None' (PEP 604) para una sintaxis más limpia y legible.

REDIS_URL = "redis://localhost:6379"
# REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379")

class RedisManager:
    """
    Gestor de conexión asíncrona a Redis.
    Tu misión es programar los métodos de conexión, obtención del cliente y cierre seguro.
    """
    def __init__(self, redis_url:str = REDIS_URL):
        # Usamos la sintaxis moderna 'redis.Redis | None' en lugar de 'Optional[redis.Redis]'
        self.redis_url = redis_url
        self._client: Redis | None = None

    async def connect(self):
        """
        PASO 1: Establece la conexión asíncrona con Redis.
        - Utiliza 'redis.from_url' pasándole la variable REDIS_URL.
        - IMPORTANTE: Asegúrate de pasar el argumento 'decode_responses=True' 
          para que las respuestas de Redis se decodifiquen automáticamente a strings de Python
          en lugar de bytes crudos.
        - Guarda la conexión en 'self._client'.
        """

        if self._client is None:
            try:
                # Redis es Lazy, crea la conexion cuando se necesita
                self._client = Redis.from_url(self.redis_url, decode_responses=True) 

                await self.client.ping() # Comprobar la conexion
                print(f"✅ Conexion exitosa a Redis")
            except Exception as e:
                raise RuntimeError(f"No se pudo conectar a Redis: {e}")


    @property
    def client(self) -> Redis:
        """ 
        PASO 2: Crea una propiedad getter segura para exponer el cliente de Redis.
        - Si 'self._redis' es None (no está conectado), debe lanzar un RuntimeError con un mensaje descriptivo.
        - Si está conectado, retorna la conexión guardada en 'self._redis'.
        """
        if self._client is None:
            raise RuntimeError("No se puede conectar a Redis: la conexion no ha sido establecida")
        return self._client


    async def close(self):
        """
        PASO 3: Cierra la conexión de forma segura al apagar la aplicación.
        - Si 'self._redis' está conectado, llama asíncronamente a su método '.close()'.
        """

        if self._client:
            try: 
                await self._client.close()
                self._client =  None
                print("✅ Conexion a Redis cerrada correctamente")
                return True
            except Exception as e:
                raise RuntimeError(f"❌ Error al cerrar la conexion a redis: {e}")

        return False

redis_manager = RedisManager()
