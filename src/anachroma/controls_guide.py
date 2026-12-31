"""Content-sized, non-blocking keyboard reference."""
from . import ui_standard as ui
from .resources import resource_dir
import tkinter as tk
from tkinter import font, ttk
from .theme import PANEL_BG, SECONDARY_BG, TEXT, GOLD_HOVER as GOLD_LIGHT


def _guide_scrollbar(parent, command):
    """Use a local layout. Native Windows tracks ignore the ttk palette."""
    bar = ttk.Scrollbar(parent, orient='vertical', command=command)
    style = ttk.Style(parent)
    if style.theme_use() in ('vista', 'xpnative', 'winnative'):
        width = bar.winfo_reqwidth()
        arrows = 'clam' if width % 2 else 'alt'
        name = 'Guide' + arrows + '.Vertical.TScrollbar'

        def element(part):
            base = 'Vertical.Scrollbar.' + part
            key = 'Guide' + arrows + '.' + base
            if key not in style.element_names():
                source = arrows if part.endswith('arrow') else 'clam'
                style.element_create(key, 'from', source, base)
            return key

        # Preserve the element suffixes used by Tk's page, drag and arrow bindings.
        style.layout(name, [(element('trough'), {'sticky': 'nswe', 'children': [
            (element('uparrow'), {'side': 'top', 'sticky': 'we'}),
            (element('downarrow'), {'side': 'bottom', 'sticky': 'we'}),
            (element('thumb'), {'expand': True, 'sticky': 'nswe'})]})])
        style.configure(name, arrowsize=width, width=width, gripcount=0,
                        borderwidth=0, bordercolor=ui.BASE, troughcolor=ui.BASE,
                        relief='flat')
        bar.configure(style=name)
    return bar


class GuidePanels(tk.Frame):
    def __init__(self, parent, groups):
        super().__init__(parent, bg=PANEL_BG)
        self.rowconfigure(0, weight=1)
        self.columnconfigure(0, weight=1)
        self.canvas = tk.Canvas(self, bg=PANEL_BG, highlightthickness=0, width=1, height=1)
        self.canvas.grid(row=0, column=0, sticky='nsew')
        self.scrollbar = _guide_scrollbar(self, self.canvas.yview)
        self.canvas.configure(yscrollcommand=self.scrollbar.set)
        # At ordinary sizes place the section directly in the grid, with
        # the canvas underneath. Only scroll overflowing content.
        self.body = tk.Frame(self, bg=SECONDARY_BG)
        self.body.grid(row=0, column=0, sticky='new')
        self.window_item = None
        self.grid_propagate(False)
        tk_scale = self.winfo_fpixels('1i') / 96
        self.scale = tk_scale
        self.text_font = font.nametofont('TkDefaultFont')
        # Tk can retain the startup DPI while the owner follows its Windows monitor.
        # Scale only the guide, never the global font or the Tk interpreter.
        if self.tk.call('tk', 'windowingsystem') == 'win32':
            owner_scale = getattr(parent.master, '_get_window_scaling', None)
            if owner_scale is not None:
                self.scale = owner_scale()
        self.adjust_font = abs(self.scale - tk_scale) > 0.01
        if self.adjust_font:
            self.text_font = self.text_font.copy()
            size = int(self.text_font.cget('size'))
            pixels = size * 96 / 72 if size > 0 else -size / tk_scale
            self.text_font.configure(size=-self.px(pixels))
        self.bold = self.text_font.copy()
        self.bold.configure(weight='bold')
        self.unit = self.bold.measure('0')
        self.row_height = self.px(30)
        # Align the first baseline even when regular and bold have different ascents.
        ascent = max(f.metrics('ascent') for f in (self.bold, self.text_font))
        descent = max(f.metrics('descent') for f in (self.bold, self.text_font))
        base = max(self.px(ui.GAP_LABEL), (self.row_height - ascent - descent) // 2)
        def padding(face):
            return (base + ascent - face.metrics('ascent'), base + descent - face.metrics('descent'))
        # AnaChroma has one short navigation section. Let Tk size its labels
        # before choosing the window geometry. Only constrain text on shrink.
        self.rows = []
        self.key_texts = []
        self.pending_scroll = None
        self.body.configure(bg=SECONDARY_BG, padx=self.px(ui.INSET), pady=self.px(ui.HALF_CONTROL))
        self.body.columnconfigure(1, weight=1)
        row = 0
        for sections in groups:
            for heading, entries in sections:
                title = tk.Label(self.body, text=heading, bg=SECONDARY_BG, fg=TEXT, font=self.bold,
                                 padx=0, pady=0, borderwidth=0, highlightthickness=0)
                self.body.rowconfigure(row, minsize=self.px(28) + self.px(ui.GAP_LABEL))
                title.grid(row=row, column=0, columnspan=2, sticky='w', pady=(0, self.px(ui.GAP_LABEL)))
                row += 1
                for text, action in entries:
                    self.body.rowconfigure(row, minsize=self.row_height)
                    key = tk.Label(self.body, text=text, bg=SECONDARY_BG, fg=GOLD_LIGHT, font=self.bold,
                                   justify='right', padx=0, pady=0, borderwidth=0, highlightthickness=0)
                    key.grid(row=row, column=0, sticky='ne', padx=(0, self.px(ui.GAP_CONTROL)), pady=padding(self.bold))
                    label = tk.Label(self.body, text=action, bg=SECONDARY_BG, fg=TEXT, font=self.text_font,
                                     justify='left', padx=0, pady=0, borderwidth=0, highlightthickness=0)
                    label.grid(row=row, column=1, sticky='nw', padx=(self.px(ui.GAP_CONTROL), 0), pady=padding(self.text_font))
                    self.rows.append((key, label))
                    self.key_texts.append(text)
                    row += 1
        self.keys = max(max(key.winfo_reqwidth(), self.bold.measure(key.cget('text'))) for key, _ in self.rows)
        self.actions = max(max(label.winfo_reqwidth(), self.text_font.measure(label.cget('text'))) for _, label in self.rows)
        self.gutter = 2 * (self.px(ui.INSET) + self.px(ui.GAP_CONTROL))
        self.content_width = self.keys + self.actions + self.gutter + self.px(ui.GAP_CONTROL)
        self.layout_width = None
        parent.bind('<MouseWheel>', self.scroll)
        parent.bind('<Button-4>', lambda event: self.scroll(event, -1))
        parent.bind('<Button-5>', lambda event: self.scroll(event, 1))

    def px(self, logical):
        return round(logical * self.scale)

    def preferred_width(self):
        return self.content_width + 2 * self.px(ui.INSET)

    def arrange(self, width):
        if width <= 1 or self.layout_width == width:
            return
        self.layout_width = width
        if self.window_item is not None:
            self.canvas.itemconfigure(self.window_item, width=width)
        available = width - self.gutter
        if available >= self.keys + self.actions:
            for (key, label), text in zip(self.rows, self.key_texts):
                key.configure(text=text, wraplength=0)
                label.configure(wraplength=0)
        else:
            limit = max(self.unit * 6, available - self.unit * 12)
            keys = [self.shortcut_lines(text, limit) for text in self.key_texts]
            key_width = max(self.bold.measure(line) for text in keys for line in text.splitlines())
            for (key, label), text in zip(self.rows, keys):
                key.configure(text=text, wraplength=limit)
                label.configure(wraplength=max(30, available - min(key_width, limit) - 2))

    def _resize(self, event):
        self.arrange(event.width)
        self.schedule_scroll()

    def shortcut_lines(self, text, limit):
        if self.bold.measure(text) <= limit:
            return text
        # Prefer whole alternatives, keeping names such as "Bild ab" intact.
        groups = text.split(' · ')
        lines = []
        for index, group in enumerate(groups):
            suffix = ' ·' if index + 1 < len(groups) else ''
            if self.bold.measure(group + suffix) <= limit:
                lines.append(group + suffix)
            else:
                lines.append(' /\n'.join(group.split(' / ')) + suffix)
        return '\n'.join(lines)

    def schedule_scroll(self, _event=None):
        if self.pending_scroll is None:
            self.pending_scroll = self.after_idle(self.update_scroll)

    def update_scroll(self):
        self.pending_scroll = None
        # A withdrawn canvas initially measures 1x1. Showing the scrollbar
        # then can wrap a second line which keeps the scrollbar visible.
        if self.canvas.winfo_height() <= 1:
            return
        needed = self.body.winfo_reqheight() > self.winfo_height()
        if needed and self.window_item is None:
            self.body.grid_remove()
            self.window_item = self.canvas.create_window(0, 0, anchor='nw', window=self.body,
                                                         width=self.canvas.winfo_width())
            self.scrollbar.grid(row=0, column=1, sticky='ns')
        elif not needed and self.window_item is not None:
            self.canvas.delete(self.window_item)
            self.window_item = None
            self.scrollbar.grid_remove()
            self.canvas.configure(scrollregion='')
            self.canvas.yview_moveto(0)
            self.body.grid()
        if self.window_item is not None:
            self.canvas.configure(scrollregion=self.canvas.bbox(self.window_item))

    def destroy(self):
        if self.pending_scroll is not None:
            self.after_cancel(self.pending_scroll)
        super().destroy()

    def scroll(self, event, steps=None):
        if not self.scrollbar.winfo_ismapped():
            return
        if steps is None:
            steps = (event.delta < 0) - (event.delta > 0)
        self.canvas.yview_scroll(steps, 'units')
        return 'break'



def show_guide(parent, title, groups):
    current = getattr(parent, 'controls_guide', None)
    if current is not None and current.winfo_exists():
        current.destroy()
        return 'break'
    dialog = tk.Toplevel(parent, bg=PANEL_BG)
    dialog.withdraw()
    dialog.attributes('-alpha', 0)
    dialog.transient(parent)
    if dialog.tk.call('tk', 'windowingsystem') == 'win32':
        dialog.iconbitmap(str(resource_dir() / 'assets/anachroma.ico'))
    dialog.title(title)
    heading_font = font.nametofont('TkDefaultFont').copy()
    heading_font.configure(size=17, weight='bold')
    dialog.heading_font = heading_font
    heading = tk.Label(dialog, text=title, bg=PANEL_BG, fg=GOLD_LIGHT, font=heading_font)
    panels = GuidePanels(dialog, groups)
    if panels.adjust_font:
        heading_font.configure(size=-panels.px(17 * 96 / 72))
    px = panels.px
    inset = px(ui.INSET)
    heading.pack(anchor='w', padx=inset, pady=(inset, px(ui.GAP_CONTROL)))
    panels.pack(fill='both', expand=True, padx=inset, pady=(0, inset))
    dialog.panels = panels
    max_width = max(200, dialog.winfo_screenwidth() - px(48))
    max_height = max(150, dialog.winfo_screenheight() - px(88))
    width = min(max_width, max(px(400), panels.preferred_width()))
    view = width - 2 * inset
    panels.arrange(view)
    dialog.update_idletasks()
    panels.configure(width=view, height=panels.body.winfo_reqheight())
    height = min(max_height, panels.body.winfo_reqheight() + heading.winfo_reqheight()
                 + 2 * inset + px(ui.GAP_CONTROL) + px(ui.GAP_LABEL))
    x = max(0, min(dialog.winfo_screenwidth() - width, parent.winfo_rootx() + (parent.winfo_width() - width) // 2))
    y = max(0, min(dialog.winfo_screenheight() - height - px(48), parent.winfo_rooty() + (parent.winfo_height() - height) // 2))
    dialog.geometry(f'{width}x{height}+{x}+{y}')
    dialog.minsize(min(340, width), min(170, height))
    def close(_event=None):
        dialog.destroy()
        return 'break'
    dialog.bind('<Escape>', close)
    dialog.bind('<F1>', close)
    # Geometry and scrollbar decisions need the mapped canvas dimensions.
    # Keep the native window transparent until both are settled.
    dialog.deiconify()
    dialog.update_idletasks()
    panels.canvas.bind('<Configure>', panels._resize)
    panels.body.bind('<Configure>', panels.schedule_scroll)
    panels.update_scroll()
    panels.body.lift()
    dialog.update_idletasks()
    dialog.attributes('-alpha', 1)
    dialog.focus_set()
    parent.controls_guide = dialog
    return 'break'
