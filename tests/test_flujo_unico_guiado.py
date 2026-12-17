"""
Flujo único: los menús y atajos de las operaciones usan los formularios guiados.

- precarga(): la entrada principal en el primer campo del formulario y el foco en el
  dato que falta (función pura, sin wx).
- Los diálogos reales (estándar, EDO, sistema) se abren precargados y con ese foco.
- Desde la ventana principal: si no falta ningún dato se calcula directamente; si falta,
  se abre el formulario de esa operación (sin el selector), Calcular envía los datos,
  un error vuelve a abrirlo con lo escrito y Cancelar devuelve el foco a la entrada.
- Los atajos del registro siguen en sus opciones de menú y llevan a su operación.

Controles wx reales y una ventana principal real (con la configuración y el historial
en una carpeta temporal). No certifican lo que anuncian NVDA o JAWS.
"""
import os

import pytest
import wx

import main
from interfaz import interfaz_guiada as gui
from interfaz.dialogos_guiados_avanzados import DialogoEDO, DialogoMatriz, DialogoSistema
from interfaz.formularios_guiados import CANTIDADES_ECUACIONES, FORMULARIOS, METODOS_SISTEMA, precarga
from nucleo import i18n
from nucleo.puente import REGISTRO, ResultadoOperacion
from test_dialogos_constructores import aplicacion_wx  # noqa: F401 (fixture)


@pytest.fixture(autouse=True)
def idioma_origen():
    i18n.establecer_idioma("es")
    yield
    i18n.establecer_idioma("es")


# ---------------- 1. precarga() ----------------

@pytest.mark.parametrize("clave,texto,variables,valores,foco", [
    # Falta un dato: la variable ya viene escrita y el foco va a ese dato
    ("taylor", "exp(t)", ("t",), {"expresion": "exp(t)", "variable": "t"}, "orden"),
    ("limite", "sin(x)/x", ("x",), {"expresion": "sin(x)/x", "variable": "x"}, "tendencia"),
    ("tangente", "x^3 - 2*x", ("x",), {"expresion": "x^3 - 2*x", "variable": "x"}, "punto"),
    ("integral_definida", "x^2", ("x",), {"expresion": "x^2", "variable": "x"}, "inferior"),
    ("derivada_n", "x^5", ("x",), {"expresion": "x^5", "variable": "x"}, "orden"),
    # Hay que elegir la variable: el foco va a Variable
    ("derivar", "x*y", ("x", "y"), {"expresion": "x*y"}, "variable"),
    ("limite", "x*y", ("x", "y"), {"expresion": "x*y"}, "variable"),
    ("integrar", "5", (), {"expresion": "5"}, "variable"),
    # Sin campo de variable: solo la expresión, foco de siempre
    ("ecuacion", "2*x = 4", (), {"expresion": "2*x = 4"}, None),
    ("edo", "y' = y", (), {"ecuacion": "y' = y"}, None),
])
def test_precarga_formularios(clave, texto, variables, valores, foco):
    assert precarga(clave, texto, variables) == (valores, foco)


@pytest.mark.parametrize("clave", list(FORMULARIOS))
def test_precarga_con_la_entrada_vacia_no_rellena_nada(clave):
    valores, foco = precarga(clave, "   ")
    assert foco is None
    assert valores == {}


def test_precarga_conserva_el_texto_literal():
    """Sin normalizar: ni espacios internos, ni mayúsculas, ni símbolos."""
    valores, _ = precarga("taylor", "  Sin( x )  +  1 ", ("x",))
    assert valores["expresion"] == "Sin( x )  +  1"


def test_precarga_sistema_de_gauss():
    valores, foco = precarga("gauss", "x + y = 2\n\n  x - y = 0  ")
    assert valores == {"cantidad": CANTIDADES_ECUACIONES.index(3),
                       "ecuacion_1": "x + y = 2", "ecuacion_2": "x - y = 0"}
    assert foco == "ecuacion_3"
    # Una línea: la primera ecuación, y el foco en la segunda
    assert precarga("gauss", "x + y = 2") == ({"cantidad": CANTIDADES_ECUACIONES.index(3),
                                               "ecuacion_1": "x + y = 2"}, "ecuacion_2")
    # Más de 6 líneas: las 6 primeras (el máximo del formulario)
    valores, foco = precarga("gauss", "\n".join(f"x{i} = {i}" for i in range(8)))
    assert valores["cantidad"] == CANTIDADES_ECUACIONES.index(6) and "ecuacion_7" not in valores
    assert foco is None


def test_precarga_sistema_clasico_con_el_metodo_del_submenu():
    valores, foco = precarga("sistema_clasico", "x + y = 10", (), "igualacion")
    assert valores == {"metodo": list(METODOS_SISTEMA).index("igualacion"), "ecuacion_1": "x + y = 10"}
    assert foco == "ecuacion_2"
    assert precarga("sistema_clasico", "", (), "sustitucion") == (
        {"metodo": list(METODOS_SISTEMA).index("sustitucion")}, None)


@pytest.mark.parametrize("clave", ["inversa", "determinante"])
def test_precarga_matriz_no_inventa_celdas(clave):
    assert precarga(clave, "1 2\n3 4") == ({}, None)


# ---------------- 2. Diálogos reales precargados ----------------

@pytest.fixture
def dialogos(aplicacion_wx):  # noqa: F811
    creados = []

    def crear(clave, texto, variables=(), variante=None):
        valores, foco = precarga(clave, texto, variables, variante)
        dlg = gui.crear_dialogo(None, clave, valores or None)
        creados.append(dlg)
        dlg.Show()
        gui.enfocar(dlg, foco)
        wx.Yield()
        return dlg

    yield crear
    for dlg in creados:
        if dlg:
            dlg.Destroy()
    wx.Yield()


def test_taylor_precargado_con_foco_en_el_orden(dialogos):
    dlg = dialogos("taylor", "exp(x)", ("x",))
    assert isinstance(dlg, gui.DialogoCalculo)
    assert dlg.obtener_valores() == {"expresion": "exp(x)", "variable": "x", "orden": "3", "punto": "0"}
    assert wx.Window.FindFocus() is dlg.campos["orden"]
    assert dlg.campos["orden"].GetSelection() == (0, 1)  # seleccionado: se reemplaza al escribir


def test_limite_precargado_conserva_la_direccion_por_defecto(dialogos):
    dlg = dialogos("limite", "sin(t)/t", ("t",))
    valores = dlg.obtener_valores()
    assert (valores["expresion"], valores["variable"], valores["tendencia"], valores["direccion"]) == \
        ("sin(t)/t", "t", "", 0)
    assert wx.Window.FindFocus() is dlg.campos["tendencia"]


def test_variable_ambigua_queda_enfocada_y_seleccionada(dialogos):
    dlg = dialogos("derivar", "x*y^2", ("x", "y"))
    assert wx.Window.FindFocus() is dlg.campos["variable"]
    assert dlg.campos["variable"].GetStringSelection() == "x"


def test_formulario_vacio_enfoca_el_primer_campo(dialogos):
    dlg = dialogos("taylor", "")
    assert dlg.campos["expresion"].GetValue() == ""
    assert wx.Window.FindFocus() is dlg.campos["expresion"]


def test_edo_precargada(dialogos):
    dlg = dialogos("edo", "y'' + y = 0")
    assert isinstance(dlg, DialogoEDO)
    assert dlg.campos["ecuacion"].GetValue() == "y'' + y = 0"
    assert wx.Window.FindFocus() is dlg.campos["ecuacion"]


def test_sistema_precargado_crea_los_campos_y_enfoca_el_vacio(dialogos):
    dlg = dialogos("gauss", "x + y + z = 6\nx - y = 0")
    assert isinstance(dlg, DialogoSistema) and dlg.cantidad == 3
    assert [dlg.campos[f"ecuacion_{n}"].GetValue() for n in (1, 2, 3)] == ["x + y + z = 6", "x - y = 0", ""]
    assert wx.Window.FindFocus() is dlg.campos["ecuacion_3"]


def test_sistema_clasico_con_su_metodo(dialogos):
    dlg = dialogos("sistema_clasico", "", (), "igualacion")
    assert list(METODOS_SISTEMA)[dlg.selector.GetSelection()] == "igualacion"
    assert wx.Window.FindFocus() is dlg.campos["ecuacion_1"]


def test_matriz_se_abre_vacia(dialogos):
    dlg = dialogos("determinante", "")
    assert isinstance(dlg, DialogoMatriz)
    assert wx.Window.FindFocus() is dlg.campos["celda_1_1"]


# ---------------- 3. Desde la ventana principal ----------------

@pytest.fixture(scope="module")
def ventana(aplicacion_wx, tmp_path_factory):  # noqa: F811
    anterior = os.environ.get("APPDATA")
    os.environ["APPDATA"] = str(tmp_path_factory.mktemp("appdata"))
    i18n.establecer_idioma("es")
    frame = main.CalculadoraAccesible()
    frame.Show()
    wx.Yield()
    yield frame
    frame.Close(force=True)
    frame.Destroy()
    wx.Yield()
    if anterior is None:
        os.environ.pop("APPDATA", None)
    else:
        os.environ["APPDATA"] = anterior


@pytest.fixture
def frame(ventana, monkeypatch):
    """Ventana sin cálculo en curso; _ejecutar se registra en lugar de calcular."""
    ventana._calculo_actual = None
    ventana.input_text.SetValue("")
    ventana.output_text.SetValue("")
    ventana.input_text.SetFocus()
    wx.Yield()
    ventana.envios = []
    monkeypatch.setattr(ventana, "_ejecutar",
                        lambda metodo, args, descripcion, al_finalizar=None:
                        ventana.envios.append((metodo, args, descripcion, al_finalizar)))
    yield ventana


def formulario_abierto():
    return next((v for v in wx.GetTopLevelWindows() if isinstance(v, wx.Dialog) and v.IsModal()), None)


def con_formulario(accion):
    """Ejecuta accion(dlg) con el formulario modal abierto (lo cierra a la fuerza si no lo hace)."""
    visto = {}

    def dentro():
        dlg = formulario_abierto()
        visto["dlg"] = dlg is not None
        if dlg is None:
            return
        visto["valores"] = dlg.obtener_valores()
        visto["foco"] = next((c for c, control in dlg.campos.items() if control is wx.Window.FindFocus()), None)
        visto["clase"] = type(dlg).__name__
        wx.CallLater(5000, lambda: dlg and dlg.IsModal() and dlg.EndModal(-1))
        accion(dlg)

    wx.CallLater(50, dentro)
    return visto


def pulsar(boton):
    evento = wx.CommandEvent(wx.wxEVT_BUTTON, boton.GetId())
    evento.SetEventObject(boton)
    boton.GetEventHandler().ProcessEvent(evento)


def calcular(dlg, **cambios):
    for campo, valor in cambios.items():
        dlg.campos[campo].SetValue(valor)
    pulsar(wx.Window.FindWindowById(wx.ID_OK, dlg))


def cancelar(dlg):
    pulsar(wx.Window.FindWindowById(wx.ID_CANCEL, dlg))


def test_directo_no_abre_ningun_formulario(frame):
    frame.input_text.SetValue("x^2-9")
    frame.on_operacion("factorizar")
    assert [e[:3] for e in frame.envios] == [("factorizar", ("x^2-9",), "la factorización")]
    assert frame.envios[0][3] is None  # cálculo libre: el error se muestra como siempre
    assert formulario_abierto() is None


def test_taylor_abre_su_formulario_precargado_y_calcula(frame):
    frame.input_text.SetValue("exp(x)")
    visto = con_formulario(lambda dlg: calcular(dlg, orden="4", punto="1"))
    frame.on_operacion("taylor")
    assert visto["dlg"] and visto["clase"] == "DialogoCalculo"
    assert visto["valores"] == {"expresion": "exp(x)", "variable": "x", "orden": "3", "punto": "0"}
    assert visto["foco"] == "orden"
    [(metodo, args, descripcion, al_finalizar)] = frame.envios
    assert (metodo, args, descripcion) == ("taylor", ("exp(x)", "x", 4, "1"), "el polinomio de Taylor de orden 4")
    assert al_finalizar is not None  # flujo guiado: con recuperación tras un error


def test_cancelar_el_formulario_no_calcula_y_devuelve_el_foco(frame):
    frame.input_text.SetValue("sin(x)/x")
    con_formulario(cancelar)
    frame.on_operacion("limite")
    assert frame.envios == []
    assert wx.Window.FindFocus() is frame.input_text
    assert frame.input_text.GetValue() == "sin(x)/x"  # la entrada no cambia


def test_error_reabre_el_formulario_con_lo_escrito(frame, monkeypatch):
    mensajes = []
    monkeypatch.setattr(wx, "MessageBox", lambda texto, *a, **k: mensajes.append(texto) or wx.OK)
    frame.input_text.SetValue("1/x")
    con_formulario(lambda dlg: calcular(dlg, inferior="-1", superior="1"))
    frame.on_operacion("integral_definida")
    [(_, args, _, al_finalizar)] = frame.envios
    assert args == ("1/x", "x", "-1", "1")

    # El motor devuelve un error: se avisa y el formulario vuelve con los valores literales
    visto = con_formulario(cancelar)
    al_finalizar(ResultadoOperacion("integral_definida", "1/x", "La integral diverge", es_error=True))
    assert mensajes == ["La integral diverge"]
    assert visto["dlg"] and visto["valores"] == {"expresion": "1/x", "variable": "x",
                                                 "inferior": "-1", "superior": "1"}
    assert len(frame.envios) == 1  # Cancelar no recalcula
    assert wx.Window.FindFocus() is frame.input_text


def test_error_corregido_en_el_formulario_recuperado(frame, monkeypatch):
    monkeypatch.setattr(wx, "MessageBox", lambda *a, **k: wx.OK)
    frame.input_text.SetValue("x^2")
    con_formulario(lambda dlg: calcular(dlg, punto="a+"))
    frame.on_operacion("tangente")
    al_finalizar = frame.envios[0][3]
    con_formulario(lambda dlg: calcular(dlg, punto="2"))
    al_finalizar(ResultadoOperacion("tangente", "x^2", "Punto no válido", es_error=True))
    assert [e[1] for e in frame.envios] == [("x^2", "x", "a+"), ("x^2", "x", "2")]


def test_variable_ambigua_se_elige_en_el_formulario(frame):
    frame.input_text.SetValue("x*y^2")
    visto = con_formulario(lambda dlg: calcular(dlg, variable="y"))
    frame.on_operacion("derivar")
    assert visto["foco"] == "variable"
    assert [e[:3] for e in frame.envios] == [("derivar", ("x*y^2", "y"), "la derivada")]


def test_entrada_vacia_abre_el_dialogo_avanzado(frame):
    visto = con_formulario(cancelar)
    frame.on_operacion("gauss")
    assert visto["clase"] == "DialogoSistema" and visto["foco"] == "ecuacion_1"
    assert frame.envios == [] and wx.Window.FindFocus() is frame.input_text


def test_ctrl_enter_sigue_siendo_el_editor_libre(frame):
    frame.input_text.SetValue("2+3*4")
    frame.on_evaluar_inteligente(None)
    assert [e[:3] for e in frame.envios] == [("evaluar", ("2+3*4",), "la evaluación")]
    assert formulario_abierto() is None


# ---------------- 4. Atajos conservados ----------------

def items_de_menu(frame):
    def items(menu):
        for item in menu.GetMenuItems():
            yield item
            if item.IsSubMenu():
                yield from items(item.GetSubMenu())
    barra = frame.GetMenuBar()
    for n in range(barra.GetMenuCount()):
        yield from items(barra.GetMenu(n))


@pytest.mark.parametrize("op", [op for op in REGISTRO if op.atajo], ids=lambda op: op.clave)
def test_cada_atajo_lleva_a_su_operacion(frame, monkeypatch, op):
    entrada = wx.AcceleratorEntry()
    assert entrada.FromString(op.atajo)
    item = next(i for i in items_de_menu(frame)
                if i.GetAccel() is not None
                and (i.GetAccel().GetFlags(), i.GetAccel().GetKeyCode()) == (entrada.GetFlags(), entrada.GetKeyCode()))
    assert item.GetItemLabelText() == wx.Control.RemoveMnemonics(i18n.tr(op.etiqueta))
    llamadas = []
    monkeypatch.setattr(frame, "on_operacion", lambda clave, variante=None: llamadas.append(clave))
    evento = wx.CommandEvent(wx.wxEVT_MENU, item.GetId())
    evento.SetEventObject(frame)
    frame.GetEventHandler().ProcessEvent(evento)
    assert llamadas == [op.clave]
