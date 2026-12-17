import multiprocessing
import os
import re
import sys
import threading

import wx
import wx.lib.dialogs

from nucleo import actualizador, portable
from nucleo import configuracion
from nucleo import exportar
from nucleo import i18n
from nucleo.i18n import N_, tr
from nucleo.historial import Historial, ruta_historial
from nucleo.parser_matematico import ParserMatematico
from nucleo.proceso_calculo import ProcesoCalculo
from nucleo.puente import OPERACION, REGISTRO, CoreMatematico, ResultadoOperacion
from interfaz import ventana_historial
from interfaz import interfaz_guiada
from interfaz.dialogo_ayuda import DialogoAyuda, leer_ayuda
from interfaz.dialogo_opciones import DialogoOpciones
from interfaz.exportacion import exportar_con_dialogo
from interfaz.formularios_guiados import CATEGORIAS_OPERACIONES, formularios_por_categoria
from interfaz.herramientas_matematicas import instalar_menu, boton_catalogo
from interfaz.portapapeles import poner_en_portapapeles
from _version import __version__


def es_instalada() -> bool:
    """True en el ejecutable compilado; False al ejecutar el código fuente (las pruebas lo sustituyen)."""
    return getattr(sys, "frozen", False)


def es_portable() -> bool:
    """True en la versión portable compilada (portable.txt junto al .exe; las pruebas lo sustituyen)."""
    return es_instalada() and portable.es_portable()


def texto_info():
    return tr("Escriba su expresión. F1 Ayuda. Alt para menús.")


# --- NAVEGACIÓN POR PASOS EN EL CUADRO DE RESULTADOS (Alt+Abajo / Alt+Arriba) ---

_INICIO_DE_PASO = re.compile(r"^\d+\. ", re.MULTILINE)


def inicios_de_pasos(texto: str) -> list:
    """
    Posiciones (índices en el texto) donde empieza cada paso numerado ("1. ", "2. "...)
    de la sección "PASO A PASO:" / "STEP BY STEP:". Lista vacía si no hay esa sección.
    Solo cuentan las líneas que empiezan por el número: los detalles van sangrados.
    """
    encabezados = {tr("PASO A PASO:"), "PASO A PASO:", "STEP BY STEP:"}
    posicion = 0
    for linea in texto.splitlines(keepends=True):
        posicion += len(linea)
        if linea.strip() in encabezados:
            return [m.start() for m in _INICIO_DE_PASO.finditer(texto, posicion)]
    return []


def paso_vecino(inicios: list, actual: int, direccion: int):
    """Inicio del paso siguiente (direccion > 0) o anterior (< 0) a la posición actual; None si no hay."""
    if direccion > 0:
        return next((p for p in inicios if p > actual), None)
    return next((p for p in reversed(inicios) if p < actual), None)


# --- Ctrl+Enter: ¿es una ecuación diferencial? ---

# y', y'', x' (también con los apóstrofes tipográficos) o dy/dx, d2y/dx2, dy(x)/dx, dx/dt
_DERIVADA_ORDINARIA = re.compile(
    r"[a-z]\s*['’′]"
    r"|(?<![a-z_])d\s*\^?\s*\d*\s*[a-z](?:\(\s*[a-z]\s*\))?\s*/\s*d\s*[a-z]")
# Diferenciales sueltos (forma M dx + N dy = 0): dx, dy... como palabra aparte
_DIFERENCIAL = re.compile(r"(?<![a-z0-9_])d([a-z])(?![a-z0-9_(])")


def es_ecuacion_diferencial(texto: str) -> bool:
    """True si la entrada es una ecuación (tiene =) escrita con derivadas ordinarias o diferenciales."""
    if "=" not in texto:
        return False
    minusculas = texto.lower()
    if _DERIVADA_ORDINARIA.search(minusculas):
        return True
    # Con dos diferenciales distintos (dx y dy): un solo "dx" puede ser un producto d*x
    return len(set(_DIFERENCIAL.findall(minusculas))) >= 2


class CalculadoraAccesible(wx.Frame):
    # Si un cálculo tarda más que esto, se abre el diálogo "Calculando…" (NVDA lo anuncia)
    MS_ANTES_DE_AVISAR = 600
    # Espera tras abrir la ventana antes de buscar actualizaciones (no retrasa el arranque)
    MS_ANTES_DE_BUSCAR_ACTUALIZACIONES = 3000
    # Versión portable recién actualizada: espera antes de confirmar que arrancó bien
    MS_ANTES_DE_CONFIRMAR_ARRANQUE = 5000
    # Largo máximo de las novedades de una versión en el diálogo de actualización
    LARGO_MAXIMO_NOVEDADES = 1500

    # Atajo de «Opciones e idioma...». Ctrl+, es el habitual para las preferencias y no lo
    # usa ninguna operación (puente.REGISTRO), ni el editor, ni la ventana (tests/test_dialogo_opciones.py lo comprueba).
    ATAJO_OPCIONES = "Ctrl+,"
    # «Nuevo cálculo guiado»: Ctrl+N (de «nuevo»), libre en el registro, la ventana y los diálogos
    ATAJO_GUIADO = "Ctrl+N"
    # Identificadores de la tabla de atajos de la ventana (crear_atajos)
    ID_EVALUAR, ID_LIMPIAR, ID_ALTERNAR_FOCO, ID_EXPORTAR_HISTORIAL = 1001, 1002, 1003, 1004

    # Barra de menús: Calcular, Resultado, Historial y Ayuda (crear_menus)
    MENU_CALCULAR = N_("&Calcular")

    def __init__(self, nucleo=None):
        """nucleo: clase del núcleo matemático (por defecto CoreMatematico); las pruebas pasan otra."""
        super().__init__(parent=None, title=f"Jansen Calculator v{__version__}", size=(800, 750))

        # Los cálculos se hacen en un proceso aparte, que se puede detener al cancelar.
        # Aquí solo se usa el núcleo para detectar variables (rápido) antes de los diálogos.
        self.core = (nucleo or CoreMatematico)()
        # Para validar la sintaxis antes de pedir datos con diálogos (variable, límites, orden...)
        self.parser = ParserMatematico()
        self.proceso = ProcesoCalculo(fabrica=nucleo)
        # Último resultado mostrado (ResultadoOperacion): lo que se copia y se exporta
        self.ultimo_resultado = None
        # Operaciones guardadas (menú Historial); se conservan entre sesiones
        self.historial = Historial(ruta_historial())
        # Explicación paso a paso o solo el resultado (Opciones e idioma, Ctrl+Shift+P); se recuerda
        self.modo_respuesta = configuracion.leer(configuracion.MODO_RESPUESTA)
        self.buscar_al_iniciar = configuracion.leer(configuracion.BUSCAR_ACTUALIZACIONES)
        self._buscando_actualizacion = False

        # Estado del cálculo en segundo plano. _calculo_actual es un "token" único por
        # cálculo: si el usuario cancela, se pone a None y el resultado tardío se descarta.
        self._calculo_actual = None
        # Hilo que detiene el proceso de cálculo tras Cancelar (la interfaz no lo espera)
        self._hilo_cancelacion = None
        self._dlg_progreso = None
        self._timer_aviso = None
        self._timer_pulso = wx.Timer(self)
        self.Bind(wx.EVT_TIMER, self._on_pulso, self._timer_pulso)

        self._wx_locale = None
        self._aplicar_locale_wx()

        self.init_ui()
        self.crear_menus()
        self.crear_atajos()
        self.Bind(wx.EVT_CLOSE, self._on_cerrar)
        self.Centre()
        self.input_text.SetFocus()

        # Al ejecutar el código fuente no se busca: se actualiza con git
        if es_instalada() and self.buscar_al_iniciar:
            wx.CallLater(self.MS_ANTES_DE_BUSCAR_ACTUALIZACIONES, self._buscar_actualizaciones, True)
        if es_portable():
            # Tras actualizarse sola: el script espera este marcador para no volver atrás.
            # Se escribe unos segundos después de abrir, cuando la ventana ya funciona.
            wx.CallLater(self.MS_ANTES_DE_CONFIRMAR_ARRANQUE, portable.confirmar_arranque, __version__)
            wx.CallAfter(self._avisar_resultado_actualizacion)

    def _on_cerrar(self, event):
        # Detiene el proceso de cálculo, aunque esté a mitad de un cálculo
        self._calculo_actual = None
        self._cerrar_progreso()
        if self._hilo_cancelacion is not None:
            self._hilo_cancelacion.join(10)  # que no arranque otro proceso tras cerrar
        self.proceso.cerrar()
        event.Skip()

    # --- IDIOMA ---

    def _aplicar_locale_wx(self):
        """
        Traduce los textos propios de wxWidgets (botones Aceptar/Cancelar de los diálogos).
        El catálogo de wx está en wx/locale; en el ejecutable compilado se copia a wx_locale/.
        """
        if getattr(sys, "frozen", False):
            carpeta = os.path.join(i18n.carpeta_recursos(), "wx_locale")
        else:
            carpeta = os.path.join(os.path.dirname(wx.__file__), "locale")
        wx.Locale.AddCatalogLookupPathPrefix(carpeta)
        idioma = wx.Locale.FindLanguageInfo(i18n.idioma_actual()).Language
        self._wx_locale = None  # libera el anterior antes de crear el nuevo
        self._wx_locale = wx.Locale(idioma)

    def on_idioma(self, codigo):
        """Cambia el idioma en caliente, lo confirma y devuelve el foco a la entrada."""
        if self.cambiar_idioma(codigo):
            self._confirmar_idioma(codigo)
        self.input_text.SetFocus()

    def cambiar_idioma(self, codigo) -> bool:
        """
        Cambia el idioma sin reiniciar: lo guarda, traduce los textos de wxWidgets y
        reconstruye los menús y las etiquetas de la ventana. False si ya era ese idioma.
        El resultado que se está mostrando se queda como está (se calculó en el otro idioma).
        """
        if codigo == i18n.idioma_actual():
            return False
        i18n.establecer_idioma(codigo)
        i18n.guardar_idioma(codigo)
        self._aplicar_locale_wx()
        self.crear_menus()
        self.actualizar_textos()
        return True

    def _confirmar_idioma(self, codigo):
        wx.MessageBox(tr("Idioma cambiado a {idioma}. Los nuevos resultados se mostrarán en este idioma.",
                         idioma=i18n.IDIOMAS[codigo]),
                      tr("Idioma"), wx.OK | wx.ICON_INFORMATION)

    # --- OPCIONES E IDIOMA (Ctrl+,) ---

    def on_opciones(self, event):
        """
        Abre «Opciones e idioma». Al aceptar guarda las preferencias y las aplica sin
        reiniciar; al cancelar no cambia nada. En los dos casos el foco vuelve al control
        que lo tenía antes (la entrada o los resultados), o a la entrada si ya no existe.
        """
        if self._calculo_actual is not None:
            # Cambiar el idioma a mitad de un cálculo borraría el aviso «Calculando...»
            self._avisar_ocupado()
            return
        origen = wx.Window.FindFocus()
        dlg = DialogoOpciones(self, i18n.idioma_actual(),
                              self.modo_respuesta == configuracion.MODO_PASOS, self.buscar_al_iniciar)
        try:
            aceptado = dlg.ShowModal() == wx.ID_OK
            elegido = (dlg.idioma, dlg.paso_a_paso, dlg.buscar_al_iniciar)
        finally:
            dlg.Destroy()
        if aceptado:
            self.aplicar_opciones(*elegido)
        self._restaurar_foco(origen)

    def aplicar_opciones(self, idioma, paso_a_paso, buscar_al_iniciar):
        """Guarda y aplica las opciones del diálogo. Solo avisa de lo que cambió."""
        if buscar_al_iniciar != self.buscar_al_iniciar:
            self.buscar_al_iniciar = buscar_al_iniciar
            configuracion.guardar(configuracion.BUSCAR_ACTUALIZACIONES, buscar_al_iniciar)
        modo = configuracion.MODO_PASOS if paso_a_paso else configuracion.MODO_RESULTADO
        modo_cambiado = modo != self.modo_respuesta
        if modo_cambiado:
            self.modo_respuesta = modo
            configuracion.guardar(configuracion.MODO_RESPUESTA, modo)
        # Cambiar el idioma reconstruye los menús; si no, se reconstruyen por la casilla del paso a paso
        idioma_cambiado = self.cambiar_idioma(idioma)
        if modo_cambiado and not idioma_cambiado:
            self.crear_menus()
        if idioma_cambiado:
            self._confirmar_idioma(idioma)
        if modo_cambiado and self.ultimo_resultado is not None:
            # Como con Ctrl+Shift+P: el resultado actual se vuelve a mostrar en el nuevo modo
            self.output_text.SetValue(self._texto_resultado(self.ultimo_resultado))
            self.output_text.SetInsertionPoint(0)

    def _restaurar_foco(self, origen):
        """Foco al control de la ventana que lo tenía antes del diálogo; si no, a la entrada."""
        destino = self.input_text
        if origen and origen is not self and wx.GetTopLevelParent(origen) is self and origen.IsShownOnScreen() \
                and origen.IsEnabled() and origen.AcceptsFocusFromKeyboard():
            destino = origen
        destino.SetFocus()

    # --- INTERFAZ ---

    def init_ui(self):
        panel = wx.Panel(self)
        sizer_main = wx.BoxSizer(wx.VERTICAL)

        # Info
        self.lbl_info = TextoInformativo(panel, style=wx.TE_READONLY | wx.BORDER_NONE)
        self.lbl_info.SetBackgroundColour(panel.GetBackgroundColour())
        sizer_main.Add(self.lbl_info, flag=wx.EXPAND | wx.ALL, border=10)

        # Input
        self.lbl_input = wx.StaticText(panel)
        sizer_main.Add(self.lbl_input, flag=wx.LEFT, border=10)
        self.input_text = wx.TextCtrl(panel, style=wx.TE_MULTILINE | wx.TE_PROCESS_ENTER)
        self.input_text.SetFont(wx.Font(14, wx.FONTFAMILY_TELETYPE, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_BOLD))
        sizer_main.Add(self.input_text, proportion=1, flag=wx.EXPAND | wx.LEFT | wx.RIGHT, border=10)

        instalar_menu(self, self.input_text)

        # Botones
        btn_sizer = wx.BoxSizer(wx.HORIZONTAL)
        self.btn_insertar = boton_catalogo(panel, self.input_text)
        btn_sizer.Add(self.btn_insertar, 0, wx.RIGHT, 5)
        self.btn_calc = wx.Button(panel)
        self.btn_calc.Bind(wx.EVT_BUTTON, self.on_evaluar_inteligente)
        self.btn_clear = wx.Button(panel)
        self.btn_guiado = wx.Button(panel)
        self.btn_guiado.Bind(wx.EVT_BUTTON, self.on_calculo_guiado)
        self.btn_clear.Bind(wx.EVT_BUTTON, self.on_limpiar)
        btn_sizer.Add(self.btn_calc, 1, wx.RIGHT | wx.EXPAND, 5)
        btn_sizer.Add(self.btn_clear, 0, wx.EXPAND)
        btn_sizer.Add(self.btn_guiado, 0, wx.LEFT | wx.EXPAND, 5)
        sizer_main.Add(btn_sizer, flag=wx.EXPAND | wx.ALL, border=10)

        # Output
        self.lbl_res = wx.StaticText(panel)
        sizer_main.Add(self.lbl_res, flag=wx.LEFT, border=10)
        self.output_text = wx.TextCtrl(panel, style=wx.TE_MULTILINE | wx.TE_READONLY | wx.TE_RICH2)
        self.output_text.SetFont(wx.Font(12, wx.FONTFAMILY_ROMAN, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_NORMAL))
        self.output_text.SetBackgroundColour(wx.Colour(250, 250, 250))
        self.output_text.Bind(wx.EVT_KEY_DOWN, self._on_tecla_resultados)
        sizer_main.Add(self.output_text, proportion=2, flag=wx.EXPAND | wx.ALL, border=10)

        self.panel = panel
        panel.SetSizer(sizer_main)
        self.actualizar_textos()

    def actualizar_textos(self):
        """Etiquetas de la ventana en el idioma actual (también al cambiar de idioma)."""
        self.lbl_info.SetValue(texto_info())
        self.lbl_input.SetLabel(tr("&Entrada Matemática:"))
        self.btn_calc.SetLabel(tr("&Calcular (Ctrl+Enter)"))
        self.btn_clear.SetLabel(tr("&Borrar (Ctrl+Retroceso)"))
        self.btn_insertar.SetLabel(tr("Insertar expresión..."))
        self.btn_insertar.SetName(tr("Insertar expresión..."))
        self.btn_guiado.SetLabel(tr("Nuevo cálculo guiado"))
        self.btn_guiado.SetName(tr("Nuevo cálculo guiado"))
        self.lbl_res.SetLabel(tr("&Resultados:"))
        self.panel.Layout()

    def crear_atajos(self):
        entries = [
            wx.AcceleratorEntry(wx.ACCEL_CTRL, wx.WXK_RETURN, self.ID_EVALUAR),
            wx.AcceleratorEntry(wx.ACCEL_CTRL, wx.WXK_BACK, self.ID_LIMPIAR),
            # F6: pasar de la entrada a los resultados y viceversa (como entre paneles en Windows)
            wx.AcceleratorEntry(wx.ACCEL_NORMAL, wx.WXK_F6, self.ID_ALTERNAR_FOCO),
            # Ctrl+Mayús+E: exportar todo el historial. Ya no tiene opción de menú (está en la
            # ventana del historial, botón «Exportar todo el historial...»), pero se conserva el atajo
            wx.AcceleratorEntry(wx.ACCEL_CTRL | wx.ACCEL_SHIFT, ord("E"), self.ID_EXPORTAR_HISTORIAL),
        ]
        self.SetAcceleratorTable(wx.AcceleratorTable(entries))
        self.Bind(wx.EVT_MENU, self.on_evaluar_inteligente, id=self.ID_EVALUAR)
        self.Bind(wx.EVT_MENU, self.on_limpiar, id=self.ID_LIMPIAR)
        self.Bind(wx.EVT_MENU, lambda e: self.alternar_foco(), id=self.ID_ALTERNAR_FOCO)
        self.Bind(wx.EVT_MENU, self.on_exportar_historial, id=self.ID_EXPORTAR_HISTORIAL)

    def _foco_en_resultados(self) -> bool:
        """True si el foco está en el cuadro de resultados (o en algo dentro de él)."""
        ventana = wx.Window.FindFocus()
        while ventana is not None and ventana is not self:
            if ventana is self.output_text:
                return True
            ventana = ventana.GetParent()
        return False

    def alternar_foco(self):
        """
        F6: desde Resultados, a la entrada; desde cualquier otro sitio (la entrada, un
        botón...), a Resultados. Si Resultados está vacío también va allí: el lector
        anuncia «Resultados... en blanco», y F6 o Escape devuelven a la entrada.
        Devuelve el control que recibe el foco.
        """
        destino = self.input_text if self._foco_en_resultados() else self.output_text
        destino.SetFocus()
        return destino

    def _item(self, menu, texto, atajo, manejador):
        """Añade una opción de menú. El atajo va aparte: wx lo reconoce en inglés (Ctrl+Shift)."""
        etiqueta = tr(texto) + (f"\t{atajo}" if atajo else "")
        self.Bind(wx.EVT_MENU, manejador, menu.Append(wx.ID_ANY, etiqueta))

    @staticmethod
    def con_mnemonico(texto, usadas):
        """
        Añade un & (Alt+letra) a un texto sin él: en la primera letra que no use ya otra
        opción del mismo menú (usadas, en minúsculas; se actualiza). Sin letra libre, sin &.
        """
        if "&" in texto:
            usadas.add(texto[texto.index("&") + 1].lower())
            return texto
        for posicion, letra in enumerate(texto):
            if letra.isalpha() and letra.lower() not in usadas:
                usadas.add(letra.lower())
                return texto[:posicion] + "&" + texto[posicion:]
        return texto

    def _item_operacion(self, menu, op, etiqueta):
        """Opción de una operación del registro (con su atajo), o submenú si tiene variantes."""
        if op.variantes:
            # Submenú: una opción por variante (p. ej. los métodos clásicos de un sistema 2x2)
            submenu = wx.Menu()
            for variante, nombre in op.variantes.items():
                item = submenu.Append(wx.ID_ANY, tr(nombre))
                self.Bind(wx.EVT_MENU, lambda e, c=op.clave, v=variante: self.on_operacion(c, v), item)
            menu.AppendSubMenu(submenu, etiqueta)
        else:
            atajo = f"\t{op.atajo}" if op.atajo else ""
            self.Bind(wx.EVT_MENU, lambda e, c=op.clave: self.on_operacion(c), menu.Append(wx.ID_ANY, etiqueta + atajo))

    def crear_menus(self):
        """
        Construye (o reconstruye, al cambiar de idioma) la barra de menús: Calcular, Resultado,
        Historial y Ayuda. En Calcular, las operaciones van en un submenú por categoría, las
        mismas del cálculo guiado (formularios_guiados.CATEGORIAS_OPERACIONES), con sus atajos.
        """
        menubar = wx.MenuBar()

        # Calcular: Evaluar, cálculo guiado, una categoría por submenú, opciones y salir
        m_calc = wx.Menu()
        m_calc.Append(self.ID_EVALUAR, tr("Evaluar") + "\tCtrl+Enter")
        self._item(m_calc, N_("Nuevo cálculo guiado"), self.ATAJO_GUIADO, self.on_calculo_guiado)
        m_calc.AppendSeparator()
        # Letras ya usadas en este menú: la de «Opciones e &idioma...» (va al final, pero cuenta)
        usadas = set()
        self.con_mnemonico(tr("Opciones e &idioma..."), usadas)
        for categoria, nombre in CATEGORIAS_OPERACIONES.items():
            submenu = wx.Menu()
            for formulario in formularios_por_categoria(categoria):
                op = formulario.operacion
                # La etiqueta del menú de siempre; Evaluar no tenía: la del formulario
                self._item_operacion(submenu, op, tr(op.etiqueta) if op.etiqueta else tr(formulario.nombre))
            m_calc.AppendSubMenu(submenu, self.con_mnemonico(tr(nombre), usadas))
        m_calc.AppendSeparator()
        self._item(m_calc, N_("Opciones e &idioma..."), self.ATAJO_OPCIONES, self.on_opciones)
        self.Bind(wx.EVT_MENU, lambda e: self.Close(), m_calc.Append(wx.ID_EXIT, tr("Salir") + "\tAlt+F4"))

        # Resultado: cómo se muestra, copiar y exportar
        m_res = wx.Menu()
        item = m_res.AppendCheckItem(wx.ID_ANY, tr("Mostrar el &paso a paso") + "\tCtrl+Shift+P")
        item.Check(self.modo_respuesta == configuracion.MODO_PASOS)
        self.Bind(wx.EVT_MENU, self.on_modo_respuesta, item)
        m_copiar = wx.Menu()
        self._item(m_copiar, N_("&Resultado"), "Ctrl+Shift+C", self.on_copiar_resultado)
        self._item(m_copiar, N_("&Explicación completa"), "Ctrl+Shift+A", self.on_copiar_explicacion)
        self._item(m_copiar, N_("&LaTeX"), "Ctrl+Shift+L", self.on_copiar_latex)
        self._item(m_copiar, N_("&MathML"), "Ctrl+Shift+M", self.on_copiar_mathml)
        m_res.AppendSubMenu(m_copiar, tr("&Copiar como"))
        self._item(m_res, N_("E&xportar a archivo..."), "Ctrl+E", self.on_exportar)

        # Historial: la ventana tiene Copiar, Exportar, Eliminar y Borrar todo
        m_hist = wx.Menu()
        self._item(m_hist, N_("Ver historial..."), "Ctrl+H", self.on_ver_historial)

        m_help = wx.Menu()
        self._item(m_help, N_("Ayuda"), "F1", self.mostrar_ayuda)
        self._item(m_help, N_("Lista de a&tajos de teclado..."), None, self.mostrar_atajos)
        self._item(m_help, N_("Buscar &actualizaciones..."), None, lambda e: self._buscar_actualizaciones(False))

        menubar.Append(m_calc, tr(self.MENU_CALCULAR))
        menubar.Append(m_res, tr("Res&ultado"))
        menubar.Append(m_hist, tr("&Historial"))
        menubar.Append(m_help, tr("A&yuda"))
        self.SetMenuBar(menubar)

    # --- LÓGICA DE UX MEJORADA ---

    def _avisar_ocupado(self):
        wx.MessageBox(tr("Ya hay un cálculo en curso. Espere a que termine o cancélelo."),
                      tr("Calculadora ocupada"), wx.OK | wx.ICON_INFORMATION)

    def obtener_texto(self):
        # Comprobar antes de mostrar diálogos de variable/orden para no pedir datos en vano
        if self._calculo_actual is not None:
            self._avisar_ocupado()
            return None
        txt = self.input_text.GetValue().strip()
        if not txt:
            # ERROR EN DIÁLOGO (User Request)
            wx.MessageBox(tr("El campo de entrada está vacío.\nPor favor escriba una expresión matemática."),
                          tr("Atención"), wx.OK | wx.ICON_WARNING)
            self.input_text.SetFocus()
            return None
        return txt

    def presentar_resultado(self, res: ResultadoOperacion):
        # Si el motor reportó un fallo, mostramos DIÁLOGO
        if res.es_error:
            wx.MessageBox(res.texto, tr("Error Matemático"), wx.OK | wx.ICON_ERROR)
            self.input_text.SetFocus()  # Volvemos al input para que corrija
        else:
            self.ultimo_resultado = res
            self.historial.agregar(res)
            self._mostrar_texto(self._texto_resultado(res))

    def _texto_resultado(self, res: ResultadoOperacion) -> str:
        """El resultado como se muestra: con la explicación paso a paso o solo el resultado."""
        if self.modo_respuesta == configuracion.MODO_RESULTADO:
            return exportar.resumen(res)
        return res.texto

    def on_modo_respuesta(self, event):
        """Alterna entre la explicación paso a paso y solo el resultado (Ctrl+Shift+P)."""
        pasos = self.modo_respuesta != configuracion.MODO_PASOS
        self.modo_respuesta = configuracion.MODO_PASOS if pasos else configuracion.MODO_RESULTADO
        configuracion.guardar(configuracion.MODO_RESPUESTA, self.modo_respuesta)
        self.crear_menus()  # la casilla del menú refleja el modo también si se cambió con el atajo
        if self.ultimo_resultado is not None:
            # El resultado actual se vuelve a mostrar en el nuevo modo: el lector de pantalla
            # lo lee, y así se puede ver el paso a paso de un resultado sin recalcularlo
            self._mostrar_texto(self._texto_resultado(self.ultimo_resultado))
        else:
            wx.MessageBox(tr("Los resultados se mostrarán con la explicación paso a paso.") if pasos
                          else tr("Se mostrará solo el resultado, sin el paso a paso."),
                          tr("Opciones"), wx.OK | wx.ICON_INFORMATION)
            self.input_text.SetFocus()

    def _mostrar_texto(self, texto):
        self.output_text.SetValue(texto)
        self.output_text.SetInsertionPoint(0)
        self.output_text.SetFocus()

    # Alt+Abajo / Alt+Arriba en Resultados: al inicio del paso siguiente o anterior
    TECLAS_PASO = {wx.WXK_DOWN: 1, wx.WXK_NUMPAD_DOWN: 1, wx.WXK_UP: -1, wx.WXK_NUMPAD_UP: -1}

    def _on_tecla_resultados(self, event):
        if event.GetKeyCode() == wx.WXK_ESCAPE and event.GetModifiers() == wx.MOD_NONE:
            self.input_text.SetFocus()  # Escape: de vuelta a la entrada, para escribir otra expresión
            return
        direccion = self.TECLAS_PASO.get(event.GetKeyCode())
        if direccion is None or event.GetModifiers() != wx.MOD_ALT:
            event.Skip()  # el resto de teclas sigue su curso (lectura con el lector de pantalla)
            return
        self.saltar_paso(direccion)  # sin Skip: sin paso al que ir, no se mueve ni pita

    def saltar_paso(self, direccion: int) -> bool:
        """Mueve el cursor al inicio del paso siguiente (1) o anterior (-1). False si no hay."""
        destino = paso_vecino(inicios_de_pasos(self.output_text.GetValue()),
                              self.output_text.GetInsertionPoint(), direccion)
        if destino is None:
            return False
        self.output_text.SetInsertionPoint(destino)
        self.output_text.ShowPosition(destino)
        return True

    # --- CÁLCULO EN SEGUNDO PLANO ---
    # SymPy puede tardar segundos (o no terminar) en simplify/limit/integrate.
    # Si se ejecutara en el hilo de la interfaz, la ventana se congelaría sin que
    # el lector de pantalla anuncie nada. Por eso: los diálogos de datos se muestran
    # aquí (hilo de UI), y el cálculo va al proceso de cálculo (proceso_calculo.py),
    # esperado desde un hilo aparte. Al cancelar se detiene ese proceso.

    def _ejecutar(self, metodo, args, descripcion, al_finalizar=None):
        """
        Ejecuta core.metodo(*args) (que devuelve un ResultadoOperacion) en el proceso de
        cálculo. Si tarda más de MS_ANTES_DE_AVISAR, muestra un diálogo "Calculando…" con
        botón Cancelar. El resultado se presenta en el hilo de la interfaz.
        """
        if self._calculo_actual is not None:
            self._avisar_ocupado()
            return

        token = object()
        self._calculo_actual = token
        self.lbl_info.SetValue(tr("Calculando: {descripcion}...", descripcion=descripcion))
        entrada = self.input_text.GetValue().strip()
        # Si se acaba de cancelar otro cálculo, este espera a que haya un proceso nuevo
        cancelacion = getattr(self, "_hilo_cancelacion", None)

        def trabajo():
            try:
                if cancelacion is not None:
                    cancelacion.join()  # si se acaba de cancelar, espera al proceso nuevo
                resultado = self.proceso.calcular(metodo, *args)
                if resultado is None:
                    return  # cancelado: el proceso ya se detuvo
            except Exception as e:
                resultado = ResultadoOperacion(operacion="", entrada=entrada,
                                               texto=tr("Error inesperado: {error}", error=e), es_error=True)
            wx.CallAfter(self._finalizar_calculo, token, resultado, al_finalizar)

        threading.Thread(target=trabajo, daemon=True).start()
        self._timer_aviso = wx.CallLater(self.MS_ANTES_DE_AVISAR, self._mostrar_progreso, token, descripcion)

    def _mostrar_progreso(self, token, descripcion):
        if token is not self._calculo_actual:
            return  # ya terminó (o se canceló) antes de hacer falta el aviso
        self._dlg_progreso = wx.ProgressDialog(
            tr("Calculando"),
            tr("Calculando {descripcion}. Puede tardar unos segundos.\n"
               "Pulse Cancelar para abandonar este cálculo.", descripcion=descripcion),
            parent=self,
            style=wx.PD_APP_MODAL | wx.PD_CAN_ABORT | wx.PD_ELAPSED_TIME,
        )
        self._timer_pulso.Start(200)

    def _on_pulso(self, event):
        if self._dlg_progreso is None:
            self._timer_pulso.Stop()
            return
        continuar, _ = self._dlg_progreso.Pulse()
        if not continuar:
            self._cancelar_calculo()

    def _cerrar_progreso(self):
        if self._timer_aviso is not None:
            self._timer_aviso.Stop()
            self._timer_aviso = None
        self._timer_pulso.Stop()
        if self._dlg_progreso is not None:
            self._dlg_progreso.Destroy()
            self._dlg_progreso = None

    def _cancelar_calculo(self):
        # El token deja de coincidir, por si el resultado llegó justo antes. El diálogo se
        # cierra y el foco vuelve a la entrada al instante; detener el proceso de cálculo
        # (y arrancar otro para el siguiente) espera a que termine, y eso va en un hilo
        # aparte para que la ventana no se congele. Un cálculo nuevo espera a ese hilo.
        self._calculo_actual = None
        self._cerrar_progreso()
        self.lbl_info.SetValue(tr("Cálculo cancelado.") + " " + texto_info())
        self.input_text.SetFocus()
        self._hilo_cancelacion = threading.Thread(target=self.proceso.cancelar, daemon=True,
                                                  name="CalculadoraAccesible-cancelar")
        self._hilo_cancelacion.start()

    def _finalizar_calculo(self, token, resultado, al_finalizar=None):
        if token is not self._calculo_actual:
            return  # cálculo cancelado: se ignora el resultado tardío
        self._calculo_actual = None
        self._cerrar_progreso()
        self.lbl_info.SetValue(texto_info())
        if al_finalizar is None:
            self.presentar_resultado(resultado)
        else:
            al_finalizar(resultado)

    # --- HANDLERS ---
    # Menús y atajos de las operaciones: si no falta ningún dato se calcula directamente
    # (_calcular); si falta alguno, se abre el formulario guiado de esa operación con la
    # entrada precargada (interfaz_guiada.abrir_formulario). Ya no hay diálogos sueltos
    # encadenados (variable, orden, punto...): todos los datos se piden en un formulario.

    def on_calculo_guiado(self, event):
        if self._calculo_actual is not None:
            self._avisar_ocupado()
            return
        interfaz_guiada.iniciar_calculo_guiado(self)

    def on_evaluar_inteligente(self, event):
        txt = self.obtener_texto()
        if not txt: return
        if es_ecuacion_diferencial(txt):
            clave = "edo"  # y' = 2*x*y, dy/dx = x, (x+y) dx + x dy = 0 (también en varias líneas)
        elif "\n" in txt and "=" in txt:
            clave = "gauss"
        elif any(signo in txt for signo in "=<>≤≥"):
            clave = "ecuacion"  # una sola línea con =, < o >: ecuación o inecuación
        else:
            clave = "evaluar"
        self._calcular(OPERACION[clave], txt)

    def on_operacion(self, clave, variante=None):
        """
        Opción de menú o atajo de una operación del registro (variante: opción de su submenú).
        Con la entrada lista y sin datos que pedir, calcula directamente; si no, abre su
        formulario guiado con la entrada en el primer campo (vacía: el formulario vacío).
        """
        if self._calculo_actual is not None:
            self._avisar_ocupado()
            return
        op = OPERACION[clave]
        txt = self.input_text.GetValue().strip()
        variables = ()
        if txt and op.datos not in self.DATOS_SIN_VARIABLE:
            if not self._sintaxis_valida(txt):
                return
            variables = tuple(self.core.DetectarVariables(txt))
        if self.calculo_directo(op, txt, variables):
            self._calcular(op, txt, variante)
        else:
            interfaz_guiada.abrir_formulario(self, clave, txt, variables, variante)

    # Operacion.datos que no llevan variable: la expresión tal cual o una ecuación por línea
    DATOS_SIN_VARIABLE = ("expresion", "lineas")

    @staticmethod
    def calculo_directo(op, txt, variables) -> bool:
        """
        True si la operación se calcula sin abrir su formulario: hay entrada y no falta
        ningún dato. Expresión: siempre. Sistemas: con 2 ecuaciones o más (una por línea).
        Con variable (derivar, integrar, extremos): si es inequívoca (una sola; ninguna,
        salvo al integrar una constante). Las que piden más datos (orden, punto, tendencia,
        límites) siempre abren su formulario.
        """
        if not txt:
            return False
        if op.datos == "expresion":
            return True
        if op.datos == "lineas":
            return sum(1 for linea in txt.splitlines() if linea.strip()) >= 2
        if op.datos == "expresion_variable":
            return len(variables) == 1 or (not variables and not op.variable_obligatoria)
        return False

    def _calcular(self, op, txt, variante=None):
        """Calcula sin pedir más datos (Ctrl+Enter y los casos de calculo_directo)."""
        if op.datos == "lineas":
            args = (txt.split("\n"),)
        elif op.datos == "expresion_variable":
            args = (txt, None)  # el motor usa la única variable (o x si no hay ninguna)
        else:
            args = (txt,)
        valores = {}
        if variante is not None:
            args = args + (variante,)
            valores["metodo"] = tr(op.variantes[variante]).lower()
        self._ejecutar(op.metodo, args, tr(op.descripcion, **valores))

    def _sintaxis_valida(self, txt) -> bool:
        """
        Comprueba la expresión antes de abrir el formulario: con un error de sintaxis (sin(x
        sin cerrar) no se detectan variables. Si falla, lo dice y devuelve el foco a la entrada.
        """
        try:
            self.parser.parsear(txt)
        except Exception as e:
            wx.MessageBox(tr("La expresión tiene un error de sintaxis:\n{error}", error=e),
                          tr("Error de sintaxis"), wx.OK | wx.ICON_ERROR)
            self.input_text.SetFocus()
            return False
        return True

    def on_limpiar(self, event):
        self.input_text.Clear()
        self.output_text.Clear()
        self.ultimo_resultado = None
        self.input_text.SetFocus()

    # --- COPIAR Y EXPORTAR ---

    def _resultado_disponible(self):
        if self.ultimo_resultado is None:
            wx.MessageBox(tr("Todavía no hay un resultado. Haga un cálculo primero."),
                          tr("Sin resultado"), wx.OK | wx.ICON_INFORMATION)
            return None
        return self.ultimo_resultado

    @staticmethod
    def _poner_en_portapapeles(texto) -> bool:
        """Copia con reintentos (interfaz/portapapeles.py; también la usa el historial)."""
        return poner_en_portapapeles(texto)

    def _copiar(self, texto, descripcion):
        """Copia al portapapeles y lo confirma con un diálogo (el lector de pantalla lo lee)."""
        if not self._poner_en_portapapeles(texto):
            wx.MessageBox(tr("No se pudo abrir el portapapeles."), tr("Error"), wx.OK | wx.ICON_ERROR)
            return
        vista = texto if len(texto) <= 200 else texto[:200] + "…"
        wx.MessageBox(tr("Copiado: {que}.", que=descripcion) + "\n\n" + vista,
                      tr("Copiado al portapapeles"), wx.OK | wx.ICON_INFORMATION)

    def on_copiar_resultado(self, event):
        res = self._resultado_disponible()
        if res: self._copiar(exportar.resultado_corto(res), tr("el resultado"))

    def on_copiar_explicacion(self, event):
        res = self._resultado_disponible()
        if res: self._copiar(res.texto, tr("la explicación completa"))

    def on_copiar_latex(self, event):
        res = self._resultado_disponible()
        if res: self._copiar(exportar.latex(res), tr("el resultado en LaTeX"))

    def on_copiar_mathml(self, event):
        res = self._resultado_disponible()
        if res: self._copiar(exportar.mathml(res), tr("el resultado en MathML"))

    def _exportar_con_dialogo(self, titulo, nombre_archivo, guardar):
        """Diálogo Guardar como y avisos (interfaz/exportacion.py; también lo usa el historial)."""
        exportar_con_dialogo(self, titulo, nombre_archivo, guardar)

    def on_exportar(self, event):
        res = self._resultado_disponible()
        if res:
            self._exportar_con_dialogo(tr("Exportar resultado"), res.operacion or "resultado",
                                       lambda formato, ruta: exportar.guardar(res, formato, ruta))

    # --- HISTORIAL ---

    def _historial_disponible(self) -> bool:
        if not len(self.historial):
            wx.MessageBox(tr("El historial está vacío. Los cálculos que haga se irán guardando aquí."),
                          tr("Historial de operaciones"), wx.OK | wx.ICON_INFORMATION)
            return False
        return True

    def on_ver_historial(self, event):
        if self._calculo_actual is not None:
            self._avisar_ocupado()
            return
        if not self._historial_disponible():
            return
        dlg = ventana_historial.DialogoHistorial(self, self.historial)
        try:
            dlg.ShowModal()
            accion, elegido = dlg.accion, dlg.elegido
        finally:
            dlg.Destroy()

        if accion == ventana_historial.MOSTRAR:
            # Vuelve a ser el resultado actual: se puede copiar y exportar
            self.ultimo_resultado = elegido
            self._mostrar_texto(self._texto_resultado(elegido))
        elif accion == ventana_historial.USAR_ENTRADA:
            self.input_text.SetValue(elegido.entrada)
            self.input_text.SetInsertionPointEnd()
            self.input_text.SetFocus()
        else:
            self.input_text.SetFocus()

    def on_exportar_historial(self, event):
        """Ctrl+Mayús+E: todo el historial a un archivo (también desde la ventana del historial)."""
        if not self._historial_disponible():
            return
        entradas = self.historial.entradas()
        self._exportar_con_dialogo(tr("Exportar historial"), tr("historial"),
                                   lambda formato, ruta: exportar.guardar_historial(entradas, formato, ruta))

    # --- ACTUALIZACIONES ---
    # La consulta y la descarga (actualizador.py) van en un hilo, para no congelar la
    # ventana; los diálogos, en el hilo de la interfaz. La búsqueda automática (al abrir)
    # no dice nada si no hay versión nueva o no hay conexión; la del menú Ayuda, sí.

    def on_buscar_al_iniciar(self, event):
        """Alterna buscar actualizaciones al iniciar (la casilla está en Opciones e idioma)."""
        self.buscar_al_iniciar = not self.buscar_al_iniciar
        configuracion.guardar(configuracion.BUSCAR_ACTUALIZACIONES, self.buscar_al_iniciar)
        self.crear_menus()

    def _buscar_actualizaciones(self, automatica):
        if self._buscando_actualizacion:
            return
        self._buscando_actualizacion = True
        if not automatica:
            self.lbl_info.SetValue(tr("Buscando actualizaciones..."))

        def trabajo():
            try:
                encontrada, error = actualizador.buscar_actualizacion(), None
            except Exception as e:
                encontrada, error = None, e
            wx.CallAfter(self._resultado_busqueda, automatica, encontrada, error)

        threading.Thread(target=trabajo, daemon=True).start()

    def _resultado_busqueda(self, automatica, act, error):
        if not self:
            return  # la ventana se cerró mientras se consultaba
        self._buscando_actualizacion = False
        if not automatica:
            self.lbl_info.SetValue(texto_info())
            if error is not None:
                wx.MessageBox(tr("No se pudo comprobar si hay una versión nueva.\n{error}", error=error),
                              tr("Buscar actualizaciones"), wx.OK | wx.ICON_WARNING)
            elif act is None:
                wx.MessageBox(tr("Ya tiene la última versión ({version}).", version=__version__),
                              tr("Buscar actualizaciones"), wx.OK | wx.ICON_INFORMATION)
            if act is None:
                self.input_text.SetFocus()
                return
        elif act is None or act.version == configuracion.leer(configuracion.VERSION_OMITIDA):
            return
        elif self._calculo_actual is not None:
            # No interrumpir un cálculo: se ofrece cuando termine
            wx.CallLater(2000, self._resultado_busqueda, automatica, act, None)
            return
        self._ofrecer_actualizacion(act)

    def _ofrecer_actualizacion(self, act):
        mensaje = tr("Hay una versión nueva de la calculadora: {nueva}. Usted tiene la {actual}.",
                     nueva=act.version, actual=__version__)
        if act.notas:
            notas = act.notas
            if len(notas) > self.LARGO_MAXIMO_NOVEDADES:
                notas = notas[:self.LARGO_MAXIMO_NOVEDADES] + "…"
            mensaje += "\n\n" + tr("Novedades:") + "\n" + notas
        mensaje += "\n\n" + tr("¿Desea descargarla e instalarla ahora?")
        dlg = wx.MessageDialog(self, mensaje, tr("Actualización disponible"),
                               wx.YES_NO | wx.CANCEL | wx.ICON_INFORMATION)
        # Escape equivale a Cancelar: por eso "Más tarde" es Cancelar y no "Omitir"
        dlg.SetYesNoCancelLabels(tr("&Actualizar ahora"), tr("&Omitir esta versión"), tr("&Más tarde"))
        try:
            respuesta = dlg.ShowModal()
        finally:
            dlg.Destroy()

        if respuesta == wx.ID_NO:
            # No se volverá a ofrecer al abrir la calculadora (sí al buscar desde el menú)
            configuracion.guardar(configuracion.VERSION_OMITIDA, act.version)
        elif respuesta == wx.ID_YES:
            if es_instalada() and act.url_instalador:
                self._descargar_e_instalar(act)
                return
            # Código fuente, o una versión publicada sin instalador: se abre su página
            wx.LaunchDefaultBrowser(act.pagina)
        self.input_text.SetFocus()

    def _descargar_e_instalar(self, act):
        """Descarga el instalador con un diálogo de progreso (con Cancelar) y lo ejecuta."""
        estado = {"descargado": 0, "total": act.tamano, "cancelar": False, "fin": None}

        def progreso(descargado, total):
            estado["descargado"], estado["total"] = descargado, total
            return not estado["cancelar"]

        def trabajo():
            try:
                estado["fin"] = ("descargado", actualizador.descargar(act, progreso=progreso))
            except actualizador.DescargaCancelada:
                estado["fin"] = ("cancelado", None)
            except Exception as e:
                estado["fin"] = ("error", e)

        # El mensaje inicial es largo para que el diálogo tenga el ancho de los siguientes
        dlg = wx.ProgressDialog(
            tr("Descargando actualización"),
            tr("Descargando la versión {version}: {mb} de {total_mb} MB.",
               version=act.version, mb="0.0", total_mb=f"{act.tamano / 1048576:.1f}"),
            maximum=100, parent=self,
            style=wx.PD_APP_MODAL | wx.PD_CAN_ABORT | wx.PD_ELAPSED_TIME | wx.PD_REMAINING_TIME)
        def actualizar_dialogo():
            # Cada 200 ms mientras dura la descarga (wx.CallLater: sin temporizador ligado a la ventana)
            if estado["fin"] is None:
                total = estado["total"]
                porcentaje = min(99, estado["descargado"] * 100 // total) if total else 0
                continuar, _ = dlg.Update(porcentaje, tr("Descargando la versión {version}: {mb} de {total_mb} MB.",
                                                         version=act.version,
                                                         mb=f"{estado['descargado'] / 1048576:.1f}",
                                                         total_mb=f"{total / 1048576:.1f}"))
                if not continuar:
                    estado["cancelar"] = True
                wx.CallLater(200, actualizar_dialogo)
                return
            dlg.Destroy()
            # Fuera de este callback, porque puede acabar cerrando la ventana
            wx.CallAfter(self._descarga_terminada, act, *estado["fin"])

        threading.Thread(target=trabajo, daemon=True).start()
        wx.CallLater(200, actualizar_dialogo)

    def _descarga_terminada(self, act, resultado, valor):
        if resultado == "cancelado":
            self.input_text.SetFocus()
            return
        if resultado == "error":
            wx.MessageBox(tr("No se pudo descargar la actualización.\n{error}", error=valor),
                          tr("Actualización"), wx.OK | wx.ICON_ERROR)
            self.input_text.SetFocus()
            return
        if es_portable():
            self._instalar_portable(act, valor)
            return
        wx.MessageBox(tr("Descarga completa. La calculadora se cerrará para instalar la versión {version} "
                         "y se abrirá de nuevo al terminar.\nWindows le pedirá permiso para instalarla.",
                         version=act.version),
                      tr("Actualización"), wx.OK | wx.ICON_INFORMATION)
        try:
            actualizador.instalar(valor)
        except actualizador.ErrorActualizacion as e:
            # Por ejemplo, si se rechazó el permiso de administrador: la calculadora sigue abierta
            wx.MessageBox(tr("No se instaló la actualización.\n{error}", error=e),
                          tr("Actualización"), wx.OK | wx.ICON_WARNING)
            self.input_text.SetFocus()
            return
        self.Close()  # el instalador necesita que la calculadora esté cerrada

    def _instalar_portable(self, act, ruta_zip):
        """
        Versión portable: extrae el ZIP descargado en un hilo (portable.preparar_actualizacion)
        y, si va bien, lanza el script de sustitución y cierra la calculadora; el script
        copia la versión nueva sin tocar «datos» y la vuelve a abrir.
        """
        self.lbl_info.SetValue(tr("Preparando la actualización..."))

        def trabajo():
            try:
                fin = ("listo", portable.preparar_actualizacion(ruta_zip, act.version, __version__))
            except Exception as e:
                fin = ("error", e)
            wx.CallAfter(self._portable_preparada, act, *fin)

        threading.Thread(target=trabajo, daemon=True).start()

    def _portable_preparada(self, act, resultado, valor):
        if not self:
            return
        self.lbl_info.SetValue(texto_info())
        if resultado == "listo":
            wx.MessageBox(tr("Descarga completa. La calculadora se cerrará para actualizarse a la versión {version} "
                             "y se abrirá de nuevo al terminar. Sus opciones e historial se conservan.",
                             version=act.version),
                          tr("Actualización"), wx.OK | wx.ICON_INFORMATION)
            try:
                portable.lanzar_sustitucion(valor)
            except OSError as e:
                valor = e
            else:
                self.Close()  # el script espera a que se cierre para copiar la versión nueva
                return
        wx.MessageBox(tr("No se instaló la actualización.\n{error}", error=valor),
                      tr("Actualización"), wx.OK | wx.ICON_WARNING)
        self.input_text.SetFocus()

    def _avisar_resultado_actualizacion(self):
        """Si la última actualización de la versión portable no se aplicó o se deshizo, lo dice."""
        mensaje = portable.leer_resultado_anterior()
        if mensaje and self:
            wx.MessageBox(mensaje, tr("Actualización"), wx.OK | wx.ICON_WARNING, self)
            self.input_text.SetFocus()

    # --- AYUDA ---

    def mostrar_ayuda(self, event):
        """
        Abre el manual (locales/ayuda_<idioma>.txt) en su propia ventana (interfaz/dialogo_ayuda.py),
        sin tocar el cuadro de Resultados. Al cerrarla (Escape o Cerrar), el foco vuelve al
        control que lo tenía; si mientras tanto llegó un resultado, a Resultados.
        """
        origen = wx.Window.FindFocus()
        resultado_antes = self.ultimo_resultado
        dlg = DialogoAyuda(self, leer_ayuda())
        try:
            dlg.ShowModal()
        finally:
            dlg.Destroy()
        if self.ultimo_resultado is not resultado_antes:
            self.output_text.SetFocus()
        else:
            self._restaurar_foco(origen)


    # Atajos que no están en la barra de menús (se añaden a la lista de Ayuda). Las teclas
    # van en inglés, como las entiende wx: se muestran en el idioma de wx (tecla_legible)
    OTROS_ATAJOS = (
        (("Ctrl+Back",), N_("Borrar la entrada y los resultados")),
        (("F6",), N_("Pasar de la entrada a Resultados y de Resultados a la entrada")),
        (("Escape",), N_("En Resultados: volver a la entrada")),
        (("Alt+Down", "Alt+Up"), N_("En Resultados: paso siguiente o anterior del paso a paso")),
        (("Ctrl+Shift+E",), N_("Exportar todo el historial a un archivo")),
        (("Delete", "Ctrl+C"), N_("En el historial: eliminar la operación o copiar su resultado")),
    )

    @staticmethod
    def tecla_legible(tecla: str) -> str:
        """La tecla como la muestra wx en los menús (en español: «Ctrl+Mayúsculas+E»)."""
        entrada = wx.AcceleratorEntry()
        return entrada.ToString() if entrada.FromString(tecla) else tecla

    def lista_de_atajos(self) -> str:
        """
        Texto de «Lista de atajos de teclado»: cada atajo de la barra de menús con el camino
        de su opción (Calcular > Cálculo diferencial > Derivar), tal como los muestra wx, y
        después los que no están en un menú. Se arma de los menús: siempre está al día.
        """
        lineas = [tr("Atajos de los menús:")]

        def recorrer(menu, camino):
            for item in menu.GetMenuItems():
                if item.IsSeparator():
                    continue
                nombre = camino + [item.GetItemLabelText()]
                if item.IsSubMenu():
                    recorrer(item.GetSubMenu(), nombre)
                elif item.GetAccel() is not None:
                    lineas.append(f"{item.GetAccel().ToString()}: {' > '.join(nombre)}")

        barra = self.GetMenuBar()
        for n in range(barra.GetMenuCount()):
            recorrer(barra.GetMenu(n), [wx.Control.RemoveMnemonics(barra.GetMenuLabel(n))])
        lineas += ["", tr("Otros atajos:")]
        lineas += [" / ".join(self.tecla_legible(t) for t in teclas) + f": {tr(descripcion)}"
                   for teclas, descripcion in self.OTROS_ATAJOS]
        return "\n".join(lineas)

    def mostrar_atajos(self, event):
        """Ayuda > Lista de atajos de teclado: en la ventana de ayuda (solo lectura, Escape cierra)."""
        origen = wx.Window.FindFocus()
        dlg = DialogoAyuda(self, self.lista_de_atajos(), titulo=tr("Atajos de teclado"),
                           etiqueta=tr("&Lista de atajos:"))
        try:
            dlg.ShowModal()
        finally:
            dlg.Destroy()
        self._restaurar_foco(origen)


class TextoInformativo(wx.TextCtrl):
    """
    (Va después de CalculadoraAccesible: algunas pruebas toman la primera clase de este archivo.)
    Cuadro de solo lectura con el estado ("Calculando...", "Cálculo cancelado."). No entra
    en la cadena de Tab: era un paso vacío entre Resultados y Entrada. Se sigue pudiendo
    leer con el lector de pantalla (navegación de objetos) y SetValue/GetValue no cambian.
    """

    def AcceptsFocusFromKeyboard(self):
        return False


if __name__ == "__main__":
    # En el ejecutable compilado, el proceso de cálculo es otra copia del .exe:
    # freeze_support() lo reconoce y ejecuta solo el cálculo (sin abrir la ventana)
    multiprocessing.freeze_support()

    # Verificación del ejecutable compilado, sin abrir la ventana:
    #   CalculadoraAccesible.exe --autoprueba informe.txt
    if len(sys.argv) > 1 and sys.argv[1] == "--autoprueba":
        from nucleo import autoprueba
        sys.exit(autoprueba.ejecutar(sys.argv[2] if len(sys.argv) > 2 else None))

    i18n.iniciar_idioma()
    app = wx.App()
    frame = CalculadoraAccesible()
    frame.Show()
    app.MainLoop()
