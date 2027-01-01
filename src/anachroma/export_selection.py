"""Small local checklist; preview selection and export selection are independent."""
from . import ui_standard as ui
from . import ui_ctk as ui_widgets
from .dialog_buttons import DialogButton, primary_button
import tkinter as tk
import customtkinter as ctk
from .app_window import AppWindow, keyboard_button
from .theme import SECONDARY_BG, MUTED


class ExportSelection(AppWindow):
    def __init__(self, app):
        super().__init__(app)
        self.app = app
        self.title(app.t("Ausgabeverfahren"))
        self.geometry("520x600")
        self.minsize(440, 420)
        self.transient(app)
        self.protocol("WM_DELETE_WINDOW", self.cancel)
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)
        self.current = tk.BooleanVar(value=app.export_ids is None)
        ui_widgets.CTkCheckBox(self, text=app.t("Aktuelles Verfahren verwenden"), variable=self.current,
                       command=self._state).grid(row=0, column=0, sticky="w", padx=ui.INSET, pady=ui.INSET)
        listing = ctk.CTkScrollableFrame(self, fg_color=SECONDARY_BG)
        # Keep CTk’s original scroll canvas padding when squaring the frame.
        listing._parent_frame.configure(corner_radius=0)
        listing.grid(row=1, column=0, sticky="nsew", padx=ui.INSET)
        listing.grid_columnconfigure(0, weight=1)
        selected = app.export_ids or (app.selected_method().id,)
        self.choices = []
        for label, method in app.methods.items():
            variable = tk.BooleanVar(value=method.id in selected)
            box = ui_widgets.CTkCheckBox(listing, text=label, variable=variable, command=self._state)
            box.grid(row=len(self.choices), column=0, sticky="w", padx=ui.GAP_CONTROL, pady=ui.HALF_CONTROL)
            self.choices.append((method.id, variable, box))
        self.note = ctk.CTkLabel(self, text="", text_color=MUTED)
        self.note.grid(row=2, column=0, sticky="ew", padx=ui.INSET, pady=ui.GAP_CONTROL)
        buttons = ctk.CTkFrame(self, fg_color="transparent")
        buttons.grid(row=3, column=0, sticky="ew", padx=ui.INSET, pady=(0, ui.GAP_SECTION))
        cancel = DialogButton(buttons, text=app.t('Abbrechen'), command=self.cancel, ink="#f2f2f2", disabled_ink="#727272")
        self.apply_button = primary_button(buttons, text=app.t('Übernehmen'), command=self.apply)
        self.apply_button.pack(side="right", padx=ui.HALF_CONTROL)
        cancel.pack(side="right", padx=ui.HALF_CONTROL)
        self.bind("<Escape>", lambda event: self.cancel())
        self._state()
        ui.place_dialog(self, 'export_selection')
        self.finish_opening()
        self.grab_set()

    def _state(self):
        for _, _, box in self.choices:
            box.configure(state="disabled" if self.current.get() else "normal")
        count = sum(variable.get() for _, variable, _ in self.choices)
        self.note.configure(text=self.app.t("Aktuelles Verfahren" if self.current.get() else f"{count} Verfahren gewählt"))
        self.apply_button.configure(state="normal" if self.current.get() or count else "disabled")

    def apply(self):
        selected = tuple(identifier for identifier, variable, _ in self.choices if variable.get())
        if not self.current.get() and not selected:
            return
        self.app.export_ids = None if self.current.get() else selected
        self.app._refresh_export_selection()
        self.cancel()

    def cancel(self):
        self.app.export_dialog = None
        self.destroy()
