"""Copia segura al portapapeles de Windows (la usan la ventana principal y el historial)."""
import time

import wx


def poner_en_portapapeles(texto) -> bool:
    """
    En Windows el portapapeles puede estar ocupado un instante (el historial del
    portapapeles, el lector de pantalla u otro programa lo abren tras cada cambio),
    así que se reintenta. Flush() deja el texto disponible aunque se cierre la calculadora.
    """
    for _ in range(10):
        if wx.TheClipboard.Open():
            try:
                copiado = wx.TheClipboard.SetData(wx.TextDataObject(texto))
            finally:
                wx.TheClipboard.Close()
            if copiado:
                wx.TheClipboard.Flush()
                return True
        time.sleep(0.05)
    return False
