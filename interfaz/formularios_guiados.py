"""Definiciones y argumentos de los formularios, sin controles ni cálculo matemático.

Cada formulario pertenece a una categoría (CATEGORIAS_OPERACIONES), que es lo que
muestra el selector guiado. Para añadir más adelante temas de secundaria, bachillerato
o universidad basta con una categoría nueva y sus formularios: el selector se arma solo.

`dialogo` indica qué ventana recoge los datos: "estandar" (DialogoCalculo, campos
declarados aquí), "edo", "sistema" o "matriz" (interfaz/dialogos_guiados_avanzados.py).
Las funciones construir_argumentos* solo comprueban que los datos estén completos y
los ordenan para el método del registro; no llaman al parser ni a los motores.
"""
import re
from dataclasses import dataclass

from nucleo.i18n import N_, tr
from nucleo.puente import OPERACION
from calculo.taylor import ORDEN_MAXIMO


TIPOS_MATEMATICOS = frozenset({"expresion", "ecuacion", "punto"})
TIPOS_VALIDOS = TIPOS_MATEMATICOS | frozenset({"variable", "orden", "selector"})


@dataclass(frozen=True)
class CampoGuiado:
    clave: str
    etiqueta: str
    inicial: str | int = ""
    opciones: tuple = ()
    tipo: str = "expresion"

    @property
    def admite_menu_matematico(self) -> bool:
        return not self.opciones and self.tipo in TIPOS_MATEMATICOS


# Categorías del selector guiado, en su orden (clave -> nombre N_)
CATEGORIAS_OPERACIONES = {
    "aritmetica": N_("Aritmética y expresiones"),
    "ecuaciones": N_("Ecuaciones y sistemas"),
    "matrices": N_("Matrices y álgebra lineal"),
    "calculo_dif": N_("Cálculo diferencial"),
    "calculo_int_edo": N_("Límites, integrales y EDO"),
}

DIALOGOS = frozenset({"estandar", "edo", "sistema", "matriz"})


@dataclass(frozen=True)
class FormularioGuiado:
    clave: str
    nombre: str
    ejemplo: str
    campos: tuple
    categoria: str = ""
    dialogo: str = "estandar"
    # Nombres de los argumentos del método cuando no son los campos de texto (diálogos especiales)
    firma: tuple = ()

    @property
    def operacion(self):
        return OPERACION[self.clave]

    @property
    def argumentos(self):
        # El orden del formulario coincide con la firma del método del registro.
        if self.firma:
            return self.firma
        return tuple(campo.clave for campo in self.campos if not campo.opciones)


EXPRESION = CampoGuiado("expresion", N_("Expresión matemática:"), tipo="expresion")
FUNCION = CampoGuiado("expresion", N_("Función:"), tipo="expresion")
VARIABLE = CampoGuiado("variable", N_("Variable:"), "x", tipo="variable")
VARIABLE_INTEGRACION = CampoGuiado("variable", N_("Variable de integración:"), "x", tipo="variable")

_FORMULARIOS = (
    FormularioGuiado("ecuacion", N_("Resolver ecuación"),
        N_("Encuentre el valor de la incógnita. Ejemplo: 2*x + 3 = 7."),
        (CampoGuiado("expresion", N_("Ecuación:"), tipo="ecuacion"),),
        categoria="ecuaciones"),
    FormularioGuiado("derivar", N_("Calcular derivada"),
        N_("Obtenga la derivada de una función. Ejemplo: x^2 + 3*x."),
        (FUNCION, VARIABLE),
        categoria="calculo_dif"),
    FormularioGuiado("limite", N_("Calcular límite"),
        N_("Estudie una función cerca de un valor. Ejemplo: sin(x)/x, cuando x tiende a 0."),
        (FUNCION, VARIABLE,
         CampoGuiado("tendencia", N_("Valor de tendencia (por ejemplo: 0, 2, infinito):"), tipo="punto"),
         CampoGuiado("direccion", N_("Dirección:"), 0,
                     (N_("Bilateral"), N_("Izquierda"), N_("Derecha")), tipo="selector")),
        categoria="calculo_int_edo"),
    FormularioGuiado("evaluar", N_("Evaluar"),
        N_("Calcule el valor de una expresión. Ejemplo: 2 + 3*4."), (EXPRESION,),
        categoria="aritmetica"),
    FormularioGuiado("simplificar", N_("Simplificar"),
        N_("Obtenga una forma más sencilla. Ejemplo: (x^2-1)/(x-1)."), (EXPRESION,),
        categoria="aritmetica"),
    FormularioGuiado("factorizar", N_("Factorizar"),
        N_("Descomponga una expresión en factores. Ejemplo: x^2-9."), (EXPRESION,),
        categoria="aritmetica"),
    FormularioGuiado("integrar", N_("Integral indefinida"),
        N_("Encuentre una función cuya derivada sea la dada. Ejemplo: 2*x, respecto de x."),
        (FUNCION, VARIABLE_INTEGRACION),
        categoria="calculo_int_edo"),
    FormularioGuiado("integral_definida", N_("Integral definida"),
        N_("Calcule una integral entre dos valores. Ejemplo: x, respecto de x, desde 0 hasta 2."),
        (FUNCION, VARIABLE_INTEGRACION,
         CampoGuiado("inferior", N_("Límite inferior:"), tipo="punto"),
         CampoGuiado("superior", N_("Límite superior:"), tipo="punto")),
        categoria="calculo_int_edo"),
    FormularioGuiado("derivada_n", N_("Derivada de orden N"),
        N_("Derive varias veces. Ejemplo: x^4, variable x, orden 3."),
        (FUNCION, VARIABLE,
         CampoGuiado("orden", N_("Orden de la derivada (entero, mínimo 1):"), "2", tipo="orden")),
        categoria="calculo_dif"),
    FormularioGuiado("tangente", N_("Recta tangente y normal"),
        N_("Calcule las rectas en un punto. Ejemplo: x^2, variable x, punto 1."),
        (FUNCION, VARIABLE,
         CampoGuiado("punto", N_("Punto de tangencia (por ejemplo: 1, 1/2):"), tipo="punto")),
        categoria="calculo_dif"),
    FormularioGuiado("extremos", N_("Extremos y crecimiento"),
        N_("Estudie los extremos y el crecimiento. Ejemplo: x^3 - 3*x, variable x."),
        (FUNCION, VARIABLE),
        categoria="calculo_dif"),
    FormularioGuiado("taylor", N_("Polinomio de Taylor"),
        N_("Aproxime una función cerca de un punto. Ejemplo: exp(x), variable x, orden 3, punto 0."),
        (FUNCION, VARIABLE,
         CampoGuiado("orden", N_("Orden del polinomio (entero de 0 a 15):"), "3", tipo="orden"),
         CampoGuiado("punto", N_("Punto de expansión (por ejemplo: 0, pi/2):"), "0", tipo="punto")),
        categoria="calculo_dif"),
    FormularioGuiado("implicita", N_("Derivada implícita"),
        N_("Derive una ecuación con dos variables. Ejemplo: x^2 + y^2 = 25."),
        (CampoGuiado("expresion", N_("Ecuación implícita:"), tipo="ecuacion"),),
        categoria="calculo_dif"),
)

# --- Entrega D: ecuaciones diferenciales, sistemas y matrices (diálogos propios) ---

# Métodos de la ecuación diferencial: código -> nombre. El código es la directiva del motor
METODOS_EDO = {
    "auto": N_("Automático"),
    "laplace": N_("Transformada de Laplace"),
    "serie": N_("Serie de potencias"),
    "y1": N_("Solución conocida y1"),
}
CANTIDADES_ECUACIONES = (2, 3, 4, 5, 6)
CANTIDAD_ECUACIONES_INICIAL = 3
DIMENSIONES_MATRIZ = (2, 3, 4)
METODOS_SISTEMA = OPERACION["sistema_clasico"].variantes


def _ecuaciones(cantidad):
    return tuple(CampoGuiado(f"ecuacion_{i}", N_("Ecuación {numero}:"), tipo="ecuacion")
                 for i in range(1, cantidad + 1))


_FORMULARIOS += (
    FormularioGuiado("edo", N_("Ecuación diferencial"),
        N_("Resuelva una ecuación diferencial ordinaria. Ejemplo: y' = 2*x*y, con la condición y(0) = 1."),
        (CampoGuiado("ecuacion", N_("Ecuación diferencial:"), tipo="ecuacion"),
         CampoGuiado("metodo", N_("Método:"), 0, tuple(METODOS_EDO.values()), tipo="selector"),
         CampoGuiado("y1", N_("Solución conocida y1 (ej: exp(x)):"), tipo="expresion"),
         CampoGuiado("condiciones", N_("Condiciones iniciales, opcional (ej: y(0) = 1, y'(0) = 0):"), tipo="ecuacion")),
        categoria="calculo_int_edo", dialogo="edo", firma=("entrada",)),
    FormularioGuiado("gauss", N_("Sistema de ecuaciones (Gauss-Jordan)"),
        N_("Resuelva un sistema de 2 a 6 ecuaciones lineales. Ejemplo: x + y + z = 6, x - y = 0, 2*z = 6."),
        (CampoGuiado("cantidad", N_("Cantidad de ecuaciones:"), CANTIDADES_ECUACIONES.index(CANTIDAD_ECUACIONES_INICIAL),
                     tuple(str(n) for n in CANTIDADES_ECUACIONES), tipo="selector"),)
        + _ecuaciones(max(CANTIDADES_ECUACIONES)),
        categoria="ecuaciones", dialogo="sistema", firma=("ecuaciones",)),
    FormularioGuiado("sistema_clasico", N_("Sistema 2x2 (método clásico)"),
        N_("Resuelva 2 ecuaciones con 2 incógnitas por sustitución, igualación o reducción. "
           "Ejemplo: x + y = 10, x - y = 2."),
        (CampoGuiado("metodo", N_("Método:"), list(METODOS_SISTEMA).index("reduccion"),
                     tuple(METODOS_SISTEMA.values()), tipo="selector"),) + _ecuaciones(2),
        categoria="ecuaciones", dialogo="sistema", firma=("ecuaciones", "metodo")),
    FormularioGuiado("inversa", N_("Matriz inversa (cofactores)"),
        N_("Calcule la inversa de una matriz cuadrada de 2x2 a 4x4. Escriba un valor en cada celda."),
        (CampoGuiado("dimension", N_("Dimensión de la matriz:"), 0,
                     tuple(f"{n}x{n}" for n in DIMENSIONES_MATRIZ), tipo="selector"),),
        categoria="matrices", dialogo="matriz", firma=("matriz",)),
    FormularioGuiado("determinante", N_("Determinante (cofactores)"),
        N_("Calcule el determinante de una matriz cuadrada de 2x2 a 4x4. Escriba un valor en cada celda."),
        (CampoGuiado("dimension", N_("Dimensión de la matriz:"), 0,
                     tuple(f"{n}x{n}" for n in DIMENSIONES_MATRIZ), tipo="selector"),),
        categoria="matrices", dialogo="matriz", firma=("matriz",)),
)

FORMULARIOS = {formulario.clave: formulario for formulario in _FORMULARIOS}
OPCIONES = tuple((f.clave, f.nombre, f.ejemplo) for f in _FORMULARIOS)


def formularios_por_categoria(categoria):
    """Formularios de una categoría, en el orden general de OPCIONES."""
    if categoria not in CATEGORIAS_OPERACIONES:
        raise ValueError(categoria)
    return tuple(f for f in _FORMULARIOS if f.categoria == categoria)


def precarga(clave, texto, variables=(), variante=None):
    """
    Formulario abierto desde un menú o un atajo (no desde el selector guiado): valores
    iniciales a partir del texto de la entrada principal y campo que recibe el foco.

    Devuelve (valores, foco): valores es un diccionario parcial con el formato de
    obtener_valores() (textos literales e índices de las listas); foco es la clave del
    campo de texto que debe enfocarse, o None para el foco de siempre (el primer campo).

    - Formularios estándar: la entrada va en el primer campo («Función», «Expresión»...).
      Si se detectó una sola variable, se escribe en «Variable». El foco va a «Variable»
      si hay que elegirla (varias variables, o ninguna); si no, al primer dato que falta
      (punto, tendencia, límites, orden).
    - Ecuación diferencial: la entrada va en «Ecuación diferencial».
    - Sistemas: una ecuación por línea (Gauss-Jordan ajusta la cantidad, de 2 a 6) y el
      método del submenú; el foco va a la primera ecuación vacía.
    - Matrices: las celdas no se deducen del texto (con texto se calcula directamente).

    variables: las detectadas en el texto; variante: método elegido en un submenú.
    """
    formulario = FORMULARIOS[clave]
    texto = texto.strip()
    valores, foco = {}, None
    if formulario.dialogo == "estandar":
        if not texto:
            return valores, foco
        valores["expresion"] = texto
        textos = [c.clave for c in formulario.campos if not c.opciones]
        faltan = [c for c in textos if c not in ("expresion", "variable")]
        if "variable" in textos:
            if len(variables) == 1:
                valores["variable"] = variables[0]
            if len(variables) != 1 or not faltan:
                foco = "variable"
        if foco is None and faltan:
            foco = faltan[0]
    elif formulario.dialogo == "edo":
        if texto:
            valores["ecuacion"] = texto
    elif formulario.dialogo == "sistema":
        lineas = [linea.strip() for linea in texto.splitlines() if linea.strip()]
        if clave == "gauss":
            cantidad = min(max(len(lineas), CANTIDAD_ECUACIONES_INICIAL), max(CANTIDADES_ECUACIONES))
            if lineas:
                valores["cantidad"] = CANTIDADES_ECUACIONES.index(cantidad)
        else:
            cantidad = 2
            if variante in METODOS_SISTEMA:
                valores["metodo"] = list(METODOS_SISTEMA).index(variante)
        for numero, linea in enumerate(lineas[:cantidad], 1):
            valores[f"ecuacion_{numero}"] = linea
        if 0 < len(lineas) < cantidad:
            foco = f"ecuacion_{len(lineas) + 1}"
    return valores, foco


class CampoObligatorio(ValueError):
    def __init__(self, campo, mensaje):
        super().__init__(mensaje)
        self.campo = campo


def construir_argumentos(clave, expresion, variable="x", tendencia="", direccion=0,
                         inferior="", superior="", orden="", punto=""):
    """Comprueba datos obligatorios y adapta su orden; el núcleo interpreta la matemática."""
    if clave not in FORMULARIOS:
        raise ValueError(clave)
    formulario = FORMULARIOS[clave]
    datos = dict(expresion=expresion.strip(), variable=variable.strip(), tendencia=tendencia.strip(),
                 inferior=inferior.strip(), superior=superior.strip(),
                 orden=str(orden).strip(), punto=punto.strip())
    for campo in formulario.argumentos:
        if not datos[campo]:
            raise CampoObligatorio(campo, tr("Complete este campo antes de calcular."))
    if "orden" in formulario.argumentos:
        try:
            datos["orden"] = int(datos["orden"])
        except ValueError:
            raise CampoObligatorio("orden", tr("El orden debe ser un número entero.")) from None
        if clave == "derivada_n" and datos["orden"] < 1:
            raise CampoObligatorio("orden", tr("El orden de derivación debe ser 1 o mayor."))
        if clave == "taylor" and not 0 <= datos["orden"] <= ORDEN_MAXIMO:
            raise CampoObligatorio("orden", tr("El orden debe estar entre 0 y {maximo}.", maximo=ORDEN_MAXIMO))
    if clave == "ecuacion" and not any(signo in datos["expresion"] for signo in "=<>≤≥"):
        raise CampoObligatorio("expresion", tr("Escriba una ecuación o inecuación con un signo =, <, >, <= o >= (ej: 2*x + 1 = 7)."))
    if clave == "implicita" and datos["expresion"].count("=") != 1:
        raise CampoObligatorio("expresion", tr("Escriba una ecuación con un signo = entre las dos variables (ej: x^2 + y^2 = 25)."))
    if clave == "limite":
        if direccion not in (0, 1, 2):
            raise ValueError(direccion)
        punto = datos["tendencia"]
        if punto.endswith(("+", "-")):
            raise CampoObligatorio("tendencia", tr("Escriba solo el valor de tendencia y elija la dirección en la lista."))
        infinito = punto.lower() in {"oo", "+oo", "-oo", "inf", "+inf", "-inf", "infinito", "-infinito", "infinity", "-infinity", "∞", "-∞"}
        if infinito and direccion:
            raise CampoObligatorio("tendencia", tr("Para infinito, seleccione Bilateral; el sentido lo determina el signo del infinito."))
        datos["tendencia"] = punto + ("", "-", "+")[direccion]
    return tuple(datos[campo] for campo in formulario.argumentos)


# --- Argumentos de los diálogos de la Entrega D ---
# Devuelven (argumentos del método, valores para la descripción del progreso), como
# los datos directos de la ventana principal (main.CalculadoraAccesible._calcular).

def _partes(texto):
    """Trozos separados por comas, punto y coma o saltos de línea fuera de paréntesis."""
    partes, nivel, actual = [], 0, ""
    for c in texto:
        nivel += (c in "([") - (c in ")]")
        if c in ",;\n" and nivel == 0:
            partes.append(actual)
            actual = ""
        else:
            actual += c
    partes.append(actual)
    return [p.strip() for p in partes if p.strip()]


_Y1 = re.compile(r"^\s*y1\s*=\s*", re.IGNORECASE)


def construir_argumentos_edo(ecuacion, metodo="auto", y1="", condiciones=""):
    """
    Une la ecuación, las condiciones iniciales y la directiva del método en la única
    cadena que lee el motor ("y'' + y = 0, y(0) = 1, laplace"). Una directiva que ya
    esté escrita en la ecuación o en las condiciones no se repite.
    """
    if metodo not in METODOS_EDO:
        raise ValueError(metodo)
    ecuacion, condiciones = ecuacion.strip(), condiciones.strip()
    if not ecuacion:
        raise CampoObligatorio("ecuacion", tr("Complete este campo antes de calcular."))
    if "=" not in ecuacion:
        raise CampoObligatorio("ecuacion", tr("Escriba la ecuación diferencial con un signo = (ej: y' = 2*x*y)."))
    solucion = _Y1.sub("", y1.strip(), count=1).strip()
    if metodo == "y1" and not solucion:
        raise CampoObligatorio("y1", tr("Escriba una solución conocida y1 de la ecuación (ej: exp(x))."))
    escritas = [p.lower() for p in _partes(ecuacion) + _partes(condiciones)]
    presentes = {"laplace": "laplace" in escritas, "serie": "serie" in escritas,
                 "y1": any(_Y1.match(p) for p in escritas)}
    entrada = ecuacion + (", " + condiciones if condiciones else "")
    if metodo in ("laplace", "serie") and not presentes[metodo]:
        entrada += ", " + metodo
    elif metodo == "y1" and not presentes["y1"]:
        entrada += ", y1 = " + solucion
    return (entrada,), {}


def construir_argumentos_sistema(clave, ecuaciones, metodo="reduccion"):
    """
    Gauss-Jordan: al menos 2 ecuaciones (las casillas vacías se ignoran). Sistema 2x2
    por método clásico: exactamente 2. Cada ecuación escrita necesita un signo =.
    Los errores nombran la casilla: CampoObligatorio("ecuacion_<n>", ...), desde 1.
    """
    if clave not in ("gauss", "sistema_clasico"):
        raise ValueError(clave)
    textos = [e.strip() for e in ecuaciones]
    for numero, texto in enumerate(textos, 1):
        if texto and "=" not in texto:
            raise CampoObligatorio(f"ecuacion_{numero}",
                                   tr("La ecuación {numero} necesita un signo = (ej: x + y = 10).", numero=numero))
    escritas = [t for t in textos if t]
    vacia = next((n for n, t in enumerate(textos, 1) if not t), None)
    if clave == "gauss":
        if len(escritas) < 2:
            raise CampoObligatorio(f"ecuacion_{vacia or 1}",
                                   tr("Escriba al menos 2 ecuaciones para resolver el sistema."))
        return (escritas,), {}
    if metodo not in METODOS_SISTEMA:
        raise ValueError(metodo)
    if vacia is not None and vacia <= 2:
        raise CampoObligatorio(f"ecuacion_{vacia}", tr("Complete este campo antes de calcular."))
    if len(escritas) != 2:
        raise CampoObligatorio("ecuacion_3", tr("El método clásico resuelve sistemas de 2 ecuaciones; "
                                                "para más, use Gauss-Jordan."))
    return (escritas, metodo), {}


def construir_argumentos_matriz(dimension, celdas):
    """
    celdas: filas de textos (al menos dimension x dimension). Devuelve la matriz como la
    lee el motor: una fila por línea y las columnas separadas por ", ", así las celdas
    con espacios ("x + 1", "1 - 1") llegan enteras. Errores: CampoObligatorio("celda_<fila>_<columna>").
    """
    if dimension not in DIMENSIONES_MATRIZ:
        raise ValueError(dimension)
    filas = []
    for i in range(dimension):
        fila = []
        for j in range(dimension):
            try:
                valor = celdas[i][j].strip()
            except IndexError:
                valor = ""
            campo = f"celda_{i + 1}_{j + 1}"
            if not valor:
                raise CampoObligatorio(campo, tr("Complete la fila {fila}, columna {columna} de la matriz.",
                                                 fila=i + 1, columna=j + 1))
            if len(_partes(valor.replace(";", ",").replace("\n", ","))) != 1 or valor.startswith((",", ";")) \
                    or valor.endswith((",", ";")):
                raise CampoObligatorio(campo, tr("Escriba un solo valor en cada celda (fila {fila}, columna {columna}).",
                                                 fila=i + 1, columna=j + 1))
            fila.append(valor)
        filas.append(", ".join(fila))
    return ("\n".join(filas),), {}
