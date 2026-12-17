"""
Diálogo «Opciones e idioma» (menú Operaciones, Ctrl+,).

Reúne en un solo diálogo modal las preferencias que antes estaban repartidas entre
los menús Opciones e «Idioma / Language»: idioma de la interfaz, mostrar el paso a
paso y buscar actualizaciones al iniciar. Solo recoge los valores: guardarlos y
aplicarlos (idioma en caliente, menús, etiquetas, foco) es tarea de la ventana
principal (main.CalculadoraAccesible.on_opciones), para que el diálogo se pueda
probar sin ella.

Accesibilidad (NVDA, JAWS): cada control tiene una etiqueta StaticText creada justo
antes (nombre MSAA) y el mismo nombre con SetName; el orden de Tab es el visual:
Idioma, Mostrar el paso a paso, Buscar actualizaciones al iniciar, Aceptar, Cancelar.
El foco inicial está en Idioma; Enter acepta (Aceptar es el botón predeterminado)
y Escape cancela. La etiqueta del idioma está en los dos idiomas («Idioma / Language»)
y cada idioma se muestra con su propio nombre, para encontrarlo aunque no se entienda
el idioma actual.
"""
import wx

from nucleo import i18n
from nucleo.i18n import tr


def _nombre(etiqueta: str) -> str:
    """Nombre accesible del control: la etiqueta sin el & del atajo ni los dos puntos."""
    return wx.Control.RemoveMnemonics(etiqueta).rstrip(":").strip()


class DialogoOpciones(wx.Dialog):
    """
    DialogoOpciones(parent, idioma, paso_a_paso, buscar_al_iniciar)

    Tras ShowModal() == wx.ID_OK, los valores elegidos están en .idioma (código de
    i18n.IDIOMAS), .paso_a_paso y .buscar_al_iniciar (bool).
    """

    def __init__(self, parent, idioma: str, paso_a_paso: bool, buscar_al_iniciar: bool):
        super().__init__(parent, title=tr("Opciones e idioma"),
                         style=wx.DEFAULT_DIALOG_STYLE)
        self.codigos = list(i18n.IDIOMAS)
        sizer = wx.BoxSizer(wx.VERTICAL)

        etiqueta = tr("&Idioma / Language:")
        self.lbl_idioma = wx.StaticText(self, label=etiqueta)
        sizer.Add(self.lbl_idioma, 0, wx.LEFT | wx.RIGHT | wx.TOP, 10)
        self.selector_idioma = wx.Choice(self, choices=[i18n.IDIOMAS[c] for c in self.codigos],
                                         name=_nombre(etiqueta))
        self.selector_idioma.SetSelection(self.codigos.index(idioma) if idioma in self.codigos else 0)
        sizer.Add(self.selector_idioma, 0, wx.EXPAND | wx.ALL, 10)

        etiqueta = tr("Mostrar el &paso a paso en los resultados")
        self.casilla_pasos = wx.CheckBox(self, label=etiqueta, name=_nombre(etiqueta))
        self.casilla_pasos.SetValue(bool(paso_a_paso))
        sizer.Add(self.casilla_pasos, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 10)

        etiqueta = tr("&Buscar actualizaciones al iniciar")
        self.casilla_actualizaciones = wx.CheckBox(self, label=etiqueta, name=_nombre(etiqueta))
        self.casilla_actualizaciones.SetValue(bool(buscar_al_iniciar))
        sizer.Add(self.casilla_actualizaciones, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 10)

        botones = wx.StdDialogButtonSizer()
        self.aceptar = wx.Button(self, wx.ID_OK, label=tr("Aceptar"), name=tr("Aceptar"))
        self.cancelar = wx.Button(self, wx.ID_CANCEL, label=tr("Cancelar"), name=tr("Cancelar"))
        botones.AddButton(self.aceptar)
        botones.AddButton(self.cancelar)
        botones.Realize()
        self.aceptar.SetDefault()
        self.SetAffirmativeId(wx.ID_OK)
        self.SetEscapeId(wx.ID_CANCEL)
        sizer.Add(botones, 0, wx.ALL | wx.ALIGN_RIGHT, 10)

        self.SetSizerAndFit(sizer)
        self.CentreOnParent()
        self.selector_idioma.SetFocus()

    @property
    def idioma(self) -> str:
        return self.codigos[max(self.selector_idioma.GetSelection(), 0)]

    @property
    def paso_a_paso(self) -> bool:
        return self.casilla_pasos.GetValue()

    @property
    def buscar_al_iniciar(self) -> bool:
        return self.casilla_actualizaciones.GetValue()
