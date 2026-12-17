"""Formularios nativos; solo recogen datos, el cálculo pertenece al proceso existente."""
import string
import unicodedata
from dataclasses import dataclass

import wx

from nucleo.i18n import N_, tr
from nucleo.puente import OPERACION, Operacion
from interfaz.dialogos_constructores import insertar_constructor
from interfaz.herramientas_matematicas import instalar_menu, boton_catalogo
from interfaz.formularios_guiados import (CATEGORIAS_OPERACIONES, FORMULARIOS, OPCIONES, CampoObligatorio,
                                         construir_argumentos, formularios_por_categoria, precarga)
from interfaz.dialogos_guiados_avanzados import DialogoEDO, DialogoMatriz, DialogoSistema


PLANTILLAS = (
    (N_("Fracción"), "(1)/(2)", 1, 2),
    (N_("Raíz cuadrada"), "sqrt(1)", 5, 6),
    (N_("Potencia"), "(x)^(2)", 1, 2),
    (N_("Paréntesis"), "(x)", 1, 2),
)


def insertar_plantilla(texto, seleccion, indice):
    """Devuelve texto y selección editable, conservando el resto de la entrada."""
    _, plantilla, inicio, fin = PLANTILLAS[indice]
    a, b = seleccion
    if a != b:
        elegido = texto[a:b]
        plantilla = plantilla[:inicio] + elegido + plantilla[fin:]
        fin = inicio + len(elegido)
    return texto[:a] + plantilla + texto[b:], (a + inicio, a + fin)


@dataclass(frozen=True)
class SolicitudGuiada:
    operacion: Operacion
    argumentos: tuple
    valores: dict

    def __iter__(self):
        # Conserva el desempaquetado (operación, argumentos) del prototipo.
        yield self.operacion
        yield self.argumentos


class DialogoCalculo(wx.Dialog):
    def __init__(self, parent, clave, valores=None):
        formulario = FORMULARIOS[clave]
        super().__init__(parent, title=tr(formulario.nombre))
        self.clave = clave
        self.argumentos = None
        self.campos = {}
        self.selectores = {}
        sizer = wx.BoxSizer(wx.VERTICAL)
        ayuda = wx.StaticText(self, label=tr(formulario.ejemplo))
        ayuda.Wrap(560)
        sizer.Add(ayuda, 0, wx.ALL, 10)
        for campo in formulario.campos:
            self._campo(sizer, campo)
            if campo.clave == "expresion":
                self._herramientas(sizer)
        botones = wx.StdDialogButtonSizer()
        calcular = wx.Button(self, wx.ID_OK, label=tr("Calcular"), name=tr("Calcular"))
        cancelar = wx.Button(self, wx.ID_CANCEL, label=tr("Cancelar"), name=tr("Cancelar"))
        botones.AddButton(calcular)
        botones.AddButton(cancelar)
        botones.Realize()
        self.SetEscapeId(wx.ID_CANCEL)
        calcular.SetDefault()
        calcular.Bind(wx.EVT_BUTTON, self._aceptar)
        sizer.Add(botones, 0, wx.ALL | wx.ALIGN_RIGHT, 10)
        self.SetSizerAndFit(sizer)
        self.CentreOnParent()
        if valores is not None:
            # Completos al recuperar un envío; parciales al abrirlo desde un menú (precarga)
            for nombre, campo in self.campos.items():
                if nombre in valores:
                    campo.SetValue(valores[nombre])
            for nombre, selector in self.selectores.items():
                if nombre in valores:
                    selector.SetSelection(valores[nombre])
        self.campos["expresion"].SetFocus()

    @property
    def direccion(self):
        try:
            return self.selectores["direccion"]
        except KeyError:
            raise AttributeError("direccion") from None

    def _campo(self, sizer, definicion):
        etiqueta = tr(definicion.etiqueta)
        sizer.Add(wx.StaticText(self, label=etiqueta), 0, wx.LEFT, 10)
        if definicion.opciones:
            campo = wx.Choice(self, choices=[tr(opcion) for opcion in definicion.opciones], name=etiqueta)
            campo.SetSelection(definicion.inicial)
            self.selectores[definicion.clave] = campo
        else:
            campo = wx.TextCtrl(self, value=str(definicion.inicial), name=etiqueta)
            self.campos[definicion.clave] = campo
            if definicion.admite_menu_matematico:
                instalar_menu(self, campo)
        sizer.Add(campo, 0, wx.EXPAND | wx.ALL, 10)

    def _herramientas(self, sizer):
        ayuda = wx.StaticText(self, label=tr(
            "Los botones de abajo, incluidos Paréntesis e Insertar expresión, insertan en el primer campo "
            "y usan el texto seleccionado como primer dato. En los demás campos matemáticos, "
            "use el menú contextual (Mayús+F10)."))
        ayuda.Wrap(560)
        sizer.Add(ayuda, 0, wx.ALL, 10)
        fila = wx.BoxSizer(wx.HORIZONTAL)
        for indice, (nombre, *_) in enumerate(PLANTILLAS):
            boton = wx.Button(self, label=tr(nombre), name=tr(nombre))
            boton.Bind(wx.EVT_BUTTON, lambda e, i=indice: self._insertar(i))
            fila.Add(boton, 0, wx.RIGHT, 5)
        fila.Add(boton_catalogo(self, self.campos["expresion"]), 0, wx.RIGHT, 5)
        sizer.Add(fila, 0, wx.ALL, 10)

    def _insertar(self, indice):
        campo = self.campos["expresion"]
        if indice < 3:
            insertar_constructor(self, campo, ("fraccion", "raiz", "potencia")[indice])
            return
        insertar_constructor(self, campo, "parentesis")

    def obtener_valores(self):
        """Copia literal del formulario, independiente de los argumentos normalizados."""
        datos = {clave: campo.GetValue() for clave, campo in self.campos.items()}
        datos.update({clave: selector.GetSelection() for clave, selector in self.selectores.items()})
        return datos

    def _aceptar(self, event):
        try:
            self.argumentos = construir_argumentos(self.clave, **self.obtener_valores())
        except CampoObligatorio as error:
            etiqueta = next(c.etiqueta for c in FORMULARIOS[self.clave].campos if c.clave == error.campo)
            wx.MessageBox(tr(etiqueta) + "\n" + str(error), tr("Datos del cálculo"), wx.OK | wx.ICON_INFORMATION, parent=self)
            control = self.campos.get(error.campo) or self.selectores[error.campo]
            control.SetFocus()
            if isinstance(control, wx.TextCtrl) and control.GetValue():
                control.SelectAll()
            return
        self.EndModal(wx.ID_OK)


def _sin_tildes(texto):
    """Para buscar sin distinguir mayúsculas ni tildes ("limite" encuentra "Límite")."""
    return "".join(c for c in unicodedata.normalize("NFD", texto.casefold()) if unicodedata.category(c) != "Mn")


class DialogoSelectorOperacion(wx.Dialog):
    """
    Elige la operación guiada por categorías. Orden de Tab: Categoría (foco inicial),
    Operación, Buscar, Continuar y Cancelar. Cambiar de categoría rellena la lista y
    selecciona su primera operación sin mover el foco; escribir en Buscar filtra en todas
    las categorías (por nombre, ejemplo o categoría) y, al vaciarlo, vuelve la categoría.
    """

    def __init__(self, parent):
        super().__init__(parent, title=tr("Nuevo cálculo guiado"))
        self.visibles = ()
        sizer = wx.BoxSizer(wx.VERTICAL)
        sizer.Add(wx.StaticText(self, label=tr("Elija qué desea calcular:")), 0, wx.ALL, 10)
        sizer.Add(wx.StaticText(self, label=tr("&Categoría:")), 0, wx.LEFT, 10)
        self.categoria = wx.Choice(self, choices=[tr(n) for n in CATEGORIAS_OPERACIONES.values()],
                                   name=wx.Control.RemoveMnemonics(tr("&Categoría:")))
        self.categoria.SetSelection(0)
        sizer.Add(self.categoria, 0, wx.EXPAND | wx.ALL, 10)
        sizer.Add(wx.StaticText(self, label=tr("&Operación:")), 0, wx.LEFT, 10)
        self.lista = wx.ListBox(self, style=wx.LB_SINGLE, size=(560, 160),
                                name=wx.Control.RemoveMnemonics(tr("&Operación:")))
        sizer.Add(self.lista, 1, wx.EXPAND | wx.ALL, 10)
        self.descripcion = wx.StaticText(self, name=tr("Descripción:"))
        sizer.Add(self.descripcion, 0, wx.EXPAND | wx.ALL, 10)
        sizer.Add(wx.StaticText(self, label=tr("&Buscar:")), 0, wx.LEFT, 10)
        self.buscar = wx.TextCtrl(self, name=wx.Control.RemoveMnemonics(tr("&Buscar:")))
        sizer.Add(self.buscar, 0, wx.EXPAND | wx.ALL, 10)
        botones = wx.StdDialogButtonSizer()
        self.continuar = wx.Button(self, wx.ID_OK, label=tr("Continuar"), name=tr("Continuar"))
        cancelar = wx.Button(self, wx.ID_CANCEL, label=tr("Cancelar"), name=tr("Cancelar"))
        botones.AddButton(self.continuar)
        botones.AddButton(cancelar)
        botones.Realize()
        self.continuar.SetDefault()
        self.SetEscapeId(wx.ID_CANCEL)
        sizer.Add(botones, 0, wx.ALL | wx.ALIGN_RIGHT, 10)
        self.categoria.Bind(wx.EVT_CHOICE, self._on_categoria)
        self.lista.Bind(wx.EVT_LISTBOX, lambda e: self._describir())
        self.lista.Bind(wx.EVT_LISTBOX_DCLICK, self._on_continuar)
        self.buscar.Bind(wx.EVT_TEXT, lambda e: self.filtrar())
        self.continuar.Bind(wx.EVT_BUTTON, self._on_continuar)
        self.filtrar()
        self.SetSizerAndFit(sizer)
        self.CentreOnParent()
        self.categoria.SetFocus()

    @property
    def clave_categoria(self):
        return list(CATEGORIAS_OPERACIONES)[self.categoria.GetSelection()]

    @property
    def clave(self):
        """Operación elegida, o None si la lista está vacía."""
        indice = self.lista.GetSelection()
        return self.visibles[indice].clave if indice != wx.NOT_FOUND and self.visibles else None

    def _on_categoria(self, event):
        # Elegir una categoría muestra esa categoría: se abandona la búsqueda (sin mover el foco)
        self.buscar.ChangeValue("")
        self.filtrar()

    def filtrar(self):
        """Rellena la lista según Buscar (si tiene texto) o según la categoría, y elige la primera."""
        consulta = _sin_tildes(self.buscar.GetValue().strip())
        if consulta:
            def coincide(f):
                textos = (tr(f.nombre), tr(f.ejemplo), tr(CATEGORIAS_OPERACIONES[f.categoria]))
                return any(consulta in _sin_tildes(t) for t in textos)
            self.visibles = tuple(f for f in FORMULARIOS.values() if coincide(f))
        else:
            self.visibles = formularios_por_categoria(self.clave_categoria)
        # Como en el selector anterior, cada opción dice su nombre y su ejemplo
        self.lista.Set([tr(f.nombre) + ": " + tr(f.ejemplo) for f in self.visibles])
        if self.visibles:
            self.lista.SetSelection(0)
        self.continuar.Enable(bool(self.visibles))
        self._describir()

    def _describir(self):
        indice = self.lista.GetSelection()
        if not self.visibles or indice == wx.NOT_FOUND:
            texto = tr("No hay operaciones que coincidan con la búsqueda.")
        else:
            formulario = self.visibles[indice]
            texto = tr(CATEGORIAS_OPERACIONES[formulario.categoria]) + ". " + tr(formulario.ejemplo)
        self.descripcion.SetLabel(texto)
        self.descripcion.Wrap(560)
        self.Layout()

    def _on_continuar(self, event):
        if self.clave is not None:
            self.EndModal(wx.ID_OK)


def elegir_operacion(parent):
    """Muestra el selector y devuelve la clave de la operación, o None si se cancela."""
    selector = DialogoSelectorOperacion(parent)
    try:
        if selector.ShowModal() != wx.ID_OK:
            return None
        return selector.clave
    finally:
        selector.Destroy()


# formulario.dialogo -> nombre de la clase que recoge los datos (se busca al usarla)
CLASES_DIALOGO = {"estandar": "DialogoCalculo", "edo": "DialogoEDO", "sistema": "DialogoSistema",
                  "matriz": "DialogoMatriz"}


def crear_dialogo(parent, clave, valores=None):
    clase = globals()[CLASES_DIALOGO[FORMULARIOS[clave].dialogo]]
    return clase(parent, clave) if valores is None else clase(parent, clave, valores)


def descripcion_progreso(operacion, argumentos):
    """«Calculando {descripción}»: con el orden, el método traducido, etc.; sin fallar si falta un dato."""
    datos = dict(zip(FORMULARIOS[operacion.clave].argumentos, argumentos))
    if operacion.variantes and datos.get("metodo") in operacion.variantes:
        datos["metodo"] = tr(operacion.variantes[datos["metodo"]]).lower()
    marcadores = {campo for _, campo, _, _ in string.Formatter().parse(operacion.descripcion) if campo}
    if not marcadores <= set(datos):
        return tr(operacion.nombre)  # falta un dato: el nombre de la operación, sin {marcadores}
    try:
        return tr(operacion.descripcion, **datos)
    except (KeyError, IndexError, ValueError):
        return tr(operacion.nombre)


def enfocar(dialogo, campo):
    """Pone el foco en un campo de texto del formulario y selecciona lo escrito (se reemplaza al teclear)."""
    control = dialogo.campos.get(campo) if campo else None
    if control is None:
        return
    control.SetFocus()
    control.SelectAll()


def solicitar_calculo(parent, anterior=None, clave=None, valores=None, foco=None):
    """
    Datos de un cálculo guiado: con el selector de operación (sin argumentos), con el
    formulario de `clave` ya elegido (menús y atajos: `valores` precargados y el campo
    `foco`), o restaurando un envío anterior sin repetir la selección.
    """
    if anterior is not None:
        clave = anterior.operacion.clave
        dialogo = crear_dialogo(parent, clave, anterior.valores)
    else:
        if clave is None:
            clave = elegir_operacion(parent)
            if clave is None:
                return None
        dialogo = crear_dialogo(parent, clave, valores or None)
        enfocar(dialogo, foco)
    try:
        if dialogo.ShowModal() == wx.ID_OK:
            return SolicitudGuiada(FORMULARIOS[clave].operacion, dialogo.argumentos, dialogo.obtener_valores())
        return None
    finally:
        dialogo.Destroy()


def iniciar_calculo_guiado(parent, anterior=None, clave=None, valores=None, foco_inicial=None):
    """
    Controla la recuperación en el hilo de wx; solo Calcular inicia otro envío.
    Sin clave empieza por el selector de operación; con clave (menús y atajos) abre
    directamente ese formulario con los valores precargados. Al cerrarlo, el foco
    vuelve al control que lo tenía (la entrada, normalmente).
    """
    foco = wx.Window.FindFocus()
    try:
        solicitud = solicitar_calculo(parent, anterior, clave, valores, foco_inicial)
    finally:
        (foco or parent.input_text).SetFocus()
    if solicitud is None:
        return

    def terminado(resultado):
        if resultado.es_error:
            wx.MessageBox(resultado.texto, tr("Error Matemático"), wx.OK | wx.ICON_ERROR, parent=parent)
            iniciar_calculo_guiado(parent, solicitud)
        else:
            parent.presentar_resultado(resultado)

    op, args = solicitud
    parent._ejecutar(op.metodo, args, descripcion_progreso(op, args), al_finalizar=terminado)


def abrir_formulario(parent, clave, texto="", variables=(), variante=None):
    """
    Menús y atajos de las operaciones: abre el formulario guiado de `clave` (o su diálogo
    de EDO, sistema o matriz) con la entrada principal precargada (precarga()), y sigue
    el flujo guiado de siempre: cálculo en el proceso aparte y recuperación tras un error.
    """
    valores, foco = precarga(clave, texto, variables, variante)
    iniciar_calculo_guiado(parent, clave=clave, valores=valores, foco_inicial=foco)
