import tkinter as tk
from tkinter import ttk


def palette(dark: bool):
    if dark:
        return {"bg": "#1e1e1e", "panel": "#2a2a2a", "text": "#e6e6e6", "primary": "#FF6B35", "accent": "#F7931E", "border": "#3a3a3a", "primary_fg": "#ffd9cc"}
    return {"bg": "#ffffff", "panel": "#f6f6f8", "text": "#202124", "primary": "#FF6B35", "accent": "#F7931E", "border": "#e0e0e0", "primary_fg": "#ffe6dd"}


def apply_theme(root: tk.Tk, dark: bool):
    style = ttk.Style()
    try:
        style.theme_use("clam")
    except Exception:
        pass
    pal = palette(dark)
    try:
        root.configure(bg=pal["bg"])
    except Exception:
        pass
    style.configure(".", font=("Segoe UI", 10))
    style.configure("TFrame", background=pal["bg"]) 
    style.configure("TLabelframe", background=pal["bg"], foreground=pal["text"], bordercolor=pal["border"]) 
    style.configure("TLabelframe.Label", background=pal["bg"], foreground=pal["text"]) 
    style.configure("TLabel", background=pal["bg"], foreground=pal["text"]) 
    style.configure("TCheckbutton", background=pal["bg"], foreground=pal["text"]) 
    style.configure("TMenubutton", background=pal["bg"], foreground=pal["text"]) 
    style.configure("Accent.TButton", background=pal["primary"], foreground="white", padding=(10, 6))
    style.map("Accent.TButton", background=[("active", pal["accent"]), ("pressed", pal["accent"])])
    style.configure("Accent.Horizontal.TProgressbar", troughcolor=pal["panel"], background=pal["primary"], bordercolor=pal["border"]) 
    style.configure("Treeview", background=pal["panel"], fieldbackground=pal["panel"], foreground=pal["text"], bordercolor=pal["border"], rowheight=24)
    style.map("Treeview", background=[("selected", pal["accent"])], foreground=[("selected", "white")])
    style.configure("Treeview.Heading", background=pal["panel"], foreground=pal["text"], relief="flat")
    style.map("Treeview.Heading", background=[("active", pal["accent"])], foreground=[("active", "white")])
    return pal


def make_banner(parent: tk.Widget, title: str, subtitle: str, pal: dict):
    banner = tk.Frame(parent, bg=pal["primary"], padx=16, pady=12)
    tk.Label(banner, text=title, font=("Segoe UI", 18, "bold"), fg="white", bg=pal["primary"]).pack(anchor="w")
    if subtitle:
        tk.Label(banner, text=subtitle, font=("Segoe UI", 10), fg=pal["primary_fg"], bg=pal["primary"]).pack(anchor="w")
    return banner


def center_window(win: tk.Tk):
    try:
        win.update_idletasks()
        w = win.winfo_width()
        h = win.winfo_height()
        sw = win.winfo_screenwidth()
        sh = win.winfo_screenheight()
        x = (sw - w) // 2
        y = (sh - h) // 2
        win.geometry(f"{w}x{h}+{x}+{y}")
    except Exception:
        pass


class Tooltip:
    def __init__(self, widget: tk.Widget, text: str, delay_ms: int = 600):
        self.widget = widget
        self.text = text
        self.delay_ms = delay_ms
        self._id = None
        self._tip = None
        widget.bind("<Enter>", self._schedule)
        widget.bind("<Leave>", self._hide)

    def _schedule(self, _):
        self._id = self.widget.after(self.delay_ms, self._show)

    def _show(self):
        if self._tip or not self.text:
            return
        x = self.widget.winfo_rootx() + 10
        y = self.widget.winfo_rooty() + self.widget.winfo_height() + 6
        self._tip = tk.Toplevel(self.widget)
        self._tip.wm_overrideredirect(True)
        self._tip.wm_geometry(f"+{x}+{y}")
        lbl = tk.Label(self._tip, text=self.text, justify=tk.LEFT, background="#333", foreground="#fff", relief=tk.SOLID, borderwidth=1, font=("Segoe UI", 9), padx=6, pady=3)
        lbl.pack()

    def _hide(self, _):
        if self._id:
            try:
                self.widget.after_cancel(self._id)
            except Exception:
                pass
            self._id = None
        if self._tip:
            try:
                self._tip.destroy()
            except Exception:
                pass
            self._tip = None


def set_scaling(win: tk.Tk, factor: float = 1.2):
    try:
        win.tk.call('tk', 'scaling', factor)
    except Exception:
        pass


def attach_menubar(root: tk.Tk, dark_var: tk.BooleanVar, on_toggle):
    m = tk.Menu(root)
    view = tk.Menu(m, tearoff=0)
    def toggle():
        dark_var.set(not dark_var.get())
        on_toggle()
    view.add_checkbutton(label="Modo escuro", onvalue=True, offvalue=False, variable=dark_var, command=toggle)
    helpm = tk.Menu(m, tearoff=0)
    def about():
        try:
            import tkinter.messagebox as messagebox
            messagebox.showinfo("Sobre", "Ferramentas utilitárias - Interface unificada")
        except Exception:
            pass
    helpm.add_command(label="Sobre", command=about)
    m.add_cascade(label="Exibir", menu=view)
    m.add_cascade(label="Ajuda", menu=helpm)
    root.config(menu=m)
    return m