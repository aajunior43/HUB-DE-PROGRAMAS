#!/usr/bin/env python3
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import os
import sys
from pathlib import Path
import threading
import time
import shutil
import tempfile
from ui_theme import apply_theme, attach_menubar, make_banner, palette, set_scaling


class TempCleanerApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Limpar Arquivos Temporários")
        self.root.geometry("900x620")
        self.root.resizable(True, True)
        try:
            self.root.iconbitmap("video_downloader.ico")
        except Exception:
            pass
        self.dark_mode = tk.BooleanVar(value=True)
        self.days = tk.IntVar(value=2)
        self.user_temp = tk.BooleanVar(value=True)
        self.win_temp = tk.BooleanVar(value=True)
        self.custom_enabled = tk.BooleanVar(value=False)
        self.custom_path = tk.StringVar(value="")
        self.keep_recent = tk.BooleanVar(value=True)
        self.include_empty_dirs = tk.BooleanVar(value=True)
        self.total_found = 0
        self.total_bytes = 0
        self.to_delete = []
        set_scaling(self.root, 1.15)
        self._build_ui()
        apply_theme(self.root, self.dark_mode.get())
        attach_menubar(self.root, self.dark_mode, self._on_theme_toggle)

    def _paths(self):
        paths = []
        try:
            p = Path(tempfile.gettempdir())
            if self.user_temp.get():
                paths.append(p)
        except Exception:
            pass
        try:
            wt = Path(os.environ.get("WINDIR", "C:/Windows")) / "Temp"
            if self.win_temp.get():
                paths.append(wt)
        except Exception:
            pass
        if self.custom_enabled.get():
            cp = Path(self.custom_path.get().strip() or "")
            if str(cp):
                paths.append(cp)
        return [p for p in paths if str(p)]

    def _build_ui(self):
        pal = palette(self.dark_mode.get())
        main = ttk.Frame(self.root, padding="16")
        main.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        banner = make_banner(main, "Limpador de Temporários", "Apaga arquivos temporários com segurança", pal)
        banner.grid(row=0, column=0, sticky=(tk.W, tk.E), pady=(0, 12))
        box = ttk.LabelFrame(main, text="Locais", padding="10")
        box.grid(row=1, column=0, sticky=(tk.W, tk.E))
        ttk.Checkbutton(box, text="Tempo do usuário (%TEMP%)", variable=self.user_temp).grid(row=0, column=0, sticky=tk.W)
        ttk.Checkbutton(box, text="Windows Temp (C:\\Windows\\Temp)", variable=self.win_temp).grid(row=0, column=1, sticky=tk.W)
        ttk.Checkbutton(box, text="Pasta personalizada", variable=self.custom_enabled, command=self._toggle_custom).grid(row=1, column=0, sticky=tk.W, pady=(8,0))
        e = ttk.Entry(box, textvariable=self.custom_path, width=60, state="disabled")
        e.grid(row=1, column=1, sticky=(tk.W, tk.E), pady=(8,0))
        ttk.Button(box, text="Escolher", command=self._pick_custom).grid(row=1, column=2, padx=(8,0), pady=(8,0))
        opts = ttk.LabelFrame(main, text="Opções", padding="10")
        opts.grid(row=2, column=0, sticky=(tk.W, tk.E), pady=(8,0))
        ttk.Checkbutton(opts, text="Manter arquivos recentes", variable=self.keep_recent).grid(row=0, column=0, sticky=tk.W)
        ttk.Label(opts, text="Mais antigos que (dias)").grid(row=0, column=1, sticky=tk.E)
        ttk.Spinbox(opts, from_=0, to=30, textvariable=self.days, width=5).grid(row=0, column=2, sticky=tk.W)
        ttk.Checkbutton(opts, text="Remover pastas vazias", variable=self.include_empty_dirs).grid(row=0, column=3, sticky=tk.W)
        actions = ttk.Frame(main)
        actions.grid(row=3, column=0, pady=(8,0))
        self.btn_analyze = ttk.Button(actions, text="Analisar", style='Accent.TButton', command=self._start_analyze)
        self.btn_analyze.grid(row=0, column=0, padx=6)
        self.btn_clean = ttk.Button(actions, text="Limpar", command=self._start_clean, state="disabled")
        self.btn_clean.grid(row=0, column=1, padx=6)
        self.btn_open = ttk.Button(actions, text="Abrir pasta", command=self._open_first)
        self.btn_open.grid(row=0, column=2, padx=6)
        prog = ttk.LabelFrame(main, text="Progresso", padding="10")
        prog.grid(row=4, column=0, sticky=(tk.W, tk.E), pady=(8,0))
        self.progress = ttk.Progressbar(prog, length=700, mode='determinate', style="Accent.Horizontal.TProgressbar")
        self.progress.grid(row=0, column=0, sticky=(tk.W, tk.E))
        self.status = ttk.Label(prog, text="Pronto")
        self.status.grid(row=1, column=0, sticky=tk.W, pady=(6,0))
        logf = ttk.LabelFrame(main, text="Log", padding="10")
        logf.grid(row=5, column=0, sticky=(tk.W, tk.E, tk.N, tk.S), pady=(8,0))
        self.log = tk.Text(logf, height=12, width=110, wrap=tk.WORD, font=("Consolas", 9), bg=pal["panel"], fg=pal["text"]) 
        self.log.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        sb = ttk.Scrollbar(logf, orient=tk.VERTICAL, command=self.log.yview)
        sb.grid(row=0, column=1, sticky=(tk.N, tk.S))
        self.log.config(yscrollcommand=sb.set)
        try:
            self.root.bind('<Return>', lambda *_: self._start_analyze())
            self.root.bind('<Escape>', lambda *_: self.log.delete('1.0', tk.END))
        except Exception:
            pass
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main.columnconfigure(0, weight=1)
        logf.columnconfigure(0, weight=1)
        logf.rowconfigure(0, weight=1)

    def _on_theme_toggle(self):
        pal = apply_theme(self.root, self.dark_mode.get())
        try:
            self.log.configure(bg=pal["panel"], fg=pal["text"]) 
        except Exception:
            pass

    def _toggle_custom(self):
        state = "normal" if self.custom_enabled.get() else "disabled"
        for w in self.root.winfo_children():
            pass
        for child in self.root.winfo_children():
            pass
        parent = self.root
        del parent
        for ch in self.root.children.values():
            pass
        target = None
        for w in self.root.winfo_children():
            pass
        try:
            entry = None
            for w in self.root.winfo_children():
                pass
        except Exception:
            pass
        try:
            box = self.root.nametowidget(str(self.root.children.get("!frame")))
        except Exception:
            box = None
        try:
            for f in self.root.winfo_children():
                for g in f.winfo_children():
                    for h in g.winfo_children():
                        if isinstance(h, ttk.Entry) and h.cget("textvariable") == str(self.custom_path):
                            h.configure(state=state)
        except Exception:
            pass

    def _pick_custom(self):
        p = filedialog.askdirectory()
        if p:
            self.custom_path.set(p)

    def _human(self, n):
        s = float(n or 0)
        for u in ("B","KB","MB","GB","TB"):
            if s < 1024:
                return f"{s:.1f}{u}"
            s /= 1024
        return f"{s:.1f}PB"

    def _iter_files(self, base: Path):
        try:
            if not base.exists():
                return
            for root, dirs, files in os.walk(base, topdown=True):
                r = Path(root)
                for name in files:
                    yield r / name
        except Exception:
            return

    def _eligible(self, p: Path, cutoff_ts: float, use_cutoff: bool):
        try:
            if not p.is_file():
                return False
            if use_cutoff:
                st = p.stat()
                if st.st_mtime >= cutoff_ts:
                    return False
            return True
        except Exception:
            return False

    def _analyze(self):
        try:
            self.to_delete = []
            self.total_found = 0
            self.total_bytes = 0
            paths = self._paths()
            cutoff = time.time() - (max(0, int(self.days.get() or 0)) * 86400)
            use_cutoff = bool(self.keep_recent.get())
            cand = []
            for p in paths:
                for f in self._iter_files(Path(p)):
                    if self._eligible(f, cutoff, use_cutoff):
                        cand.append(f)
            total = len(cand)
            self.progress.config(maximum=max(1, total), value=0)
            i = 0
            for f in cand:
                try:
                    sz = f.stat().st_size
                    self.total_bytes += sz
                    self.to_delete.append(f)
                    self.total_found += 1
                    i += 1
                    self.progress.config(value=i)
                    if i % 50 == 0:
                        self.root.update_idletasks()
                except Exception:
                    pass
            self.status.config(text=f"Arquivos candidatos: {self.total_found} | {self._human(self.total_bytes)}")
            self.log.insert(tk.END, f"Análise concluída em {len(paths)} pasta(s)\n")
            self.log.insert(tk.END, f"Candidatos: {self.total_found} | {self._human(self.total_bytes)}\n")
            self.log.see(tk.END)
            self.btn_clean.config(state="normal" if self.total_found else "disabled")
        except Exception as e:
            self.status.config(text=f"Erro: {e}")

    def _clean(self):
        try:
            removed = 0
            freed = 0
            total = len(self.to_delete)
            self.progress.config(maximum=max(1, total), value=0)
            i = 0
            for f in list(self.to_delete):
                try:
                    sz = 0
                    try:
                        sz = f.stat().st_size
                    except Exception:
                        sz = 0
                    try:
                        os.chmod(f, 0o700)
                    except Exception:
                        pass
                    try:
                        f.unlink(missing_ok=True)
                        removed += 1
                        freed += sz
                    except Exception:
                        pass
                finally:
                    i += 1
                    self.progress.config(value=i)
                    if i % 50 == 0:
                        self.root.update_idletasks()
            if self.include_empty_dirs.get():
                for base in self._paths():
                    try:
                        for root, dirs, files in os.walk(base, topdown=False):
                            r = Path(root)
                            try:
                                if not any(Path(root).iterdir()):
                                    try:
                                        os.rmdir(root)
                                    except Exception:
                                        pass
                            except Exception:
                                pass
                    except Exception:
                        pass
            self.status.config(text=f"Removidos: {removed} | Liberado: {self._human(freed)}")
            self.log.insert(tk.END, f"Removidos {removed} arquivos, liberados {self._human(freed)}\n")
            self.log.see(tk.END)
            self.btn_clean.config(state="disabled")
        except Exception as e:
            self.status.config(text=f"Erro: {e}")

    def _start_analyze(self):
        self.btn_analyze.config(state="disabled")
        self.btn_clean.config(state="disabled")
        self.progress.config(value=0)
        self.status.config(text="Analisando...")
        t = threading.Thread(target=self._thread_wrapper, args=(self._analyze,), daemon=True)
        t.start()

    def _start_clean(self):
        if not self.to_delete:
            return
        if not messagebox.askyesno("Confirmar", f"Remover {self.total_found} arquivos temporários?"):
            return
        self.btn_analyze.config(state="disabled")
        self.btn_clean.config(state="disabled")
        self.progress.config(value=0)
        self.status.config(text="Limpando...")
        t = threading.Thread(target=self._thread_wrapper, args=(self._clean,), daemon=True)
        t.start()

    def _thread_wrapper(self, fn):
        try:
            fn()
        finally:
            self.btn_analyze.config(state="normal")

    def _open_first(self):
        try:
            base = None
            for p in self._paths():
                base = p
                break
            if not base:
                return
            b = str(base)
            if sys.platform.startswith("win"):
                os.startfile(b)
            elif sys.platform == "darwin":
                os.system(f"open '{b}'")
            else:
                os.system(f"xdg-open '{b}'")
        except Exception as e:
            messagebox.showerror("Erro", str(e))


def main():
    root = tk.Tk()
    apply_theme(root, True)
    app = TempCleanerApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()