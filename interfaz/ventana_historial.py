"""
Diálogo del historial de operaciones (accesible con teclado y lector de pantalla).

Lista con la operación más reciente primero. Enter = Mostrar, Supr = Eliminar,
Ctrl+C = Copiar el resultado (sin cerrar el historial), Esc = Cerrar. Al cerrar con una acción, la ventana principal consulta
'accion' y 'elegido' para mostrar el resultado o reutilizar su entrada.
"""
import wx

from nucleo import exportar
from nucleo.historial import Historial, describir
from nucleo.i18n import tr
from interfaz.portapapeles import poner_en_portapapeles

MOSTRAR = "mostrar"
USAR_ENTRADA = "usar_entrada"


class DialogoHistorial(wx.Dialog):
    def __init__(self, parent, historial: Historial):
        super().__init__(parent, title=tr("Historial de operaciones"), size=(700, 450),
                         style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER)
        self.historial = historial
        self.accion = None
        self.elegido = None
        self._visibles = []  # ResultadoOperacion en el orden de la lista (más reciente primero)

        sizer = wx.BoxSizer(wx.VERTICAL)
        etiqueta = wx.StaticText(self, label=tr("&Operaciones (la más reciente primero):"))
        sizer.Add(etiqueta, flag=wx.LEFT | wx.TOP, border=10)
        self.lista = wx.ListBox(self, style=wx.LB_SINGLE)
        self.lista.Bind(wx.EVT_LISTBOX_DCLICK, self._on_mostrar)
        self.lista.Bind(wx.EVT_KEY_DOWN, self._on_tecla)
        sizer.Add(self.lista, proportion=1, flag=wx.EXPAND | wx.ALL, border=10)

        botones = wx.BoxSizer(wx.HORIZONTAL)
        self.btn_mostrar = wx.Button(self, label=tr("&Mostrar"))
        self.btn_usar = wx.Button(self, label=tr("&Usar entrada"))
        self.btn_eliminar = wx.Button(self, label=tr("&Eliminar (Supr)"))
        self.btn_copiar = wx.Button(self, label=tr("Co&piar resultado (Ctrl+C)"))
        self.btn_vaciar = wx.Button(self, label=tr("&Borrar todo"))
        self.btn_cerrar = wx.Button(self, wx.ID_CANCEL, label=tr("&Cerrar"))
        for boton, manejador in ((self.btn_mostrar, self._on_mostrar), (self.btn_usar, self._on_usar),
                                 (self.btn_copiar, self._on_copiar),
                                 (self.btn_eliminar, self._on_eliminar), (self.btn_vaciar, self._on_vaciar)):
            boton.Bind(wx.EVT_BUTTON, manejador)
            botones.Add(boton, flag=wx.RIGHT, border=5)
        botones.Add(self.btn_cerrar)
        sizer.Add(botones, flag=wx.ALL, border=10)

        # Ctrl+C copia el resultado desde cualquier control del diálogo (la lista o un botón)
        id_copiar = wx.NewIdRef()
        self.Bind(wx.EVT_MENU, self._on_copiar, id=id_copiar)
        self.SetAcceleratorTable(wx.AcceleratorTable([wx.AcceleratorEntry(wx.ACCEL_CTRL, ord("C"), id_copiar)]))

        self.SetSizer(sizer)
        self.btn_mostrar.SetDefault()  # Enter en la lista = Mostrar
        self.actualizar_lista(0)
        self.lista.SetFocus()

    # --- Lista ---

    def actualizar_lista(self, seleccion: int) -> None:
        self._visibles = list(reversed(self.historial.entradas()))
        self.lista.Set([describir(r, self.historial.numero(r)) for r in self._visibles])
        hay = bool(self._visibles)
        if hay:
            self.lista.SetSelection(min(seleccion, len(self._visibles) - 1))
        for boton in (self.btn_mostrar, self.btn_usar, self.btn_copiar, self.btn_eliminar, self.btn_vaciar):
            boton.Enable(hay)

    def _enfocar_tras_borrar(self) -> None:
        """Tras borrar, el foco vuelve a la lista; si quedó vacía, a Cerrar (lo único que se puede hacer)."""
        (self.lista if self._visibles else self.btn_cerrar).SetFocus()

    def seleccionado(self):
        indice = self.lista.GetSelection()
        return self._visibles[indice] if indice != wx.NOT_FOUND else None

    # --- Acciones ---

    def _terminar(self, accion: str) -> None:
        elegido = self.seleccionado()
        if elegido is None:
            return
        self.accion, self.elegido = accion, elegido
        self.EndModal(wx.ID_OK)

    def _on_mostrar(self, event):
        self._terminar(MOSTRAR)

    def _on_usar(self, event):
        self._terminar(USAR_ENTRADA)

    def _on_copiar(self, event):
        """Copia el resultado corto de la operación elegida; el historial sigue abierto."""
        elegido = self.seleccionado()
        if elegido is None:
            return
        texto = exportar.resultado_corto(elegido)
        if poner_en_portapapeles(texto):
            vista = texto if len(texto) <= 200 else texto[:200] + "…"
            wx.MessageBox(tr("Copiado: {que}.", que=tr("el resultado")) + "\n\n" + vista,
                          tr("Copiado al portapapeles"), wx.OK | wx.ICON_INFORMATION, self)
        else:
            wx.MessageBox(tr("No se pudo abrir el portapapeles."), tr("Error"), wx.OK | wx.ICON_ERROR, self)
        self.lista.SetFocus()

    def _on_eliminar(self, event):
        elegido = self.seleccionado()
        if elegido is None:
            return
        indice = self.lista.GetSelection()
        self.historial.eliminar(elegido)
        self.actualizar_lista(indice)
        self._enfocar_tras_borrar()

    def _on_vaciar(self, event):
        if wx.MessageBox(tr("¿Borrar todas las operaciones del historial?"), tr("Borrar historial"),
                         wx.YES_NO | wx.NO_DEFAULT | wx.ICON_QUESTION, self) != wx.YES:
            return
        self.historial.vaciar()
        self.actualizar_lista(0)
        self._enfocar_tras_borrar()

    def _on_tecla(self, event):
        if event.GetKeyCode() == wx.WXK_DELETE:
            self._on_eliminar(event)
        elif event.GetKeyCode() == ord("C") and event.GetModifiers() == wx.MOD_CONTROL:
            self._on_copiar(event)  # por si la tabla de atajos no lo recibe antes
        else:
            event.Skip()
