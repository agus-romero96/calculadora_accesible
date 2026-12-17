"""
Navegación por teclado de la ventana principal y ventana de ayuda (F1).

- Ctrl+N abre «Nuevo cálculo guiado» (el mismo flujo que el botón).
- F6 alterna el foco entre la entrada y el cuadro de Resultados.
- Escape en Resultados vuelve a la entrada, sin estorbar a Alt+Arriba/Abajo ni al resto de teclas.
- F1 abre el manual en su propio diálogo (interfaz/dialogo_ayuda.py), de solo lectura,
  que se cierra con Escape o Cerrar sin borrar el resultado y devolviendo el foco.

Controles wx reales y una ventana principal real (con su proceso de cálculo), con la
configuración y el historial en una carpeta temporal. No certifican lo que anuncian
NVDA o JAWS: eso queda para la comprobación manual.
"""
import os

import pytest
import wx

import main
from interfaz import dialogo_ayuda, interfaz_guiada
from interfaz.dialogo_ayuda import DialogoAyuda, leer_ayuda
from nucleo import i18n
from nucleo.puente import ResultadoOperacion
from test_dialogos_constructores import aplicacion_wx  # noqa: F401 (fixture)
from test_entrega_d_guiada import recorrido_tab

INICIO_MANUAL = {"es": "MANUAL DE USUARIO", "en": "USER MANUAL"}


@pytest.fixture(autouse=True)
def idioma_origen():
    i18n.establecer_idioma("es")
    yield
    i18n.establecer_idioma("es")


def tecla(codigo, evento=wx.wxEVT_KEY_DOWN, alt=False, ctrl=False, shift=False, objeto=None):
    resultado = wx.KeyEvent(evento)
    resultado.SetKeyCode(codigo)
    resultado.SetAltDown(alt)
    resultado.SetControlDown(ctrl)
    resultado.SetShiftDown(shift)
    if objeto is not None:
        resultado.SetEventObject(objeto)
    return resultado


def pulsar_escape(dlg):
    """Escape tal como lo recibe el diálogo (EVT_CHAR_HOOK desde el control con el foco)."""
    dlg.GetEventHandler().ProcessEvent(tecla(wx.WXK_ESCAPE, wx.wxEVT_CHAR_HOOK, objeto=dlg.texto))


def pulsar(boton):
    evento = wx.CommandEvent(wx.wxEVT_BUTTON, boton.GetId())
    evento.SetEventObject(boton)
    boton.GetEventHandler().ProcessEvent(evento)


def modal(dlg, accion):
    """Abre dlg con ShowModal, ejecuta accion(dlg) dentro del bucle modal y devuelve el código."""
    wx.CallAfter(accion, dlg)
    respaldo = wx.CallLater(5000, lambda: dlg.IsModal() and dlg.EndModal(-1))
    try:
        return dlg.ShowModal()
    finally:
        respaldo.Stop()


# ---------------- 1. El diálogo de ayuda ----------------

@pytest.fixture
def ayuda(aplicacion_wx):  # noqa: F811
    creados = []

    def crear(texto="Línea 1\nLínea 2\nLínea 3"):
        dlg = DialogoAyuda(None, texto)
        creados.append(dlg)
        return dlg

    yield crear
    for dlg in creados:
        if dlg:
            dlg.Destroy()
    wx.Yield()


def test_controles_nombres_y_solo_lectura(ayuda):
    dlg = ayuda()
    assert dlg.GetTitle() == "Ayuda"
    # La etiqueta se crea justo antes del cuadro: es su nombre para el lector de pantalla
    hijos = list(dlg.GetChildren())
    assert hijos.index(dlg.lbl_texto) + 1 == hijos.index(dlg.texto)
    assert dlg.lbl_texto.GetLabel() == "&Manual de usuario:"
    assert dlg.texto.GetName() == "Manual de usuario"
    assert dlg.texto.IsMultiLine() and not dlg.texto.IsEditable()
    assert dlg.texto.GetValue() == "Línea 1\nLínea 2\nLínea 3"
    assert dlg.cerrar.GetLabel() == "&Cerrar" and dlg.cerrar.GetId() == wx.ID_CLOSE


def test_foco_inicial_al_principio_y_tab_sin_trampas(ayuda):
    dlg = ayuda("x" * 5000)
    dlg.Show()
    wx.Yield()
    assert wx.Window.FindFocus() is dlg.texto
    assert dlg.texto.GetInsertionPoint() == 0
    # Tab: cuadro -> Cerrar -> cuadro (el recorrido vuelve al principio)
    assert recorrido_tab(dlg) == ["Manual de usuario", "Cerrar"]


def test_escape_y_cerrar_son_la_misma_orden(ayuda):
    dlg = ayuda()
    assert dlg.GetEscapeId() == wx.ID_CLOSE and dlg.GetAffirmativeId() == wx.ID_CLOSE


def test_escape_cierra_el_modal(ayuda):
    assert modal(ayuda(), pulsar_escape) == wx.ID_CLOSE


def test_boton_cerrar_cierra_el_modal(ayuda):
    assert modal(ayuda(), lambda dlg: pulsar(dlg.cerrar)) == wx.ID_CLOSE


def test_las_flechas_no_cierran_el_dialogo(ayuda):
    """Leer con las flechas no cierra nada: solo Escape (y Cerrar)."""
    dlg = ayuda()
    dlg.Show()
    wx.Yield()
    evento = tecla(wx.WXK_DOWN, wx.wxEVT_CHAR_HOOK, objeto=dlg.texto)
    dlg.GetEventHandler().ProcessEvent(evento)
    wx.Yield()
    assert dlg.IsShown()


def test_textos_en_ingles(ayuda):
    i18n.establecer_idioma("en")
    dlg = ayuda()
    assert dlg.GetTitle() == "Help"
    assert dlg.lbl_texto.GetLabel() == "&User manual:"
    assert dlg.texto.GetName() == "User manual"
    assert dlg.cerrar.GetLabel() == "&Close"


@pytest.mark.parametrize("idioma", ["es", "en"])
def test_leer_ayuda_en_cada_idioma(idioma):
    i18n.establecer_idioma(idioma)
    texto = leer_ayuda()
    assert texto.startswith(INICIO_MANUAL[idioma])
    assert texto == leer_ayuda(idioma)


def test_leer_ayuda_sin_archivo_avisa(monkeypatch, tmp_path):
    monkeypatch.setattr(dialogo_ayuda.i18n, "carpeta_locales", lambda: str(tmp_path))
    assert leer_ayuda("es") == "No se encontró el archivo de ayuda."


@pytest.mark.parametrize("idioma, textos", [
    ("es", ("[Ctrl + N]", "NUEVO CÁLCULO GUIADO", "[F6]", "[Escape]           : En Resultados, volver a la entrada",
            "ventana aparte", "Escape (o\n                        Cerrar) la cierra")),
    ("en", ("[Ctrl + N]", "NEW GUIDED CALCULATION", "[F6]", "[Escape]           : In Results, go back to the input",
            "separate window", "Escape (or Close) closes it")),
])
def test_el_manual_documenta_los_atajos(idioma, textos):
    with open(os.path.join(i18n.carpeta_locales(), f"ayuda_{idioma}.txt"), encoding="utf-8") as f:
        manual = f.read()
    for texto in textos:
        assert texto in manual, (idioma, texto)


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
def frame(ventana):
    """Cada prueba empieza en español, sin cálculo en curso y con el foco en la entrada."""
    ventana.cambiar_idioma("es")
    ventana._calculo_actual = None
    ventana.ultimo_resultado = None
    ventana.output_text.SetValue("")
    ventana.input_text.SetValue("")
    ventana.input_text.SetFocus()
    wx.Yield()
    yield ventana
    ventana.cambiar_idioma("es")


def item_por_texto(frame, texto):
    def items(menu):
        for item in menu.GetMenuItems():
            yield item
            if item.IsSubMenu():
                yield from items(item.GetSubMenu())
    barra = frame.GetMenuBar()
    return next(i for n in range(barra.GetMenuCount()) for i in items(barra.GetMenu(n))
                if i.GetItemLabelText() == texto)


def enviar_menu(frame, identificador):
    evento = wx.CommandEvent(wx.wxEVT_MENU, identificador)
    evento.SetEventObject(frame)
    frame.GetEventHandler().ProcessEvent(evento)


def con_resultado(frame, texto="RESULTADO: 4\n\nPASO A PASO:\n1. Uno\n2. Dos"):
    res = ResultadoOperacion(operacion="Evaluar", entrada="2+2", texto=texto)
    frame.ultimo_resultado = res
    frame.output_text.SetValue(texto)
    return res


# --- Ctrl+N ---

@pytest.mark.parametrize("idioma, etiqueta", [("es", "Nuevo cálculo guiado"), ("en", "New guided calculation")])
def test_ctrl_n_en_nuevo_calculo_guiado(frame, idioma, etiqueta):
    frame.cambiar_idioma(idioma)
    atajo = item_por_texto(frame, etiqueta).GetAccel()
    assert (atajo.GetFlags(), atajo.GetKeyCode()) == (wx.ACCEL_CTRL, ord("N"))


def test_ctrl_n_abre_el_mismo_flujo_guiado(frame, monkeypatch):
    llamadas = []
    monkeypatch.setattr(interfaz_guiada, "iniciar_calculo_guiado", lambda padre: llamadas.append(padre))
    enviar_menu(frame, item_por_texto(frame, "Nuevo cálculo guiado").GetId())
    assert llamadas == [frame]
    # El botón sigue llevando al mismo sitio
    pulsar(frame.btn_guiado)
    assert llamadas == [frame, frame]


def test_ctrl_n_durante_un_calculo_avisa(frame, monkeypatch):
    llamadas, avisos = [], []
    monkeypatch.setattr(interfaz_guiada, "iniciar_calculo_guiado", lambda padre: llamadas.append(padre))
    monkeypatch.setattr(wx, "MessageBox", lambda mensaje, *a, **k: avisos.append(mensaje) or wx.OK)
    frame._calculo_actual = object()
    enviar_menu(frame, item_por_texto(frame, "Nuevo cálculo guiado").GetId())
    assert llamadas == [] and any("en curso" in m for m in avisos)


def test_ctrl_n_y_f6_no_chocan_con_otros_atajos(frame):
    atajos = {}
    barra = frame.GetMenuBar()
    for n in range(barra.GetMenuCount()):
        for item in barra.GetMenu(n).GetMenuItems():
            atajo = item.GetAccel()
            if atajo is not None:
                atajos.setdefault((atajo.GetFlags(), atajo.GetKeyCode()), []).append(item.GetItemLabelText())
    assert atajos[(wx.ACCEL_CTRL, ord("N"))] == ["Nuevo cálculo guiado"]
    # F6 está en la tabla de la ventana, no en los menús
    assert (wx.ACCEL_NORMAL, wx.WXK_F6) not in atajos


# --- F6 ---

def test_f6_de_la_entrada_a_resultados_y_vuelta(frame):
    con_resultado(frame)
    assert frame.alternar_foco() is frame.output_text
    assert wx.Window.FindFocus() is frame.output_text
    assert frame.alternar_foco() is frame.input_text
    assert wx.Window.FindFocus() is frame.input_text


def test_f6_desde_otro_control_va_a_resultados(frame):
    frame.btn_guiado.SetFocus()
    wx.Yield()
    assert frame.alternar_foco() is frame.output_text


def test_f6_con_resultados_vacios_no_atrapa_el_foco(frame):
    assert frame.output_text.GetValue() == ""
    for _ in range(3):  # ida y vuelta varias veces, sin errores ni bucles
        assert frame.alternar_foco() is frame.output_text
        assert frame.alternar_foco() is frame.input_text
    assert frame.output_text.GetValue() == ""


def test_f6_por_la_tabla_de_atajos(frame):
    enviar_menu(frame, frame.ID_ALTERNAR_FOCO)
    assert wx.Window.FindFocus() is frame.output_text
    enviar_menu(frame, frame.ID_ALTERNAR_FOCO)
    assert wx.Window.FindFocus() is frame.input_text


def test_f6_no_cambia_el_resultado(frame):
    res = con_resultado(frame)
    texto = frame.output_text.GetValue()
    frame.alternar_foco()
    frame.alternar_foco()
    assert frame.output_text.GetValue() == texto and frame.ultimo_resultado is res


# --- Escape en Resultados ---

def test_escape_en_resultados_vuelve_a_la_entrada(frame):
    con_resultado(frame)
    frame.output_text.SetFocus()
    evento = tecla(wx.WXK_ESCAPE)
    frame._on_tecla_resultados(evento)
    assert wx.Window.FindFocus() is frame.input_text
    assert not evento.GetSkipped()


@pytest.mark.parametrize("modificador", ["alt", "ctrl", "shift"])
def test_escape_con_modificadores_sigue_su_curso(frame, modificador):
    frame.output_text.SetFocus()
    evento = tecla(wx.WXK_ESCAPE, **{modificador: True})
    frame._on_tecla_resultados(evento)
    assert evento.GetSkipped()
    assert wx.Window.FindFocus() is frame.output_text


@pytest.mark.parametrize("codigo, ctrl", [(wx.WXK_DOWN, False), (wx.WXK_HOME, False), (ord("C"), True)])
def test_lectura_y_ctrl_c_siguen_su_curso(frame, codigo, ctrl):
    frame.output_text.SetFocus()
    evento = tecla(codigo, ctrl=ctrl)
    frame._on_tecla_resultados(evento)
    assert evento.GetSkipped()
    assert wx.Window.FindFocus() is frame.output_text


def test_alt_abajo_sigue_saltando_de_paso(frame):
    con_resultado(frame)
    frame.output_text.SetFocus()
    frame.output_text.SetInsertionPoint(0)
    evento = tecla(wx.WXK_DOWN, alt=True)
    frame._on_tecla_resultados(evento)
    assert not evento.GetSkipped()
    assert frame.output_text.GetValue()[frame.output_text.GetInsertionPoint():].startswith("1. Uno")
    assert wx.Window.FindFocus() is frame.output_text


# --- F1: la ayuda en su ventana ---

def abrir_ayuda(frame, accion):
    """Llama a mostrar_ayuda (modal real); accion(dlg) se ejecuta con el diálogo abierto."""
    visto = {}

    def dentro():
        dlg = next(v for v in wx.GetTopLevelWindows() if isinstance(v, DialogoAyuda) and v.IsModal())
        visto.update(titulo=dlg.GetTitle(), texto=dlg.texto.GetValue(), padre=dlg.GetParent(),
                     foco=wx.Window.FindFocus() is dlg.texto)
        respaldo = wx.CallLater(5000, lambda: dlg and dlg.IsModal() and dlg.EndModal(-1))
        accion(dlg)
        visto["respaldo"] = respaldo

    wx.CallLater(50, dentro)
    frame.mostrar_ayuda(None)
    if "respaldo" in visto:
        visto["respaldo"].Stop()
    return visto


@pytest.mark.parametrize("idioma, titulo", [("es", "Ayuda"), ("en", "Help")])
def test_f1_abre_la_ayuda_aparte_y_escape_la_cierra(frame, idioma, titulo):
    frame.cambiar_idioma(idioma)
    res = con_resultado(frame)
    previo = frame.output_text.GetValue()
    frame.input_text.SetFocus()
    wx.Yield()
    visto = abrir_ayuda(frame, pulsar_escape)
    assert visto["titulo"] == titulo and visto["padre"] is frame and visto["foco"]
    assert visto["texto"].startswith(INICIO_MANUAL[idioma])
    wx.Yield()  # wx destruye las ventanas de nivel superior en el siguiente ciclo inactivo
    assert not any(isinstance(v, DialogoAyuda) for v in wx.GetTopLevelWindows())
    # El resultado sigue en pantalla y se puede copiar o exportar
    assert frame.output_text.GetValue() == previo and frame.ultimo_resultado is res
    assert wx.Window.FindFocus() is frame.input_text


def test_f1_devuelve_el_foco_a_resultados(frame):
    con_resultado(frame)
    frame.output_text.SetFocus()
    wx.Yield()
    abrir_ayuda(frame, lambda dlg: pulsar(dlg.cerrar))
    assert wx.Window.FindFocus() is frame.output_text


def test_f1_desde_un_boton_devuelve_el_foco_al_boton(frame):
    frame.btn_guiado.SetFocus()
    wx.Yield()
    abrir_ayuda(frame, pulsar_escape)
    assert wx.Window.FindFocus() is frame.btn_guiado


def test_f1_sin_resultado_no_escribe_en_resultados(frame):
    abrir_ayuda(frame, pulsar_escape)
    assert frame.output_text.GetValue() == "" and frame.ultimo_resultado is None


def test_f1_si_llega_un_resultado_el_foco_va_a_resultados(frame):
    """Un cálculo que termina con la ayuda abierta: al cerrarla, el foco va a ese resultado."""
    frame.input_text.SetFocus()
    wx.Yield()

    def llega_y_cierra(dlg):
        con_resultado(frame, "RESULTADO: 9")
        pulsar_escape(dlg)

    abrir_ayuda(frame, llega_y_cierra)
    assert wx.Window.FindFocus() is frame.output_text


def test_atajo_f1_sigue_en_el_menu_ayuda(frame):
    atajo = item_por_texto(frame, "Ayuda").GetAccel()
    assert (atajo.GetFlags(), atajo.GetKeyCode()) == (wx.ACCEL_NORMAL, wx.WXK_F1)
