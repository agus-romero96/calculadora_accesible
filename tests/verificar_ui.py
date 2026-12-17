"""
Verificación automática de la interfaz (abre la ventana real unos 15 segundos).

No forma parte de la suite de pytest porque necesita escritorio. Ejecútela a mano
tras cambiar main.py:

    python -X utf8 tests/verificar_ui.py

Comprueba: cálculos rápidos y lentos en el proceso de cálculo, el diálogo
"Calculando", la cancelación (que detiene de verdad el proceso), errores
inesperados del cálculo, los menús, copiar al portapapeles, exportar, el cambio
de idioma, la ayuda (F1, en su propia ventana, que se cierra con Escape), los
atajos de teclado Ctrl+N, F6 y Escape en Resultados, que cada operación del
registro (puente.REGISTRO) se calcula directamente o abre su formulario guiado
precargado y llama a su método, y que al cerrar la ventana termina el proceso de cálculo.
wx.MessageBox y el diálogo de guardar se sustituyen para que nada modal bloquee, y
el cambio de idioma no se guarda (no altera la preferencia del usuario). El
historial se guarda en una carpeta temporal, no en el del usuario.

El núcleo es tests/nucleo_pruebas.py: el cálculo ocurre en otro proceso, así que
los casos lentos o con error se piden con la entrada ("dormir 2", "fallar").
Todo el arranque está bajo  if __name__ == "__main__": el proceso de cálculo
vuelve a importar este archivo y no debe abrir otra ventana.
"""
import json
import os
import sys
import tempfile
import time

CARPETA_TESTS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(CARPETA_TESTS))
sys.path.insert(0, CARPETA_TESTS)

resultados = []
mensajes = []


def check(nombre, cond): resultados.append((nombre, bool(cond)))


def cuando_libre(siguiente, limite=15):
    """Llama a siguiente() cuando termina el cálculo en curso (sin depender de cuánto tarda)."""
    inicio = time.monotonic()
    def comprobar():
        if f._calculo_actual is None or time.monotonic() - inicio > limite:
            siguiente()
        else:
            wx.CallLater(100, comprobar)
    wx.CallLater(100, comprobar)


def portapapeles():
    # Igual que al copiar: el portapapeles de Windows puede estar ocupado un instante
    # (hasta 2 s). Si no se puede leer, "" hace fallar la comprobación sin cortar los pasos.
    for _ in range(40):
        datos = wx.TextDataObject()
        if wx.TheClipboard.Open():
            leido = wx.TheClipboard.GetData(datos)
            wx.TheClipboard.Close()
            if leido:
                return datos.GetText()
        time.sleep(0.05)
    return ""


def paso1():  # rápido: sin diálogo de progreso
    f.proceso.calcular("evaluar", "1")  # espera a que el proceso de cálculo termine de arrancar
    f.input_text.SetValue("2+2"); f.on_evaluar_inteligente(None)
    wx.CallLater(300, lambda: (check("rápido: resultado", f.output_text.GetValue().splitlines()[0] == "RESULTADO: 4"),
                               check("rápido: sin diálogo", f._dlg_progreso is None),
                               check("rápido: libre", f._calculo_actual is None), paso2()))


def paso2():  # lento: aparece diálogo y luego resultado
    f.input_text.SetValue("dormir 2"); f.on_evaluar_inteligente(None)
    def durante():
        check("lento: diálogo visible", f._dlg_progreso is not None)
        check("lento: info dice calculando", f.lbl_info.GetValue().startswith("Calculando"))
        f.input_text.SetValue("3+3"); f.on_operacion("simplificar")  # debe rechazarse
        check("lento: rechaza segundo cálculo", any("en curso" in m for m in mensajes))
    def despues():
        check("lento: resultado", f.output_text.GetValue() == "RESULTADO: lento")
        check("lento: diálogo cerrado", f._dlg_progreso is None)
        paso3()
    wx.CallLater(1000, durante); wx.CallLater(3000, despues)


def paso3():  # cancelar: se detiene el proceso que calculaba
    calculando = f.proceso._proceso
    f.output_text.SetValue("previo"); f.input_text.SetValue("dormir 30"); f.on_evaluar_inteligente(None)
    def cancelar():
        check("cancelar: diálogo visible", f._dlg_progreso is not None)
        f._cancelar_calculo()
        # La interfaz no espera a que se detenga el proceso: eso va en un hilo aparte
        check("cancelar: el diálogo se cierra al instante", f._dlg_progreso is None)
        check("cancelar: la detención va en segundo plano", f._hilo_cancelacion is not None)
        esperar(lambda: not f._hilo_cancelacion.is_alive(), detenido)
    def detenido():
        check("cancelar: el proceso que calculaba ya no existe", not calculando.is_alive())
        check("cancelar: otro proceso listo", f.proceso.esta_vivo() and f.proceso.pid != calculando.pid)
        wx.CallLater(300, despues)
    def despues():
        check("cancelar: resultado ignorado", f.output_text.GetValue() == "previo")
        check("cancelar: libre", f._calculo_actual is None and f._dlg_progreso is None)
        check("cancelar: info", f.lbl_info.GetValue().startswith("Cálculo cancelado"))
        paso4()
    wx.CallLater(1000, cancelar)


def paso4():  # excepción inesperada en el cálculo -> error, sin colgarse
    f.input_text.SetValue("fallar"); n = len(mensajes); f.on_operacion("factorizar")
    def despues():
        check("excepción: se muestra como error", any("Error inesperado" in m for m in mensajes[n:]))
        check("excepción: libre", f._calculo_actual is None)
        paso5()
    cuando_libre(despues)


def submenu(menu, texto):
    """Submenú de menu cuya etiqueta (sin &) es texto."""
    return next(i.GetSubMenu() for i in menu.GetMenuItems() if i.IsSubMenu() and i.GetItemLabelText() == texto)


def paso5():  # menús (Calcular, Resultado, Historial, Ayuda) y sistemas clásicos
    mb = f.GetMenuBar()
    check("menú: cuatro menús", [mb.GetMenuLabelText(i) for i in range(mb.GetMenuCount())]
          == ["Calcular", "Resultado", "Historial", "Ayuda"])
    calcular = mb.GetMenu(mb.FindMenu("Calcular"))
    check("menú: un submenú por categoría del cálculo guiado",
          [i.GetItemLabelText() for i in calcular.GetMenuItems() if i.IsSubMenu()]
          == ["Aritmética y expresiones", "Ecuaciones y sistemas", "Matrices y álgebra lineal",
              "Cálculo diferencial", "Límites, integrales y EDO"])
    alg = submenu(calcular, "Ecuaciones y sistemas")
    labels = [i.GetItemLabelText() for i in alg.GetMenuItems()]
    check("menú: submenú clásicos", any("método clásico" in l for l in labels))
    sub = [i for i in alg.GetMenuItems() if i.IsSubMenu()][0].GetSubMenu()
    check("menú: 3 métodos", [i.GetItemLabelText() for i in sub.GetMenuItems()] == ["Sustitución", "Igualación", "Reducción"])
    check("menú: Gauss con Ctrl+G", any("Gauss" in i.GetItemLabel() and "Ctrl+G" in i.GetItemLabel() for i in alg.GetMenuItems()))
    check("menú: Resultado, sin menús Opciones ni Idioma", mb.FindMenu("Resultado") != wx.NOT_FOUND
          and mb.FindMenu("Idioma / Language") == wx.NOT_FOUND and mb.FindMenu("Opciones") == wx.NOT_FOUND)
    ops = list(calcular.GetMenuItems())
    check("menú: Opciones e idioma (Ctrl+,) antes de Salir",
          [i.GetItemLabelText() for i in ops[-2:]] == ["Opciones e idioma...", "Salir"]
          and (ops[-2].GetAccel().GetFlags(), ops[-2].GetAccel().GetKeyCode()) == (wx.ACCEL_CTRL, ord(",")))
    f.input_text.SetValue("x + y = 10\nx - y = 2"); f.on_operacion("sistema_clasico", "igualacion")
    def despues():
        out = f.output_text.GetValue()
        check("clásico: igualación resuelve", out.splitlines()[:3] == ["RESULTADO:", "x = 6", "y = 4"]
              and "MÉTODO: Igualación" in out)
        paso6()
    cuando_libre(despues)


def paso6():  # copiar al portapapeles
    n = len(mensajes)
    f.on_copiar_resultado(None)
    check("copiar: resultado en portapapeles", portapapeles() == "x = 6, y = 4")
    check("copiar: confirma con diálogo", any("Copiado" in m for m in mensajes[n:]))
    f.on_copiar_latex(None)
    check("copiar: LaTeX", portapapeles().startswith(r"\begin{cases}"))
    f.on_copiar_mathml(None)
    check("copiar: MathML", portapapeles().startswith("<math"))
    f.on_copiar_explicacion(None)
    check("copiar: explicación", portapapeles().startswith("RESULTADO:") and "MÉTODO: Igualación" in portapapeles())
    paso7()


class DialogoGuardarFalso:
    """Sustituye a wx.FileDialog: 'elige' una ruta sin extensión y un formato."""
    indice = 0
    def __init__(self, *a, **k): pass
    def ShowModal(self): return wx.ID_OK
    def GetFilterIndex(self): return DialogoGuardarFalso.indice
    def GetPath(self): return os.path.join(carpeta_tmp, "exportado")
    def Destroy(self): pass


def paso7():  # exportar (HTML = primer formato, JSON = último)
    original = wx.FileDialog
    wx.FileDialog = DialogoGuardarFalso
    try:
        DialogoGuardarFalso.indice = 0
        f.on_exportar(None)
        ruta_html = os.path.join(carpeta_tmp, "exportado.html")
        check("exportar: HTML con extensión añadida", os.path.exists(ruta_html))
        check("exportar: HTML con MathML", "<math" in open(ruta_html, encoding="utf-8").read())
        DialogoGuardarFalso.indice = list(main.exportar.FORMATOS).index("json")
        f.on_exportar(None)
        datos = json.load(open(os.path.join(carpeta_tmp, "exportado.json"), encoding="utf-8"))
        check("exportar: JSON", datos["result"]["text"] == "x = 6, y = 4")
    finally:
        wx.FileDialog = original
    f.on_limpiar(None)
    n = len(mensajes)
    f.on_copiar_resultado(None)
    check("sin resultado: avisa", any("no hay un resultado" in m for m in mensajes[n:]))
    paso8()


def en_formulario(cambios=None, visto=None):
    """
    Al abrirse el formulario guiado (modal) de una operación, anota lo que muestra en
    visto, escribe cambios ({campo: texto}) y pulsa Calcular; con cambios=None, Cancelar.
    """
    visto = {} if visto is None else visto

    def actuar():
        dlg = next((v for v in wx.GetTopLevelWindows() if isinstance(v, wx.Dialog) and v.IsModal()), None)
        visto["abierto"] = dlg is not None
        if dlg is None:
            return
        visto["valores"] = dlg.obtener_valores()
        visto["foco"] = next((c for c, control in dlg.campos.items() if control is wx.Window.FindFocus()), None)
        for campo, valor in (cambios or {}).items():
            dlg.campos[campo].SetValue(valor)
        boton = wx.Window.FindWindowById(wx.ID_OK if cambios is not None else wx.ID_CANCEL, dlg)
        evento = wx.CommandEvent(wx.wxEVT_BUTTON, boton.GetId())
        evento.SetEventObject(boton)
        boton.GetEventHandler().ProcessEvent(evento)
        wx.CallLater(3000, lambda: dlg and dlg.IsModal() and dlg.EndModal(wx.ID_CANCEL))  # respaldo

    wx.CallLater(200, actuar)
    return visto


def paso8():  # derivar con variable elegida: el atajo abre el formulario con la variable enfocada
    f.input_text.SetValue("x*y^2")
    visto = en_formulario({"variable": "y"})
    f.on_operacion("derivar")  # modal: vuelve al pulsar Calcular
    check("formulario: Ctrl+D con varias variables abre el formulario precargado",
          visto.get("abierto") and visto.get("valores", {}).get("expresion") == "x*y^2")
    check("formulario: foco en Variable", visto.get("foco") == "variable")
    cuando_libre(paso9)


def ayuda_con_escape(nombre, comprobar_texto):
    """
    Abre la ayuda (F1) de verdad, comprueba su ventana y la cierra con Escape. Devuelve
    el control que tiene el foco al volver. El cuadro de Resultados no debe cambiar.
    """
    from interfaz.dialogo_ayuda import DialogoAyuda
    visto = {}

    def revisar():
        dlg = next((v for v in wx.GetTopLevelWindows() if isinstance(v, DialogoAyuda) and v.IsModal()), None)
        visto["abierta"] = dlg is not None
        if dlg is None:
            return
        visto["texto"] = comprobar_texto(dlg.texto.GetValue())
        visto["foco"] = wx.Window.FindFocus() is dlg.texto and dlg.texto.GetInsertionPoint() == 0
        visto["solo_lectura"] = not dlg.texto.IsEditable()
        tecla = wx.KeyEvent(wx.wxEVT_CHAR_HOOK)
        tecla.SetKeyCode(wx.WXK_ESCAPE)
        tecla.SetEventObject(dlg.texto)
        dlg.GetEventHandler().ProcessEvent(tecla)
        # Respaldo: si Escape no la cerrara, se cierra igual para no bloquear el resto
        wx.CallLater(2000, lambda: dlg and dlg.IsModal() and dlg.EndModal(wx.ID_ABORT))

    previo = f.output_text.GetValue()
    f.input_text.SetFocus()
    wx.CallLater(300, revisar)
    f.mostrar_ayuda(None)  # modal: vuelve al cerrarse
    check(f"{nombre}: se abre en una ventana aparte", visto.get("abierta"))
    check(f"{nombre}: texto del manual", visto.get("texto"))
    check(f"{nombre}: foco al principio del manual", visto.get("foco"))
    check(f"{nombre}: cuadro de solo lectura", visto.get("solo_lectura"))
    check(f"{nombre}: Escape la cierra", not any(isinstance(v, DialogoAyuda) and v.IsModal()
                                                 for v in wx.GetTopLevelWindows()))
    check(f"{nombre}: no borra el resultado", f.output_text.GetValue() == previo)
    check(f"{nombre}: el foco vuelve a la entrada", wx.Window.FindFocus() is f.input_text)


def teclado():  # Ctrl+N, F6 y Escape en Resultados
    ops = f.GetMenuBar().GetMenu(f.GetMenuBar().FindMenu("Calcular"))
    guiado = next(i for i in ops.GetMenuItems() if i.GetItemLabelText() == "Nuevo cálculo guiado")
    check("Ctrl+N: en «Nuevo cálculo guiado»",
          (guiado.GetAccel().GetFlags(), guiado.GetAccel().GetKeyCode()) == (wx.ACCEL_CTRL, ord("N")))
    f.input_text.SetFocus()
    check("F6: de la entrada a Resultados", f.alternar_foco() is f.output_text
          and wx.Window.FindFocus() is f.output_text)
    check("F6: de Resultados a la entrada", f.alternar_foco() is f.input_text
          and wx.Window.FindFocus() is f.input_text)
    f.btn_calc.SetFocus()
    check("F6: desde un botón, a Resultados", f.alternar_foco() is f.output_text)
    tecla = wx.KeyEvent(wx.wxEVT_KEY_DOWN)
    tecla.SetKeyCode(wx.WXK_ESCAPE)
    f.output_text.SetFocus()
    f._on_tecla_resultados(tecla)
    check("Escape en Resultados: vuelve a la entrada", wx.Window.FindFocus() is f.input_text)


def paso9():  # ayuda, atajos de teclado y cambio de idioma
    check("derivar vía fachada con variable elegida", f.output_text.GetValue().startswith("RESULTADO: 2*x*y"))
    ayuda_con_escape("ayuda", lambda t: "Ctrl + G" in t and "x*sin(x)" in t and "[F6]" in t and "[Ctrl + N]" in t)
    teclado()
    f.on_idioma("en")
    mb = f.GetMenuBar()
    check("inglés: menús traducidos", mb.FindMenu("Calculate") != wx.NOT_FOUND and mb.FindMenu("Result") != wx.NOT_FOUND)
    check("inglés: etiquetas traducidas", f.btn_calc.GetLabel() == "&Calculate (Ctrl+Enter)")
    check("inglés: Options and language en Calculate",
          any(i.GetItemLabelText() == "Options and language..."
              for i in mb.GetMenu(mb.FindMenu("Calculate")).GetMenuItems()))
    f.input_text.SetValue("x^3"); f.on_operacion("derivar")
    def despues():
        check("inglés: resultado traducido", f.output_text.GetValue().startswith("RESULT: 3*x**2"))
        ayuda_con_escape("inglés: ayuda", lambda t: t.startswith("USER MANUAL") and "[F6]" in t)
        f.on_idioma("es")
        check("vuelta a español", f.GetMenuBar().FindMenu("Calcular") != wx.NOT_FOUND
              and f.lbl_info.GetValue().startswith("Escriba"))
        paso10()
    cuando_libre(despues)


def paso10():  # historial
    from interfaz import ventana_historial
    entradas = f.historial.entradas()
    check("historial: guarda los cálculos correctos (no los errores)",
          len(entradas) >= 4 and not any(r.es_error for r in entradas))
    check("historial: menú Historial", f.GetMenuBar().FindMenu("Historial") != wx.NOT_FOUND)

    # El diálogo (sin mostrarlo): lista, la más reciente primero, y Suprimir
    dlg = ventana_historial.DialogoHistorial(f, f.historial)
    lineas = dlg.lista.GetStrings()
    check("historial: lista con la más reciente primero",
          len(lineas) == len(entradas) and lineas[0].startswith(f"{len(entradas)}. Derivada: x^3"))
    check("historial: primera fila seleccionada", dlg.lista.GetSelection() == 0)
    evento = wx.KeyEvent(wx.wxEVT_KEY_DOWN)
    evento.SetKeyCode(wx.WXK_DELETE)
    dlg._on_tecla(evento)
    check("historial: Suprimir elimina", len(f.historial) == len(entradas) - 1)
    # Exportar desde la ventana del historial: la operación elegida y todo el historial
    original_dlg = wx.FileDialog
    wx.FileDialog = DialogoGuardarFalso
    try:
        DialogoGuardarFalso.indice = list(main.exportar.FORMATOS).index("json")
        dlg._on_exportar(None)
        datos = json.load(open(os.path.join(carpeta_tmp, "exportado.json"), encoding="utf-8"))
        elegido = dlg.seleccionado()
        check("historial: botón Exportar operación",
              (datos["operation"], datos["input"]) == (elegido.operacion, elegido.entrada))
        dlg._on_exportar_todo(None)
        datos = json.load(open(os.path.join(carpeta_tmp, "exportado.json"), encoding="utf-8"))
        check("historial: botón Exportar todo el historial", len(datos["entries"]) == len(f.historial))
    finally:
        wx.FileDialog = original_dlg
    check("historial: los botones de exportar siguen abiertos (no cierran)", dlg.accion is None)
    dlg.Destroy()

    # Mostrar y Usar entrada desde la ventana principal (ShowModal simulado)
    original = ventana_historial.DialogoHistorial.ShowModal
    gauss = next(r for r in f.historial.entradas() if r.operacion == "sistema_clasico")

    def elegir(accion):
        def mostrar_modal(self):
            self.accion, self.elegido = accion, gauss
            return wx.ID_OK
        return mostrar_modal

    try:
        ventana_historial.DialogoHistorial.ShowModal = elegir(ventana_historial.MOSTRAR)
        f.on_ver_historial(None)
        check("historial: Mostrar vuelve a mostrar el resultado",
              f.output_text.GetValue() == gauss.texto and f.ultimo_resultado is gauss)
        cantidad = len(f.historial)
        f.on_copiar_resultado(None)
        check("historial: el resultado mostrado se puede copiar", portapapeles() == "x = 6, y = 4")
        check("historial: Mostrar no duplica la entrada", len(f.historial) == cantidad)
        ventana_historial.DialogoHistorial.ShowModal = elegir(ventana_historial.USAR_ENTRADA)
        f.on_ver_historial(None)
        check("historial: Usar entrada", f.input_text.GetValue() == "x + y = 10\nx - y = 2")
    finally:
        ventana_historial.DialogoHistorial.ShowModal = original

    # Exportar el historial completo (Ctrl+Mayús+E, ya sin opción de menú)
    original_dlg = wx.FileDialog
    wx.FileDialog = DialogoGuardarFalso
    try:
        DialogoGuardarFalso.indice = list(main.exportar.FORMATOS).index("json")
        f.on_exportar_historial(None)
        datos = json.load(open(os.path.join(carpeta_tmp, "exportado.json"), encoding="utf-8"))
        check("historial: exportar todo", len(datos["entries"]) == len(f.historial))
    finally:
        wx.FileDialog = original_dlg

    # Se guarda en disco: al abrir de nuevo la calculadora vuelve el mismo historial
    guardado = main.Historial(main.ruta_historial()).entradas()
    check("historial: se conserva al volver a abrir",
          main.ruta_historial().startswith(carpeta_appdata)
          and [r.entrada for r in guardado] == [r.entrada for r in f.historial.entradas()])
    paso11()


def paso11():  # cada operación del registro: calcula directo o abre su formulario precargado
    from nucleo.puente import REGISTRO
    sistema = "x + y = 10\nx - y = 2"
    # clave: (entrada, cambios en el formulario (None: se calcula sin formulario), variante del
    # submenú, (método, argumentos, descripción))
    casos = {
        "evaluar": ("5x^3", None, None, ("evaluar", ("5x^3",), "la evaluación")),
        "simplificar": ("5x^3", None, None, ("simplificar", ("5x^3",), "la simplificación")),
        "factorizar": ("5x^3", None, None, ("factorizar", ("5x^3",), "la factorización")),
        # Una sola variable: se calcula sin preguntar
        "derivar": ("5x^3", None, None, ("derivar", ("5x^3", None), "la derivada")),
        # Falta el orden: formulario con la función y la variable detectada ya escritas
        "derivada_n": ("5x^3", {"orden": "3"}, None,
                       ("derivada_enecima", ("5x^3", "x", 3), "la derivada de orden 3")),
        # Integrar una constante: el formulario pide la variable
        "integrar": ("5", {"variable": "t"}, None, ("integrar", ("5", "t"), "la integral")),
        "integral_definida": ("x^2", {"inferior": "0", "superior": "oo"}, None,
                              ("integral_definida", ("x^2", "x", "0", "oo"), "la integral definida")),
        "limite": ("sin(x)/x", {"tendencia": "0"}, None, ("limite", ("sin(x)/x", "x", "0"), "el límite")),
        "tangente": ("x^3 - 2x", {"punto": "1"}, None,
                     ("recta_tangente", ("x^3 - 2x", "x", "1"), "la recta tangente")),
        "extremos": ("x^3 - 3x", None, None, ("extremos", ("x^3 - 3x", None), "el estudio de extremos")),
        "implicita": ("x^2 + y^2 = 25", None, None,
                      ("derivada_implicita", ("x^2 + y^2 = 25",), "la derivada implícita")),
        "edo": ("y' = 2*x*y", None, None,
                ("ecuacion_diferencial", ("y' = 2*x*y",), "la ecuación diferencial")),
        # Orden 3 y punto 0 ya vienen en el formulario
        "taylor": ("exp(x)", {}, None,
                   ("taylor", ("exp(x)", "x", 3, "0"), "el polinomio de Taylor de orden 3")),
        "ecuacion": ("x^2 - 4 <= 0", None, None, ("ecuacion", ("x^2 - 4 <= 0",), "la ecuación")),
        "gauss": (sistema, None, None, ("sistema_gauss", (sistema.split("\n"),), "el sistema por Gauss-Jordan")),
        "sistema_clasico": (sistema, None, "reduccion",
                            ("sistema_clasico", (sistema.split("\n"), "reduccion"), "el sistema por reducción")),
        "inversa": ("1 2\n3 4", None, None, ("inversa", ("1 2\n3 4",), "la matriz inversa")),
        "determinante": ("1 2\n3 4", None, None, ("determinante", ("1 2\n3 4",), "el determinante")),
    }
    check("registro: cada operación tiene caso", set(casos) == {op.clave for op in REGISTRO})
    llamadas = []
    original_ejecutar = f._ejecutar
    f._ejecutar = lambda metodo, args, descripcion, al_finalizar=None: llamadas.append((metodo, args, descripcion))
    try:
        for op in REGISTRO:
            entrada, cambios, variante, esperado = casos[op.clave]
            f.input_text.SetValue(entrada)
            llamadas.clear()
            visto = en_formulario(cambios) if cambios is not None else {}
            f.on_operacion(op.clave, variante)
            if cambios is None:
                check(f"registro: {op.clave} (directo)", llamadas == [esperado])
            else:
                check(f"registro: {op.clave} (formulario)", llamadas == [esperado] and visto.get("abierto")
                      and visto["valores"].get("expresion") == entrada)
        # Cancelar el formulario no calcula nada y el foco vuelve a la entrada
        f.input_text.SetValue("5"); llamadas.clear()
        visto = en_formulario(None)
        f.on_operacion("integrar")
        check("registro: cancelar el formulario no calcula", llamadas == [] and visto.get("abierto"))
        check("registro: tras cancelar, el foco vuelve a la entrada", wx.Window.FindFocus() is f.input_text)
        # Con la entrada vacía se abre el formulario vacío (antes: aviso de campo vacío)
        f.input_text.SetValue(""); llamadas.clear(); n = len(mensajes)
        visto = en_formulario(None)
        f.on_operacion("taylor")
        check("registro: entrada vacía abre el formulario sin avisar",
              visto.get("abierto") and visto["valores"]["expresion"] == "" and len(mensajes) == n)
        # Ctrl+Enter con una sola línea con =, < o > resuelve la ecuación o inecuación
        f.input_text.SetValue("2*x + 1 > 7"); llamadas.clear(); f.on_evaluar_inteligente(None)
        check("Ctrl+Enter: una inecuación se resuelve",
              llamadas == [("ecuacion", ("2*x + 1 > 7",), "la ecuación")])
        f.input_text.SetValue("x + y = 10\nx - y = 2"); llamadas.clear(); f.on_evaluar_inteligente(None)
        check("Ctrl+Enter: varias líneas siguen siendo un sistema", llamadas[0][0] == "sistema_gauss")
        f.input_text.SetValue("y' = 2*x*y\ny(0) = 1"); llamadas.clear(); f.on_evaluar_inteligente(None)
        check("Ctrl+Enter: una ecuación diferencial va a EDO", llamadas[0][0] == "ecuacion_diferencial")
        # Un error de sintaxis se avisa antes de abrir el formulario
        n = len(mensajes)
        f.input_text.SetValue("sin(x"); llamadas.clear(); f.on_operacion("integral_definida")
        abiertos = [v for v in wx.GetTopLevelWindows() if isinstance(v, wx.Dialog) and v.IsModal()]
        check("sintaxis: se avisa sin abrir el formulario",
              llamadas == [] and not abiertos and any("sintaxis" in m for m in mensajes[n:]))
    finally:
        f._ejecutar = original_ejecutar
    paso12()


def paso12():  # opción "Mostrar el paso a paso" (Ctrl+Shift+P)
    from nucleo import configuracion
    mb = f.GetMenuBar()
    resultado = mb.GetMenu(mb.FindMenu("Resultado"))
    casilla = resultado.GetMenuItems()[0]
    check("modo: menú Resultado con la casilla marcada",
          casilla.IsCheckable() and casilla.IsChecked() and "Ctrl+Shift+P" in casilla.GetItemLabel())
    f.input_text.SetValue("x^2*sin(x)"); f.on_operacion("derivar")

    def despues():
        res = f.ultimo_resultado
        check("modo: por defecto, paso a paso", f.output_text.GetValue() == res.texto)
        f.on_modo_respuesta(None)
        check("modo: solo el resultado vuelve a mostrar el actual", f.output_text.GetValue() == main.exportar.resumen(res))
        check("modo: se guarda", configuracion.leer(configuracion.MODO_RESPUESTA) == "resultado")
        mb = f.GetMenuBar()
        check("modo: la casilla se desmarca",
              not mb.GetMenu(mb.FindMenu("Resultado")).GetMenuItems()[0].IsChecked())
        f.input_text.SetValue("x^3"); f.on_operacion("derivar")
        cuando_libre(despues_nuevo)

    def despues_nuevo():
        check("modo: un cálculo nuevo sale sin el paso a paso",
              f.output_text.GetValue().splitlines() == ["RESULTADO: 3*x**2", "Operación: Derivada",
                                                       "Entrada: x^3", "Variable: x"])
        check("modo: el historial guarda la explicación completa", f.historial.entradas()[-1].texto.count("\n") > 5)
        f.on_copiar_explicacion(None)
        check("modo: Copiar explicación sigue copiando el paso a paso", portapapeles() == f.ultimo_resultado.texto)
        f.on_modo_respuesta(None)
        check("modo: vuelve al paso a paso", f.output_text.GetValue() == f.ultimo_resultado.texto
              and configuracion.leer(configuracion.MODO_RESPUESTA) == "pasos")
        f.on_limpiar(None)
        n = len(mensajes)
        f.on_modo_respuesta(None)
        check("modo: sin resultado, lo confirma con un diálogo", any("solo el resultado" in m for m in mensajes[n:]))
        f.on_modo_respuesta(None)
        paso13()

    cuando_libre(despues)


def esperar(condicion, siguiente, limite=10):
    """Llama a siguiente() cuando se cumple condicion() (o se agota el límite)."""
    inicio = time.monotonic()
    def comprobar():
        if condicion() or time.monotonic() - inicio > limite:
            siguiente()
        else:
            wx.CallLater(50, comprobar)
    wx.CallLater(50, comprobar)


class DialogoMensajeFalso:
    """Sustituye a wx.MessageDialog: guarda el mensaje y 'pulsa' el botón de respuesta."""
    respuesta = None
    mensajes = []
    def __init__(self, padre, mensaje, *a, **k): DialogoMensajeFalso.mensajes.append(mensaje)
    def SetYesNoCancelLabels(self, *etiquetas): self.etiquetas = etiquetas
    def ShowModal(self): return DialogoMensajeFalso.respuesta
    def Destroy(self): pass


def paso13():  # actualizaciones: buscar, ofrecer, omitir, descargar e instalar (red simulada)
    from nucleo import actualizador
    from nucleo import configuracion
    mb = f.GetMenuBar()
    from interfaz.dialogo_opciones import DialogoOpciones
    dlg = DialogoOpciones(f, "es", True, f.buscar_al_iniciar)
    check("actualizar: casilla 'al iniciar' marcada por defecto en Opciones e idioma",
          dlg.buscar_al_iniciar is True and "actualizaciones" in dlg.casilla_actualizaciones.GetLabel())
    dlg.Destroy()
    check("actualizar: opción en el menú Ayuda", any("actualizaciones" in i.GetItemLabelText()
                                                    for i in mb.GetMenu(mb.FindMenu("Ayuda")).GetMenuItems()))
    f.on_buscar_al_iniciar(None)
    check("actualizar: desmarcar 'al iniciar' se guarda",
          configuracion.leer(configuracion.BUSCAR_ACTUALIZACIONES) is False and f.buscar_al_iniciar is False)
    f.on_buscar_al_iniciar(None)

    nueva = actualizador.Actualizacion("9.0.0", "- Novedad de prueba", "https://ejemplo/v9.0.0",
                                       url_instalador="https://ejemplo/setup.exe",
                                       nombre_instalador="setup.exe", tamano=4 * 1048576)
    respuestas = {"buscar": None}
    llamadas = []

    def buscar():
        if isinstance(respuestas["buscar"], Exception):
            raise respuestas["buscar"]
        return respuestas["buscar"]

    def descargar(act, progreso):
        for i in range(1, 5):
            time.sleep(0.15)
            if not progreso(i * 1048576, act.tamano):
                raise actualizador.DescargaCancelada()
        return os.path.join(carpeta_tmp, "setup.exe")

    originales = (actualizador.buscar_actualizacion, actualizador.descargar, actualizador.instalar,
                  main.es_instalada, wx.MessageDialog)
    actualizador.buscar_actualizacion = buscar
    actualizador.descargar = descargar
    actualizador.instalar = lambda ruta: llamadas.append(("instalar", ruta))
    main.es_instalada = lambda: True
    wx.MessageDialog = DialogoMensajeFalso
    f.Close = lambda *a: llamadas.append(("cerrar",))

    def restaurar():
        (actualizador.buscar_actualizacion, actualizador.descargar, actualizador.instalar,
         main.es_instalada, wx.MessageDialog) = originales
        del f.Close

    def buscando(): return f._buscando_actualizacion

    # 1. Ya está al día
    n = len(mensajes)
    f._buscar_actualizaciones(False)
    def al_dia():
        check("actualizar: al día lo dice", any("Ya tiene la última versión" in m for m in mensajes[n:]))
        check("actualizar: info restaurada", f.lbl_info.GetValue().startswith("Escriba"))
        respuestas["buscar"] = actualizador.ErrorActualizacion("No hay conexión con GitHub (prueba).")
        m = len(mensajes)
        f._buscar_actualizaciones(False)
        esperar(lambda: not buscando(), lambda: sin_conexion(m))

    # 2. Sin conexión: la búsqueda manual avisa; la automática calla
    def sin_conexion(m):
        check("actualizar: sin conexión avisa", any("No hay conexión con GitHub" in x for x in mensajes[m:]))
        m = len(mensajes)
        f._buscar_actualizaciones(True)
        esperar(lambda: not buscando(), lambda: automatica_sin_conexion(m))

    def automatica_sin_conexion(m):
        check("actualizar: la búsqueda al iniciar no avisa si falla", len(mensajes) == m)
        respuestas["buscar"] = nueva
        DialogoMensajeFalso.respuesta = wx.ID_CANCEL  # Más tarde
        f._buscar_actualizaciones(False)
        esperar(lambda: not buscando(), mas_tarde)

    # 3. Versión nueva: Más tarde no cambia nada; Omitir la recuerda
    def mas_tarde():
        ofrecido = DialogoMensajeFalso.mensajes[-1] if DialogoMensajeFalso.mensajes else ""
        check("actualizar: ofrece la versión nueva con sus novedades", "9.0.0" in ofrecido and "Novedad de prueba" in ofrecido)
        check("actualizar: Más tarde no descarga ni omite",
              not llamadas and configuracion.leer(configuracion.VERSION_OMITIDA) is None)
        DialogoMensajeFalso.respuesta = wx.ID_NO  # Omitir esta versión
        f._buscar_actualizaciones(False)
        esperar(lambda: not buscando(), omitir)

    def omitir():
        check("actualizar: Omitir la recuerda", configuracion.leer(configuracion.VERSION_OMITIDA) == "9.0.0")
        DialogoMensajeFalso.mensajes.clear()
        f._buscar_actualizaciones(True)
        esperar(lambda: not buscando(), omitida_al_iniciar)

    def omitida_al_iniciar():
        check("actualizar: la omitida no se ofrece al iniciar", not DialogoMensajeFalso.mensajes)
        # 4. Actualizar ahora: descarga con progreso, instala y cierra
        DialogoMensajeFalso.respuesta = wx.ID_YES
        f._buscar_actualizaciones(False)
        esperar(lambda: llamadas, actualizado, limite=15)

    def actualizado():
        check("actualizar: descarga, instala y cierra",
              llamadas == [("instalar", os.path.join(carpeta_tmp, "setup.exe")), ("cerrar",)])
        check("actualizar: avisa antes de cerrar", any("se cerrará para instalar" in m for m in mensajes))
        # 5. Si se rechaza el permiso de administrador, sigue abierta
        def rechazar(ruta): raise actualizador.ErrorActualizacion("cancelada por el usuario")
        actualizador.instalar = rechazar
        llamadas.clear()
        n = len(mensajes)
        f._buscar_actualizaciones(False)
        esperar(lambda: any("No se instaló" in m for m in mensajes[n:]), lambda: rechazado(n), limite=15)

    def rechazado(n):
        check("actualizar: permiso rechazado, avisa y no cierra",
              any("No se instaló" in m for m in mensajes[n:]) and not llamadas)
        restaurar()
        fin()

    esperar(lambda: not buscando(), al_dia)


def fin():
    calculando = f.proceso._proceso
    f.Close()  # como el usuario: al cerrar la última ventana termina el bucle de eventos
    check("cerrar: termina el proceso de cálculo", not calculando.is_alive())
    for n, ok in resultados: print(("OK  " if ok else "FAIL"), n)
    fallos = sum(not ok for _, ok in resultados)
    print(f"\n{len(resultados) - fallos}/{len(resultados)} comprobaciones correctas")
    app.codigo_salida = 1 if fallos else 0


if __name__ == "__main__":
    # El historial se guarda junto a la configuración: una carpeta temporal en lugar de la del usuario
    carpeta_appdata = tempfile.mkdtemp()
    os.environ["APPDATA"] = carpeta_appdata
    # Se comparan los textos del código, no los de locales/es.json (editable)
    os.environ["CALCULADORA_TEXTOS_ORIGEN"] = "1"
    import wx
    wx.MessageBox = lambda msg, *a, **k: mensajes.append(msg)
    from nucleo import i18n
    i18n.guardar_idioma = lambda codigo: None
    i18n.establecer_idioma("es")
    import main
    from nucleo_pruebas import NucleoPruebas

    app = wx.App()
    f = main.CalculadoraAccesible(nucleo=NucleoPruebas); f.Show()
    carpeta_tmp = tempfile.mkdtemp()

    wx.CallLater(200, paso1)
    app.codigo_salida = 1
    def tiempo_agotado():
        # Lo comprobado hasta aquí indica en qué paso se quedó
        for n, ok in resultados: print(("OK  " if ok else "FAIL"), n)
        abiertas = [f"{type(v).__name__} {v.GetTitle()!r}" for v in wx.GetTopLevelWindows()]
        print(f"TIEMPO AGOTADO tras {len(resultados)} comprobaciones; ventanas abiertas: {abiertas}", flush=True)
        os._exit(1)  # el bucle de eventos puede no terminar (ver "Pendiente" en el CHANGELOG)
    wx.CallLater(60000, tiempo_agotado)
    app.MainLoop()
    sys.exit(app.codigo_salida)
