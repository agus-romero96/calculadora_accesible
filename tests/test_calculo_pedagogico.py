"""
Detalles pedagógicos de los motores de Cálculo (Fase 2 de la Issue #9; docs/AUDITORIA.md, Parte 1
punto 7 y Parte 2 puntos 2, 3, 4 y 9): derivada implícita con términos semejantes agrupados,
sin la variable interna _u en las sustituciones, identidades recíprocas con su nombre en la
sustitución trigonométrica, fracciones parciales sin 0/(...), sin completar un cuadrado que ya
lo es y con el ajuste de constante antes del logaritmo, avisos de integración, integrales
definidas divergentes con límites invertidos, x^(-1) = 1/x y x - x0 con constantes simbólicas.
Cada resultado se verifica contra SymPy.
"""
import re

import pytest
import sympy

from nucleo import i18n
from calculo import sustitucion_trig
from calculo.pasos import diferencia_texto, forma_final
from nucleo.parser_matematico import ParserMatematico

x, y = ParserMatematico.simbolo("x"), ParserMatematico.simbolo("y")


def en_ingles(funcion):
    anterior = i18n.idioma_actual()
    try:
        i18n.establecer_idioma("en")
        return funcion()
    finally:
        i18n.establecer_idioma(anterior)


def funcion(entrada):
    return ParserMatematico().parsear(entrada).doit()


def textos(res):
    return "\n".join(l for p in res.pasos for l in (p.titulo, p.regla, p.partes, *p.calculo, p.queda))


def pasos(salida):
    return re.split(r"\n(?=\d+\. )", salida.split("PASO A PASO:")[1].strip())


def primitiva_correcta(res, entrada):
    assert res.es_exitoso, res.mensaje_error
    assert sympy.simplify(sympy.diff(res.resultado, x) - funcion(entrada)) == 0


# ---------------- 1. Derivada implícita: términos semejantes ----------------

IMPLICITAS = [
    ("x + y^2 = x + 1", "0", "Agrupamos términos semejantes: 1 - 1 = 0."),
    ("x^2 + 3*y = x + y", "(1 - 2*x)/2", "Agrupamos términos semejantes: 3*y' - y' = 2*y'."),
    ("x + y^2 = 2*x", "1/(2*y)", "Agrupamos términos semejantes: 2 - 1 = 1."),
]


@pytest.mark.parametrize("entrada, resultado, agrupa", IMPLICITAS, ids=[c[0] for c in IMPLICITAS])
def test_implicita_agrupa_semejantes_antes_de_despejar(core, entrada, resultado, agrupa):
    res = core.derivada_implicita(entrada)
    assert not res.es_error, res.texto
    assert res.texto.splitlines()[0] == f"RESULTADO: dy/dx = {resultado}"
    izq, der = (funcion(lado) for lado in entrada.split("="))
    assert sympy.simplify(res.valor - sympy.idiff(izq - der, y, x)) == 0
    despeje = pasos(res.texto)[-1]
    assert agrupa in despeje
    # Se agrupa antes de dividir, y no queda ninguna cuenta sin hacer
    assert despeje.index(agrupa) < despeje.index("Dividimos")
    assert "1/(2*y) - 1/(2*y)" not in res.texto and "/(3 - 1)" not in res.texto and "(2 - 1)/" not in res.texto
    assert "factor común 2*y" not in res.texto


def test_implicita_agrupa_semejantes_en_ingles(core):
    res = en_ingles(lambda: core.derivada_implicita("x^2 + 3*y = x + y"))
    assert res.texto.splitlines()[0] == "RESULT: dy/dx = (1 - 2*x)/2"
    assert "We combine like terms: 3*y' - y' = 2*y'." in res.texto


# ---------------- 2. Integrales por sustitución: sin _u ----------------

@pytest.mark.parametrize("entrada", ["(x + 1)^3", "2*x*(x^2 + 1)^3"])
def test_sustitucion_no_muestra_la_variable_interna(core, entrada):
    res = core.calculo.CalcularIntegral(entrada)
    primitiva_correcta(res, entrada)
    texto = textos(res)
    assert "_u" not in texto
    assert "la base es u y el exponente n es 3." in texto
    ingles = textos(en_ingles(lambda: core.calculo.CalcularIntegral(entrada)))
    assert "_u" not in ingles


# ---------------- 3. Sustitución trigonométrica: identidades recíprocas ----------------

def _volver(texto):
    return next(l for l in texto.splitlines() if "la primitiva en t es" in l)


def test_reciprocas_no_se_llaman_angulo_doble(core):
    res = core.calculo.CalcularIntegral("1/(x^2 - 4)^(3/2)")
    primitiva_correcta(res, "1/(x^2 - 4)^(3/2)")
    linea = _volver(textos(res))
    assert "Con las identidades recíprocas, 1/sin(t) = csc(t) y 1/cos(t) = sec(t), queda -csc(t)/4." in linea
    assert "ángulo doble" not in linea
    ingles = textos(en_ingles(lambda: core.calculo.CalcularIntegral("1/(x^2 - 4)^(3/2)")))
    assert "With the reciprocal identities, 1/sin(t) = csc(t) and 1/cos(t) = sec(t), we get -csc(t)/4." in ingles
    assert "double angle" not in ingles


def test_csc_que_ya_estaba_no_se_explica_con_el_angulo_doble(core):
    # expand_trig escribe csc(t) como 1/sin(t): eso no es el ángulo doble
    res = core.calculo.CalcularIntegral("1/(x*sqrt(4 - x^2))")
    primitiva_correcta(res, "1/(x*sqrt(4 - x^2))")
    linea = _volver(textos(res))
    assert "ángulo doble" not in linea and "recíprocas" not in linea


def test_el_angulo_doble_se_sigue_explicando(core):
    res = core.calculo.CalcularIntegral("x^2/sqrt(4 - x^2)")
    primitiva_correcta(res, "x^2/sqrt(4 - x^2)")
    linea = _volver(textos(res))
    assert "Con las fórmulas del ángulo doble" in linea and "recíprocas" not in linea


def test_caso_de_la_auditoria_en_senos_y_cosenos():
    """1/(x^2*sqrt(x^2 + 4)): sec(t)/(4*tan(t)^2) se escribe en senos y cosenos, y -1/(4*sin(t)) es -csc(t)/4."""
    f = funcion("1/(x^2*sqrt(x^2 + 4))")
    explicador = sustitucion_trig.ExplicadorTrig(x)
    primitiva = explicador.explicar(f)
    assert sympy.simplify(sympy.diff(primitiva, x) - f) == 0
    texto = "\n".join(l for p in explicador.pasos for l in (p.titulo, p.regla, p.partes, *p.calculo, p.queda))
    assert "sec(t)/(4*tan(t)^2) = cos(t)/(4*sin(t)^2)." in texto
    linea = _volver(texto)
    assert "la primitiva en t es -1/(4*sin(t))." in linea
    assert "Con las identidades recíprocas" in linea and "queda -csc(t)/4." in linea
    assert "ángulo doble" not in linea


# ---------------- 4. Fracciones parciales ----------------

def test_fraccion_con_coeficiente_cero_no_se_escribe(core):
    entrada = "(x^2 - 2*x + 2)/(x - 1)^3"
    res = core.calculo.CalcularIntegral(entrada)
    primitiva_correcta(res, entrada)
    assert res.estrategia_principal == "Fracciones parciales"
    paso = next(p for p in res.pasos if p.titulo == "Descomposición en fracciones simples")
    assert "B/(x - 1)^2 = 0/(x - 1)^2 = 0: esa fracción no se escribe." in paso.calculo
    assert paso.queda.endswith("= ∫ (1/(x - 1) + 1/(x - 1)^3) dx")
    assert paso.calculo[-1] == "(x^2 - 2*x + 2)/(x - 1)^3 = 1/(x - 1) + 1/(x - 1)^3."
    integrar = next(p for p in res.pasos if p.titulo == "Integrar cada fracción simple")
    assert not any("0/(" in l for l in integrar.calculo)
    ingles = textos(en_ingles(lambda: core.calculo.CalcularIntegral(entrada)))
    assert "B/(x - 1)^2 = 0/(x - 1)^2 = 0: that fraction is not written." in ingles


def test_sin_termino_en_x_no_se_completa_el_cuadrado(core):
    res = core.calculo.CalcularIntegral("(x + 1)/(x^2 + 4)")
    primitiva_correcta(res, "(x + 1)/(x^2 + 4)")
    assert res.estrategia_principal == "Fracciones parciales"
    texto = textos(res)
    assert "Completamos el cuadrado" not in texto
    assert "∫ 1/(x^2 + 4) dx: ∫ 1/(u^2 + k^2) du = (1/k)*atan(u/k), con u = x y k = sqrt(4) = 2." in texto
    # Con término en x se sigue completando
    assert "Completamos el cuadrado" in textos(core.calculo.CalcularIntegral("(3*x+5)/(x^2+2*x+5)"))


def test_logaritmo_con_coeficiente_distinto_de_uno(core):
    entrada = "1/((2*x + 1)*(x + 1))"
    res = core.calculo.CalcularIntegral(entrada)
    primitiva_correcta(res, entrada)
    texto = textos(res)
    linea = next(l for l in texto.splitlines() if l.startswith("∫ 2/(2*x + 1) dx"))
    # 2/2 = 1 se dice una vez y no se arrastra (2/2)*∫
    assert linea == ("∫ 2/(2*x + 1) dx: con el cambio u = 2*x + 1, du = 2 dx, así que dx = du/2; como 2/2 = 1, "
                     "queda ∫ 1/u du = log(u) = log(2*x + 1).")
    assert "(2/2)" not in texto
    # La igualdad falsa ∫ 2/(2*x + 1) dx = 2*log(2*x + 1) ya no aparece
    assert "= 2*log(2*x + 1)" not in texto and "se divide entre" not in texto
    ingles = textos(en_ingles(lambda: core.calculo.CalcularIntegral(entrada)))
    assert "with the substitution u = 2*x + 1, du = 2 dx, so dx = du/2; since 2/2 = 1, we get ∫ 1/u du" in ingles


@pytest.mark.parametrize("entrada, linea", [
    ("1/((2*x + 1)*(x + 3))", "∫ (2/5)/(2*x + 1) dx: con el cambio u = 2*x + 1, du = 2 dx, así que dx = du/2; "
                              "como (2/5)/2 = 1/5, queda (1/5)*∫ 1/u du = (1/5)*log(u) = log(2*x + 1)/5, porque "
                              "∫ 1/u du = log(u)."),
    ("x/((2*x + 1)*(x + 1))", "∫ (-1)/(2*x + 1) dx: con el cambio u = 2*x + 1, du = 2 dx, así que dx = du/2; "
                              "como (-1)/2 = -1/2, queda (-1/2)*∫ 1/u du = (-1/2)*log(u) = -log(2*x + 1)/2, porque "
                              "∫ 1/u du = log(u)."),
])
def test_ajuste_de_constante_simplifica_el_cociente(core, entrada, linea):
    res = core.calculo.CalcularIntegral(entrada)
    primitiva_correcta(res, entrada)
    assert linea in textos(res).splitlines()


# ---------------- 5. Avisos y pasos finales ----------------

def test_aviso_de_integral_multivariable_dice_integracion(core):
    res = core.calculo.CalcularIntegral("x + a")
    assert res.es_exitoso
    assert any("Se asume integración respecto a 'x'." in a for a in res.advertencias), res.advertencias
    assert not any("derivación" in a for a in res.advertencias)
    derivada = core.calculo.CalcularDerivada("x + a")
    assert any("Se asume derivación respecto a 'x'." in a for a in derivada.advertencias)
    ingles = en_ingles(lambda: core.calculo.CalcularIntegral("x + a"))
    assert any("Integration with respect to 'x' is assumed." in a for a in ingles.advertencias)


def test_integral_divergente_con_limites_invertidos_no_cambia_el_signo(core):
    res = core.integral_definida("1/x", "x", "1", "-1")
    assert not res.es_error
    assert res.texto.splitlines()[0] == "RESULTADO: No existe (la integral diverge)"
    lista = pasos(res.texto)
    assert lista[-1].startswith(f"{len(lista)}. Conclusión.")
    # Se anunció «al final se cambia el signo»: la conclusión dice por qué no hace falta
    assert lista[-1].rstrip().endswith("Como la integral diverge, no hay ningún valor al que cambiarle el signo por "
                                       "la inversión de los límites.")
    assert "Cambiar el signo" not in res.texto and "nan" not in res.texto
    ingles = en_ingles(lambda: core.integral_definida("1/x", "x", "1", "-1")).texto
    assert "nan" not in ingles
    assert "Since the integral diverges, there is no value whose sign must be changed" in ingles
    # Sin invertir los límites no hace falta decirlo
    directa = core.integral_definida("1/x", "x", "-1", "1").texto
    assert "cambiarle el signo" not in directa


def test_integral_a_infinito_con_limites_invertidos_si_cambia_el_signo(core):
    res = core.integral_definida("1/x^2", "x", "1", "-1")
    assert res.texto.splitlines()[0].startswith("RESULTADO: -Infinito")
    ultimo = pasos(res.texto)[-1]
    assert "Cambiar el signo" in ultimo and "−(oo) = -oo" in ultimo
    assert "cambiarle el signo" not in res.texto


def test_exponente_menos_uno_se_escribe_1_entre_x(core):
    res = core.calculo.CalcularIntegral("1/x^2")
    primitiva_correcta(res, "1/x^2")
    texto = textos(res)
    assert "Un exponente negativo pasa la potencia al denominador: x^(-1) = 1/x." in texto
    assert "1/x^1" not in texto
    assert forma_final(x, sympy.Integer(-1)) == ["Un exponente negativo pasa la potencia al denominador: x^(-1) = 1/x."]
    assert forma_final(x + 1, sympy.Integer(-2)) == [
        "Un exponente negativo pasa la potencia al denominador: (x + 1)^(-2) = 1/(x + 1)^2."]


@pytest.mark.parametrize("punto, esperado", [
    (sympy.pi / 4, "x - pi/4"), (sympy.sqrt(2), "x - sqrt(2)"), (-sympy.pi / 4, "x + pi/4"),
    (sympy.Integer(1), "x - 1"), (sympy.Integer(-1), "x + 1"), (sympy.Integer(0), "x"),
    (sympy.E, "x - E"), (2 * sympy.pi / 3, "x - 2*pi/3"),
])
def test_diferencia_con_la_variable_delante(punto, esperado):
    assert diferencia_texto(x, punto) == esperado


def test_recta_tangente_en_pi_cuartos_sin_reordenar(core):
    res = core.recta_tangente("sin(x)", "x", "pi/4")
    assert not res.es_error
    assert "-pi/4 + x" not in res.texto and "Operamos: x - pi/4" not in res.texto
    assert "Sustituimos: y - sqrt(2)/2 = (sqrt(2)/2)*(x - pi/4)." in res.texto
    tangente = res.valor[0]
    verdad = sympy.sin(sympy.pi / 4) + sympy.cos(sympy.pi / 4) * (x - sympy.pi / 4)
    assert sympy.simplify(tangente.rhs - verdad) == 0


@pytest.mark.parametrize("punto, valor, potencia", [
    ("pi/4", sympy.pi / 4, "(x - pi/4)^2"), ("1", sympy.Integer(1), "(x - 1)^2"),
])
def test_taylor_sin_dobles_parentesis_ni_reordenar(core, punto, valor, potencia):
    res = core.taylor("sin(x)", "x", 2, punto)
    assert not res.es_error
    planteamiento = pasos(res.texto)[0]
    assert f"f''({punto})/2!*{potencia}" in planteamiento
    assert "((" not in planteamiento and "-pi/4 + x" not in res.texto
    verdad = sympy.series(sympy.sin(x), x, valor, 3).removeO()
    assert sympy.simplify(res.valor - verdad) == 0
