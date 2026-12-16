"""
Serialización de objetos SymPy sin evaluarlos.

La usan el historial (para guardarlo en disco) y el proceso de cálculo (para traer
el resultado desde el otro proceso). Con el pickle normal de SymPy, cada nodo se
reconstruye con su constructor, que evalúa: el planteamiento "1/6 + 1/3" volvería
como 1/2 y la ecuación y = y de un sistema con infinitas soluciones como True.
"""
import io
import pickle

from sympy import Atom, Basic, Function, Order, Set
from sympy.concrete.expr_with_limits import ExprWithLimits
from sympy.core.function import AppliedUndef
from sympy.core.parameters import evaluate


def _sin_evaluar(cls, args):
    with evaluate(False):
        return cls(*args)


def _funcion(nombre, real, args):
    """y(x) de una ecuación diferencial: su clase se crea al vuelo y pickle no la encuentra por nombre."""
    return Function(nombre, real=real)(*args)


class _Pickler(pickle.Pickler):
    def reducer_override(self, obj):
        if isinstance(obj, AppliedUndef):
            return _funcion, (obj.func.__name__, bool(obj.is_real), obj.args)
        # Cada nodo se reconstruye sin evaluar, salvo las integrales (y sumas), cuyo
        # constructor no calcula nada pero sin evaluar añadiría un "1*" al integrando, y los
        # conjuntos solución de una ecuación: ya están en forma canónica, y Union sin evaluar
        # falla (necesita comparar los extremos de los intervalos). Tampoco O(x^7) de una serie: sin evaluar
        # no se puede construir.
        if isinstance(obj, Basic) and not isinstance(obj, (Atom, ExprWithLimits, Set, Order)):
            return _sin_evaluar, (type(obj), obj.args)
        return NotImplemented


def a_bytes(objeto) -> bytes:
    buffer = io.BytesIO()
    _Pickler(buffer, protocol=4).dump(objeto)
    return buffer.getvalue()


# Módulos que cambiaron de nombre al pasar al paquete nucleo/: los historiales guardados por las
# versiones 1.3 a 1.7 nombran así las funciones de reconstrucción (historial._sin_evaluar,
# serializacion._sin_evaluar, serializacion._funcion) dentro del pickle.
MODULOS_HEREDADOS = {
    "historial": "nucleo.historial",
    "serializacion": "nucleo.serializacion",
}


class _Unpickler(pickle.Unpickler):
    def find_class(self, module, name):
        return super().find_class(MODULOS_HEREDADOS.get(module, module), name)


def de_bytes(datos: bytes):
    return _Unpickler(io.BytesIO(datos)).load()
