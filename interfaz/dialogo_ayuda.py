"""
Ventana de ayuda (F1, menú Ayuda).

Muestra el manual (locales/ayuda_<idioma>.txt) en un diálogo modal propio, para no
borrar lo que haya en el cuadro de Resultados de la ventana principal.

Accesibilidad (NVDA, JAWS): la etiqueta «Manual de usuario:» se crea justo antes del
cuadro de texto (es su nombre para el lector) y el cuadro es un TextCtrl nativo de
solo lectura, que se recorre con las flechas y las órdenes de lectura del lector.
El foco empieza en el cuadro, al principio del manual. Tab pasa al botón Cerrar y
vuelve al cuadro (no hay más controles: sin trampas de foco). Escape y Cerrar cierran
el diálogo desde cualquiera de los dos; devolver el foco al control que lo tenía antes
de F1 es tarea de la ventana principal (main.CalculadoraAccesible.mostrar_ayuda).
"""
import os

import wx

from nucleo import i18n
from nucleo.i18n import tr


def ruta_ayuda(idioma: str = None) -> str:
    """Ruta del manual en el idioma dado (por defecto, el activo)."""
    return os.path.join(i18n.carpeta_locales(), f"ayuda_{idioma or i18n.idioma_actual()}.txt")


def leer_ayuda(idioma: str = None) -> str:
    """Texto del manual; si falta el archivo, un aviso en lugar de fallar."""
    try:
        with open(ruta_ayuda(idioma), encoding="utf-8") as f:
            return f.read()
    except OSError:
        return tr("No se encontró el archivo de ayuda.")


def _nombre(etiqueta: str) -> str:
    """Nombre accesible: la etiqueta sin el & del atajo ni los dos puntos."""
    return wx.Control.RemoveMnemonics(etiqueta).rstrip(":").strip()


class DialogoAyuda(wx.Dialog):
    """
    DialogoAyuda(parent, texto): el manual en un cuadro de solo lectura y un botón Cerrar.
    titulo y etiqueta (con &) cambian el título y el nombre del cuadro: la lista de atajos
    de teclado usa este mismo diálogo.
    """

    def __init__(self, parent, texto: str, titulo: str = None, etiqueta: str = None):
        super().__init__(parent, title=titulo or tr("Ayuda"),
                         style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER | wx.MAXIMIZE_BOX)
        sizer = wx.BoxSizer(wx.VERTICAL)

        # La etiqueta va antes del cuadro: así el lector la anuncia como su nombre
        etiqueta = etiqueta or tr("&Manual de usuario:")
        self.lbl_texto = wx.StaticText(self, label=etiqueta)
        sizer.Add(self.lbl_texto, 0, wx.LEFT | wx.RIGHT | wx.TOP, 10)
        # TE_RICH2: el manual pasa de 32 KB, el límite de un cuadro de texto simple de Windows
        self.texto = wx.TextCtrl(self, value=texto, name=_nombre(etiqueta),
                                 style=wx.TE_MULTILINE | wx.TE_READONLY | wx.TE_RICH2)
        sizer.Add(self.texto, 1, wx.EXPAND | wx.ALL, 10)

        botones = wx.StdDialogButtonSizer()
        self.cerrar = wx.Button(self, wx.ID_CLOSE, label=tr("&Cerrar"), name=_nombre(tr("&Cerrar")))
        botones.AddButton(self.cerrar)
        botones.Realize()
        self.cerrar.Bind(wx.EVT_BUTTON, lambda e: self.EndModal(wx.ID_CLOSE) if self.IsModal() else self.Close())
        # Escape (y la X de la ventana) equivalen a Cerrar
        self.SetEscapeId(wx.ID_CLOSE)
        self.SetAffirmativeId(wx.ID_CLOSE)
        sizer.Add(botones, 0, wx.ALL | wx.ALIGN_RIGHT, 10)

        self.SetSizer(sizer)
        self.SetSize(self.FromDIP(wx.Size(720, 560)))
        self.CentreOnParent()
        self.texto.SetInsertionPoint(0)
        self.texto.ShowPosition(0)
        self.texto.SetFocus()
