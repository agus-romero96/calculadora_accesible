"""
Diálogo «Opciones e idioma» (interfaz/dialogo_opciones.py) y barra de menús simplificada.

Controles wx reales y una ventana principal real (con su proceso de cálculo), con la
configuración y el historial en una carpeta temporal. No certifican lo que anuncian
NVDA o JAWS (eso sigue pendiente en docs/ACCESIBILIDAD_GUIADA.md).
"""
import os

import pytest
import wx

import main
from interfaz.dialogo_opciones import DialogoOpciones
from nucleo import configuracion, i18n
from nucleo.puente import ResultadoOperacion
from test_dialogos_constructores import aplicacion_wx  # noqa: F401 (fixture)
from test_entrega_d_guiada import recorrido_tab

ORDEN_TAB = ["Idioma / Language", "Mostrar el paso a paso en los resultados",
             "Buscar actualizaciones al iniciar", "Aceptar", "Cancelar"]
BARRA = ["&Calcular", "Res&ultado", "&Historial", "A&yuda"]


@pytest.fixture(autouse=True)
def idioma_origen():
    i18n.establecer_idioma("es")
    yield
    i18n.establecer_idioma("es")


@pytest.fixture
def dialogo(aplicacion_wx):  # noqa: F811
    creados = []

    def crear(idioma="es", pasos=True, buscar=True):
        dlg = DialogoOpciones(None, idioma, pasos, buscar)
        creados.append(dlg)
        return dlg

    yield crear
    for dlg in creados:
        dlg.Destroy()
    wx.Yield()


def mostrar(dlg):
    dlg.Show()
    wx.Yield()
    return dlg


def pulsar(boton):
    evento = wx.CommandEvent(wx.wxEVT_BUTTON, boton.GetId())
    evento.SetEventObject(boton)
    boton.GetEventHandler().ProcessEvent(evento)


# ---------------- 1. El diálogo ----------------

def test_controles_valores_iniciales_y_nombres(dialogo):
    dlg = dialogo("en", pasos=False, buscar=True)
    assert dlg.GetTitle() == "Opciones e idioma"
    assert dlg.selector_idioma.GetStrings() == list(i18n.IDIOMAS.values())
    assert dlg.idioma == "en" and dlg.paso_a_paso is False and dlg.buscar_al_iniciar is True
    assert dlg.casilla_pasos.GetLabel() == "Mostrar el &paso a paso en los resultados"
    assert dlg.casilla_actualizaciones.GetLabel() == "&Buscar actualizaciones al iniciar"
    # La etiqueta del idioma se crea justo antes de la lista: es su nombre para el lector
    hijos = list(dlg.GetChildren())
    assert hijos.index(dlg.lbl_idioma) + 1 == hijos.index(dlg.selector_idioma)
    assert dlg.lbl_idioma.GetLabel() == "&Idioma / Language:"
    assert dlg.selector_idioma.GetName() == "Idioma / Language"


def test_idioma_desconocido_selecciona_el_primero(dialogo):
    assert dialogo("fr").idioma == list(i18n.IDIOMAS)[0]


def test_cambiar_controles_cambia_los_valores(dialogo):
    dlg = dialogo("es", pasos=True, buscar=True)
    dlg.selector_idioma.SetSelection(list(i18n.IDIOMAS).index("en"))
    dlg.casilla_pasos.SetValue(False)
    dlg.casilla_actualizaciones.SetValue(False)
    assert (dlg.idioma, dlg.paso_a_paso, dlg.buscar_al_iniciar) == ("en", False, False)


def test_foco_inicial_y_orden_de_tab(dialogo):
    dlg = mostrar(dialogo())
    assert wx.Window.FindFocus() is dlg.selector_idioma
    assert recorrido_tab(dlg) == ORDEN_TAB


def test_mayus_tab_recorre_al_reves(dialogo):
    dlg = mostrar(dialogo())
    nombres = []
    for _ in ORDEN_TAB:
        actual = wx.Window.FindFocus()
        nombres.append(actual.GetName())
        actual.Navigate(wx.NavigationKeyEvent.IsBackward)
        wx.Yield()
    assert nombres == [ORDEN_TAB[0]] + ORDEN_TAB[:0:-1]


def test_aceptar_predeterminado_y_escape_cancela(dialogo):
    dlg = dialogo()
    assert dlg.GetDefaultItem() is dlg.aceptar
    assert dlg.aceptar.GetId() == wx.ID_OK and dlg.cancelar.GetId() == wx.ID_CANCEL
    assert dlg.GetEscapeId() == wx.ID_CANCEL and dlg.GetAffirmativeId() == wx.ID_OK


@pytest.mark.parametrize("boton, esperado", [("aceptar", wx.ID_OK), ("cancelar", wx.ID_CANCEL)])
def test_botones_cierran_el_modal(dialogo, boton, esperado):
    dlg = dialogo()
    wx.CallAfter(pulsar, getattr(dlg, boton))
    respaldo = wx.CallLater(5000, dlg.EndModal, -1)
    try:
        assert dlg.ShowModal() == esperado
    finally:
        respaldo.Stop()


def test_textos_en_ingles(dialogo):
    i18n.establecer_idioma("en")
    dlg = dialogo("en")
    assert dlg.GetTitle() == "Options and language"
    assert dlg.lbl_idioma.GetLabel() == "&Language / Idioma:"
    assert dlg.casilla_pasos.GetLabel() == "Show the &step-by-step explanation in results"
    assert dlg.casilla_actualizaciones.GetLabel() == "Check for &updates at startup"
    assert [dlg.aceptar.GetLabel(), dlg.cancelar.GetLabel()] == ["OK", "Cancel"]


# ---------------- 2. La ventana principal ----------------

@pytest.fixture(scope="module")
def ventana(aplicacion_wx, tmp_path_factory):  # noqa: F811
    """Ventana principal real, con configuración e historial en una carpeta temporal."""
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
    i18n.establecer_idioma("es")
    if anterior is None:
        os.environ.pop("APPDATA", None)
    else:
        os.environ["APPDATA"] = anterior


@pytest.fixture
def mensajes(monkeypatch):
    registro = []
    monkeypatch.setattr(wx, "MessageBox", lambda mensaje, *a, **k: registro.append(mensaje) or wx.OK)
    return registro


@pytest.fixture
def opciones_por_defecto(ventana):
    """Cada prueba empieza en español, con el paso a paso y la búsqueda al iniciar."""
    restablecer(ventana)
    ventana._calculo_actual = None
    ventana.ultimo_resultado = None
    ventana.output_text.SetValue("")
    yield ventana
    restablecer(ventana)


def restablecer(ventana):
    # cambiar_idioma no avisa: puede ejecutarse cuando wx.MessageBox ya no está sustituido
    ventana.cambiar_idioma("es")
    ventana.aplicar_opciones("es", True, True)


def items(menu):
    for item in menu.GetMenuItems():
        yield item
        if item.IsSubMenu():
            yield from items(item.GetSubMenu())


def todos_los_items(frame):
    barra = frame.GetMenuBar()
    for i in range(barra.GetMenuCount()):
        yield from items(barra.GetMenu(i))


def item_por_texto(frame, texto):
    return next(i for i in todos_los_items(frame) if i.GetItemLabelText() == texto)


def test_barra_de_menus_simplificada(opciones_por_defecto, mensajes):
    barra = opciones_por_defecto.GetMenuBar()
    assert [barra.GetMenuLabel(i) for i in range(barra.GetMenuCount())] == BARRA
    for viejo in ("Opciones", "Idioma / Language", "Operaciones", "Cálculo", "Álgebra"):
        assert barra.FindMenu(viejo) == wx.NOT_FOUND


def test_opciones_en_calcular_con_ctrl_coma(opciones_por_defecto, mensajes):
    barra = opciones_por_defecto.GetMenuBar()
    operaciones = barra.GetMenu(barra.FindMenu("Calcular"))
    etiquetas = [i.GetItemLabelText() for i in operaciones.GetMenuItems()]
    # Justo antes de Salir, tras el separador
    assert etiquetas[-2:] == ["Opciones e idioma...", "Salir"]
    item = item_por_texto(opciones_por_defecto, "Opciones e idioma...")
    atajo = item.GetAccel()
    assert (atajo.GetFlags(), atajo.GetKeyCode()) == (wx.ACCEL_CTRL, ord(","))


def test_paso_a_paso_en_resultado(opciones_por_defecto, mensajes):
    barra = opciones_por_defecto.GetMenuBar()
    casilla = barra.GetMenu(barra.FindMenu("Resultado")).GetMenuItems()[0]
    assert casilla.IsCheckable() and casilla.IsChecked()
    assert casilla.GetItemLabelText() == "Mostrar el paso a paso"
    atajo = casilla.GetAccel()
    assert (atajo.GetFlags(), atajo.GetKeyCode()) == (wx.ACCEL_CTRL | wx.ACCEL_SHIFT, ord("P"))


def test_atajos_sin_colisiones(opciones_por_defecto, mensajes):
    """Cada atajo de la barra lleva a una sola orden; Ctrl+Enter es la misma que el botón."""
    atajos = {}
    for item in todos_los_items(opciones_por_defecto):
        atajo = item.GetAccel()
        if atajo is not None:
            clave = (atajo.GetFlags(), atajo.GetKeyCode())
            assert clave not in atajos, (item.GetItemLabelText(), atajos.get(clave))
            atajos[clave] = item.GetItemLabelText()
    assert (wx.ACCEL_CTRL, ord(",")) in atajos
    # La tabla de la ventana (Ctrl+Enter, Ctrl+Retroceso, F6, Ctrl+Mayús+E) no pisa otra orden de los menús
    assert atajos[(wx.ACCEL_CTRL, wx.WXK_RETURN)] == "Evaluar"
    assert (wx.ACCEL_CTRL, wx.WXK_BACK) not in atajos
    assert (wx.ACCEL_CTRL | wx.ACCEL_SHIFT, ord("E")) not in atajos
    # Se conservan todos los de antes
    for esperado in ("Ctrl+S", "Ctrl+F", "Ctrl+D", "Ctrl+Shift+D", "Ctrl+I", "Ctrl+Shift+I", "Ctrl+L",
                     "Ctrl+T", "Ctrl+Shift+X", "Ctrl+Shift+T", "Ctrl+J", "Ctrl+Shift+R", "Ctrl+R",
                     "Ctrl+G", "Ctrl+M", "Ctrl+K", "Ctrl+Shift+C", "Ctrl+Shift+A", "Ctrl+Shift+L",
                     "Ctrl+Shift+M", "Ctrl+E", "Ctrl+H", "Ctrl+Shift+P", "F1", "Ctrl+N"):
        entrada = wx.AcceleratorEntry()
        assert entrada.FromString(esperado)
        assert (entrada.GetFlags(), entrada.GetKeyCode()) in atajos, esperado


def test_la_orden_del_menu_abre_el_dialogo(opciones_por_defecto, mensajes, monkeypatch):
    abiertos = []
    monkeypatch.setattr(opciones_por_defecto, "on_opciones", lambda e: abiertos.append(e))
    opciones_por_defecto.crear_menus()  # vuelve a enlazar con el método sustituido
    item = item_por_texto(opciones_por_defecto, "Opciones e idioma...")
    evento = wx.CommandEvent(wx.wxEVT_MENU, item.GetId())
    opciones_por_defecto.GetEventHandler().ProcessEvent(evento)
    assert len(abiertos) == 1
    monkeypatch.undo()
    opciones_por_defecto.crear_menus()


def test_cambio_de_idioma_en_caliente(opciones_por_defecto, mensajes):
    frame = opciones_por_defecto
    frame.aplicar_opciones("en", True, True)
    barra = frame.GetMenuBar()
    assert [barra.GetMenuLabel(i) for i in range(barra.GetMenuCount())] == [
        "&Calculate", "Res&ult", "Hi&story", "&Help"]
    assert frame.btn_calc.GetLabel() == "&Calculate (Ctrl+Enter)"
    assert frame.lbl_input.GetLabel() == i18n.tr("&Entrada Matemática:")
    assert frame.btn_guiado.GetName() == "New guided calculation"
    assert frame.lbl_info.GetValue() == main.texto_info() and frame.lbl_info.GetValue().startswith("Type")
    assert any(i.GetItemLabelText() == "Options and language..." for i in todos_los_items(frame))
    assert configuracion.leer(configuracion.IDIOMA) == "en" and i18n.idioma_actual() == "en"
    assert mensajes == ["Language changed to English. New results will be shown in this language."]
    # Ctrl+, sigue funcionando en inglés
    item = item_por_texto(frame, "Options and language...")
    assert (item.GetAccel().GetFlags(), item.GetAccel().GetKeyCode()) == (wx.ACCEL_CTRL, ord(","))
    frame.aplicar_opciones("es", True, True)
    assert frame.GetMenuBar().FindMenu("Calcular") != wx.NOT_FOUND
    assert frame.btn_calc.GetLabel() == "&Calcular (Ctrl+Enter)"
    assert configuracion.leer(configuracion.IDIOMA) == "es"


def test_sin_cambios_no_avisa_ni_guarda(opciones_por_defecto, mensajes):
    ruta = configuracion.ruta_configuracion()
    antes = open(ruta, encoding="utf-8").read() if os.path.exists(ruta) else None
    opciones_por_defecto.aplicar_opciones("es", True, True)
    assert mensajes == []
    assert (open(ruta, encoding="utf-8").read() if os.path.exists(ruta) else None) == antes


def test_paso_a_paso_y_actualizaciones_se_guardan(opciones_por_defecto, mensajes):
    frame = opciones_por_defecto
    res = ResultadoOperacion(operacion="derivar", entrada="x^2", texto="RESULTADO: 2*x\nPASO A PASO:\n1. Regla",
                             valor=None, parametros={"variable": "x"})
    frame.ultimo_resultado = res
    frame.output_text.SetValue(res.texto)
    frame.aplicar_opciones("es", False, False)
    assert frame.modo_respuesta == configuracion.MODO_RESULTADO and frame.buscar_al_iniciar is False
    assert configuracion.leer(configuracion.MODO_RESPUESTA) == configuracion.MODO_RESULTADO
    assert configuracion.leer(configuracion.BUSCAR_ACTUALIZACIONES) is False
    # El resultado actual se vuelve a mostrar en el nuevo modo, como con Ctrl+Shift+P
    assert frame.output_text.GetValue() == main.exportar.resumen(res)
    barra = frame.GetMenuBar()
    assert not barra.GetMenu(barra.FindMenu("Resultado")).GetMenuItems()[0].IsChecked()
    assert mensajes == []


class DialogoAutomatico(DialogoOpciones):
    """El diálogo real, modal, con una acción programada al abrirse (y cierre de seguridad)."""
    accion = None
    vistos = []

    def ShowModal(self):
        def iniciar():
            DialogoAutomatico.vistos.append((wx.Window.FindFocus() is self.selector_idioma,
                                             self.idioma, self.paso_a_paso, self.buscar_al_iniciar))
            DialogoAutomatico.accion(self)
        wx.CallAfter(iniciar)
        respaldo = wx.CallLater(5000, self.EndModal, wx.ID_CANCEL)
        try:
            return super().ShowModal()
        finally:
            respaldo.Stop()


@pytest.fixture
def automatico(monkeypatch):
    DialogoAutomatico.vistos = []
    monkeypatch.setattr(main, "DialogoOpciones", DialogoAutomatico)
    return DialogoAutomatico


def test_on_opciones_aceptar_aplica_y_devuelve_el_foco(opciones_por_defecto, mensajes, automatico):
    frame = opciones_por_defecto
    frame.output_text.SetValue("resultado anterior")
    frame.output_text.SetFocus()
    wx.Yield()

    def elegir(dlg):
        dlg.selector_idioma.SetSelection(list(i18n.IDIOMAS).index("en"))
        dlg.casilla_actualizaciones.SetValue(False)
        pulsar(dlg.aceptar)

    automatico.accion = elegir
    frame.on_opciones(None)
    wx.Yield()
    # Al abrirse: foco en Idioma y los valores actuales
    assert automatico.vistos == [(True, "es", True, True)]
    assert i18n.idioma_actual() == "en" and frame.buscar_al_iniciar is False
    assert frame.GetMenuBar().FindMenu("Calculate") != wx.NOT_FOUND
    assert len(mensajes) == 1
    # El foco vuelve a Resultados, donde estaba; el texto mostrado no cambia
    assert wx.Window.FindFocus() is frame.output_text
    assert frame.output_text.GetValue() == "resultado anterior"


def test_on_opciones_cancelar_no_cambia_nada(opciones_por_defecto, mensajes, automatico):
    frame = opciones_por_defecto
    frame.input_text.SetFocus()
    wx.Yield()

    def cancelar(dlg):
        dlg.selector_idioma.SetSelection(list(i18n.IDIOMAS).index("en"))
        dlg.casilla_pasos.SetValue(False)
        pulsar(dlg.cancelar)

    automatico.accion = cancelar
    frame.on_opciones(None)
    wx.Yield()
    assert i18n.idioma_actual() == "es" and frame.modo_respuesta == configuracion.MODO_PASOS
    assert mensajes == []
    assert wx.Window.FindFocus() is frame.input_text


def test_foco_a_la_entrada_si_el_origen_no_sirve(opciones_por_defecto, mensajes, automatico):
    frame = opciones_por_defecto
    # El cuadro informativo no entra en el Tab: no se le devuelve el foco
    automatico.accion = lambda dlg: pulsar(dlg.cancelar)
    frame.lbl_info.SetFocus()
    wx.Yield()
    frame.on_opciones(None)
    wx.Yield()
    assert wx.Window.FindFocus() is frame.input_text


def test_on_opciones_durante_un_calculo_avisa(opciones_por_defecto, mensajes, automatico):
    frame = opciones_por_defecto
    frame._calculo_actual = object()
    try:
        frame.on_opciones(None)
    finally:
        frame._calculo_actual = None
    assert automatico.vistos == []
    assert mensajes == ["Ya hay un cálculo en curso. Espere a que termine o cancélelo."]


def test_on_idioma_se_conserva(opciones_por_defecto, mensajes):
    frame = opciones_por_defecto
    frame.on_idioma("en")
    assert frame.GetMenuBar().FindMenu("Result") != wx.NOT_FOUND and len(mensajes) == 1
    frame.on_idioma("en")  # mismo idioma: no avisa otra vez
    assert len(mensajes) == 1
    frame.on_idioma("es")
    assert frame.GetMenuBar().FindMenu("Resultado") != wx.NOT_FOUND


def test_ctrl_shift_p_y_casilla_de_actualizaciones_se_conservan(opciones_por_defecto, mensajes):
    frame = opciones_por_defecto
    frame.on_modo_respuesta(None)
    assert frame.modo_respuesta == configuracion.MODO_RESULTADO
    frame.on_modo_respuesta(None)
    assert frame.modo_respuesta == configuracion.MODO_PASOS
    frame.on_buscar_al_iniciar(None)
    assert configuracion.leer(configuracion.BUSCAR_ACTUALIZACIONES) is False
    frame.on_buscar_al_iniciar(None)
    assert configuracion.leer(configuracion.BUSCAR_ACTUALIZACIONES) is True


def test_ayudas_describen_el_dialogo():
    for codigo, textos in {"es": ("Opciones e idioma", "Ctrl + ,", "Idioma / Language"),
                           "en": ("Options and language", "Ctrl + ,", "Language / Idioma")}.items():
        ayuda = open(os.path.join(i18n.carpeta_locales(), f"ayuda_{codigo}.txt"), encoding="utf-8").read()
        assert all(t in ayuda for t in textos), codigo
        assert "menú Opciones" not in ayuda and "Options menu" not in ayuda
