"""
Regresiones de Álgebra, Sistemas y Matrices (Fase 2 de la Issue #9; docs/AUDITORIA.md, Parte 1
puntos 3, 4 y 23, y Parte 2 punto 9 sobre determinantes):

  1. Gauss-Jordan con ecuaciones que se cumplen siempre (x = x) o nunca (x = x + 1).
  2. Sistemas 2x2 por sustitución, igualación y reducción cuando una ecuación no tiene una de
     las incógnitas, o se reduce a un número (x - x = 0, 0 = 5).
  3. Ecuaciones de primer grado con coeficientes irracionales (sqrt(2)*x + x = 1).
  4. Lectura de matrices con comas, matriz vacía y ceros escritos sin operar (1 - 1).
  5. Determinantes 4x4: cada menor 3x3 se forma antes de desarrollarlo y con sus propias letras.

Cada resultado se compara con el de SymPy y cada paso sigue el estándar (Regla, En este caso,
cuentas y Queda), con el resultado primero.
"""
import re

import pytest
import sympy

from nucleo import i18n
from algebra.ecuaciones import despejar
from algebra.matrix_logic import MotorMatrices
from nucleo.parser_matematico import ParserMatematico

x = sympy.Symbol("x")
METODOS = ["sustitucion", "igualacion", "reduccion"]


def pasos(salida):
    texto = salida.split("PASO A PASO:")[1]
    return re.split(r"\n(?=\d+\. )", texto.strip())


def titulos(salida):
    return [p.splitlines()[0].split(". ", 1)[1] for p in pasos(salida)]


def con_formato(salida, *, con_partes=True):
    for paso in pasos(salida):
        assert "Regla: " in paso and "Queda: " in paso, paso
        if con_partes:
            assert "En este caso: " in paso, paso


def en_ingles(funcion):
    anterior = i18n.idioma_actual()
    try:
        i18n.establecer_idioma("en")
        return funcion()
    finally:
        i18n.establecer_idioma(anterior)


def verdad_2x2(ecuaciones):
    """La solución de SymPy, {nombre: valor}, de un sistema escrito como texto."""
    parser = ParserMatematico()
    expresiones = []
    for e in ecuaciones:
        izquierda, derecha = e.split("=")
        expresiones.append(parser.parsear(izquierda).doit() - parser.parsear(derecha).doit())
    simbolos = sorted(set().union(*(e.free_symbols for e in expresiones)), key=lambda s: s.name)
    (solucion,) = sympy.solve(expresiones, simbolos, dict=True)
    return {s.name: v for s, v in solucion.items()}


# ---------------- 1. Gauss-Jordan con ecuaciones tautológicas ----------------

def test_gauss_dos_identidades_es_compatible_indeterminado(core):
    res = core.sistema_gauss(["x = x", "y = y"])
    assert not res.es_error, res.texto
    assert "BooleanTrue" not in res.texto
    assert res.texto.splitlines()[:3] == ["RESULTADO: Infinitas soluciones (grados de libertad: 2).",
                                          "x es libre (puede valer cualquier número)",
                                          "y es libre (puede valer cualquier número)"]
    assert ("La ecuación 1, x = x, se cumple siempre (es una identidad): al pasar todo a un lado no queda ninguna "
            "incógnita, solo 0 = 0, una fila de ceros.") in res.texto
    assert "La ecuación 2, y = y, se cumple siempre" in res.texto
    assert pasos(res.texto)[-1].splitlines()[-1] == "   Queda: todas las incógnitas son libres"
    con_formato(res.texto)


def test_gauss_identidad_y_una_ecuacion(core):
    res = core.sistema_gauss(["x = x", "x + y = 2"])
    assert not res.es_error, res.texto
    assert res.texto.splitlines()[:3] == ["RESULTADO: Infinitas soluciones (grados de libertad: 1).", "x = 2 - y",
                                          "y es libre (puede valer cualquier número)"]
    assert "y no tiene pivote: es libre, puede valer cualquier número." in res.texto
    # La misma solución que SymPy
    xs, ys = sympy.symbols("x y")
    assert sympy.linsolve([xs + ys - 2], [xs, ys]) == sympy.FiniteSet((2 - ys, ys))
    con_formato(res.texto)


def test_gauss_igualdad_imposible(core):
    res = core.sistema_gauss(["x = x + 1", "y = 2"])
    assert not res.es_error, res.texto
    assert res.texto.startswith("RESULTADO: Sin solución (SISTEMA INCOMPATIBLE).")
    assert res.valor == sympy.EmptySet
    assert ("En la ecuación 1, x = x + 1, al pasar todo a un lado no queda ninguna incógnita: queda 0 = 1, "
            "que es imposible.") in res.texto
    con_formato(res.texto)


def test_gauss_identidad_con_solucion_unica(core):
    res = core.sistema_gauss(["x - x = 0", "x + y = 3", "x - y = 1"])
    assert res.texto.splitlines()[:3] == ["RESULTADO:", "x = 2", "y = 1"]
    assert pasos(res.texto)[-1].count(": se cumple.") == 3


def test_gauss_sin_incognitas_da_un_error_claro(core):
    res = core.sistema_gauss(["0 = 0"])
    assert res.es_error
    assert "El sistema no tiene incógnitas: ninguna ecuación tiene letras que resolver." in res.texto


def test_gauss_identidades_en_ingles(core):
    texto = en_ingles(lambda: core.sistema_gauss(["x = x", "y = y"]).texto)
    assert texto.splitlines()[0] == "RESULT: Infinitely many solutions (degrees of freedom: 2)."
    assert ("Equation 1, x = x, always holds (it is an identity): moving everything to one side leaves no unknown, "
            "only 0 = 0, a row of zeros.") in texto
    assert texto.rstrip().splitlines()[-1].endswith(": all the unknowns are free")


# ---------------- 2. Sistemas 2x2 por los métodos clásicos ----------------

UNA_INCOGNITA = [
    ["2*y = 4", "3*x + 2*y = 10"],
    ["3*x + 2*y = 10", "2*y = 4"],
    ["2*x + 3*y = 7", "4*y = 4"],
    ["3*x = 6", "2*x + 5*y = 9"],
    ["y = 3", "x = 2"],
    ["2*x = 4", "3*y = 9"],
    # Sin coeficientes 1 o -1 y con las dos incógnitas en cada ecuación
    ["2*x + 3*y = 12", "4*x - 5*y = 2"],
]


@pytest.mark.parametrize("metodo", METODOS)
@pytest.mark.parametrize("ecuaciones", UNA_INCOGNITA, ids=[" ; ".join(e) for e in UNA_INCOGNITA])
def test_metodos_clasicos_con_una_incognita_ausente(core, ecuaciones, metodo):
    res = core.sistema_clasico(ecuaciones, metodo)
    assert not res.es_error, res.texto
    verdad = verdad_2x2(ecuaciones)
    assert res.texto.splitlines()[:3] == ["RESULTADO:", f"x = {verdad['x']}", f"y = {verdad['y']}"]
    assert "desaparece de la ecuación" not in res.texto and not re.search(r"\bnan\b|zoo", res.texto)
    assert "por 0" not in res.texto and "por (0)" not in res.texto
    lista = pasos(res.texto)  # con pasos: los pasos llegaron a la solución de SymPy
    assert lista[-1].startswith(f"{len(lista)}. Comprobación.")
    assert lista[-1].count(": se cumple.") == 2
    con_formato(res.texto)


def test_sustitucion_despeja_en_la_ecuacion_de_una_incognita(core):
    texto = core.sistema_clasico(["2*y = 4", "3*x + 2*y = 10"], "sustitucion").texto
    assert titulos(texto) == ["Despejar y en la ecuación 1.", "Sustituir en la ecuación 2.",
                              "Resolver la ecuación en x.", "Comprobación."]
    assert ("elegimos la ecuación 1, 2*y = 4, y despejamos y, porque es la única incógnita de esa ecuación y su "
            "despeje da directamente su valor.") in texto
    assert "Cambiamos y por (2): 3*x + 2*2 = 10." in texto


def test_sustitucion_sin_coeficiente_1_elige_una_incognita_presente(core):
    texto = core.sistema_clasico(["2*x + 3*y = 12", "4*x - 5*y = 2"], "sustitucion").texto
    assert "Despejar x en la ecuación 1." in titulos(texto)
    assert "elegimos la ecuación 1, 2*x + 3*y = 12, y despejamos x." in texto


def test_igualacion_despeja_la_incognita_comun(core):
    texto = core.sistema_clasico(["2*y = 4", "3*x + 2*y = 10"], "igualacion").texto
    assert titulos(texto)[:3] == ["Despejar y en la ecuación 1.", "Despejar y en la ecuación 2.", "Igualar los despejes."]
    assert "Igualamos: 2 = 5 - 3*x/2." in texto
    # El despeje de la ecuación 1 ya era el valor de y: no se repite un paso «Hallar y»
    assert "Hallar y." not in titulos(texto)


def test_reduccion_con_una_incognita_ya_eliminada(core):
    texto = core.sistema_clasico(["2*y = 4", "3*x + 2*y = 10"], "reduccion").texto
    assert titulos(texto) == ["Elegir la incógnita que se elimina.", "Resolver la ecuación en y.", "Hallar x.",
                              "Comprobación."]
    assert "en la ecuación 1, 2*y = 4, no aparece x (su coeficiente es 0)." in texto
    # Se sustituye en la ecuación que de verdad tiene x, la 2
    assert "y = 2 y la ecuación 2 es 3*x + 2*y = 10." in texto
    assert "Sustituimos y = 2: 3*x + 2*2 = 10." in texto


def test_reduccion_normal_sustituye_en_la_ecuacion_1(core):
    texto = core.sistema_clasico(["2*x + 3*y = 12", "x - y = 1"], "reduccion").texto
    assert "y = 2 y la ecuación 1 es 2*x + 3*y = 12." in texto


@pytest.mark.parametrize("metodo", METODOS)
def test_cada_ecuacion_con_su_incognita(core, metodo):
    texto = core.sistema_clasico(["y = 3", "x = 2"], metodo).texto
    assert texto.splitlines()[:3] == ["RESULTADO:", "x = 2", "y = 3"]
    assert titulos(texto) == ["Una incógnita en cada ecuación.", "Resolver la ecuación en y.",
                              "Resolver la ecuación en x.", "Comprobación."]
    assert "la ecuación 1, y = 3, solo tiene y, y la ecuación 2, x = 2, solo tiene x." in texto
    assert "Queda: de la ecuación 1 sale y; de la ecuación 2, x" in texto
    assert "y ya está despejada." in texto
    con_formato(texto)


@pytest.mark.parametrize("metodo", METODOS)
@pytest.mark.parametrize("ecuaciones, resultado, valor, linea", [
    (["x - x = 0", "x + y = 2"],
     "RESULTADO: Infinitas soluciones: SISTEMA INDETERMINADO (una ecuación se cumple siempre y no pone ninguna "
     "condición).", None,
     "Solo queda la ecuación 2, x + y = 2: una sola ecuación con dos incógnitas tiene infinitas soluciones"),
    (["0 = 5", "x + y = 2"], "RESULTADO: Sin solución: SISTEMA INCOMPATIBLE (una ecuación es imposible).",
     sympy.EmptySet, "Ecuación 1: 0 = 5. Al pasar todo a un lado no queda ninguna incógnita: 0 = 5, que es imposible."),
    (["x = x", "y = y"],
     "RESULTADO: Infinitas soluciones: SISTEMA INDETERMINADO (una ecuación se cumple siempre y no pone ninguna "
     "condición).", None, "Ninguna ecuación pone condiciones: cualquier valor de x y de y es solución."),
    (["x + y = 2", "x - x = 3"], "RESULTADO: Sin solución: SISTEMA INCOMPATIBLE (una ecuación es imposible).",
     sympy.EmptySet, "Una ecuación imposible basta: el sistema no tiene solución."),
])
def test_ecuacion_reducida_a_un_numero(core, ecuaciones, resultado, valor, linea, metodo):
    res = core.sistema_clasico(ecuaciones, metodo)
    assert not res.es_error, res.texto
    assert "generators" not in res.texto
    assert res.texto.splitlines()[0] == resultado
    assert res.valor == valor
    assert linea in res.texto
    assert titulos(res.texto) == ["Ecuaciones sin incógnitas."]
    # Ni rectas paralelas ni la misma recta: una igualdad entre números no es una recta
    assert "paralelas" not in res.texto and "misma recta" not in res.texto
    con_formato(res.texto)


def test_identidad_con_una_sola_incognita_sugiere_gauss(core):
    res = core.sistema_clasico(["x - x = 0", "x = 2"], "sustitucion")
    assert not res.es_error and "Gauss-Jordan" in res.texto


def test_sigue_rechazando_ecuaciones_no_lineales(core):
    res = core.sistema_clasico(["x*y = 1", "x + y = 2"], "sustitucion")
    assert res.es_error and "no es lineal" in res.texto


def test_metodos_clasicos_en_ingles(core):
    texto = en_ingles(lambda: core.sistema_clasico(["y = 3", "x = 2"], "reduccion").texto)
    assert "One unknown in each equation." in texto
    assert "equation 1, y = 3, only has y, and equation 2, x = 2, only has x." in texto
    texto = en_ingles(lambda: core.sistema_clasico(["2*y = 4", "3*x + 2*y = 10"], "reduccion").texto)
    assert "x does not appear in equation 1, 2*y = 4 (its coefficient is 0)." in texto
    assert "y = 2 and equation 2 is 3*x + 2*y = 10." in texto
    texto = en_ingles(lambda: core.sistema_clasico(["x - x = 0", "x + y = 2"], "igualacion").texto)
    assert texto.splitlines()[0] == ("RESULT: Infinitely many solutions: DEPENDENT SYSTEM (one equation always holds "
                                     "and sets no condition).")
    assert "Equations without unknowns." in texto


# ---------------- 3. Primer grado con coeficientes irracionales ----------------

def test_despejar_saca_factor_comun_irracional():
    lineas, valor = despejar(sympy.sqrt(2) * x + x, 1, x)
    assert valor == sympy.sqrt(2) - 1
    assert lineas == [
        "Sacamos factor común x: x + sqrt(2)*x = (1 + sqrt(2))*x, así que queda (1 + sqrt(2))*x = 1.",
        "Dividimos los dos lados entre (1 + sqrt(2)): x = 1/(1 + sqrt(2)).",
        "Racionalizamos: multiplicamos arriba y abajo por el conjugado del denominador, 1 - sqrt(2): "
        "1/(1 + sqrt(2)) = 1*(1 - sqrt(2))/((1 + sqrt(2))*(1 - sqrt(2))) = (1 - sqrt(2))/(-1) = -1 + sqrt(2).",
    ]
    # Ningún paso falso: nada que «pasar» al otro lado
    assert not any(l.startswith("Pasamos") for l in lineas)


def test_despejar_irracional_con_terminos_en_los_dos_lados():
    izquierda, derecha = sympy.sqrt(2) * x + x + 3, 2 * x
    lineas, valor = despejar(izquierda, derecha, x)
    assert sympy.simplify(valor - sympy.solve(sympy.Eq(izquierda, derecha), x)[0]) == 0
    assert lineas[:4] == [
        "Pasamos 2*x a la izquierda cambiando de signo (es restar 2*x en los dos lados).",
        "Pasamos 3 a la derecha cambiando de signo (es restar 3 en los dos lados).",
        "Queda x + sqrt(2)*x - 2*x = -3.",
        "Operamos cada lado: -x + sqrt(2)*x = -3.",
    ]
    assert lineas[4] == "Sacamos factor común x: -x + sqrt(2)*x = (-1 + sqrt(2))*x, así que queda (-1 + sqrt(2))*x = -3."
    assert "x*(1 + sqrt(2))" not in " ".join(lineas)


def test_despejar_con_coeficiente_simbolico_no_racionaliza():
    lineas, valor = despejar(sympy.pi * x + x, 2, x)
    assert valor == 2 / (1 + sympy.pi)
    assert lineas == ["Sacamos factor común x: x + pi*x = (1 + pi)*x, así que queda (1 + pi)*x = 2.",
                      "Dividimos los dos lados entre (1 + pi): x = 2/(1 + pi)."]


def test_despejar_un_solo_termino_irracional_no_saca_factor_comun():
    lineas, valor = despejar(sympy.sqrt(3) * x, 2, x)
    assert valor == 2 * sympy.sqrt(3) / 3
    assert lineas == ["Dividimos los dos lados entre sqrt(3): x = 2/(sqrt(3)) = 2*sqrt(3)/3."]


def test_ecuacion_irracional_completa(core):
    res = core.ecuacion("sqrt(2)*x + x = 1")
    assert not res.es_error, res.texto
    assert res.texto.splitlines()[0] == "RESULTADO: x = -1 + sqrt(2) (aproximadamente 0.414214)"
    assert res.valor == sympy.FiniteSet(sympy.sqrt(2) - 1)
    despeje = pasos(res.texto)[0]
    assert "Pasamos" not in despeje
    assert despeje.splitlines()[-1] == "   Queda: x = -1 + sqrt(2)"
    assert "1 = 1 se cumple" in res.texto


def test_inecuacion_irracional(core):
    res = core.ecuacion("sqrt(2)*x + x < 1")
    assert not res.es_error, res.texto
    assert res.texto.splitlines()[0] == "RESULTADO: x < -1 + sqrt(2), es decir, (-∞, -1 + sqrt(2))"
    assert "Como (1 + sqrt(2)) es positivo, el sentido de la desigualdad no cambia" in res.texto


def test_ecuacion_irracional_en_ingles(core):
    texto = en_ingles(lambda: core.ecuacion("sqrt(2)*x + x = 1").texto)
    assert "We factor out x: x + sqrt(2)*x = (1 + sqrt(2))*x, so we get (1 + sqrt(2))*x = 1." in texto
    assert "We rationalize: we multiply the numerator and the denominator by the conjugate of the denominator" in texto


# ---------------- 4. Lectura de matrices ----------------

@pytest.mark.parametrize("fila, columnas", [
    ("x + 1, 2", ["x + 1", "2"]),
    ("Max(1, 2), 3", ["Max(1, 2)", "3"]),
    ("1, 2,", ["1", "2"]),
    ("1 2 3", ["1", "2", "3"]),
    ("  1   -2  ", ["1", "-2"]),
])
def test_partir_fila(fila, columnas):
    assert MotorMatrices._partir_fila(fila) == columnas


def test_matriz_con_comas_y_espacios_internos(core):
    res = core.determinante("x + 1, 2\n3, 4")
    assert not res.es_error, res.texto
    assert res.expresion.shape == (2, 2)
    assert str(res.expresion) == "Matrix([[x + 1, 2], [3, 4]])"
    assert sympy.simplify(res.valor - res.expresion.det()) == 0
    assert "Fila 1: [ x + 1, 2 ]" in res.texto
    inversa = core.inversa("x + 1, 2\n3, 4")
    assert not inversa.es_error and inversa.valor.shape == (2, 2)
    assert sympy.simplify(inversa.valor * inversa.expresion) == sympy.eye(2)


def test_matriz_separada_por_espacios_sigue_igual(core):
    res = core.determinante("1 2\n3 4")
    assert res.valor == -2 and res.expresion == sympy.Matrix([[1, 2], [3, 4]])


@pytest.mark.parametrize("entrada", ["[]", "[[]]"])
def test_matriz_vacia(core, entrada):
    det = core.determinante(entrada)
    assert det.es_error and "La matriz está vacía." in det.texto
    inversa = core.inversa(entrada)
    assert inversa.es_error
    assert "La matriz está vacía." in inversa.texto
    assert "det(A)" not in inversa.texto and "Queda" not in inversa.texto


def test_matriz_vacia_en_ingles(core):
    texto = en_ingles(lambda: core.inversa("[]").texto)
    assert "The matrix is empty." in texto


def test_cero_escrito_sin_operar(core):
    res = core.determinante("1 - 1, 2, 3\n0, 4, 5\n1, 0, 2")
    assert not res.es_error, res.texto
    assert res.valor == -2 == sympy.simplify(res.expresion.det())
    # La columna 1 tiene dos ceros (uno escrito como 1 - 1): se desarrolla por ella
    assert "la columna 1 es [" in res.texto and "tiene 2 ceros" in res.texto
    assert re.search(r"a11 = 1 - 1(\*1)? = 0: su término vale 0 y no hace falta su menor\.", res.texto)
    assert "Queda: det(A) = a31*C31" in res.texto
    con_formato(res.texto)


# ---------------- 5. Determinantes 4x4 ----------------

def test_4x4_forma_cada_menor_antes_de_desarrollarlo(core):
    res = core.determinante("1 2 3 4\n5 6 7 8\n2 6 4 8\n3 1 1 2")
    assert res.valor == 72 == res.expresion.det()
    lista = titulos(res.texto)
    for menor in ("M11", "M12", "M13", "M14"):
        i = lista.index(f"Formar el menor {menor}.")
        assert lista[i + 1] == f"Desarrollo por cofactores de {menor}."
        assert lista[i + 2] == f"Cofactores y suma de {menor}."
    assert ("Quitamos la fila 1 y la columna 3 de A; la matriz que queda es:\n   Fila 1: [ 5, 6, 8 ]\n"
            "   Fila 2: [ 2, 6, 8 ]\n   Fila 3: [ 3, 1, 2 ]") in res.texto
    assert "Queda: M13 = det([ 5, 6, 8 ]; [ 2, 6, 8 ]; [ 3, 1, 2 ])" in res.texto
    con_formato(res.texto)


def test_4x4_cada_menor_con_sus_propias_letras(core):
    texto = core.determinante("1 2 3 4\n5 6 7 8\n2 6 4 8\n3 1 1 2").texto
    letras = re.findall(r"en (M1\d) los elementos se llaman (\w)_ij, sus menores (\w)_ij y sus cofactores (\w)_ij", texto)
    assert [l[0] for l in letras] == ["M11", "M12", "M13", "M14"]
    usadas = [l for _, *trio in letras for l in trio]
    # Ninguna letra se repite entre menores ni coincide con las de A (a, M, C)
    assert len(set(u.lower() for u in usadas)) == len(usadas) == 12
    assert not {"a", "m", "c"} & {u.lower() for u in usadas}
    # Cada desarrollo usa solo sus letras
    for nombre, e, m, c in letras:
        desarrollo = texto.split(f"Cofactores y suma de {nombre}.")[1].split("Queda:")[0]
        assert re.search(rf"\b{e}\d\d = ", desarrollo) and re.search(rf"\b{c}\d\d = ", desarrollo)
    final = pasos(texto)[-1]
    assert re.search(r"M11 = -?\d+, calculado en los pasos 2 a 4\.", final)
    assert re.search(r"M14 = -?\d+, calculado en los pasos 11 a 13\.", final)


def test_4x4_en_ingles(core):
    texto = en_ingles(lambda: core.determinante("1 2 0 1\n0 1 3 0\n2 0 1 1\n1 1 0 2").texto)
    assert "Forming the minor M22." in texto
    assert "We remove row 2 and column 2 from A; the remaining matrix is:" in texto
    assert "in M23 the entries are called f_ij, its minors P_ij and its cofactors G_ij." in texto
    assert "M23 = -5, calculated in steps 5 to 7." in texto
