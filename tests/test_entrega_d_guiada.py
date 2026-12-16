"""
Fase 3 de la Issue #9: selector guiado por categorías y Entrega D (ecuación diferencial,
Gauss-Jordan, sistema 2x2 por método clásico, matriz inversa y determinante).

Controles wx reales y cálculo real en el proceso separado; no certifican lo que anuncian
NVDA o JAWS (eso sigue pendiente en docs/ACCESIBILIDAD_GUIADA.md).
"""
import inspect

import pytest
import wx

from nucleo import i18n
from nucleo.puente import OPERACION, CoreMatematico
from interfaz import dialogos_constructores
from interfaz import interfaz_guiada as gui
from interfaz.dialogos_guiados_avanzados import DialogoEDO, DialogoMatriz, DialogoSistema
from interfaz.formularios_guiados import (
    CATEGORIAS_OPERACIONES, FORMULARIOS, OPCIONES, CampoObligatorio, construir_argumentos_edo,
    construir_argumentos_matriz, construir_argumentos_sistema, formularios_por_categoria)
from test_dialogos_constructores import aplicacion_wx, modal  # noqa: F401 (fixture)
from test_recuperacion_guiada import VentanaPrueba, proceso  # noqa: F401 (fixture)

NUEVAS = ("edo", "gauss", "sistema_clasico", "inversa", "determinante")


def mostrar(dialogo):
    """Muestra sin modal para poder comprobar el foco real."""
    dialogo.Show()
    wx.Yield()
    return dialogo


def recorrido_tab(dialogo, vueltas=40):
    """Nombres de los controles al pulsar Tab desde el foco actual hasta volver a él."""
    primero = actual = wx.Window.FindFocus()
    nombres = []
    for _ in range(vueltas):
        nombres.append(actual.GetName())
        actual.Navigate(wx.NavigationKeyEvent.IsForward)
        wx.Yield()
        actual = wx.Window.FindFocus()
        if actual is primero:
            break
    return nombres


def tecla(codigo, ctrl=False):
    evento = wx.KeyEvent(wx.wxEVT_KEY_DOWN)
    evento.SetKeyCode(codigo)
    evento.SetControlDown(ctrl)
    return evento


# ---------------- 1. Categorías y formularios ----------------

def test_categorias_en_orden_y_cada_operacion_en_una():
    assert list(CATEGORIAS_OPERACIONES) == ["aritmetica", "ecuaciones", "matrices", "calculo_dif", "calculo_int_edo"]
    esperado = {
        "aritmetica": ["evaluar", "simplificar", "factorizar"],
        "ecuaciones": ["ecuacion", "gauss", "sistema_clasico"],
        "matrices": ["inversa", "determinante"],
        "calculo_dif": ["derivar", "derivada_n", "tangente", "extremos", "taylor", "implicita"],
        "calculo_int_edo": ["limite", "integrar", "integral_definida", "edo"],
    }
    for categoria, claves in esperado.items():
        assert [f.clave for f in formularios_por_categoria(categoria)] == claves
    todas = [f.clave for c in CATEGORIAS_OPERACIONES for f in formularios_por_categoria(c)]
    assert sorted(todas) == sorted(FORMULARIOS) and len(todas) == len(OPCIONES) == 18
    with pytest.raises(ValueError):
        formularios_por_categoria("bachillerato")


def test_formularios_nuevos_usan_su_dialogo_y_la_firma_del_metodo():
    dialogos = {"edo": "edo", "gauss": "sistema", "sistema_clasico": "sistema",
                "inversa": "matriz", "determinante": "matriz"}
    for clave, formulario in FORMULARIOS.items():
        assert formulario.dialogo == dialogos.get(clave, "estandar")
        firma = inspect.signature(getattr(CoreMatematico, formulario.operacion.metodo))
        assert len(formulario.argumentos) == len(firma.parameters) - 1
    assert FORMULARIOS["sistema_clasico"].argumentos == ("ecuaciones", "metodo")


# ---------------- Validadores puros ----------------

@pytest.mark.parametrize("datos,esperado", [
    (dict(ecuacion=" y' = 2*x*y "), "y' = 2*x*y"),
    (dict(ecuacion="y' = 2*x*y", condiciones=" y(0) = 1 "), "y' = 2*x*y, y(0) = 1"),
    (dict(ecuacion="y'' + y = 0", metodo="laplace", condiciones="y(0) = 0, y'(0) = 1"),
     "y'' + y = 0, y(0) = 0, y'(0) = 1, laplace"),
    (dict(ecuacion="y'' + x*y = 0", metodo="serie"), "y'' + x*y = 0, serie"),
    (dict(ecuacion="y'' - 2*y' + y = 0", metodo="y1", y1=" exp(x) "), "y'' - 2*y' + y = 0, y1 = exp(x)"),
    (dict(ecuacion="y'' - 2*y' + y = 0", metodo="y1", y1="Y1 = exp(x)"), "y'' - 2*y' + y = 0, y1 = exp(x)"),
    # Directivas ya escritas: no se repiten
    (dict(ecuacion="y'' + y = 0, Laplace", metodo="laplace"), "y'' + y = 0, Laplace"),
    (dict(ecuacion="y'' + x*y = 0", metodo="serie", condiciones="serie"), "y'' + x*y = 0, serie"),
    (dict(ecuacion="y'' - 2*y' + y = 0, y1 = exp(x)", metodo="y1", y1="exp(x)"), "y'' - 2*y' + y = 0, y1 = exp(x)"),
    # Con el método automático, y1 se ignora
    (dict(ecuacion="y' = y", y1="exp(x)"), "y' = y"),
])
def test_argumentos_edo(datos, esperado):
    assert construir_argumentos_edo(**datos) == ((esperado,), {})


@pytest.mark.parametrize("datos,campo", [
    (dict(ecuacion="  "), "ecuacion"),
    (dict(ecuacion="y' + y"), "ecuacion"),
    (dict(ecuacion="y' = y", metodo="y1", y1="  "), "y1"),
    (dict(ecuacion="y' = y", metodo="y1", y1="y1 = "), "y1"),
])
def test_errores_edo(datos, campo):
    with pytest.raises(CampoObligatorio) as error:
        construir_argumentos_edo(**datos)
    assert error.value.campo == campo and str(error.value)


def test_metodo_edo_desconocido():
    with pytest.raises(ValueError):
        construir_argumentos_edo("y' = y", "euler")


def test_argumentos_sistema():
    assert construir_argumentos_sistema("gauss", [" x + y + z = 6 ", "", "x - y = 0", "2*z = 6"]) == \
        ((["x + y + z = 6", "x - y = 0", "2*z = 6"],), {})
    assert construir_argumentos_sistema("sistema_clasico", ["x + y = 10", "x - y = 2"], "igualacion") == \
        ((["x + y = 10", "x - y = 2"], "igualacion"), {})
    assert construir_argumentos_sistema("sistema_clasico", ["x + y = 10", "x - y = 2"])[0][1] == "reduccion"


@pytest.mark.parametrize("clave,ecuaciones,campo", [
    ("gauss", ["x + y = 1", "x - y"], "ecuacion_2"),
    ("gauss", ["x + y = 1", "", ""], "ecuacion_2"),
    ("gauss", ["", ""], "ecuacion_1"),
    ("sistema_clasico", ["x + y = 1", ""], "ecuacion_2"),
    ("sistema_clasico", ["x + y", "x - y = 2"], "ecuacion_1"),
    ("sistema_clasico", ["x = 1", "y = 2", "z = 3"], "ecuacion_3"),
])
def test_errores_sistema(clave, ecuaciones, campo):
    with pytest.raises(CampoObligatorio) as error:
        construir_argumentos_sistema(clave, ecuaciones)
    assert error.value.campo == campo and str(error.value)


def test_argumentos_matriz_conservan_espacios_y_comas_internas():
    assert construir_argumentos_matriz(2, [[" x + 1 ", "2"], ["1 - 1", "atan2(1, 2)"]]) == \
        (("x + 1, 2\n1 - 1, atan2(1, 2)",), {})
    # Celdas sobrantes (de una dimensión mayor) no se envían
    assert construir_argumentos_matriz(2, [["1", "2", "9"], ["3", "4", "9"], ["9", "9", "9"]])[0] == ("1, 2\n3, 4",)


@pytest.mark.parametrize("celdas,campo", [
    ([["1", ""], ["3", "4"]], "celda_1_2"),
    ([["1", "2"], ["3"]], "celda_2_2"),
    ([["1", "2"], ["3, 5", "4"]], "celda_2_1"),
    ([["1", "2;"], ["3", "4"]], "celda_1_2"),
])
def test_errores_matriz(celdas, campo):
    with pytest.raises(CampoObligatorio) as error:
        construir_argumentos_matriz(2, celdas)
    assert error.value.campo == campo and str(error.value)
    with pytest.raises(ValueError):
        construir_argumentos_matriz(5, celdas)


@pytest.mark.parametrize("metodo,argumentos,valor", [
    ("ecuacion_diferencial", construir_argumentos_edo("y' = 2*x*y", condiciones="y(0) = 1")[0], "[Eq(y, exp(x**2))]"),
    ("sistema_gauss", construir_argumentos_sistema("gauss", ["x + y = 10", "x - y = 2"])[0], "[Eq(x, 6), Eq(y, 4)]"),
    ("sistema_clasico", construir_argumentos_sistema("sistema_clasico", ["x + y = 10", "x - y = 2"], "sustitucion")[0],
     "[Eq(x, 6), Eq(y, 4)]"),
    ("inversa", construir_argumentos_matriz(2, [["1", "2"], ["3", "4"]])[0], "Matrix([[-2, 1], [3/2, -1/2]])"),
    ("determinante", construir_argumentos_matriz(2, [["x + 1", "2"], ["1 - 1", "3"]])[0], "3*x + 3"),
])
def test_los_argumentos_son_los_que_espera_el_motor(core, metodo, argumentos, valor):
    resultado = getattr(core, metodo)(*argumentos)
    assert not resultado.es_error and str(resultado.valor) == valor


# ---------------- 2. Selector por categorías ----------------

@pytest.fixture
def selector(aplicacion_wx):
    dialogo = mostrar(gui.DialogoSelectorOperacion(None))
    yield dialogo
    dialogo.Destroy()


def test_selector_foco_orden_de_tab_y_botones(selector):
    assert wx.Window.FindFocus() is selector.categoria
    assert recorrido_tab(selector) == ["Categoría:", "Operación:", "Buscar:", "Continuar", "Cancelar"]
    assert selector.GetEscapeId() == wx.ID_CANCEL
    assert selector.GetDefaultItem() is selector.FindWindow(wx.ID_OK)
    for control in (selector.categoria, selector.lista, selector.buscar):
        assert isinstance(control.GetPrevSibling(), wx.StaticText)
        assert control.GetPrevSibling().GetLabelText() == control.GetName()
    assert [f.clave for f in selector.visibles] == ["evaluar", "simplificar", "factorizar"]
    assert selector.lista.GetSelection() == 0 and selector.clave == "evaluar"
    # Como en el selector anterior, cada opción dice su nombre y su ejemplo
    assert selector.lista.GetString(0) == gui.tr("Evaluar") + ": " + gui.tr(FORMULARIOS["evaluar"].ejemplo)


@pytest.mark.parametrize("indice,claves", [(1, ["ecuacion", "gauss", "sistema_clasico"]),
                                           (2, ["inversa", "determinante"]),
                                           (4, ["limite", "integrar", "integral_definida", "edo"])])
def test_cambiar_categoria_selecciona_la_primera_sin_mover_el_foco(selector, indice, claves):
    selector.lista.SetSelection(2)
    selector.categoria.SetSelection(indice)
    selector.categoria.GetEventHandler().ProcessEvent(
        wx.CommandEvent(wx.EVT_CHOICE.typeId, selector.categoria.GetId()))
    assert [f.clave for f in selector.visibles] == claves
    assert selector.lista.GetSelection() == 0 and selector.clave == claves[0]
    assert wx.Window.FindFocus() is selector.categoria
    assert gui.tr(FORMULARIOS[claves[0]].ejemplo) in selector.descripcion.GetLabel().replace("\n", " ")


@pytest.mark.parametrize("consulta,incluye", [
    ("limite", "limite"),          # sin tilde
    ("GAUSS", "gauss"),            # sin mayúsculas
    ("y' = 2*x*y", "edo"),          # por el ejemplo
    ("álgebra lineal", "inversa"),  # por la categoría
])
def test_buscar_filtra_en_todas_las_categorias_y_al_vaciar_vuelve_la_categoria(selector, consulta, incluye):
    selector.buscar.SetFocus()
    selector.buscar.SetValue(consulta)
    assert incluye in [f.clave for f in selector.visibles]
    assert selector.lista.GetSelection() == 0
    assert wx.Window.FindFocus() is selector.buscar
    selector.buscar.SetValue("")
    assert [f.clave for f in selector.visibles] == ["evaluar", "simplificar", "factorizar"]


def test_busqueda_sin_resultados_y_categoria_abandona_la_busqueda(selector):
    selector.buscar.SetValue("xyz sin coincidencias")
    assert selector.visibles == () and selector.clave is None
    assert not selector.continuar.IsEnabled()
    assert selector.descripcion.GetLabel() == gui.tr("No hay operaciones que coincidan con la búsqueda.")
    selector._on_continuar(None)  # no cierra sin operación
    assert selector.IsShown()
    selector.categoria.SetSelection(2)
    selector._on_categoria(None)
    assert selector.buscar.GetValue() == "" and selector.continuar.IsEnabled()
    assert [f.clave for f in selector.visibles] == ["inversa", "determinante"]


def test_elegir_operacion(aplicacion_wx):
    padre = wx.Frame(None)
    try:
        def elegir(dialogo):
            dialogo.categoria.SetSelection(1)
            dialogo._on_categoria(None)
            dialogo.lista.SetSelection(1)
            dialogo._on_continuar(None)
        original = gui.DialogoSelectorOperacion.ShowModal
        try:
            gui.DialogoSelectorOperacion.ShowModal = lambda self: modal_nativo(self, lambda: elegir(self))
            assert gui.elegir_operacion(padre) == "gauss"
            gui.DialogoSelectorOperacion.ShowModal = lambda self: wx.ID_CANCEL
            assert gui.elegir_operacion(padre) is None
        finally:
            gui.DialogoSelectorOperacion.ShowModal = original
    finally:
        padre.Destroy()


def modal_nativo(dialogo, accion):
    """Como modal(), con el ShowModal de wx (aquí la clase lo tiene sustituido)."""
    errores = []

    def iniciar():
        try:
            accion()
        except Exception as error:
            errores.append(error)
            dialogo.EndModal(wx.ID_CANCEL)

    wx.CallAfter(iniciar)
    timer = wx.CallLater(5000, lambda: dialogo.EndModal(wx.ID_CANCEL))
    try:
        resultado = wx.Dialog.ShowModal(dialogo)
    finally:
        timer.Stop()
    if errores:
        raise errores[0]
    return resultado


# ---------------- 3. Diálogos de la Entrega D ----------------

def aceptar(dialogo, mensajes):
    """Pulsa Calcular; devuelve True si el diálogo terminó (EndModal sin modal: se registra)."""
    terminado = []
    dialogo.EndModal = lambda codigo: terminado.append(codigo)
    dialogo._aceptar(None)
    return terminado == [wx.ID_OK]


@pytest.fixture
def mensajes(monkeypatch):
    lista = []
    monkeypatch.setattr(wx, "MessageBox", lambda texto, *a, **k: lista.append(texto))
    return lista


def test_dialogo_edo_campo_y1_solo_con_su_metodo(aplicacion_wx, mensajes):
    dialogo = mostrar(DialogoEDO(None, "edo"))
    try:
        assert wx.Window.FindFocus() is dialogo.campos["ecuacion"]
        assert not dialogo.campo_y1.IsShown() and not dialogo.campo_y1.IsEnabled()
        assert "Solución conocida y1 (ej: exp(x)):" not in recorrido_tab(dialogo)
        assert dialogo.metodo.GetStrings() == ["Automático", "Transformada de Laplace", "Serie de potencias",
                                               "Solución conocida y1"]
        dialogo.campos["ecuacion"].SetFocus()
        dialogo.metodo.SetSelection(3)
        dialogo.metodo.GetEventHandler().ProcessEvent(wx.CommandEvent(wx.EVT_CHOICE.typeId, dialogo.metodo.GetId()))
        assert dialogo.campo_y1.IsShown() and dialogo.campo_y1.IsEnabled()
        assert wx.Window.FindFocus() is dialogo.campos["ecuacion"]  # mostrar y1 no roba el foco
        assert recorrido_tab(dialogo)[:4] == ["Ecuación diferencial:", "Método:", "Solución conocida y1 (ej: exp(x)):",
                                             "Condiciones iniciales, opcional (ej: y(0) = 1, y'(0) = 0):"]
        for campo in dialogo.campos.values():
            assert campo._menu_matematico
            assert campo.GetPrevSibling().GetLabel() == campo.GetName()
        # Sin y1: aviso, foco en y1 y el diálogo sigue abierto
        dialogo.campos["ecuacion"].SetValue("y'' - 2*y' + y = 0")
        assert not aceptar(dialogo, mensajes)
        assert len(mensajes) == 1 and mensajes[0].startswith("Solución conocida y1")
        assert wx.Window.FindFocus() is dialogo.campo_y1 and dialogo.argumentos is None
        dialogo.campo_y1.SetValue("exp(x)")
        dialogo.campos["condiciones"].SetValue("y(0) = 1, y'(0) = 2")
        assert aceptar(dialogo, mensajes)
        assert dialogo.argumentos == ("y'' - 2*y' + y = 0, y(0) = 1, y'(0) = 2, y1 = exp(x)",)
        assert dialogo.obtener_valores() == {"ecuacion": "y'' - 2*y' + y = 0", "y1": "exp(x)",
                                             "condiciones": "y(0) = 1, y'(0) = 2", "metodo": 3}
    finally:
        dialogo.Destroy()


def test_dialogo_edo_restaura_los_valores(aplicacion_wx):
    valores = {"ecuacion": "y' = (", "y1": "", "condiciones": " y(0) = 1 ", "metodo": 1}
    dialogo = DialogoEDO(None, "edo", valores)
    try:
        assert dialogo.obtener_valores() == valores
        assert not dialogo.campo_y1.IsShown()
    finally:
        dialogo.Destroy()


def test_catalogo_inserta_en_el_ultimo_campo_matematico(aplicacion_wx, monkeypatch):
    dialogo = mostrar(DialogoEDO(None, "edo"))
    enviados = []
    monkeypatch.setattr(dialogos_constructores, "solicitar_expresion",
                        lambda padre, tipo, inicial: enviados.append((tipo, inicial)) or "exp(x)")
    try:
        assert dialogo.campo_destino() is dialogo.campos["ecuacion"]
        condiciones = dialogo.campos["condiciones"]
        condiciones.SetFocus()
        wx.Yield()
        condiciones.SetValue("y(0) = ")
        condiciones.SetInsertionPointEnd()
        dialogo.boton_catalogo.SetFocus()  # al pulsar el botón, el foco está en él
        wx.Yield()
        dialogo.boton_catalogo.GetEventHandler().ProcessEvent(
            wx.CommandEvent(wx.EVT_BUTTON.typeId, dialogo.boton_catalogo.GetId()))
        assert enviados == [("catalogo", "")]
        assert condiciones.GetValue() == "y(0) = exp(x)" and dialogo.campos["ecuacion"].GetValue() == ""
        assert wx.Window.FindFocus() is condiciones
    finally:
        dialogo.Destroy()


def test_dialogo_gauss_crea_ecuaciones_y_conserva_el_texto(aplicacion_wx, mensajes):
    dialogo = mostrar(DialogoSistema(None, "gauss"))
    try:
        assert dialogo.selector.GetStrings() == ["2", "3", "4", "5", "6"] and dialogo.cantidad == 3
        assert list(dialogo.campos) == ["ecuacion_1", "ecuacion_2", "ecuacion_3"]
        assert wx.Window.FindFocus() is dialogo.campos["ecuacion_1"]
        dialogo.campos["ecuacion_1"].SetValue("x + y + z = 6")
        dialogo.campos["ecuacion_3"].SetValue("2*z = 6")
        dialogo.selector.SetSelection(0)
        dialogo.selector.GetEventHandler().ProcessEvent(
            wx.CommandEvent(wx.EVT_CHOICE.typeId, dialogo.selector.GetId()))
        assert list(dialogo.campos) == ["ecuacion_1", "ecuacion_2"]
        dialogo.selector.SetSelection(4)
        dialogo.cambiar_cantidad(dialogo.cantidad)
        assert list(dialogo.campos) == [f"ecuacion_{n}" for n in range(1, 7)]
        assert dialogo.campos["ecuacion_1"].GetValue() == "x + y + z = 6"
        assert dialogo.campos["ecuacion_3"].GetValue() == "2*z = 6"  # vuelve el texto del campo quitado
        for numero, campo in enumerate(dialogo.campos.values(), 1):
            assert campo.GetName() == f"Ecuación {numero}:" and campo._menu_matematico
            assert campo.GetPrevSibling().GetLabel() == campo.GetName()
        dialogo.selector.SetFocus()
        assert recorrido_tab(dialogo)[:8] == ["Cantidad de ecuaciones:"] + [f"Ecuación {n}:" for n in range(1, 7)] \
            + ["Insertar expresión..."]
        dialogo.campos["ecuacion_2"].SetValue("x - y")
        assert not aceptar(dialogo, mensajes)
        assert mensajes[-1].startswith("Ecuación 2:") and wx.Window.FindFocus() is dialogo.campos["ecuacion_2"]
        dialogo.campos["ecuacion_2"].SetValue("x - y = 0")
        assert aceptar(dialogo, mensajes)
        assert dialogo.argumentos == (["x + y + z = 6", "x - y = 0", "2*z = 6"],)
        valores = dialogo.obtener_valores()
        assert valores["cantidad"] == 4 and valores["ecuacion_3"] == "2*z = 6" and len(valores) == 7
    finally:
        dialogo.Destroy()
    recuperado = DialogoSistema(None, "gauss", valores)
    try:
        assert recuperado.obtener_valores() == valores
    finally:
        recuperado.Destroy()


def test_dialogo_sistema_clasico(aplicacion_wx, mensajes):
    dialogo = DialogoSistema(None, "sistema_clasico")
    try:
        assert dialogo.selector.GetStrings() == [gui.tr(n) for n in OPERACION["sistema_clasico"].variantes.values()]
        assert dialogo.selector.GetStringSelection() == "Reducción"
        assert list(dialogo.campos) == ["ecuacion_1", "ecuacion_2"]
        dialogo.campos["ecuacion_1"].SetValue("x + y = 10")
        assert not aceptar(dialogo, mensajes)
        dialogo.campos["ecuacion_2"].SetValue("x - y = 2")
        dialogo.selector.SetSelection(1)
        assert aceptar(dialogo, mensajes)
        assert dialogo.argumentos == (["x + y = 10", "x - y = 2"], "igualacion")
        assert dialogo.obtener_valores() == {"ecuacion_1": "x + y = 10", "ecuacion_2": "x - y = 2", "metodo": 1}
    finally:
        dialogo.Destroy()


@pytest.fixture
def matriz(aplicacion_wx):
    dialogo = mostrar(DialogoMatriz(None, "determinante"))
    yield dialogo
    dialogo.Destroy()


def test_dialogo_matriz_celdas_con_nombre_y_dimension(matriz, mensajes):
    assert matriz.selector.GetStrings() == ["2x2", "3x3", "4x4"] and matriz.dimension == 2
    assert wx.Window.FindFocus() is matriz.campos["celda_1_1"]
    assert [c.GetName() for c in matriz.campos.values()] == [
        "Fila 1, columna 1:", "Fila 1, columna 2:", "Fila 2, columna 1:", "Fila 2, columna 2:"]
    for campo in matriz.campos.values():
        assert campo.GetPrevSibling().GetLabel() == campo.GetName() and campo._menu_matematico
    assert recorrido_tab(matriz)[:5] == ["Fila 1, columna 1:", "Fila 1, columna 2:", "Fila 2, columna 1:",
                                         "Fila 2, columna 2:", "Insertar expresión..."]
    for clave, valor in {"celda_1_1": "x + 1", "celda_1_2": "2", "celda_2_1": "1 - 1"}.items():
        matriz.campos[clave].SetValue(valor)
    assert not aceptar(matriz, mensajes)
    assert mensajes[-1].startswith("Fila 2, columna 2:") and wx.Window.FindFocus() is matriz.campos["celda_2_2"]
    matriz.campos["celda_2_2"].SetValue("3")
    assert aceptar(matriz, mensajes) and matriz.argumentos == ("x + 1, 2\n1 - 1, 3",)
    matriz.selector.SetSelection(2)
    matriz.selector.GetEventHandler().ProcessEvent(wx.CommandEvent(wx.EVT_CHOICE.typeId, matriz.selector.GetId()))
    assert len(matriz.campos) == 16 and matriz.campos["celda_1_1"].GetValue() == "x + 1"
    assert matriz.campos["celda_4_4"].GetName() == "Fila 4, columna 4:"
    matriz.campos["celda_4_4"].SetValue("9")
    matriz.selector.SetSelection(0)
    matriz.cambiar_dimension(2)
    matriz.selector.SetSelection(2)
    matriz.cambiar_dimension(4)
    assert matriz.campos["celda_4_4"].GetValue() == "9"  # se conserva lo escrito fuera de la vista


def test_dialogo_matriz_ctrl_flechas(matriz):
    for campo in matriz.campos.values():
        campo.SetValue("ab cd")
    c11, c12, c21, c22 = (matriz.campos[f"celda_{i}_{j}"] for i in (1, 2) for j in (1, 2))

    def pulsar(campo, codigo, ctrl=True):
        evento = tecla(codigo, ctrl)
        matriz._on_tecla_celda(evento, *map(int, next(k for k, v in matriz.campos.items() if v is campo)[6:].split("_")))
        wx.Yield()
        return evento

    c11.SetFocus()
    assert not pulsar(c11, wx.WXK_DOWN).GetSkipped() and wx.Window.FindFocus() is c21
    assert not pulsar(c21, wx.WXK_DOWN).GetSkipped() and wx.Window.FindFocus() is c21  # borde: no se mueve
    assert not pulsar(c21, wx.WXK_UP).GetSkipped() and wx.Window.FindFocus() is c11
    c11.SetInsertionPoint(2)
    assert pulsar(c11, wx.WXK_RIGHT).GetSkipped() and wx.Window.FindFocus() is c11  # dentro del texto: palabra
    c11.SetInsertionPointEnd()
    assert not pulsar(c11, wx.WXK_RIGHT).GetSkipped() and wx.Window.FindFocus() is c12
    c12.SetInsertionPoint(0)
    assert not pulsar(c12, wx.WXK_LEFT).GetSkipped() and wx.Window.FindFocus() is c11
    # Sin Ctrl, Tab y las flechas solas siguen su curso
    for codigo, ctrl in ((wx.WXK_DOWN, False), (wx.WXK_TAB, False), (wx.WXK_LEFT, False), (ord("A"), True)):
        assert pulsar(c11, codigo, ctrl).GetSkipped()
    assert c22.GetValue() == "ab cd"


# ---------------- 4. Despacho y progreso ----------------

@pytest.mark.parametrize("clave,clase", [("edo", DialogoEDO), ("gauss", DialogoSistema),
                                         ("sistema_clasico", DialogoSistema), ("inversa", DialogoMatriz),
                                         ("determinante", DialogoMatriz), ("derivar", gui.DialogoCalculo)])
def test_crear_dialogo_segun_el_formulario(aplicacion_wx, clave, clase):
    dialogo = gui.crear_dialogo(None, clave)
    try:
        assert type(dialogo) is clase and dialogo.clave == clave and dialogo.argumentos is None
    finally:
        dialogo.Destroy()


@pytest.mark.parametrize("clave,argumentos,esperado", [
    ("sistema_clasico", (["x + y = 10", "x - y = 2"], "igualacion"), "el sistema por igualación"),
    ("gauss", (["x = 1", "y = 2"],), "el sistema por Gauss-Jordan"),
    ("edo", ("y' = y",), "la ecuación diferencial"),
    ("derivada_n", ("x^4", "x", 3), "la derivada de orden 3"),
    ("inversa", ("1, 2\n3, 4",), "la matriz inversa"),
])
def test_descripcion_del_progreso(clave, argumentos, esperado):
    assert gui.descripcion_progreso(OPERACION[clave], argumentos) == esperado


def test_descripcion_del_progreso_sin_un_dato_no_falla():
    # Sin el orden, «la derivada de orden {orden}» no se puede rellenar: se usa el nombre
    assert gui.descripcion_progreso(OPERACION["derivada_n"], ()) == "Derivada de orden N"


# ---------------- Recuperación tras error en el proceso separado ----------------

CASOS_RECUPERACION = [
    ("edo", {"ecuacion": "y' = (", "y1": "", "condiciones": "y(0) = 1", "metodo": 0},
     {"ecuacion": "y' = 2*x*y"}, "[Eq(y, exp(x**2))]"),
    ("gauss", {"ecuacion_1": "x+y=1=2", "ecuacion_2": "x-y=0", "cantidad": 0},
     {"ecuacion_1": "x + y = 10", "ecuacion_2": "x - y = 2"}, "[Eq(x, 6), Eq(y, 4)]"),
    ("sistema_clasico", {"ecuacion_1": "x+y=1=2", "ecuacion_2": "x - y = 2", "metodo": 1},
     {"ecuacion_1": "x + y = 10"}, "[Eq(x, 6), Eq(y, 4)]"),
    ("inversa", {"celda_1_1": "1", "celda_1_2": "2", "celda_2_1": "2", "celda_2_2": "4", "dimension": 0},
     {"celda_2_1": "3"}, "Matrix([[-2, 1], [3/2, -1/2]])"),
    ("determinante", {"celda_1_1": "1", "celda_1_2": "(", "celda_2_1": "3", "celda_2_2": "4", "dimension": 0},
     {"celda_1_2": "2"}, "-2"),
]


@pytest.mark.parametrize("clave,valores,correccion,esperado", CASOS_RECUPERACION)
@pytest.mark.parametrize("cancelar", [False, True])
def test_error_del_proceso_recupera_el_formulario(aplicacion_wx, proceso, monkeypatch, clave, valores,
                                                  correccion, esperado, cancelar):
    padre = VentanaPrueba(proceso)
    clase = getattr(gui, gui.CLASES_DIALOGO[FORMULARIOS[clave].dialogo])
    formularios, mensajes, errores, timers = [], [], [], []

    class Selector:
        clave = None

        def __init__(self, *a):
            Selector.clave = clave

        def ShowModal(self):
            return wx.ID_OK

        def Destroy(self):
            pass

    monkeypatch.setattr(gui, "DialogoSelectorOperacion", Selector)
    monkeypatch.setattr(wx, "MessageBox", lambda texto, *a, **k: mensajes.append(texto))

    def crear(parent, operacion, anteriores=None):
        dialogo = clase(parent, operacion, anteriores)
        vuelta = len(formularios)
        formularios.append(anteriores)

        def actuar():
            try:
                if vuelta == 0:
                    # Primera vez: la dimensión, cantidad o método primero, después los textos
                    for nombre in ("cantidad", "dimension", "metodo"):
                        if nombre in valores:
                            dialogo.selectores[nombre].SetSelection(valores[nombre])
                    if "cantidad" in valores:
                        dialogo.cambiar_cantidad(dialogo.cantidad)
                    if "dimension" in valores:
                        dialogo.cambiar_dimension(dialogo.dimension)
                    if clave == "edo":
                        dialogo._mostrar_y1()
                    for nombre, campo in dialogo.campos.items():
                        campo.SetValue(valores[nombre])
                else:
                    assert len(padre.envios) == 1  # sin reenvíos automáticos
                    assert dialogo.obtener_valores() == valores  # copia literal recuperada
                    if cancelar:
                        dialogo.EndModal(wx.ID_CANCEL)
                        return
                    for nombre, texto in correccion.items():
                        dialogo.campos[nombre].SetValue(texto)
                dialogo._aceptar(None)
            except Exception as error:
                errores.append(error)
                dialogo.EndModal(wx.ID_CANCEL)

        wx.CallAfter(actuar)
        timers.append(wx.CallLater(8000, lambda: dialogo.EndModal(wx.ID_CANCEL) if dialogo and dialogo.IsModal()
                                   else None))
        return dialogo

    monkeypatch.setattr(gui, clase.__name__, crear)
    try:
        assert modal(padre, lambda: gui.iniciar_calculo_guiado(padre)) == (wx.ID_CANCEL if cancelar else wx.ID_OK)
        assert not errores
        assert formularios == [None, valores]
        assert len(mensajes) == 1
        assert len(padre.envios) == (1 if cancelar else 2)
        if cancelar:
            assert padre.resultados == []
        else:
            resultado, = padre.resultados
            assert not resultado.es_error and resultado.operacion == clave
            assert str(resultado.valor) == esperado
            assert padre.focos == [(padre.output_text, 0)]
    finally:
        for timer in timers:
            timer.Stop()
        if padre._calculo_actual is not None:
            padre._calculo_actual = None
            proceso.cancelar()
        padre._cerrar_progreso()
        padre.Destroy()


# ---------------- 5. Inglés ----------------

def test_selector_y_dialogos_en_ingles(aplicacion_wx):
    anterior = i18n.idioma_actual()
    i18n.establecer_idioma("en")
    dialogos = []
    try:
        selector = gui.DialogoSelectorOperacion(None)
        dialogos.append(selector)
        assert selector.categoria.GetStrings() == ["Arithmetic and expressions", "Equations and systems",
                                                   "Matrices and linear algebra", "Differential calculus",
                                                   "Limits, integrals and ODEs"]
        assert [selector.categoria.GetName(), selector.lista.GetName(), selector.buscar.GetName()] == \
            ["Category:", "Operation:", "Search:"]
        assert selector.continuar.GetLabel() == "Continue"
        selector.buscar.SetValue("differential")
        assert "edo" in [f.clave for f in selector.visibles]
        edo = DialogoEDO(None, "edo")
        dialogos.append(edo)
        assert edo.metodo.GetStrings() == ["Automatic", "Laplace transform", "Power series", "Known solution y1"]
        assert edo.campos["ecuacion"].GetName() == "Differential equation:"
        sistema = DialogoSistema(None, "gauss")
        dialogos.append(sistema)
        assert sistema.campos["ecuacion_2"].GetName() == "Equation 2:"
        assert sistema.GetTitle() == "System of equations (Gauss-Jordan)"
        matriz = DialogoMatriz(None, "inversa")
        dialogos.append(matriz)
        assert matriz.campos["celda_2_1"].GetName() == "Row 2, column 1:"
        with pytest.raises(CampoObligatorio) as error:
            construir_argumentos_sistema("gauss", ["x + y = 1", "x - y"])
        assert str(error.value) == "Equation 2 needs an = sign (e.g. x + y = 10)."
        assert gui.descripcion_progreso(OPERACION["sistema_clasico"], ([], "sustitucion")) == \
            "the system by substitution"
    finally:
        for dialogo in dialogos:
            dialogo.Destroy()
        i18n.establecer_idioma(anterior)
