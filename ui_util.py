"""Small Tk helpers shared by the KDownloader tabs."""
import tkinter as tk
from tkinter import ttk

_SCROLLABLE = {"Text", "Listbox", "Treeview"}   # widgets that scroll themselves


class ScrollFrame(ttk.Frame):
    """A frame whose content (`.inner`) scrolls vertically when it is taller
    than the window. The scrollbar appears only when needed; the mouse wheel
    scrolls the page unless the pointer is over a widget that scrolls itself."""

    def __init__(self, parent, **kw):
        super().__init__(parent, **kw)
        self.rowconfigure(0, weight=1)
        self.columnconfigure(0, weight=1)
        self.canvas = tk.Canvas(self, highlightthickness=0, borderwidth=0)
        self.vsb = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=self.vsb.set)
        self.canvas.grid(row=0, column=0, sticky="nsew")
        self.vsb.grid(row=0, column=1, sticky="ns")
        self.inner = ttk.Frame(self.canvas)
        self._win = self.canvas.create_window(0, 0, window=self.inner, anchor="nw")
        self.inner.bind("<Configure>", lambda e: self._layout())
        self.canvas.bind("<Configure>", lambda e: self._layout())
        self.bind_all("<MouseWheel>", self._wheel, add="+")
        self.after_idle(self._sync_bg)

    def _sync_bg(self):
        try:   # canvas behind the content should look like the window
            bg = ttk.Style().lookup("TFrame", "background") or self.winfo_toplevel()["bg"]
            self.canvas.configure(bg=bg)
        except tk.TclError:
            pass

    def _needed(self):
        return self.inner.winfo_reqheight() > self.canvas.winfo_height() + 1

    def _layout(self):
        w, h = self.canvas.winfo_width(), self.canvas.winfo_height()
        # fill the width; fill the height too when there is room (so stretchy
        # rows such as the log still grow), else take the content's height
        self.canvas.itemconfigure(self._win, width=w,
                                  height=max(h, self.inner.winfo_reqheight()))
        self.canvas.configure(scrollregion=(0, 0, w, max(h, self.inner.winfo_reqheight())))
        if self._needed():
            self.vsb.grid()
        else:
            self.vsb.grid_remove()
            self.canvas.yview_moveto(0)

    def _wheel(self, e):
        if not self.winfo_ismapped() or not self._needed():
            return
        w = e.widget
        if not isinstance(w, tk.Misc) or not str(w).startswith(str(self)):
            return
        try:
            if w.winfo_class() in _SCROLLABLE:
                return
        except tk.TclError:
            return
        self.canvas.yview_scroll(-1 if e.delta > 0 else 1, "units")


class CheckList(ttk.Frame):
    """Scrollable list of ☑/☐ rows (click toggles) with All / None buttons.
    Fixed height, so long lists never push the rest of the window away."""
    ON, OFF = "☑  ", "☐  "

    def __init__(self, parent, height=6, on_change=None, **kw):
        super().__init__(parent, **kw)
        self.on_change = on_change
        self.labels, self.states = [], []
        box = ttk.Frame(self)
        box.pack(fill="both", expand=True)
        self.lb = tk.Listbox(box, height=height, activestyle="none",
                             selectmode="single", exportselection=False)
        sb = ttk.Scrollbar(box, orient="vertical", command=self.lb.yview)
        self.lb.configure(yscrollcommand=sb.set)
        self.lb.pack(side="left", fill="both", expand=True)
        sb.pack(side="left", fill="y")
        self.lb.bind("<ButtonRelease-1>", self._click)
        self.lb.bind("<space>", self._key)
        b = ttk.Frame(self)
        b.pack(fill="x", pady=(3, 0))
        ttk.Button(b, text="All", width=6, command=lambda: self.set_all(True)).pack(side="left")
        ttk.Button(b, text="None", width=6, command=lambda: self.set_all(False)).pack(side="left", padx=4)
        self.count = ttk.Label(b, text="", foreground="gray")
        self.count.pack(side="left", padx=6)

    def set_items(self, labels, states):
        self.labels, self.states = list(labels), list(states)
        self.lb.delete(0, "end")
        for i in range(len(self.labels)):
            self.lb.insert("end", self._text(i))
        self._count()

    def get(self):
        return [i for i, s in enumerate(self.states) if s]

    def set_all(self, value):
        self.states = [value] * len(self.labels)
        for i in range(len(self.labels)):
            self._redraw(i)
        self._changed()

    def _text(self, i):
        return (self.ON if self.states[i] else self.OFF) + self.labels[i]

    def _redraw(self, i):
        self.lb.delete(i)
        self.lb.insert(i, self._text(i))

    def _toggle(self, i):
        if 0 <= i < len(self.labels):
            self.states[i] = not self.states[i]
            self._redraw(i)
            self.lb.selection_clear(0, "end")
            self._changed()

    def _click(self, e):
        i = self.lb.nearest(e.y)
        bbox = self.lb.bbox(i)
        if bbox and bbox[1] <= e.y <= bbox[1] + bbox[3]:
            self._toggle(i)

    def _key(self, e):
        cur = self.lb.curselection()
        if cur:
            self._toggle(cur[0])

    def _count(self):
        self.count.configure(text=f"{sum(self.states)} of {len(self.states)} selected"
                             if self.labels else "")

    def _changed(self):
        self._count()
        if self.on_change:
            self.on_change()

    def configure_state(self, state):
        self.lb.configure(state=state)
