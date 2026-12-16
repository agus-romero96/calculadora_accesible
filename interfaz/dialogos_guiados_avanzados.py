"""
Diálogos guiados de la Entrega D: ecuación diferencial, sistemas y matrices.

Cumplen el protocolo de DialogoCalculo (interfaz_guiada.py): se crean con
(parent, clave, valores=None), al pulsar Calcular dejan en .argumentos los argumentos
del método del registro, y .obtener_valores() devuelve la copia literal de lo escrito
para recuperar el formulario si el cálculo da error. Solo recogen datos: la
comprobación es la de formularios_guiados.py, y el cálculo, el del proceso de cálculo.

Accesibilidad: cada campo tiene su etiqueta (StaticText creada justo antes, de la que
el lector de pantalla toma el nombre) y además su nombre explícito; los campos que
se generan al cambiar la cantidad de ecuaciones o la dimensión van en un panel propio,
así el orden de Tab sigue el orden visual. «Insertar expresión...» y el menú contextual
(Mayús+F10) insertan en el último campo matemático que tuvo el foco.
"""
import wx

from nucleo.i18n import tr
from interfaz.dialogos_constructores import insertar_constructor
from interfaz.herramientas_matematicas import instalar_menu
from interfaz.formularios_guiados import (
    CANTIDADES_ECUACIONES, DIMENSIONES_MATRIZ, FORMULARIOS, METODOS_EDO, METODOS_SISTEMA, CampoObligatorio,
    construir_argumentos_edo, construir_argumentos_matriz, construir_argumentos_sistema)

ANCHO_TEXTO = 560


class DialogoGuiadoBase(wx.Dialog):
    """Ayuda, campos etiquetados, botón de catálogo, Calcular/Cancelar y avisos de campo."""

    def __init__(self, parent, clave):
        self.formulario = FORMULARIOS[clave]
        super().__init__(parent, title=tr(self.formulario.nombre))
        self.clave = clave
        self.argumentos = None
        self.campos = {}       # clave -> wx.TextCtrl (en el orden del formulario)
        self.selectores = {}   # clave -> wx.Choice
        self._ultimo_matematico = None
        self.sizer = wx.BoxSizer(wx.VERTICAL)
        ayuda = wx.StaticText(self, label=tr(self.formulario.ejemplo))
        ayuda.Wrap(ANCHO_TEXTO)
        self.sizer.Add(ayuda, 0, wx.ALL, 10)

    # --- Controles ---

    def _definicion(self, clave):
        definicion = next(c for c in self.formulario.campos if c.clave == clave)
        return definicion

    def _selector(self, padre, sizer, clave, inicial=None):
        definicion = self._definicion(clave)
        etiqueta = tr(definicion.etiqueta)
        sizer.Add(wx.StaticText(padre, label=etiqueta), 0, wx.LEFT | wx.TOP, 10)
        selector = wx.Choice(padre, choices=[tr(o) for o in definicion.opciones], name=etiqueta)
        selector.SetSelection(definicion.inicial if inicial is None else inicial)
        sizer.Add(selector, 0, wx.EXPAND | wx.ALL, 10)
        self.selectores[clave] = selector
        return selector

    def _texto(self, padre, sizer, clave, etiqueta, valor="", borde=10):
        """Etiqueta y campo de texto matemático con menú contextual; recuerda el último enfocado."""
        texto = wx.StaticText(padre, label=etiqueta)
        sizer.Add(texto, 0, wx.LEFT | wx.TOP, borde)
        campo = wx.TextCtrl(padre, value=valor, name=etiqueta)
        sizer.Add(campo, 0, wx.EXPAND | wx.ALL, borde)
        instalar_menu(self, campo)
        campo.Bind(wx.EVT_SET_FOCUS, lambda e, c=campo: self._al_enfocar(e, c))
        self.campos[clave] = campo
        return texto, campo

    def _al_enfocar(self, event, campo):
        self._ultimo_matematico = campo
        event.Skip()

    def campo_destino(self):
        """Campo donde inserta «Insertar expresión...»: el último matemático enfocado, o el primero."""
        campo = self._ultimo_matematico
        if not campo or campo not in self.campos.values():
            campo = next(iter(self.campos.values()))
        return campo

    def _herramientas(self):
        ayuda = wx.StaticText(self, label=tr(
            "«Insertar expresión...» inserta en el último campo matemático que tuvo el foco, usando el texto "
            "seleccionado como primer dato. En cualquier campo matemático también puede usar el menú "
            "contextual (Mayús+F10)."))
        ayuda.Wrap(ANCHO_TEXTO)
        self.sizer.Add(ayuda, 0, wx.LEFT | wx.RIGHT | wx.TOP, 10)
        self.boton_catalogo = wx.Button(self, label=tr("Insertar expresión..."), name=tr("Insertar expresión..."))
        self.boton_catalogo.Bind(wx.EVT_BUTTON, self._insertar_catalogo)
        self.sizer.Add(self.boton_catalogo, 0, wx.ALL, 10)

    def _insertar_catalogo(self, event):
        insertar_constructor(self, self.campo_destino(), "catalogo")

    def _botones(self):
        botones = wx.StdDialogButtonSizer()
        calcular = wx.Button(self, wx.ID_OK, label=tr("Calcular"), name=tr("Calcular"))
        cancelar = wx.Button(self, wx.ID_CANCEL, label=tr("Cancelar"), name=tr("Cancelar"))
        botones.AddButton(calcular)
        botones.AddButton(cancelar)
        botones.Realize()
        self.SetEscapeId(wx.ID_CANCEL)
        calcular.SetDefault()
        calcular.Bind(wx.EVT_BUTTON, self._aceptar)
        self.sizer.Add(botones, 0, wx.ALL | wx.ALIGN_RIGHT, 10)
        self.SetSizerAndFit(self.sizer)
        self.CentreOnParent()

    def _reajustar(self):
        """Tras mostrar, ocultar o crear campos: recoloca y ajusta el tamaño sin mover el foco."""
        self.Layout()
        self.Fit()

    # --- Datos ---

    def obtener_valores(self):
        """Copia literal del formulario, independiente de los argumentos normalizados."""
        datos = {clave: campo.GetValue() for clave, campo in self.campos.items()}
        datos.update({clave: selector.GetSelection() for clave, selector in self.selectores.items()})
        return datos

    def _restaurar_textos(self, valores):
        for clave, campo in self.campos.items():
            if clave in valores:
                campo.SetValue(valores[clave])

    def _construir(self):
        raise NotImplementedError

    def _nombre_campo(self, clave):
        """Texto del aviso: la etiqueta visible del campo con el error."""
        campo = self.campos.get(clave)
        return campo.GetName() if campo else ""

    def _aceptar(self, event):
        try:
            self.argumentos, _ = self._construir()
        except CampoObligatorio as error:
            self.argumentos = None
            nombre = self._nombre_campo(error.campo)
            wx.MessageBox((nombre + "\n" if nombre else "") + str(error), tr("Datos del cálculo"),
                          wx.OK | wx.ICON_INFORMATION, parent=self)
            control = self.campos.get(error.campo) or next(iter(self.campos.values()))
            control.SetFocus()
            if control.GetValue():
                control.SelectAll()
            return
        self.EndModal(wx.ID_OK)


class DialogoEDO(DialogoGuiadoBase):
    """Ecuación, método (automático, Laplace, serie o solución conocida y1), y1 y condiciones."""

    def __init__(self, parent, clave="edo", valores=None):
        super().__init__(parent, clave)
        valores = valores or {}
        self._texto(self, self.sizer, "ecuacion", tr(self._definicion("ecuacion").etiqueta))
        self.metodo = self._selector(self, self.sizer, "metodo", valores.get("metodo"))
        self.etiqueta_y1, self.campo_y1 = self._texto(self, self.sizer, "y1", tr(self._definicion("y1").etiqueta))
        self._texto(self, self.sizer, "condiciones", tr(self._definicion("condiciones").etiqueta))
        self._herramientas()
        self._botones()
        self._restaurar_textos(valores)
        self.metodo.Bind(wx.EVT_CHOICE, lambda e: self._mostrar_y1())
        self._mostrar_y1()
        self.campos["ecuacion"].SetFocus()

    @property
    def codigo_metodo(self):
        return list(METODOS_EDO)[self.metodo.GetSelection()]

    def _mostrar_y1(self):
        """El campo y1 solo existe para el lector de pantalla y el Tab con el método «Solución conocida y1»."""
        visible = self.codigo_metodo == "y1"
        for control in (self.etiqueta_y1, self.campo_y1):
            control.Show(visible)
            control.Enable(visible)
        self._reajustar()

    def _construir(self):
        return construir_argumentos_edo(self.campos["ecuacion"].GetValue(), self.codigo_metodo,
                                        self.campo_y1.GetValue(), self.campos["condiciones"].GetValue())


class DialogoSistema(DialogoGuiadoBase):
    """
    Sistema 2x2 por método clásico (método y 2 ecuaciones) o Gauss-Jordan (cantidad de
    ecuaciones de 2 a 6, que crea los campos Ecuación 1 ... Ecuación N).
    """

    def __init__(self, parent, clave, valores=None):
        super().__init__(parent, clave)
        valores = valores or {}
        self.clasico = clave == "sistema_clasico"
        self._guardados = {}  # texto de las ecuaciones que se quitaron al bajar la cantidad
        selector = "metodo" if self.clasico else "cantidad"
        self.selector = self._selector(self, self.sizer, selector, valores.get(selector))
        # Las ecuaciones van en su panel: al crearlas o quitarlas, el Tab sigue el orden visual
        self.panel_ecuaciones = wx.Panel(self)
        self.panel_ecuaciones.SetSizer(wx.BoxSizer(wx.VERTICAL))
        self.sizer.Add(self.panel_ecuaciones, 0, wx.EXPAND)
        self._crear_ecuaciones(self.cantidad, valores)
        self._herramientas()
        self._botones()
        if not self.clasico:
            self.selector.Bind(wx.EVT_CHOICE, lambda e: self.cambiar_cantidad(self.cantidad))
        self.campos["ecuacion_1"].SetFocus()

    @property
    def cantidad(self):
        return 2 if self.clasico else CANTIDADES_ECUACIONES[self.selector.GetSelection()]

    def _crear_ecuaciones(self, cantidad, valores):
        sizer = self.panel_ecuaciones.GetSizer()
        etiqueta = self._definicion("ecuacion_1").etiqueta
        for numero in range(1, cantidad + 1):
            clave = f"ecuacion_{numero}"
            valor = valores.get(clave, self._guardados.get(clave, ""))
            self._texto(self.panel_ecuaciones, sizer, clave, tr(etiqueta, numero=numero), valor)

    def cambiar_cantidad(self, cantidad):
        """Crea o quita campos; los textos escritos se conservan (también los de campos quitados)."""
        actuales = {clave: campo.GetValue() for clave, campo in self.campos.items()}
        self._guardados.update(actuales)
        if self._ultimo_matematico in self.campos.values():
            self._ultimo_matematico = None
        self.campos.clear()
        self.panel_ecuaciones.DestroyChildren()
        self.panel_ecuaciones.GetSizer().Clear()
        self._crear_ecuaciones(cantidad, actuales)
        self.panel_ecuaciones.Layout()
        self._reajustar()

    def _construir(self):
        ecuaciones = [self.campos[f"ecuacion_{n}"].GetValue() for n in range(1, self.cantidad + 1)]
        if self.clasico:
            metodo = list(METODOS_SISTEMA)[self.selector.GetSelection()]
            return construir_argumentos_sistema(self.clave, ecuaciones, metodo)
        return construir_argumentos_sistema(self.clave, ecuaciones)


class DialogoMatriz(DialogoGuiadoBase):
    """
    Dimensión (2x2 a 4x4) y una cuadrícula de campos «Fila i, columna j». Ctrl+Arriba y
    Ctrl+Abajo pasan a la celda de arriba o de abajo; Ctrl+Izquierda y Ctrl+Derecha, a la
    de al lado cuando el cursor está al principio o al final del texto (dentro del texto
    siguen moviendo por palabras). Tab y Mayús+Tab recorren las celdas fila a fila.
    """
    FLECHAS = {wx.WXK_UP: (-1, 0), wx.WXK_DOWN: (1, 0), wx.WXK_LEFT: (0, -1), wx.WXK_RIGHT: (0, 1),
               wx.WXK_NUMPAD_UP: (-1, 0), wx.WXK_NUMPAD_DOWN: (1, 0),
               wx.WXK_NUMPAD_LEFT: (0, -1), wx.WXK_NUMPAD_RIGHT: (0, 1)}

    def __init__(self, parent, clave, valores=None):
        super().__init__(parent, clave)
        valores = valores or {}
        self._guardados = {}
        self.selector = self._selector(self, self.sizer, "dimension", valores.get("dimension"))
        self.panel_celdas = wx.Panel(self)
        self.sizer.Add(self.panel_celdas, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, 5)
        self._crear_celdas(self.dimension, valores)
        self._herramientas()
        self._botones()
        self.selector.Bind(wx.EVT_CHOICE, lambda e: self.cambiar_dimension(self.dimension))
        self.campos["celda_1_1"].SetFocus()

    @property
    def dimension(self):
        return DIMENSIONES_MATRIZ[self.selector.GetSelection()]

    def _crear_celdas(self, dimension, valores):
        rejilla = wx.FlexGridSizer(dimension, dimension, 0, 0)
        for i in range(1, dimension + 1):
            for j in range(1, dimension + 1):
                clave = f"celda_{i}_{j}"
                caja = wx.BoxSizer(wx.VERTICAL)
                _, campo = self._texto(self.panel_celdas, caja, clave,
                                       tr("Fila {fila}, columna {columna}:", fila=i, columna=j),
                                       valores.get(clave, self._guardados.get(clave, "")), borde=5)
                campo.Bind(wx.EVT_KEY_DOWN, lambda e, f=i, c=j: self._on_tecla_celda(e, f, c))
                rejilla.Add(caja, 0, wx.EXPAND)
        self.panel_celdas.SetSizer(rejilla, deleteOld=True)

    def cambiar_dimension(self, dimension):
        """Rehace la cuadrícula conservando lo escrito (también en las celdas que dejan de verse)."""
        actuales = {clave: campo.GetValue() for clave, campo in self.campos.items()}
        self._guardados.update(actuales)
        if self._ultimo_matematico in self.campos.values():
            self._ultimo_matematico = None
        self.campos.clear()
        self.panel_celdas.DestroyChildren()
        self._crear_celdas(dimension, actuales)
        self.panel_celdas.Layout()
        self._reajustar()

    def _on_tecla_celda(self, event, fila, columna):
        desplazamiento = self.FLECHAS.get(event.GetKeyCode())
        if desplazamiento is None or event.GetModifiers() != wx.MOD_CONTROL:
            event.Skip()  # edición normal, Tab y Mayús+Tab
            return
        campo = self.campos[f"celda_{fila}_{columna}"]
        df, dc = desplazamiento
        if dc:
            # En horizontal solo se sale de la celda desde su borde; si no, Ctrl+flecha mueve por palabras
            inicio, fin = campo.GetSelection()
            al_borde = inicio == fin and (campo.GetInsertionPoint() == 0 if dc < 0
                                          else campo.GetInsertionPoint() == campo.GetLastPosition())
            if not al_borde:
                event.Skip()
                return
        destino = self.campos.get(f"celda_{fila + df}_{columna + dc}")
        if destino is not None:
            destino.SetFocus()
            destino.SetInsertionPointEnd()
        # En el borde de la matriz no se hace nada (sin Skip: sin pitido ni salto de palabra)

    def _construir(self):
        n = self.dimension
        celdas = [[self.campos[f"celda_{i}_{j}"].GetValue() for j in range(1, n + 1)] for i in range(1, n + 1)]
        return construir_argumentos_matriz(n, celdas)
