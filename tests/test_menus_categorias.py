"""
Barra de menús en cuatro menús (Calcular, Resultado, Historial y Ayuda) y botones de
exportar en la ventana del historial.

- Calcular: Evaluar, Nuevo cálculo guiado, un submenú por categoría del cálculo guiado
  (formularios_guiados.CATEGORIAS_OPERACIONES y formularios_por_categoria), Opciones e
  idioma y Salir. Cada operación conserva su atajo.
- Resultado: paso a paso, «Copiar como» (resultado, explicación, LaTeX, MathML) y Exportar.
- Historial: Ver historial. Ayuda: el manual (F1), la lista de atajos y Buscar actualizaciones.
- Ningún atajo se repite (menús y tabla de la ventana) y las letras de Alt no chocan.
- Historial: Exportar operación y Exportar todo el historial, en orden de Tab.

Controles wx reales y una ventana principal real (configuración e historial en una
carpeta temporal). No certifican lo que anuncian NVDA o JAWS.
"""
import json
import os

import pytest
import wx

import main
from interfaz import ventana_historial
from interfaz.dialogo_ayuda import DialogoAyuda
from interfaz.formularios_guiados import CATEGORIAS_OPERACIONES, formularios_por_categoria
from nucleo import exportar, i18n
from nucleo.historial import Historial
from nucleo.i18n import tr
from nucleo.puente import REGISTRO
from test_dialogos_constructores import aplicacion_wx  # noqa: F401 (fixture)
from test_entrega_d_guiada import recorrido_tab

C = main.CalculadoraAccesible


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
    i18n.establecer_idioma("es")
    if anterior is None:
        os.environ.pop("APPDATA", None)
    else:
        os.environ["APPDATA"] = anterior


@pytest.fixture(params=["es", "en"])
def frame(ventana, request):
    """La ventana en cada idioma (los menús se reconstruyen al cambiarlo)."""
    i18n.establecer_idioma("es")
    ventana.cambiar_idioma(request.param)
    ventana.idioma = request.param
    yield ventana
    ventana.cambiar_idioma("es")


@pytest.fixture
def frame_es(ventana):
    ventana.cambiar_idioma("es")
    ventana._calculo_actual = None
    yield ventana


def menu(frame, posicion):
    return frame.GetMenuBar().GetMenu(posicion)


def etiquetas(menu_wx):
    return [None if i.IsSeparator() else i.GetItemLabelText() for i in menu_wx.GetMenuItems()]


def atajo(item):
    accel = item.GetAccel()
    return None if accel is None else (accel.GetFlags(), accel.GetKeyCode())


def atajo_de(texto):
    entrada = wx.AcceleratorEntry()
    assert entrada.FromString(texto), texto
    return entrada.GetFlags(), entrada.GetKeyCode()


def todos(menu_wx):
    for item in menu_wx.GetMenuItems():
        yield item
        if item.IsSubMenu():
            yield from todos(item.GetSubMenu())


# ---------------- 1. Los cuatro menús ----------------

def test_cuatro_menus_en_orden(frame):
    barra = frame.GetMenuBar()
    esperado = {"es": ["Calcular", "Resultado", "Historial", "Ayuda"],
                "en": ["Calculate", "Result", "History", "Help"]}[frame.idioma]
    assert [barra.GetMenuLabelText(i) for i in range(barra.GetMenuCount())] == esperado


def test_calcular_estructura(frame):
    calcular = menu(frame, 0)
    categorias = [tr(nombre) for nombre in CATEGORIAS_OPERACIONES.values()]
    assert etiquetas(calcular) == ([tr("Evaluar"), tr("Nuevo cálculo guiado"), None] + categorias
                                   + [None, wx.Control.RemoveMnemonics(tr("Opciones e &idioma...")), tr("Salir")])
    items = calcular.GetMenuItems()
    assert atajo(items[0]) == atajo_de("Ctrl+Enter") and items[0].GetId() == C.ID_EVALUAR
    assert atajo(items[1]) == atajo_de("Ctrl+N")
    assert atajo(items[-2]) == atajo_de("Ctrl+,")
    assert items[-1].GetId() == wx.ID_EXIT


def test_cinco_submenus_con_las_operaciones_de_cada_categoria(frame):
    calcular = menu(frame, 0)
    submenus = [i for i in calcular.GetMenuItems() if i.IsSubMenu()]
    assert len(submenus) == len(CATEGORIAS_OPERACIONES) == 5
    for item, categoria in zip(submenus, CATEGORIAS_OPERACIONES):
        formularios = formularios_por_categoria(categoria)
        operaciones = item.GetSubMenu().GetMenuItems()
        assert len(operaciones) == len(formularios), categoria
        for opcion, formulario in zip(operaciones, formularios):
            op = formulario.operacion
            texto = wx.Control.RemoveMnemonics(tr(op.etiqueta) if op.etiqueta else tr(formulario.nombre))
            assert opcion.GetItemLabelText() == texto
            # Cada operación conserva su atajo; las variantes van en su submenú
            assert atajo(opcion) == (atajo_de(op.atajo) if op.atajo else None), op.clave
            assert opcion.IsSubMenu() == bool(op.variantes)


def test_cada_operacion_del_registro_esta_una_vez(frame_es):
    claves = []
    for categoria in CATEGORIAS_OPERACIONES:
        claves += [f.clave for f in formularios_por_categoria(categoria)]
    assert sorted(claves) == sorted(op.clave for op in REGISTRO)


def test_resultado_historial_y_ayuda(frame):
    resultado, historial, ayuda = menu(frame, 1), menu(frame, 2), menu(frame, 3)
    casilla, copiar, exportar_item = resultado.GetMenuItems()
    assert casilla.IsCheckable() and atajo(casilla) == atajo_de("Ctrl+Shift+P")
    assert copiar.IsSubMenu() and copiar.GetItemLabelText() == wx.Control.RemoveMnemonics(tr("&Copiar como"))
    assert [atajo(i) for i in copiar.GetSubMenu().GetMenuItems()] == [
        atajo_de(t) for t in ("Ctrl+Shift+C", "Ctrl+Shift+A", "Ctrl+Shift+L", "Ctrl+Shift+M")]
    assert etiquetas(copiar.GetSubMenu()) == [wx.Control.RemoveMnemonics(tr(t)) for t in
                                             ("&Resultado", "&Explicación completa", "&LaTeX", "&MathML")]
    assert atajo(exportar_item) == atajo_de("Ctrl+E")
    # Historial: solo Ver historial (exportar y borrar están en su ventana)
    [ver] = historial.GetMenuItems()
    assert ver.GetItemLabelText() == tr("Ver historial...") and atajo(ver) == atajo_de("Ctrl+H")
    # Ayuda: manual (F1), lista de atajos (sin atajo propio) y actualizaciones
    manual, lista, actualizaciones = ayuda.GetMenuItems()
    assert atajo(manual) == atajo_de("F1")
    assert lista.GetItemLabelText() == wx.Control.RemoveMnemonics(tr("Lista de a&tajos de teclado..."))
    assert atajo(lista) is None and atajo(actualizaciones) is None


def test_ningun_atajo_se_repite(frame):
    vistos = {}
    barra = frame.GetMenuBar()
    for n in range(barra.GetMenuCount()):
        for item in todos(barra.GetMenu(n)):
            clave = atajo(item)
            if clave is not None:
                assert clave not in vistos, (item.GetItemLabelText(), vistos.get(clave))
                vistos[clave] = item.GetItemLabelText()
    # Los de la tabla de la ventana no pisan ninguno (Ctrl+Enter es la misma orden que Evaluar)
    for texto in ("Ctrl+Back", "F6", "Ctrl+Shift+E"):
        assert atajo_de(texto) not in vistos, texto
    # Se conservan todos los atajos de antes, y Ctrl+Mayús+E en la tabla de la ventana
    for op in REGISTRO:
        if op.atajo:
            assert atajo_de(op.atajo) in vistos, op.atajo
    for texto in ("Ctrl+Enter", "Ctrl+N", "Ctrl+,", "Ctrl+Shift+P", "Ctrl+Shift+C", "Ctrl+Shift+A",
                  "Ctrl+Shift+L", "Ctrl+Shift+M", "Ctrl+E", "Ctrl+H", "F1"):
        assert atajo_de(texto) in vistos, texto


def test_letras_de_alt_sin_choques(frame):
    """En cada menú y submenú, dos opciones no comparten la letra subrayada (Alt+letra)."""
    def letras(menu_wx):
        usadas = [i.GetItemLabel().split("\t")[0] for i in menu_wx.GetMenuItems() if not i.IsSeparator()]
        return [t[t.index("&") + 1].lower() for t in usadas if "&" in t]

    barra = frame.GetMenuBar()
    principales = [barra.GetMenuLabel(i) for i in range(barra.GetMenuCount())]
    letras_barra = [t[t.index("&") + 1].lower() for t in principales]
    assert len(letras_barra) == len(set(letras_barra))
    for n in range(barra.GetMenuCount()):
        for menu_wx in [barra.GetMenu(n)] + [i.GetSubMenu() for i in todos(barra.GetMenu(n)) if i.IsSubMenu()]:
            usadas = letras(menu_wx)
            assert len(usadas) == len(set(usadas)), (frame.idioma, etiquetas(menu_wx))
    # Las cinco categorías tienen letra
    categorias = [i.GetItemLabel() for i in menu(frame, 0).GetMenuItems() if i.IsSubMenu()]
    assert all("&" in c for c in categorias)


@pytest.mark.parametrize("texto,usadas,esperado", [
    ("Límites", {"l"}, "L&ímites"),
    ("Matrices", set(), "&Matrices"),
    ("Ya &tiene", set(), "Ya &tiene"),
    ("ab", {"a", "b"}, "ab"),
])
def test_con_mnemonico(texto, usadas, esperado):
    assert C.con_mnemonico(texto, set(usadas)) == esperado


def test_las_opciones_llevan_a_su_operacion(frame_es, monkeypatch):
    llamadas = []
    monkeypatch.setattr(frame_es, "on_operacion", lambda clave, variante=None: llamadas.append((clave, variante)))
    calcular = menu(frame_es, 0)
    ecuaciones = next(i.GetSubMenu() for i in calcular.GetMenuItems() if i.GetItemLabelText() == "Ecuaciones y sistemas")
    clasico = next(i.GetSubMenu() for i in ecuaciones.GetMenuItems() if i.IsSubMenu())
    for item in (ecuaciones.GetMenuItems()[0], clasico.GetMenuItems()[1]):
        evento = wx.CommandEvent(wx.wxEVT_MENU, item.GetId())
        evento.SetEventObject(frame_es)
        frame_es.GetEventHandler().ProcessEvent(evento)
    assert llamadas == [("ecuacion", None), ("sistema_clasico", "igualacion")]


def test_ctrl_mayus_e_sigue_exportando_el_historial(frame_es, monkeypatch):
    llamadas = []
    monkeypatch.setattr(frame_es, "on_exportar_historial", lambda e: llamadas.append(e))
    frame_es.crear_atajos()  # vuelve a enlazar con el método sustituido
    evento = wx.CommandEvent(wx.wxEVT_MENU, C.ID_EXPORTAR_HISTORIAL)
    evento.SetEventObject(frame_es)
    frame_es.GetEventHandler().ProcessEvent(evento)
    assert len(llamadas) == 1


# ---------------- 2. Lista de atajos de teclado ----------------

def test_lista_de_atajos_sale_de_los_menus(frame):
    texto = frame.lista_de_atajos()
    lineas = texto.splitlines()
    barra = frame.GetMenuBar()
    for n in range(barra.GetMenuCount()):
        for item in todos(barra.GetMenu(n)):
            if atajo(item) is not None:
                assert any(l.startswith(item.GetAccel().ToString() + ": ") and l.endswith(item.GetItemLabelText())
                           for l in lineas), item.GetItemLabelText()
    # El camino del menú y los atajos que no están en un menú
    taylor = next(l for l in lineas if l.endswith(tr("Polinomio de Ta&ylor").replace("&", "")))
    assert " > ".join([barra.GetMenuLabelText(0), tr("Cálculo diferencial")]) in taylor
    for teclas, descripcion in C.OTROS_ATAJOS:
        assert any(l.endswith(": " + tr(descripcion)) for l in lineas)
    assert C.tecla_legible("Ctrl+Shift+E") == wx.AcceleratorEntry(wx.ACCEL_CTRL | wx.ACCEL_SHIFT, ord("E")).ToString()


def test_lista_de_atajos_en_la_ventana_de_ayuda(frame_es):
    visto = {}

    def dentro():
        dlg = next(v for v in wx.GetTopLevelWindows() if isinstance(v, DialogoAyuda) and v.IsModal())
        visto.update(titulo=dlg.GetTitle(), nombre=dlg.texto.GetName(), texto=dlg.texto.GetValue(),
                     foco=wx.Window.FindFocus() is dlg.texto)
        wx.CallLater(5000, lambda: dlg and dlg.IsModal() and dlg.EndModal(-1))
        evento = wx.KeyEvent(wx.wxEVT_CHAR_HOOK)
        evento.SetKeyCode(wx.WXK_ESCAPE)
        evento.SetEventObject(dlg.texto)
        dlg.GetEventHandler().ProcessEvent(evento)

    frame_es.output_text.SetFocus()
    wx.Yield()
    wx.CallLater(50, dentro)
    frame_es.mostrar_atajos(None)
    assert visto["titulo"] == "Atajos de teclado" and visto["nombre"] == "Lista de atajos" and visto["foco"]
    assert visto["texto"] == frame_es.lista_de_atajos()
    assert wx.Window.FindFocus() is frame_es.output_text  # vuelve a donde estaba


# ---------------- 3. Ventana del historial ----------------

@pytest.fixture
def dialogo_historial(aplicacion_wx, core, monkeypatch):  # noqa: F811
    historial = Historial()
    historial.agregar(core.derivar("x^3"))
    historial.agregar(core.sistema_gauss(["x + y = 10", "x - y = 2"]))
    dlg = ventana_historial.DialogoHistorial(None, historial)
    exportados = []
    monkeypatch.setattr(ventana_historial, "exportar_con_dialogo",
                        lambda padre, titulo, nombre, guardar: exportados.append((padre, titulo, nombre, guardar)))
    yield dlg, historial, exportados
    dlg.Destroy()
    wx.Yield()


ORDEN_TAB = ["Mostrar", "Usar entrada", "Copiar resultado (Ctrl+C)", "Exportar operación...",
             "Exportar todo el historial...", "Eliminar (Supr)", "Borrar todo", "Cerrar"]


def test_botones_del_historial_en_orden_de_tab(dialogo_historial):
    dlg, _, _ = dialogo_historial
    dlg.Show()
    wx.Yield()
    assert wx.Window.FindFocus() is dlg.lista
    nombres = recorrido_tab(dlg)
    assert nombres[1:] == ORDEN_TAB  # después de la lista
    assert dlg.btn_exportar.GetLabel() == "E&xportar operación..."
    assert dlg.btn_exportar_todo.GetLabel() == "Exportar &todo el historial..."


def test_letras_de_alt_del_historial_sin_choques(aplicacion_wx, core):  # noqa: F811
    for idioma in ("es", "en"):
        i18n.establecer_idioma(idioma)
        historial = Historial()
        historial.agregar(core.derivar("x^3"))
        dlg = ventana_historial.DialogoHistorial(None, historial)
        try:
            textos = [c.GetLabel() for c in dlg.GetChildren() if isinstance(c, (wx.Button, wx.StaticText))]
            letras = [t[t.index("&") + 1].lower() for t in textos if "&" in t]
            assert len(letras) == len(set(letras)), (idioma, textos)
        finally:
            dlg.Destroy()
    i18n.establecer_idioma("es")


def test_exportar_operacion_elegida_sin_cerrar(dialogo_historial, tmp_path):
    dlg, historial, exportados = dialogo_historial
    dlg.lista.SetSelection(1)  # la segunda: la derivada (la más reciente va primero)
    dlg._on_exportar(None)
    [(padre, titulo, nombre, guardar)] = exportados
    elegido = historial.entradas()[0]
    assert padre is dlg and titulo == "Exportar resultado" and nombre == elegido.operacion
    ruta = tmp_path / "op.json"
    guardar("json", str(ruta))
    datos = json.loads(ruta.read_text(encoding="utf-8"))
    assert (datos["operation"], datos["input"]) == (elegido.operacion, elegido.entrada) == ("derivar", "x^3")
    assert dlg.accion is None and dlg.elegido is None  # el historial sigue abierto


def test_exportar_todo_el_historial(dialogo_historial, tmp_path):
    dlg, historial, exportados = dialogo_historial
    dlg._on_exportar_todo(None)
    [(padre, titulo, nombre, guardar)] = exportados
    assert padre is dlg and titulo == "Exportar historial" and nombre == "historial"
    ruta = tmp_path / "todo.json"
    guardar("json", str(ruta))
    assert len(json.loads(ruta.read_text(encoding="utf-8"))["entries"]) == len(historial) == 2
    assert dlg.accion is None


def test_historial_vacio_desactiva_exportar_y_borrar(dialogo_historial, monkeypatch):
    dlg, historial, exportados = dialogo_historial
    monkeypatch.setattr(wx, "MessageBox", lambda *a, **k: wx.YES)
    dlg._on_vaciar(None)
    assert len(historial) == 0
    for boton in (dlg.btn_exportar, dlg.btn_exportar_todo, dlg.btn_eliminar, dlg.btn_vaciar, dlg.btn_copiar):
        assert not boton.IsEnabled()
    assert dlg.btn_cerrar.IsEnabled()
    dlg._on_exportar(None)
    dlg._on_exportar_todo(None)
    assert exportados == []  # sin operaciones, no se abre el diálogo de guardar


def test_tras_exportar_el_foco_vuelve_a_la_lista(dialogo_historial):
    dlg, _, _ = dialogo_historial
    dlg.Show()
    dlg.btn_exportar.SetFocus()
    wx.Yield()
    dlg._on_exportar(None)
    wx.Yield()
    assert wx.Window.FindFocus() is dlg.lista


def test_exportar_con_dialogo_usa_la_ventana_que_lo_pide(dialogo_historial, monkeypatch, tmp_path):
    """El diálogo Guardar como se abre sobre el historial, no sobre la ventana principal."""
    from interfaz import exportacion
    dlg, historial, _ = dialogo_historial
    padres, avisos = [], []

    class GuardarFalso:
        def __init__(self, padre, *a, **k): padres.append(padre)
        def ShowModal(self): return wx.ID_OK
        def GetFilterIndex(self): return list(exportar.FORMATOS).index("json")
        def GetPath(self): return str(tmp_path / "salida")
        def Destroy(self): pass

    monkeypatch.setattr(exportacion.wx, "FileDialog", GuardarFalso)
    monkeypatch.setattr(exportacion.wx, "MessageBox", lambda mensaje, titulo, estilo, padre: avisos.append(padre))
    ruta = exportacion.exportar_con_dialogo(dlg, "Exportar", "historial",
                                            lambda formato, ruta: exportar.guardar_historial(
                                                historial.entradas(), formato, ruta))
    assert ruta == str(tmp_path / "salida.json") and os.path.exists(ruta)
    assert padres == [dlg] and avisos == [dlg]
