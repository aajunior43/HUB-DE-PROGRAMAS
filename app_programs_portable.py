#!/usr/bin/env python3
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from ui_theme import apply_theme, attach_menubar
import os
import sys
from pathlib import Path
import datetime
import threading
import shutil

try:
    import winreg
except Exception:
    winreg = None


class ProgramsPortableApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Transformar Programas em Portáteis")
        self.root.geometry("980x600")
        self.root.resizable(True, True)
        try:
            self.root.iconbitmap("video_downloader.ico")
        except:
            pass
        self.dest = tk.StringVar(value=str(Path.home() / "Desktop" / "Portable_Programs"))
        self.size_limit_mb = tk.IntVar(value=2048)
        self.exclude_patterns = tk.StringVar(value=".log;.tmp;cache;temp;update;updater;installer")
        self.programs = []
        self._build_ui()
        self._apply_theme()
        self._refresh_programs()

    def _palette(self):
        return {"bg":"#1e1e1e","panel":"#2a2a2a","text":"#e6e6e6","primary":"#2ecc71","accent":"#27ae60","border":"#3a3a3a","primary_fg":"#d9ffe9"}

    def _apply_theme(self):
        pal = self._palette()
        try:
            style = ttk.Style()
            try:
                style.theme_use('clam')
            except:
                pass
            self.root.configure(bg=pal["bg"])
            style.configure('TFrame', background=pal["bg"]) 
            style.configure('TLabelframe', background=pal["bg"], foreground=pal["text"], bordercolor=pal["border"]) 
            style.configure('TLabelframe.Label', background=pal["bg"], foreground=pal["text"]) 
            style.configure('TLabel', background=pal["bg"], foreground=pal["text"]) 
            style.configure('Accent.TButton', background=pal["primary"], foreground='white')
            style.map('Accent.TButton', background=[('active', pal["accent"]), ('pressed', pal["accent"])])
        except:
            pass

    def _build_ui(self):
        pal = self._palette()
        main = ttk.Frame(self.root, padding="16")
        main.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        banner = tk.Frame(main, bg=pal["primary"], padx=16, pady=12)
        banner.grid(row=0, column=0, sticky=(tk.W, tk.E), pady=(0, 12))
        tk.Label(banner, text="Converter Instalados em Pastas Portáteis", font=("Segoe UI", 16, "bold"), fg="white", bg=pal["primary"]).pack(anchor="w")
        tk.Label(banner, text="Copia a pasta de instalação para Desktop/Portable_Programs e cria um launcher .bat", font=("Segoe UI", 9), fg=pal["primary_fg"], bg=pal["primary"]).pack(anchor="w")

        opts = ttk.LabelFrame(main, text="Opções", padding="10")
        opts.grid(row=1, column=0, sticky=(tk.W, tk.E))
        ttk.Label(opts, text="Destino").grid(row=0, column=0, sticky=tk.W)
        ttk.Entry(opts, textvariable=self.dest, width=60).grid(row=0, column=1, padx=(6,8))
        ttk.Button(opts, text="Procurar", command=self._browse).grid(row=0, column=2)
        ttk.Label(opts, text="Limite por app (MB)").grid(row=1, column=0, sticky=tk.W, pady=(8,0))
        ttk.Spinbox(opts, from_=100, to=20_000, textvariable=self.size_limit_mb, width=8).grid(row=1, column=1, sticky=tk.W, pady=(8,0))
        ttk.Label(opts, text="Excluir padrões").grid(row=1, column=2, sticky=tk.E, pady=(8,0))
        ttk.Entry(opts, textvariable=self.exclude_patterns, width=40).grid(row=1, column=3, sticky=tk.W, pady=(8,0))

        tablef = ttk.LabelFrame(main, text="Programas", padding="10")
        tablef.grid(row=2, column=0, sticky=(tk.N, tk.S, tk.E, tk.W), pady=(8,0))
        cols = ("name","version","publisher","location")
        self.tree = ttk.Treeview(tablef, columns=cols, show='headings', height=18, selectmode='extended')
        for c, w in zip(cols, (260,120,180,360)):
            self.tree.heading(c, text=c.capitalize())
            self.tree.column(c, width=w, anchor='w')
        self.tree.grid(row=0, column=0, sticky=(tk.N, tk.S, tk.E, tk.W))
        sb = ttk.Scrollbar(tablef, orient=tk.VERTICAL, command=self.tree.yview)
        sb.grid(row=0, column=1, sticky=(tk.N, tk.S))
        hsb = ttk.Scrollbar(tablef, orient=tk.HORIZONTAL, command=self.tree.xview)
        hsb.grid(row=1, column=0, sticky=(tk.E, tk.W))
        self.tree.configure(yscrollcommand=sb.set, xscrollcommand=hsb.set)

        actions = ttk.Frame(main)
        actions.grid(row=3, column=0, pady=(8,0))
        ttk.Button(actions, text="Atualizar lista", command=self._refresh_programs).grid(row=0, column=0, padx=6)
        ttk.Button(actions, text="Converter selecionados", style='Accent.TButton', command=self._convert_selected).grid(row=0, column=1, padx=6)

        logf = ttk.LabelFrame(main, text="Log", padding="10")
        logf.grid(row=4, column=0, sticky=(tk.W, tk.E, tk.N, tk.S), pady=(8,0))
        self.log = tk.Text(logf, height=10, width=110, wrap=tk.WORD, font=("Consolas", 9), bg=pal["panel"], fg=pal["text"])
        self.log.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        sblog = ttk.Scrollbar(logf, orient=tk.VERTICAL, command=self.log.yview)
        sblog.grid(row=0, column=1, sticky=(tk.N, tk.S))
        self.log.config(yscrollcommand=sblog.set)
        self.status = ttk.Label(main, text="Pronto")
        self.status.grid(row=5, column=0, sticky=tk.W, pady=(8,0))
        footerf = ttk.Frame(main)
        footerf.grid(row=6, column=0, sticky=(tk.W, tk.E), pady=(8,0))
        footerf.columnconfigure(0, weight=1)
        ttk.Label(footerf, text="DEV ALEKSANDRO ALVES").grid(row=0, column=0, sticky=tk.E)

        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main.columnconfigure(0, weight=1)
        main.rowconfigure(2, weight=1)
        tablef.columnconfigure(0, weight=1)
        tablef.rowconfigure(0, weight=1)

    def _browse(self):
        p = filedialog.askdirectory(initialdir=str(Path(self.dest.get()).parent))
        if p:
            self.dest.set(p)

    def _log(self, msg):
        try:
            self.log.insert(tk.END, msg + "\n")
            self.log.see(tk.END)
        except:
            pass

    def _refresh_programs(self):
        self.programs = self._enumerate_programs()
        for i in self.tree.get_children():
            self.tree.delete(i)
        for prog in self.programs:
            self.tree.insert('', tk.END, values=(prog.get('name',''), prog.get('version',''), prog.get('publisher',''), prog.get('location','')))
        self.status.config(text=f"Programas detectados: {len(self.programs)}")

    def _enumerate_programs(self):
        items = []
        if winreg is None:
            return items
        roots = [
            (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall"),
            (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall"),
            (winreg.HKEY_CURRENT_USER, r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall"),
        ]
        seen = set()
        for root, path in roots:
            try:
                with winreg.OpenKey(root, path) as key:
                    for i in range(0, winreg.QueryInfoKey(key)[0]):
                        try:
                            subname = winreg.EnumKey(key, i)
                            with winreg.OpenKey(key, subname) as sub:
                                name = self._reg_get(sub, 'DisplayName')
                                if not name or name in seen:
                                    continue
                                seen.add(name)
                                version = self._reg_get(sub, 'DisplayVersion') or ''
                                publisher = self._reg_get(sub, 'Publisher') or ''
                                loc = self._reg_get(sub, 'InstallLocation') or ''
                                icon = self._reg_get(sub, 'DisplayIcon') or ''
                                items.append({
                                    'name': name,
                                    'version': version,
                                    'publisher': publisher,
                                    'location': loc,
                                    'icon': icon,
                                })
                        except Exception:
                            continue
            except Exception:
                continue
        items.sort(key=lambda x: x.get('name','').lower())
        return items

    def _reg_get(self, key, value):
        try:
            v, t = winreg.QueryValueEx(key, value)
            if isinstance(v, bytes):
                try:
                    return v.decode('utf-8', errors='ignore')
                except Exception:
                    return ''
            return str(v)
        except Exception:
            return ''

    def _convert_selected(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showinfo("Converter", "Selecione um ou mais programas na tabela")
            return
        rows = [self.tree.item(i)['values'] for i in sel]
        names = [r[0] for r in rows]
        targets = [p for p in self.programs if p.get('name') in names]
        threading.Thread(target=self._do_convert, args=(targets,), daemon=True).start()

    def _do_convert(self, targets):
        try:
            dest_root = Path(self.dest.get())
            dest_root.mkdir(parents=True, exist_ok=True)
            limit = max(1, int(self.size_limit_mb.get() or 1)) * 1024 * 1024
            excl = [s.strip().lower() for s in (self.exclude_patterns.get() or '').split(';') if s.strip()]
            for p in targets:
                name = p.get('name','')
                loc = p.get('location','')
                icon = p.get('icon','')
                if not loc or not Path(loc).exists():
                    self._log(f"Ignorando (sem localização): {name}")
                    continue
                folder = dest_root / name.replace(' ','_').replace('/','_').replace('\\','_')
                folder.mkdir(parents=True, exist_ok=True)
                self._log(f"Copiando: {name} -> {folder}")
                total = 0
                for root, dirs, files in os.walk(loc):
                    rpath = Path(root)
                    if any(ex and ex in rpath.as_posix().lower() for ex in excl):
                        continue
                    for f in files:
                        src = rpath / f
                        try:
                            sz = src.stat().st_size
                        except Exception:
                            continue
                        if total + sz > limit:
                            continue
                        low = f.lower()
                        if any(ex and ex in low for ex in excl):
                            continue
                        rel = src.relative_to(loc)
                        dst = folder / rel
                        try:
                            dst.parent.mkdir(parents=True, exist_ok=True)
                            shutil.copy2(src, dst)
                            total += sz
                        except Exception as e:
                            self._log(f"Ignorado: {src} ({e})")
                # Detectar executável principal e criar launcher .bat
                exe = self._guess_main_exe(folder, name, icon)
                if exe:
                    bat = folder / f"Start-{name.replace(' ','_')}.bat"
                    rel = os.path.relpath(exe, folder)
                    try:
                        bat.write_text(f"@echo off\ncd /d %~dp0\nstart \"\" \"{rel}\" %*\n", encoding='utf-8')
                        self._log(f"Launcher criado: {bat}")
                    except Exception as e:
                        self._log(f"Falha ao criar launcher: {e}")
                else:
                    self._log(f"Executável principal não encontrado para: {name}")
            self.status.config(text="Conversão concluída (portátil)")
        except Exception as e:
            self.status.config(text=f"Erro: {e}")

    def _guess_main_exe(self, folder: Path, name: str, icon: str) -> Path | None:
        try:
            # 1) DisplayIcon do registro
            if icon:
                exe_path = icon.split(',')[0].strip().strip('"')
                exe = folder / Path(exe_path).name
                if exe.exists():
                    return exe
            # 2) procurar .exe no topo que contenha parte do nome
            name_low = name.lower().replace(' ','')
            candidates = []
            for root, dirs, files in os.walk(folder):
                rpath = Path(root)
                for f in files:
                    if f.lower().endswith('.exe'):
                        p = rpath / f
                        fname = f.lower()
                        if any(x in fname for x in (name_low,)) and not any(x in fname for x in ('unins','uninstall','setup','update','updater','crash','helper')):
                            candidates.append(p)
                # não descer demais se já achou algo na raiz
                if candidates and rpath == folder:
                    break
            if candidates:
                # preferir o menor caminho (mais próximo da raiz)
                candidates.sort(key=lambda x: (len(x.parts), -x.stat().st_size))
                return candidates[0]
            # 3) fallback: maior .exe próximo da raiz
            root_exes = [p for p in (folder).glob('*.exe')]
            if root_exes:
                root_exes.sort(key=lambda x: -x.stat().st_size)
                return root_exes[0]
        except Exception:
            return None
        return None


def main():
    root = tk.Tk()
    dark = tk.BooleanVar(value=True)
    apply_theme(root, dark.get())
    app = ProgramsPortableApp(root)
    attach_menubar(root, dark, lambda: apply_theme(root, dark.get()))
    root.mainloop()


if __name__ == "__main__":
    main()