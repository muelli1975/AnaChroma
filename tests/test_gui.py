"""Real Tk widget checks; run under Xvfb on Linux CI."""
from pathlib import Path
import os
import time
from dataclasses import replace
import numpy as np
from PIL import Image
import pytest

pytestmark = pytest.mark.skipif(not os.environ.get("DISPLAY") and os.name != "nt", reason="A Tk display is required")



def check_opening(window, icon_path):
    """Check the opening frame and repeat after CTk's delayed icon timer."""
    import sys
    if sys.platform != 'win32':
        return
    import ctypes
    from ctypes import wintypes
    import tkinter as tk

    user = ctypes.windll.user32
    gdi = ctypes.windll.gdi32
    class IconInfo(ctypes.Structure):
        _fields_ = [('icon', wintypes.BOOL), ('x', wintypes.DWORD), ('y', wintypes.DWORD),
                    ('mask', wintypes.HBITMAP), ('color', wintypes.HBITMAP)]
    user.SendMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
    user.SendMessageW.restype = ctypes.c_ssize_t
    user.GetIconInfo.argtypes = [wintypes.HANDLE, ctypes.POINTER(IconInfo)]
    gdi.GetBitmapBits.argtypes = [wintypes.HBITMAP, wintypes.LONG, ctypes.c_void_p]
    gdi.DeleteObject.argtypes = [wintypes.HANDLE]

    def pixels(widget, size):
        frame = int(str(widget.tk.call('wm', 'frame', widget)), 0)
        handle = user.SendMessageW(frame, 0x7f, size, 0)  # WM_GETICON
        info = IconInfo()
        assert handle and user.GetIconInfo(handle, ctypes.byref(info)), 'Missing window icon'
        try:
            count = gdi.GetBitmapBits(info.color, 0, None)
            assert count > 0
            bits = ctypes.create_string_buffer(count)
            assert gdi.GetBitmapBits(info.color, count, bits) == count
            return bits.raw
        finally:
            gdi.DeleteObject(info.color)
            gdi.DeleteObject(info.mask)

    window.update_idletasks()
    first_geometry = window.geometry()
    first_icons = [pixels(window, i) for i in (0, 1)]
    reference = tk.Toplevel(window.master)
    reference.withdraw()
    try:
        reference.attributes('-alpha', 0)
        reference.iconbitmap(str(icon_path))
        reference.deiconify()
        reference.update_idletasks()
        assert first_icons == [pixels(reference, i) for i in (0, 1)], 'Wrong opening icon'
    finally:
        reference.destroy()
    elapsed = tk.BooleanVar(window, False)
    window.after(350, lambda: elapsed.set(True))
    window.wait_variable(elapsed)
    assert window.geometry() == first_geometry, (window.geometry(), first_geometry)
    assert [pixels(window, i) for i in (0, 1)] == first_icons, 'Icon changed after opening'


@pytest.fixture
def app(tmp_path, monkeypatch):
    import customtkinter as ctk
    from anachroma import gui
    ctk.set_appearance_mode("dark")
    monkeypatch.setattr(gui,"user_dir",lambda:tmp_path)
    monkeypatch.setattr(gui.messagebox,"showwarning",lambda *a,**k:None)
    monkeypatch.setattr(gui.messagebox,"showerror",lambda *a,**k:None)
    root=gui.AnaChromaApp()
    callback_errors=[]
    root.report_callback_exception=lambda *error:callback_errors.append(error)
    root.update()
    yield root
    root.close()
    end=time.monotonic()+5
    while time.monotonic()<end:
        try:
            root.update()
            if not root.winfo_exists():break
        except Exception: break
        time.sleep(.01)
    assert not callback_errors, callback_errors


def test_close_with_pending_menu_hint(app):
    # The fixture closes the application and checks for Tk callback errors.
    hint = app.language_menu._full_choice
    hint.hide()
    hint.schedule()
    assert hint.timer is not None


def wait_for(app, condition, timeout=20):
    end=time.monotonic()+timeout
    while time.monotonic()<end:
        app.update()
        if condition():return
        time.sleep(.01)
    raise AssertionError(f"GUI worker did not finish: {app.status.cget('text')}; "
                         f"input={app.preview_path()}; preview={getattr(app.preview_image, 'size', None)}")


def test_exact_entry_slider_wheel_and_cancel(app):
    original=app.selected_method()
    app.create_custom();app.update()
    editor=app.editor
    check_opening(editor, Path(__file__).resolve().parents[1] / "assets/anachroma.ico")
    untouched=editor.controls[0][0][1].get()
    cell=editor.controls[0][0][0]
    cell.var.set("0,456100123456")
    assert editor.draft().left[0][0]==.456100123456
    assert editor.draft().left[0][0] != cell.slider.get() or cell.get()==.456100123456
    assert editor.controls[0][0][1].get()==untouched
    cell.var.set("2.5")
    assert cell.get()==2.5 and cell.slider.cget("to")==2.5
    cell.entry.focus_force();app.update()
    cell.entry._entry.event_generate("<MouseWheel>", delta=120);app.update()
    assert cell.get()==pytest.approx(2.501)
    assert editor.controls[0][0][1].get()==untouched
    cell.var.set("-")
    assert str(editor.save_button.cget("state"))=="disabled"
    editor.cancel();app.update()
    assert app.editor is None and app.draft is None
    assert app.selected_method()==original


def test_start_demo_live_preview_does_not_become_batch_input(app):
    wait_for(app, lambda: app.preview_image is not None)
    w, h = app.preview_image.size
    assert 0 < w <= 1600 and abs(w/h-16/9) < .01
    assert app.inputs is None
    assert app.save_button.cget("state") == "disabled"
    assert app.all_button.cget("state") == "disabled"
    assert app.previous_button.cget("state") == "disabled"
    assert "Beispielbild" in app.filename.cget("text")
    previous = np.asarray(app.preview_image).copy()
    gray = next(method for method in app.methods.values() if method.suffix == "grey")
    app._refresh_methods(gray.id); app._method_changed()
    wait_for(app, lambda: app.preview_image is not None and
             not np.array_equal(previous, np.asarray(app.preview_image)))


def test_missing_cielab_can_switch_back_and_export(app, tmp_path, monkeypatch):
    from anachroma import gui
    monkeypatch.setattr(gui, "find_tool", lambda _: None)
    monkeypatch.setattr("anachroma.metadata.find_tool", lambda _: None)
    source = tmp_path / "sbs.png"
    Image.new("RGB", (32, 12), (60, 120, 180)).save(source)
    app.load_input(source)
    wait_for(app, lambda: app.inputs is not None and app.preview_image is not None)
    cielab = next(m for m in app.methods.values() if m.mode == "cielab")
    app._refresh_methods(cielab.id); app._method_changed()
    wait_for(app, lambda: "CIELab nicht gefunden" in app.status.cget("text"))
    assert app.method_menu.cget("state") == "normal"
    assert app.file_button.cget("state") == "normal"
    app._refresh_methods("builtin:10"); app._method_changed()
    wait_for(app, lambda: app.preview_image is not None)
    app.start_export(False)
    wait_for(app, lambda: not app.batch_running, timeout=45)
    assert list((tmp_path / "output").glob("*.jpg"))
    assert "Metadatenwarnung" in app.status.cget("text")


def test_language_switch_editor_template_and_slider_factors(app, tmp_path):
    app._language_changed("English"); app.update()
    assert app.action_button.cget("text") == "Save image"
    assert app.file_button.cget("text") == "Single image…"
    assert app.method_var.get().endswith("+ red")
    assert app.preview_note.cget("text").endswith("+ red")
    first = app.selected_method()
    assert first.name.endswith("+ rot") and first.id == "builtin:1"
    app._size_selected("Custom"); app.update()
    assert app.size_var.get() == "Benutzerdefiniert" and app.custom_size.winfo_ismapped()
    app.create_custom(); app.update()
    editor = app.editor
    assert editor.template.get().endswith("+ red")
    assert "+ red – custom variant" in editor.name.get()
    editor._template("Dubois LCD (Sanders/McAllister) + red")
    assert editor.draft().left == first.left and editor.draft().right == first.right
    template = next(m for m in editor.templates.values() if m.suffix == "wimmer")
    editor._template(template.name)
    assert "Wimmer" in editor.name.get() and editor.suffix.get() == "eigen_wimmer"
    assert editor.draft().left == template.left and editor.draft().right == template.right
    assert not hasattr(editor, "brightness") and not hasattr(editor, "contrast")
    assert all(c.slider.cget("from_") == .625 and c.slider.cget("to") == 1.25 for c in editor.powers)
    assert all(m.mode in {"linear", "srgb"} for m in editor.templates.values())
    # Template changes reset adjustments and update its proposed identity.
    editor._template(next(m.name for m in editor.templates.values() if m.suffix == "color"))
    assert editor.suffix.get() == "eigen_color"
    editor.cancel(); app._language_changed("Deutsch"); app.update()
    assert app.file_button.cget("text") == "Einzelbild…"
    assert app.settings.language == "de"
    app._refresh_methods("builtin:1"); app.request_preview()
    assert app.method_var.get().endswith("+ rot")
    assert app.preview_note.cget("text").endswith("+ rot")


def test_input_mode_action_and_recursive_output(app, tmp_path):
    root = tmp_path / "Urlaub"
    (root / "Tag1").mkdir(parents=True)
    Image.new("RGB", (32, 8), (80, 90, 100)).save(root / "eins.png")
    Image.new("RGB", (32, 8), (80, 90, 100)).save(root / "Tag1" / "zwei.png")
    app.recursive.set(True)
    app.load_input(root)
    wait_for(app, lambda: app.inputs is not None and not app.scanning)
    assert app.inputs.folder_input and len(app.inputs.files) == 2
    assert "Bildordner" in app.input_label.cget("text")
    assert app.action_button.cget("text") == "Alle verarbeiten"
    app.primary_action()
    wait_for(app, lambda: not app.batch_running, timeout=45)
    assert list((tmp_path/"output"/"Tag1").glob("zwei_*.jpg"))
    app.load_input(root / "eins.png")
    wait_for(app, lambda: app.inputs is not None and not app.inputs.folder_input and not app.scanning)
    assert app.action_button.cget("text") == "Bild speichern"
    assert not app.save_button.winfo_ismapped()


def test_stereofine_output_selection_and_persistence(app, tmp_path, monkeypatch):
    from anachroma import gui
    from anachroma.settings import load_settings
    from anachroma.theme import DISABLED, TEXT
    assert app.use_program_output.get()
    assert app._effective_output() == (tmp_path / "output").resolve()
    assert app.output_status.cget("text") == str((tmp_path / "output").resolve())
    assert app.output_checkbox.cget("text") == "Unterordner im Programmordner\nverwenden"
    assert app.custom_output_label.cget("text") == "Eigener Ausgabeordner"
    assert app.output_button.cget("text") == "Auswählen …"
    assert app.output_button.cget("state") == "normal"
    assert app.custom_output_label.cget("text_color") == DISABLED
    chosen = []
    custom = tmp_path / "Urlaub" / "fertig"
    monkeypatch.setattr(gui.filedialog, "askdirectory", lambda **kw: chosen.append(kw) or "")
    app.output_button.invoke()
    assert len(chosen) == 1
    assert app.use_program_output.get() and not app.output_var.get()
    assert app.output_button.cget("state") == "normal"
    monkeypatch.setattr(gui.filedialog, "askdirectory", lambda **kw: str(custom))
    app.output_button.invoke()
    assert not app.use_program_output.get()
    assert app._effective_output() == custom.resolve()
    assert app.output_status.cget("text") == str(custom.resolve())
    assert app.output_label.cget("text_color") == TEXT
    saved = load_settings(app.settings_path)
    assert not saved.use_program_output and saved.output == str(custom)
    app.output_checkbox.toggle()
    assert app._effective_output() == (tmp_path / "output").resolve()
    assert app.output_status.cget("text") == str((tmp_path / "output").resolve())
    assert app.output_var.get() == str(custom)
    assert app.output_label.cget("text_color") == DISABLED
    assert load_settings(app.settings_path).use_program_output
    app.output_checkbox.toggle()
    assert app._effective_output() == custom.resolve()
    root = tmp_path / "Urlaub"
    (root / "Tag1").mkdir(parents=True)
    custom.mkdir()
    Image.new("RGB", (32, 8)).save(root / "Tag1" / "original.png")
    Image.new("RGB", (32, 8)).save(custom / "already-created.png")
    app.recursive.set(True)
    app.load_input(root)
    assert app.output_button.cget("state") == "disabled"
    wait_for(app, lambda: not app.scanning)
    assert len(app.inputs.files) == 1
    assert app.output_status.cget("text") == str(custom.resolve())
    assert app.output_button.cget("state") == "normal"
    app.output_checkbox.toggle()
    wait_for(app, lambda: not app.scanning)
    assert len(app.inputs.files) == 2
    assert app.output_status.cget("text") == str((tmp_path / "output").resolve())
    assert app.output_button.cget("state") == "normal"
    app.output_checkbox.toggle()
    wait_for(app, lambda: not app.scanning)
    assert len(app.inputs.files) == 1 and app._effective_output() == custom.resolve()
    app._language_changed("English")
    assert app.output_checkbox.cget("text") == "Use subfolder in\nprogram folder"
    assert app.custom_output_label.cget("text") == "Custom output folder"
    assert app.output_button.cget("text") == "Choose"
    assert app.output_status.cget("text") == str(custom.resolve())
    app.load_input(root / "Tag1" / "original.png")
    wait_for(app, lambda: not app.scanning)
    assert app.output_status.cget("text") == str(custom.resolve())
    app.output_var.set("")
    app._state()
    assert app.output_status.cget("text") == "No custom output folder selected"
    app._language_changed("Deutsch")
    assert app.output_status.cget("text") == "Kein eigener Ausgabeordner gewählt"


def test_preview_navigation_and_preset_roundtrip(app,tmp_path):
    for i in range(2):
        Image.new("RGB",(32,8),(64+i*80,90,180)).save(tmp_path/f"bild{i}.png")
    app.load_input(tmp_path/"bild1.png")
    wait_for(app,lambda: app.inputs is not None and app.preview_image is not None and app.preview_image.size==(16,8))
    assert app.index==1 and app.preview_image.size==(16,8)
    app.navigate(-1)
    wait_for(app,lambda: app.index==0 and app.preview_after is None)
    app.create_custom();app.update()
    editor=app.editor
    wait_for(app, lambda: app.preview_image is not None and app.draft is not None)
    editor.name.set("Mein Rot/Cyan")
    editor.suffix.set("mein_rotcyan")
    editor.controls[0][0][0].var.set("0.456100123456")
    editor.save();app.update()
    assert app.editor is None
    assert app.selected_method().left[0][0]==.456100123456
    from anachroma.presets import load_presets
    assert load_presets(app.presets_path)[0]==app.selected_method()
    app.size_var.set("Benutzerdefiniert"); app._size_changed();app.update()
    assert app.custom_size.winfo_ismapped()
    app.size_var.set("Original");app._size_changed();app.update()
    assert not app.custom_size.winfo_ismapped()
    app.start_export(False)
    # Real metadata copying has a 30-second tool timeout; allow it to finish.
    wait_for(app,lambda: not app.batch_running, timeout=45)
    assert (tmp_path/"output"/"bild0_mein_rotcyan.jpg").is_file()


def test_corrupt_preset_file_is_not_replaced(tmp_path,monkeypatch):
    from anachroma import gui
    from anachroma.matrices import BUILTINS
    path=tmp_path/"presets"/"presets.json";path.parent.mkdir(exist_ok=True);path.write_text("broken")
    monkeypatch.setattr(gui,"user_dir",lambda:tmp_path)
    monkeypatch.setattr(gui.messagebox,"showwarning",lambda *a,**k:None)
    root=gui.AnaChromaApp()
    try:
        with pytest.raises(ValueError):root.save_custom(BUILTINS[0].as_custom())
        assert path.read_text()=="broken"
    finally:
        root.close()
        for _ in range(10):
            try:root.update()
            except Exception:break
            time.sleep(.01)


def assert_family_palette(root):
    """Inspect actual widget colors, including hidden controls and disabled states."""
    import tkinter as tk
    palette = {"#111111", "#181818", "#202020", "#282828", "#333333", "#f2f2f2",
               "#b8b8b8", "#727272", "#9c7c38", "#c6a95e", "#000000", "#7f3939", "#944545"}
    def visit(widget):
        if type(widget).__name__.startswith("CTk"):
            for option in ("fg_color", "bg_color", "border_color", "hover_color", "text_color",
                           "text_color_disabled", "button_color", "button_hover_color", "progress_color",
                           "scrollbar_button_color", "scrollbar_button_hover_color", "placeholder_text_color",
                           "dropdown_fg_color", "dropdown_hover_color", "dropdown_text_color"):
                try:
                    if option == "border_color" and widget.cget("border_width") == 0:
                        continue
                    color = widget.cget(option)
                except (ValueError, AttributeError, tk.TclError):
                    continue
                if isinstance(color, (list, tuple)):
                    color = color[-1]
                if not color or color == "transparent":
                    continue
                rgb = "#" + "".join(f"{part//257:02x}" for part in root.winfo_rgb(color))
                assert rgb in palette, (type(widget).__name__, option, color, rgb)
        for child in widget.winfo_children():
            visit(child)
    visit(root)


def test_family_palette_and_rectangular_preview_surround(app):
    assert_family_palette(app)
    assert app.file_button.cget("fg_color") == "#181818"
    assert app.file_button.cget("hover_color") == "#282828"
    assert app.file_button.cget("border_color") == "#333333"
    assert app.size_menu.cget("fg_color") == "#202020"
    assert app.size_menu.cget("text_color_disabled") == "#727272"
    assert app.preview_panel.cget("fg_color") == "#000000"
    assert app.preview_panel.cget("corner_radius") == 0
    app.scanning = True; app._state()
    assert app.format_menu.cget("state") == "disabled"
    assert list(app.format_menu.cget("values")) == ["JPEG 90 · 4:4:4", "JPEG 95 · 4:4:4", "PNG · 16 Bit", "TIFF · 16 Bit"]
    for box in (app.recursive_box, app.output_checkbox):
        assert box.cget("fg_color") == box.cget("hover_color") == "#727272"
    assert_family_palette(app)
    app.scanning = False; app._state()
    assert app.output_checkbox.cget("fg_color") == "#9c7c38"
    assert app.output_checkbox.cget("hover_color") == "#c6a95e"
    wait_for(app, lambda: app.preview_image is not None)
    # Use actual image widgets in both windows: the displayed width determines
    # StereoFine's surround (3% + 2 pixels, at least 16 pixels).
    def check_preview(panel, label, displayed):
        width, height = displayed.width(), displayed.height()
        border = max(16, round(width * .03) + 2)
        info = label.grid_info()
        assert info["padx"] == info["pady"] == border
        assert width + 2*border <= panel.winfo_width()
        assert height + 2*border <= panel.winfo_height()
        assert panel.cget("corner_radius") == 0
    for size in ((1600, 900), (900, 1600), (32, 8)):
        app.preview_image = Image.new("RGB", size)
        app._fit_preview(); app.update_idletasks()
        check_preview(app.preview_panel, app.preview_label, app.preview_photo)
    app.create_custom(); app.update()
    editor = app.editor
    wait_for(app, lambda: app.preview_image is not None and app.draft is not None)
    assert_family_palette(editor)
    assert not hasattr(editor, "live_preview")
    assert editor.save_button.winfo_width() >= 210
    check_preview(app.preview_panel, app.preview_label, app.preview_photo)
    editor.cancel(); app.update()


def test_modeless_editor_and_export_checklist(app):
    from anachroma.matrices import BUILTINS
    original = BUILTINS[2].as_custom()
    app.custom = [original]; app._refresh_methods(original.id)
    app.edit_custom(); app.update()
    editor = app.editor
    assert not editor.grab_current()
    editor.controls[0][0][0].var.set("0.42")
    editor.cancel(); app.update()
    app.choose_export_methods(); app.update()
    dialog = app.export_dialog
    dialog.current.set(False); dialog._state()
    for _, variable, _ in dialog.choices: variable.set(False)
    dialog._state(); assert str(dialog.apply_button.cget("state")) == "disabled"
    for _, variable, _ in dialog.choices[:2]: variable.set(True)
    dialog._state(); dialog.apply(); app.update()
    assert len(app.output_methods()) == 2
    old_selection = app.export_ids
    app._refresh_methods(BUILTINS[3].id); app._method_changed()
    assert app.export_ids == old_selection
    values = app.method_menu.cget("values")
    assert values[len(BUILTINS)] == app.t("Eigenes Verfahren anlegen…")
    assert values[len(BUILTINS)+1].endswith(original.name)


def test_preview_physical_pixels_at_increased_scaling(app):
    import customtkinter as ctk
    try:
        ctk.set_widget_scaling(1.5); app.update()
        for size in ((1600, 900), (900, 1600), (32, 8)):
            app.preview_image = Image.new("RGB", size)
            app._fit_preview(); app.update_idletasks()
            width, height = app.preview_photo.width(), app.preview_photo.height()
            border = max(16, round(width*.03)+2)
            assert width + 2*border <= app.preview_panel.winfo_width()
            assert height + 2*border <= app.preview_panel.winfo_height()
    finally:
        ctk.set_widget_scaling(1.)


def test_navigation_focus_guard_and_multiple_exports(app, tmp_path, monkeypatch):
    from types import SimpleNamespace
    from anachroma.matrices import BUILTINS
    monkeypatch.setattr("anachroma.metadata.copy_metadata", lambda *a, **k: "")
    for i in range(2): Image.new("RGB", (32, 8), (i*80, 90, 150)).save(tmp_path/f"bild{i}.png")
    app.load_input(tmp_path/"bild0.png")
    wait_for(app, lambda: not app.scanning and app.inputs is not None)
    app._size_selected("Benutzerdefiniert"); app.update()
    import tkinter as tk
    original = app.selected_method().id
    app.edge_var.set("long")
    tk.Misc.focus_force(app.long_radio)
    app.update()
    for symbol, modifier, expected in (("Right", 0, "short"), ("Left", 4, "short"), ("Up", 0, "long")):
        for phase in ("Press", "Release"):
            tk.Misc.event_generate(app.focus_get(), f"<Key{phase}-{symbol}>", state=modifier)
            app.update()
        assert app.edge_var.get() == expected
        assert app.index == 0 and app.selected_method().id == original
    app.pixel_entry.focus_force(); app.update()
    app._key(SimpleNamespace(keysym="Next", state=0, widget=app.pixel_entry._entry))
    assert app.index == 0
    app.preview_label.focus_force(); app.update()
    app._key(SimpleNamespace(keysym="Next", state=0, widget=app))
    assert app.index == 1
    original = app.selected_method().id
    app._key(SimpleNamespace(keysym="Right", state=4, widget=app))
    assert app.selected_method().id != original
    app.export_ids = (BUILTINS[0].id, BUILTINS[1].id)
    app.start_export(False)
    assert app.language_menu.cget("state") == app.pixel_entry.cget("state") == "disabled"
    wait_for(app, lambda: not app.batch_running, timeout=45)
    files = sorted(p.name for p in (tmp_path/"output").glob("*.jpg"))
    assert files == ["bild1_dubois.jpg", "bild1_dubois_lcd.jpg"]
    assert "2 Ausgaben gespeichert" in app.status.cget("text")


@pytest.mark.parametrize("scale", [1., 1.5])
@pytest.mark.parametrize("language", ["Deutsch", "English"])
def test_editor_fixed_fields_keep_exact_long_values_and_wheel_hint(app, scale, language):
    import customtkinter as ctk
    ctk.set_widget_scaling(scale)
    ctk.set_window_scaling(scale)
    try:
        app._language_changed(language)
        app.create_custom(); app.update()
        editor = app.editor
        app.update();time.sleep(.03);app.update()
        cells = [c for grid in editor.controls for row in grid for c in row] + editor.powers
        def positions():
            return (editor.winfo_width(),editor.winfo_height(),
                    tuple((c.winfo_rootx()-editor.winfo_rootx(),c.winfo_rooty()-editor.winfo_rooty(),c.winfo_width(),c.winfo_height(),
                           c.entry.winfo_rootx()-editor.winfo_rootx(),c.entry.winfo_rooty()-editor.winfo_rooty(),c.entry.winfo_width(),c.entry.winfo_height())
                          for c in cells))
        fixed = positions()
        from anachroma.matrices import BUILTINS
        from tkinter import font as tkfont
        for cell in cells:
            entry=cell.entry._entry
            values_to_fit = [value for m in BUILTINS if m.editable
                            for matrix in (m.left,m.right) for row in matrix for value in row]
            values_to_fit += [value for m in BUILTINS if m.editable for value in m.powers]
            assert max(tkfont.Font(font=entry.cget("font")).measure(repr(float(v)))
                       for v in values_to_fit)+8 <= entry.winfo_width()
        untouched=editor.controls[0][0][1].get()
        for cell in (editor.controls[0][0][0],editor.controls[1][2][2],editor.powers[0]):
            for fraction in (.17,.53,.91):
                # Real click path, including slider focus and change callbacks.
                canvas=cell.slider._canvas
                canvas.event_generate("<Button-1>",x=round(canvas.winfo_width()*fraction),
                                      y=canvas.winfo_height()//2)
                app.update();time.sleep(.03);app.update()
                assert positions()==fixed
        assert editor.controls[0][0][1].get()==untouched
        values = ("-0.12345678901234568", "1.2345678901234567", "-2.345678901234567e+20")
        for grid in editor.controls:
            for row in grid:
                for cell, value in zip(row, values):
                    cell.var.set(value)
        editor.correct.set(True)
        for cell in editor.powers:
            cell.var.set("0.6666666666666666")
        app.update()
        time.sleep(.03); app.update()
        for cell in [c for grid in editor.controls for row in grid for c in row] + editor.powers:
            entry = cell.entry._entry
            entry.xview_moveto(0)
            app.update()
            assert entry.xview()[1] < 1., "Long custom text should scroll inside the fixed field"
            assert entry.winfo_rootx() >= editor.winfo_rootx()
            assert entry.winfo_rootx()+entry.winfo_width() <= editor.winfo_rootx()+editor.winfo_width()
            assert cell.get() == float(cell.var.get())
        assert positions()==fixed
        assert editor.draft().left[0] == tuple(map(float, values))
        def labels(widget):
            yield widget
            for child in widget.winfo_children():
                yield from labels(child)
        hint = "Mausrad: ausgewählten Wert fein ändern." if language == "Deutsch" else "Mouse wheel: finely adjust the selected value."
        hint_label = next(w for w in labels(editor) if isinstance(w, ctk.CTkLabel) and w.cget("text") == hint)
        assert hint_label.winfo_rooty()+hint_label.winfo_height() <= editor.body.winfo_rooty()+editor.body.winfo_height()
        editor.cancel()
    finally:
        ctk.set_widget_scaling(1.)
        ctk.set_window_scaling(1.)


def test_controls_guide_during_scan_and_batch(app):
    for language, flag in (("Deutsch", "scanning"), ("English", "batch_running")):
        app._language_changed(language)
        setattr(app, flag, True)
        app._state()
        assert app.shortcuts_button.cget("state") == "normal"
        app.shortcuts_button.invoke()
        guide = app.controls_guide
        check_opening(guide, Path(__file__).resolve().parents[1] / "assets/anachroma.ico")
        assert guide.winfo_exists() and app.grab_current() is None
        expected = "← / → · Bild auf / Bild ab" if language == "Deutsch" else "← / → · Page Up / Page Down"
        navigation = guide.panels.rows[0][0]
        assert navigation.cget("text") == expected
        assert navigation.winfo_width() >= guide.panels.bold.measure(expected)
        for width in (360, 860):
            guide.geometry(f"{width}x260")
            app.update()
            panels = guide.panels
            lines = navigation.cget("text").splitlines()
            assert not any(line.strip() in {"ab", "Down"} for line in lines)
            assert "Bild ab" in navigation.cget("text") or "Page Down" in navigation.cget("text")
            assert all(panels.bold.measure(line) <= navigation.winfo_width() for line in lines)
            for key, action in panels.rows:
                assert key.winfo_rootx() + key.winfo_width() <= action.winfo_rootx()
                assert action.winfo_rootx() + action.winfo_width() <= panels.canvas.winfo_rootx() + panels.canvas.winfo_width()
                assert action.winfo_height() >= action.winfo_reqheight()
            panels.canvas.yview_moveto(1)
            app.update_idletasks()
            assert panels.canvas.yview()[1] >= 0.99
        guide.destroy()
        assert getattr(app, flag)
        setattr(app, flag, False)
        app._state()


@pytest.mark.parametrize("language", ["Deutsch", "English"])
def test_scrolled_editor_roundtrip(app, language):
    import customtkinter as ctk
    from anachroma.matrices import BUILTINS
    from anachroma.presets import load_presets
    ctk.set_widget_scaling(1.5)
    ctk.set_window_scaling(1.5)
    try:
        app.geometry("940x680")
        app._language_changed(language)
        selected = next(k for k, v in app.methods.items() if v == BUILTINS[3])
        app.method_menu.set(selected)
        app._method_changed(selected)
        app.update()
        assert "Cosima AnaglyphType=3 (Gerhard P. Herbig)" in selected
        assert app.method_menu._text_label.cget("text").replace("\n", " ").split() == selected.split()
        app.create_custom()
        app.update()
        ed = app.editor
        label = app.t(BUILTINS[3].name)
        ed.template.set(label)
        ed._template(label)
        app.update()
        assert ed.draft().left == BUILTINS[3].left and ed.draft().right == BUILTINS[3].right
        ed.name.set("Cosima Herbig 3")
        ed.suffix.set("herbig3")
        ed.controls[0][0][0].var.set("0.410023")
        app.update()
        ed.save_button.invoke()
        app.update()
        assert app.editor is None and app.selected_method().left[0][0] == .410023
        snapshot = app.presets_path.read_bytes()
        canvas = app.sidebar._parent_canvas
        for save in (False,True):
            canvas.yview_moveto(0)
            app.update()
            button = app.edit_button
            for turn in range(100):
                x = button.winfo_rootx()-canvas.winfo_rootx()
                y = button.winfo_rooty()-canvas.winfo_rooty()
                if min(x,y)>=-1 and x+button.winfo_width()<=canvas.winfo_width()+1 and y+button.winfo_height()<=canvas.winfo_height()+1:
                    break
                if app.tk.call("tk","windowingsystem") == "x11":
                    canvas.event_generate("<Button-5>")
                else:
                    canvas.event_generate("<MouseWheel>",delta=-120)
                app.update()
            else:
                pytest.fail("Edit command could not be reached by scrolling")
            assert turn > 0 and button.cget("state") == "normal"
            assert button._text_label.winfo_reqwidth() <= button._text_label.winfo_width()
            # A visible rectangle alone does not prove that the click reaches Edit.
            cx = button.winfo_rootx() + button.winfo_width() // 2
            cy = button.winfo_rooty() + button.winfo_height() // 2
            target = app.winfo_containing(cx, cy)
            assert target is not None
            assert target is button or str(target).startswith(str(button) + ".")
            point = dict(x=cx-target.winfo_rootx(), y=cy-target.winfo_rooty())
            target.event_generate("<ButtonPress-1>", **point)
            target.event_generate("<ButtonRelease-1>", **point)
            app.update()
            ed = app.editor
            assert ed is not None and ed.winfo_viewable()
            cell = ed.controls[0][0][0]
            assert cell.get() == .410023
            cell.var.set("0.327")
            app.update()
            if save:
                ed.save_button.invoke()
            else:
                cell.entry._entry.focus_force()
                app.update()
                cell.entry._entry.event_generate("<Escape>")
            app.update()
            assert app.editor is None
            if not save:
                assert app.presets_path.read_bytes() == snapshot
            assert load_presets(app.presets_path)[0].left[0][0] == (.327 if save else .410023)
    finally:
        ctk.set_widget_scaling(1)
        ctk.set_window_scaling(1)
