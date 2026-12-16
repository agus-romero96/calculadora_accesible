"""
Ergonomía con NVDA, flujo de la interfaz y modo libre (Issue #9, Fase 2; docs/AUDITORIA.md, Parte 3).

Los métodos de la ventana principal se prueban sobre un objeto falso (sin abrir la
ventana ni arrancar el proceso de cálculo); los controles que importan (cuadro de
resultados, cuadro informativo, diálogo del historial) son controles wx reales.
"""
import threading
import time
import types
from types import SimpleNamespace

import pytest
import wx

import main
from calculo.edo import _partir
from interfaz import interfaz_guiada as gui
from interfaz import ventana_historial
from nucleo import exportar
from nucleo.historial import Historial
from nucleo.parser_matematico import ParserMatematico
from nucleo.puente import OPERACION

C = main.CalculadoraAccesible


@pytest.fixture(scope="module")
def app():
    aplicacion = wx.App.Get() or wx.App(False)
    yield aplicacion


@pytest.fixture
def marco(app):
    frame = wx.Frame(None)
    panel = wx.Panel(frame)
    yield frame, panel
    frame.Destroy()


def tecla(codigo, alt=False, ctrl=False):
    evento = wx.KeyEvent(wx.wxEVT_KEY_DOWN)
    evento.SetKeyCode(codigo)
    evento.SetAltDown(alt)
    evento.SetControlDown(ctrl)
    return evento


# ---------------- 1. Alt+Abajo / Alt+Arriba entre pasos ----------------

TEXTO_PASOS = ("RESULTADO: 2*x\n==============================\nOPERACIÓN: DERIVADA\n\n"
               "PASO A PASO:\n"
               "1. Regla de la potencia en x^2. " + "texto largo " * 30 + "\n"
               "   Regla: 1. no es un paso (va sangrado).\n"
               "2. Sustitución.\n"
               "   Queda: 2*x\n"
               "3. Simplificación.\n")


def test_inicios_de_pasos_solo_tras_el_encabezado():
    texto = "1. antes del encabezado no cuenta\n" + TEXTO_PASOS
    inicios = main.inicios_de_pasos(texto)
    assert [texto[i:i + 3] for i in inicios] == ["1. ", "2. ", "3. "]
    assert main.inicios_de_pasos("RESULTADO: 4") == []
    ingles = "RESULT: 4\n\nSTEP BY STEP:\n1. One.\n2. Two."
    assert [ingles[i:i + 7] for i in main.inicios_de_pasos(ingles)] == ["1. One.", "2. Two."]


def test_paso_vecino():
    inicios = [10, 20, 30]
    assert main.paso_vecino(inicios, 0, 1) == 10
    assert main.paso_vecino(inicios, 10, 1) == 20
    assert main.paso_vecino(inicios, 30, 1) is None
    assert main.paso_vecino(inicios, 25, -1) == 20  # a mitad de un paso: a su inicio
    assert main.paso_vecino(inicios, 10, -1) is None
    assert main.paso_vecino([], 5, 1) is None


@pytest.fixture
def resultados(marco):
    _, panel = marco
    cuadro = wx.TextCtrl(panel, style=wx.TE_MULTILINE | wx.TE_READONLY | wx.TE_RICH2, size=(300, 200))
    falso = SimpleNamespace(output_text=cuadro, TECLAS_PASO=C.TECLAS_PASO)
    falso.saltar_paso = types.MethodType(C.saltar_paso, falso)
    falso.pulsar = lambda evento: C._on_tecla_resultados(falso, evento) or evento
    return falso


def test_alt_abajo_y_alt_arriba_saltan_entre_pasos(resultados):
    cuadro = resultados.output_text
    cuadro.SetValue(TEXTO_PASOS)
    cuadro.SetInsertionPoint(0)

    def linea_actual():
        return TEXTO_PASOS[cuadro.GetInsertionPoint():].split("\n")[0]

    for esperado in ("1. Regla", "2. Sustitución.", "3. Simplificación."):
        evento = resultados.pulsar(tecla(wx.WXK_DOWN, alt=True))
        assert not evento.GetSkipped()
        assert linea_actual().startswith(esperado)
    # Ya en el último paso: no se mueve (ni error)
    resultados.pulsar(tecla(wx.WXK_DOWN, alt=True))
    assert linea_actual().startswith("3. Simplificación.")
    resultados.pulsar(tecla(wx.WXK_UP, alt=True))
    assert linea_actual().startswith("2. Sustitución.")
    resultados.pulsar(tecla(wx.WXK_NUMPAD_UP, alt=True))
    assert linea_actual().startswith("1. Regla")
    posicion = cuadro.GetInsertionPoint()
    resultados.pulsar(tecla(wx.WXK_UP, alt=True))  # primer paso: se queda
    assert cuadro.GetInsertionPoint() == posicion


def test_sin_paso_a_paso_no_se_mueve(resultados):
    cuadro = resultados.output_text
    cuadro.SetValue("RESULTADO: 4\nOperación: Evaluación")
    cuadro.SetInsertionPoint(5)
    evento = resultados.pulsar(tecla(wx.WXK_DOWN, alt=True))
    assert cuadro.GetInsertionPoint() == 5 and not evento.GetSkipped()
    assert resultados.saltar_paso(-1) is False


@pytest.mark.parametrize("codigo,alt,ctrl", [(wx.WXK_DOWN, False, False), (wx.WXK_UP, False, True),
                                             (ord("A"), True, False), (wx.WXK_HOME, False, False)])
def test_las_demas_teclas_siguen_su_curso(resultados, codigo, alt, ctrl):
    resultados.output_text.SetValue(TEXTO_PASOS)
    resultados.output_text.SetInsertionPoint(0)
    evento = resultados.pulsar(tecla(codigo, alt=alt, ctrl=ctrl))
    assert evento.GetSkipped()
    assert resultados.output_text.GetInsertionPoint() == 0


# ---------------- 2. El cuadro informativo no entra en la cadena de Tab ----------------

def test_cuadro_informativo_fuera_de_la_cadena_de_tab(marco):
    _, panel = marco
    antes = wx.Button(panel, label="antes")
    info = main.TextoInformativo(panel, style=wx.TE_READONLY | wx.BORDER_NONE)
    despues = wx.TextCtrl(panel)
    info.SetValue(main.texto_info())
    assert info.GetValue() == main.texto_info()
    assert not info.AcceptsFocusFromKeyboard() and not info.CanAcceptFocusFromKeyboard()
    assert despues.CanAcceptFocusFromKeyboard()
    assert isinstance(info, wx.TextCtrl)


# ---------------- 3. Cancelar no congela la interfaz ----------------

def test_cancelar_no_espera_al_proceso():
    soltar = threading.Event()
    orden = []

    def cancelar_lento():
        soltar.wait(5)
        orden.append("proceso detenido")

    falso = SimpleNamespace(
        _calculo_actual=object(), _hilo_cancelacion=None,
        proceso=SimpleNamespace(cancelar=cancelar_lento),
        _cerrar_progreso=lambda: orden.append("diálogo cerrado"),
        lbl_info=SimpleNamespace(SetValue=lambda texto: orden.append(texto)),
        input_text=SimpleNamespace(SetFocus=lambda: orden.append("foco")))
    inicio = time.monotonic()
    C._cancelar_calculo(falso)
    assert time.monotonic() - inicio < 1  # el proceso sigue "deteniéndose"
    assert falso._calculo_actual is None
    assert orden[0] == "diálogo cerrado" and orden[1].startswith("Cálculo cancelado") and orden[2] == "foco"
    assert falso._hilo_cancelacion.daemon and falso._hilo_cancelacion.is_alive()
    soltar.set()
    falso._hilo_cancelacion.join(5)
    assert orden[-1] == "proceso detenido"


def test_un_calculo_nuevo_espera_a_la_cancelacion(app, monkeypatch):
    soltar = threading.Event()
    orden = []

    def detener():
        soltar.wait(5)
        orden.append("cancelado")

    cancelacion = threading.Thread(target=detener, daemon=True)
    cancelacion.start()
    falso = SimpleNamespace(
        _calculo_actual=None, _hilo_cancelacion=cancelacion, MS_ANTES_DE_AVISAR=600,
        proceso=SimpleNamespace(calcular=lambda *a: orden.append("calcular")),
        lbl_info=SimpleNamespace(SetValue=lambda texto: None),
        input_text=SimpleNamespace(GetValue=lambda: "2+2"),
        _mostrar_progreso=lambda *a: None)
    monkeypatch.setattr(main.wx, "CallAfter", lambda *a, **k: None)
    monkeypatch.setattr(main.wx, "CallLater", lambda *a, **k: None)
    C._ejecutar(falso, "evaluar", ("2+2",), "la evaluación")
    time.sleep(0.2)
    assert orden == []  # el cálculo espera a que termine la cancelación
    soltar.set()
    for _ in range(50):
        if len(orden) == 2:
            break
        time.sleep(0.05)
    assert orden == ["cancelado", "calcular"]


# ---------------- 4. Historial: foco en Cerrar y Ctrl+C ----------------

@pytest.fixture
def dialogo_historial(app, core, monkeypatch):
    mensajes = []
    monkeypatch.setattr(wx, "MessageBox", lambda mensaje, *a, **k: mensajes.append(mensaje) or wx.YES)
    historial = Historial()
    historial.agregar(core.derivar("x^3"))
    historial.agregar(core.sistema_gauss(["x + y = 10", "x - y = 2"]))
    dlg = ventana_historial.DialogoHistorial(None, historial)
    focos = []
    dlg.lista.SetFocus = lambda: focos.append("lista")
    dlg.btn_cerrar.SetFocus = lambda: focos.append("cerrar")
    yield dlg, historial, focos, mensajes
    dlg.Destroy()


def test_suprimir_la_ultima_operacion_lleva_el_foco_a_cerrar(dialogo_historial):
    dlg, historial, focos, _ = dialogo_historial
    dlg._on_tecla(tecla(wx.WXK_DELETE))
    assert len(historial) == 1 and focos == ["lista"]  # aún quedan operaciones
    dlg._on_tecla(tecla(wx.WXK_DELETE))
    assert len(historial) == 0 and focos[-1] == "cerrar"
    assert not dlg.btn_copiar.IsEnabled() and dlg.btn_cerrar.IsEnabled()


def test_borrar_todo_lleva_el_foco_a_cerrar(dialogo_historial):
    dlg, historial, focos, _ = dialogo_historial
    dlg._on_vaciar(None)
    assert len(historial) == 0 and focos == ["cerrar"]


def test_ctrl_c_copia_el_resultado_sin_cerrar(dialogo_historial, monkeypatch):
    dlg, historial, focos, mensajes = dialogo_historial
    copiado = []
    monkeypatch.setattr(ventana_historial, "poner_en_portapapeles", lambda texto: copiado.append(texto) or True)
    evento = tecla(ord("C"), ctrl=True)
    dlg._on_tecla(evento)
    sistema = historial.entradas()[-1]  # la más reciente, primera de la lista
    assert copiado == [exportar.resultado_corto(sistema)] == ["x = 6, y = 4"]
    assert any(m.startswith("Copiado") for m in mensajes)
    assert dlg.accion is None and dlg.elegido is None  # el diálogo sigue abierto
    assert focos == ["lista"] and not evento.GetSkipped()
    # La C sin Ctrl sigue su curso (búsqueda por letra en la lista)
    letra = tecla(ord("C"))
    dlg._on_tecla(letra)
    assert letra.GetSkipped() and len(copiado) == 1


def test_ctrl_c_avisa_si_el_portapapeles_falla(dialogo_historial, monkeypatch):
    dlg, _, _, mensajes = dialogo_historial
    monkeypatch.setattr(ventana_historial, "poner_en_portapapeles", lambda texto: False)
    dlg._on_copiar(None)
    assert any("portapapeles" in m for m in mensajes)


# ---------------- 5. Modo libre ----------------

@pytest.mark.parametrize("entrada,clave", [
    ("y' = 2*x*y", "edo"),
    ("y'' + y = 0, y(0) = 1, y'(0) = 0", "edo"),
    ("dy/dx = x*y", "edo"),
    ("d2y/dx2 = -y", "edo"),
    ("(2*x*y + 3) dx + (x^2 - 1) dy = 0", "edo"),
    ("y' = 2*x*y\ny(0) = 1", "edo"),
    ("x' = y\ny' = -x", "edo"),
    ("dx/dt = y\ndy/dt = -x", "edo"),
    ("x = 2", "ecuacion"),
    ("2*x + 1 > 7", "ecuacion"),
    ("x = 2\ny = 3", "gauss"),
    ("y'", "evaluar"),  # sin =, no es una ecuación
    ("2+2", "evaluar"),
])
def test_ctrl_enter_reconoce_ecuaciones_diferenciales(entrada, clave):
    llamadas = []
    falso = SimpleNamespace(obtener_texto=lambda: entrada, _calcular=lambda *a: llamadas.append(a))
    C.on_evaluar_inteligente(falso, None)
    assert llamadas == [(OPERACION[clave], entrada)]


@pytest.mark.parametrize("texto", ["dx = 2", "a*dx + b = 0", "d = 3", "x^2 + y^2 = 25", "sqrt(x) = 3"])
def test_no_confunde_ecuaciones_algebraicas(texto):
    assert not main.es_ecuacion_diferencial(texto)


def test_partir_acepta_saltos_de_linea():
    assert _partir("y' = 2*x*y\ny(0) = 1") == ["y' = 2*x*y", "y(0) = 1"]
    assert _partir("y'' + y = 0\r\ny(0) = 1; y'(0) = 0") == ["y'' + y = 0", "y(0) = 1", "y'(0) = 0"]
    assert _partir("y' = f(x,\ny)") == ["y' = f(x,\ny)"]  # dentro de paréntesis no se parte


def test_edo_en_varias_lineas(core):
    una = core.ecuacion_diferencial("y' = 2*x*y, y(0) = 1")
    varias = core.ecuacion_diferencial("y' = 2*x*y\ny(0) = 1")
    assert not varias.es_error and varias.texto.splitlines()[0] == una.texto.splitlines()[0]
    sistema = core.ecuacion_diferencial("x' = y\ny' = -x\nx(0) = 1\ny(0) = 0")
    assert not sistema.es_error
    assert sistema.texto.splitlines()[0] == "RESULTADO: x = cos(t); y = -sin(t)"


def ventana_falsa(core, respuestas, elegir=None):
    """Lo que usan los diálogos de datos de la ventana principal, con respuestas preparadas."""
    falso = SimpleNamespace(core=core, parser=ParserMatematico(), pedidos=[], focos=[])
    falso.input_text = SimpleNamespace(SetFocus=lambda: falso.focos.append("entrada"))

    def pedir(mensaje, titulo, valor=""):
        falso.pedidos.append(mensaje)
        return respuestas.pop(0)

    falso._pedir_texto = pedir
    for nombre in ("_sintaxis_valida", "_datos_expresion_variable", "_variable_detectada",
                   "_resolver_ambiguedad_variable"):
        setattr(falso, nombre, types.MethodType(getattr(C, nombre), falso))
    if elegir is not None:
        falso._resolver_ambiguedad_variable = elegir
    return falso


def datos(falso, clave, txt):
    op = OPERACION[clave]
    return C.PEDIR_DATOS[op.datos](falso, txt, op)


def test_limite_con_una_variable_solo_pide_la_tendencia(core):
    falso = ventana_falsa(core, ["0"])
    assert datos(falso, "limite", "sin(t)/t") == (("sin(t)/t", "t", "0"), {})
    assert len(falso.pedidos) == 1 and "Tendencia" in falso.pedidos[0]


def test_derivada_n_con_una_variable_solo_pide_el_orden(core):
    falso = ventana_falsa(core, ["3"])
    assert datos(falso, "derivada_n", "x^5") == (("x^5", "x", 3), {"orden": 3})
    assert len(falso.pedidos) == 1 and "Orden" in falso.pedidos[0]


@pytest.mark.parametrize("clave,respuestas,esperado", [
    ("limite", ["0"], ("x*y", "y", "0")),
    ("derivada_n", ["2"], ("x*y", "y", 2)),
])
def test_con_varias_variables_se_pregunta(core, clave, respuestas, esperado):
    preguntas = []
    falso = ventana_falsa(core, respuestas, elegir=lambda txt, op: preguntas.append(op.verbo) or "y")
    assert datos(falso, clave, "x*y")[0] == esperado
    assert preguntas == [OPERACION[clave].verbo] and preguntas[0]


def test_cancelar_la_eleccion_de_variable_no_calcula(core):
    falso = ventana_falsa(core, [], elegir=lambda txt, op: None)
    assert datos(falso, "limite", "x*y") is None


def test_limite_guarda_la_variable_detectada(core):
    res = core.limite("sin(t)/t", None, "0")
    assert res.parametros["variable"] == "t"
    assert any("t" in linea for linea in exportar.resumen(res).splitlines() if "Variable" in linea)


@pytest.mark.parametrize("clave", ["integrar", "integral_definida", "derivar", "limite", "derivada_n",
                                   "tangente", "taylor", "extremos"])
def test_error_de_sintaxis_antes_de_pedir_datos(core, monkeypatch, clave):
    mensajes = []
    monkeypatch.setattr(main.wx, "MessageBox", lambda mensaje, *a, **k: mensajes.append(mensaje))
    falso = ventana_falsa(core, ["x", "0", "1"])
    assert datos(falso, clave, "sin(x") is None
    assert falso.pedidos == []  # no se abrió ningún diálogo de datos
    assert len(mensajes) == 1 and "sintaxis" in mensajes[0] and falso.focos == ["entrada"]


def test_integrar_constante_con_variable_vacia_cancela(core):
    falso = ventana_falsa(core, [""])
    assert datos(falso, "integrar", "5") is None
    falso = ventana_falsa(core, ["t"])
    assert datos(falso, "integrar", "5") == (("5", "t"), {})


# ---------------- 6. Ayuda de las herramientas de la interfaz guiada ----------------

def test_ayuda_de_herramientas_describe_botones_y_menu_contextual(app):
    dialogo = gui.DialogoCalculo(None, "derivar")
    try:
        textos = [hijo.GetLabel() for hijo in dialogo.GetChildren() if isinstance(hijo, wx.StaticText)]
        ayuda = next(t for t in textos if "Mayús+F10" in t)
        assert "Paréntesis" in ayuda and "Insertar expresión" in ayuda and "primer campo" in ayuda
        assert not any("abren formularios" in t for t in textos)
    finally:
        dialogo.Destroy()
