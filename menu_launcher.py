#!/usr/bin/env python3
import tkinter as tk
from tkinter import ttk, messagebox
import subprocess
import os
import sys
from pathlib import Path
from ui_theme import palette, apply_theme, make_banner, center_window, attach_menubar, Tooltip, set_scaling


class Launcher:
    def __init__(self, root):
        self.root = root
        self.root.title("Menu de Aplicativos")
        self.root.geometry("620x520")
        self.root.resizable(True, True)
        try:
            self.root.iconbitmap("video_downloader.ico")
        except:
            pass
        self.dark_mode = tk.BooleanVar(value=True)
        self.filter_var = tk.StringVar()
        self.apps = {
            "Vídeo": Path(__file__).parent / "app_video.py",
            "Facebook": Path(__file__).parent / "app_facebook.py",
            "Instagram": Path(__file__).parent / "app_instagram.py",
            "Pinterest": Path(__file__).parent / "app_pinterest.py",
            "Música": Path(__file__).parent / "app_music.py",
            "WhatsApp Grupos": Path(__file__).parent / "app_whatsapp_groups.py",
            "Telegram": Path(__file__).parent / "app_telegram.py",
            "Backup Navegadores": Path(__file__).parent / "app_browser_backup.py",
            "Backup Programas": Path(__file__).parent / "app_programs_backup.py",
            "Portabilizar Programas": Path(__file__).parent / "app_programs_portable.py",
            "Limpar Temporários": Path(__file__).parent / "app_temp_cleaner.py",
            "Limpar Downloads e Lixeira": Path(__file__).parent / "clean_downloads_recycle_bin.py",
            "Vídeo 9:16 (Áudio+Imagens)": Path(__file__).parent / "app_slideshow_audio_images.py",
        }
        set_scaling(self.root, 1.15)
        self._build_ui()
        apply_theme(self.root, self.dark_mode.get())
        attach_menubar(self.root, self.dark_mode, self._on_theme_toggle)
        center_window(self.root)

    def _py_exec(self):
        exe = Path(sys.executable)
        if sys.platform.startswith("win"):
            pyw = exe.with_name("pythonw.exe")
            if pyw.exists():
                return str(pyw)
        return sys.executable

    def _palette(self, dark):
        if dark:
            return {"bg":"#1e1e1e","panel":"#2a2a2a","text":"#e6e6e6","primary":"#FF6B35","accent":"#F7931E","border":"#3a3a3a","primary_fg":"#ffd9cc"}
        return {"bg":"#ffffff","panel":"#f6f6f8","text":"#202124","primary":"#FF6B35","accent":"#F7931E","border":"#e0e0e0","primary_fg":"#ffe6dd"}

    def _pal(self):
        return palette(self.dark_mode.get())

    def _center_window(self):
        try:
            self.root.update_idletasks()
            w = self.root.winfo_width()
            h = self.root.winfo_height()
            sw = self.root.winfo_screenwidth()
            sh = self.root.winfo_screenheight()
            x = (sw - w) // 2
            y = (sh - h) // 2
            self.root.geometry(f"{w}x{h}+{x}+{y}")
        except:
            pass

    def _build_ui(self):
        pal = self._pal()
        rootf = ttk.Frame(self.root, padding="16")
        rootf.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        self.banner = make_banner(rootf, "Menu de Aplicativos", "Escolha qual ferramenta abrir", pal)
        self.banner.grid(row=0, column=0, sticky=(tk.W, tk.E), pady=(0, 12))
        searchf = ttk.Frame(rootf)
        searchf.grid(row=1, column=0, sticky=(tk.W, tk.E), pady=(0, 8))
        ttk.Label(searchf, text="Pesquisar:").grid(row=0, column=0, sticky=tk.W)
        e = ttk.Entry(searchf, textvariable=self.filter_var)
        e.grid(row=0, column=1, padx=(6, 8), sticky=(tk.W, tk.E))
        e.bind('<Control-f>', lambda *_: e.focus_set())
        e.bind('<Escape>', lambda *_: self._clear_filter())
        clearb = ttk.Button(searchf, text="Limpar", command=lambda: self._clear_filter())
        clearb.grid(row=0, column=2)
        searchf.columnconfigure(1, weight=1)
        self.grid_frame = ttk.LabelFrame(rootf, text="Aplicativos", padding="12")
        self.grid_frame.grid(row=2, column=0, sticky=(tk.N, tk.S, tk.E, tk.W))
        self.buttons = {}
        self._emoji = {"Vídeo": "🎬", "Música": "🎵", "Facebook": "📘", "Instagram": "📸", "Pinterest": "📌", "WhatsApp Grupos": "🟢", "Telegram": "📨", "Backup Navegadores": "🗂️", "Backup Programas": "📦", "Portabilizar Programas": "🛠️", "Limpar Temporários": "🧹", "Limpar Downloads e Lixeira": "🗑️", "Vídeo 9:16 (Áudio+Imagens)": "📱"}
        statusf = ttk.Frame(rootf)
        statusf.grid(row=3, column=0, sticky=(tk.W, tk.E), pady=(12,0))
        self.status = ttk.Label(statusf, text="Pronto")
        self.status.grid(row=0, column=0, sticky=tk.W)
        statusf.columnconfigure(0, weight=1)
        ttk.Label(statusf, text="DEV ALEKSANDRO ALVES").grid(row=0, column=1, sticky=tk.E)
        self.filter_var.trace_add('write', lambda *args: self._render_buttons())
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        rootf.columnconfigure(0, weight=1)
        rootf.rowconfigure(2, weight=1)
        self.grid_frame.columnconfigure(0, weight=1)
        self.grid_frame.columnconfigure(1, weight=1)
        self._render_buttons()

    def _clear_filter(self):
        self.filter_var.set("")

    def _render_buttons(self):
        for child in getattr(self, '_btn_widgets', []):
            child.destroy()
        self._btn_widgets = []
        query = self.filter_var.get().strip().lower()
        names = [n for n in sorted(self.apps.keys()) if (query in n.lower())]
        r = 0
        c = 0
        for name in names:
            text = f"{self._emoji.get(name, '🔹')} {name}"
            b = ttk.Button(self.grid_frame, text=text, style='Accent.TButton', command=lambda n=name: self.launch(n))
            b.grid(row=r, column=c, padx=6, pady=8, sticky=(tk.E, tk.W))
            try:
                Tooltip(b, f"Abrir {name}")
            except Exception:
                pass
            self._btn_widgets.append(b)
            c += 1
            if c > 1:
                c = 0
                r += 1
        if hasattr(self, 'status'):
            self.status.config(text=f"{len(names)} aplicativo(s)")

    def _on_theme_toggle(self):
        pal = apply_theme(self.root, self.dark_mode.get())
        try:
            self.banner.configure(bg=pal["primary"]) 
            for w in self.banner.winfo_children():
                if isinstance(w, tk.Label):
                    w.configure(bg=pal["primary"], fg=("white" if "bold" in str(w.cget("font")) else pal["primary_fg"]))
        except Exception:
            pass

    def launch(self, name):
        path = self.apps.get(name)
        if not path or not path.exists():
            messagebox.showerror("Erro", f"Arquivo não encontrado: {path}")
            return
        exe = self._py_exec()
        if path.name == "clean_downloads_recycle_bin.py" and sys.platform.startswith("win"):
            try:
                pyexe = Path(sys.executable)
                if pyexe.name.lower() == "pythonw.exe":
                    cand = pyexe.with_name("python.exe")
                    if cand.exists():
                        pyexe = cand
                subprocess.Popen([str(pyexe), str(path)], cwd=str(Path(__file__).parent), creationflags=subprocess.CREATE_NEW_CONSOLE)
            except Exception:
                try:
                    cmd = f'cmd /c start "" "{str(pyexe)}" "{str(path)}"'
                    subprocess.Popen(cmd, cwd=str(Path(__file__).parent), shell=True)
                except Exception as e2:
                    messagebox.showerror("Erro", f"Falha ao abrir {name}: {e2}")
                    return
        else:
            try:
                subprocess.Popen([exe, str(path)], cwd=str(Path(__file__).parent))
            except Exception as e:
                messagebox.showerror("Erro", f"Falha ao abrir {name}: {e}")
                return
        self.status.config(text=f"Abrindo {name}...")


def main():
    root = tk.Tk()
    app = Launcher(root)
    root.mainloop()


if __name__ == "__main__":
    main()