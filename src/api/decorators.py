from functools import wraps
from typing import Callable

def rate_limit(limit: int, window: int, cost: int = 1):
    """
    Decorador para inyectar límites específicos y costos dinámicos en los endpoints de FastAPI.
    
    PASO 1: Completa el decorador.
    - Debe aceptar limit, window y cost.
    - Debe guardar estos valores como atributos en la función de destino (ej: func.rate_limit_limit = limit).
    - Retorna el wrapper asíncrono para mantener la firma del endpoint intacta.
    """
    def decorator(func: Callable):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            return await func(*args, **kwargs)
        
        # STAFF ENGINEER TIP: Guardamos los atributos de Rate Limit tanto en la función original
        # como en el wrapper decorado. Así nos aseguramos de que el middleware pueda leer los 
        # metadatos sin importar qué nivel de envoltura obtenga FastAPI durante el ciclo de vida del request.
        for f in (func, wrapper):
            setattr(f, "rate_limit_limit", limit)
            setattr(f, "rate_limit_window", window)
            setattr(f, "rate_limit_cost", cost)
            
        return wrapper
    return decorator
