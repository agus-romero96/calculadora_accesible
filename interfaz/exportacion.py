"""
Exportar a un archivo con el diálogo «Guardar como» (nombre del archivo y lista «Tipo»).

Lo usan la ventana principal (Resultado > Exportar a archivo..., Ctrl+E; exportar el
historial con Ctrl+Mayús+E) y la ventana del historial (botones de exportar). El
diálogo y los avisos se abren sobre la ventana que lo pide (padre), para que el foco
vuelva a ella al cerrarlos.
"""
import os

import wx

from nucleo import exportar
from nucleo.i18n import tr


def exportar_con_dialogo(padre, titulo, nombre_archivo, guardar):
    """
    Pide archivo y formato (lista 'Tipo' del diálogo Guardar) y llama a guardar(formato, ruta).
    Devuelve la ruta guardada, o None si se canceló o no se pudo guardar (ya avisado).
    """
    claves = list(exportar.FORMATOS)
    filtros = "|".join(f"{tr(nombre)} (*.{ext})|*.{ext}" for nombre, ext in exportar.FORMATOS.values())
    dlg = wx.FileDialog(padre, titulo, defaultFile=f"{nombre_archivo}.html",
                        wildcard=filtros, style=wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT)
    try:
        if dlg.ShowModal() != wx.ID_OK:
            return None
        formato = claves[dlg.GetFilterIndex()]
        ruta = dlg.GetPath()
    finally:
        dlg.Destroy()

    extension = "." + exportar.FORMATOS[formato][1]
    if not ruta.lower().endswith(extension):
        ruta = os.path.splitext(ruta)[0] + extension
    try:
        guardar(formato, ruta)
    except Exception as e:
        wx.MessageBox(tr("No se pudo guardar el archivo:\n{error}", error=e), tr("Error"),
                      wx.OK | wx.ICON_ERROR, padre)
        return None
    wx.MessageBox(tr("Resultado exportado en:\n{ruta}", ruta=ruta), titulo, wx.OK | wx.ICON_INFORMATION, padre)
    return ruta
