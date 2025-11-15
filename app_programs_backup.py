#!/usr/bin/env python3
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from ui_theme import apply_theme, attach_menubar
import os
import sys
from pathlib import Path
import datetime
import threading
import csv
import json
import zipfile
import shutil

try:
    import winreg
except Exception:
    winreg = None


class ProgramsBackupApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Backup de Programas Instalados")
        self.root.geometry("980x600")
        self.root.resizable(True, True)
        try:
            self.root.iconbitmap("video_downloader.ico")
        except:
            pass
        self.dest = tk.StringVar(value=str(Path.home() / "Desktop"))
        self.compress_level = tk.IntVar(value=8)
        self.size_limit_mb = tk.IntVar(value=512)
        self.exclude_patterns = tk.StringVar(value=".log;.tmp;cache;temp")
        self.programs = []
        self._build_ui()
        self._apply_theme()
        self._refresh_programs()

    def _palette(self):
        return {"bg":"#1e1e1e","panel":"#2a2a2a","text":"#e6e6e6","primary":"#00BCD4","accent":"#0097A7","border":"#3a3a3a","primary_fg":"#d8faff"}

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
        tk.Label(banner, text="Backup de Programas Instalados (Lista e Arquivos)", font=("Segoe UI", 16, "bold"), fg="white", bg=pal["primary"]).pack(anchor="w")
        tk.Label(banner, text="Gera lista TXT/CSV/JSON e opcionalmente compacta as pastas de instalação (com limite de tamanho)", font=("Segoe UI", 9), fg=pal["primary_fg"], bg=pal["primary"]).pack(anchor="w")

        opts = ttk.LabelFrame(main, text="Opções", padding="10")
        opts.grid(row=1, column=0, sticky=(tk.W, tk.E))
        ttk.Label(opts, text="Destino").grid(row=0, column=0, sticky=tk.W)
        ttk.Entry(opts, textvariable=self.dest, width=60).grid(row=0, column=1, padx=(6,8))
        ttk.Button(opts, text="Procurar", command=self._browse).grid(row=0, column=2)
        ttk.Label(opts, text="Limite por app (MB)").grid(row=1, column=0, sticky=tk.W, pady=(8,0))
        ttk.Spinbox(opts, from_=50, to=10_000, textvariable=self.size_limit_mb, width=8).grid(row=1, column=1, sticky=tk.W, pady=(8,0))
        ttk.Label(opts, text="Compressão ZIP (0-9)").grid(row=1, column=2, sticky=tk.E, pady=(8,0))
        ttk.Spinbox(opts, from_=0, to=9, textvariable=self.compress_level, width=4).grid(row=1, column=3, sticky=tk.W, pady=(8,0))
        ttk.Label(opts, text="Excluir padrões").grid(row=2, column=0, sticky=tk.W, pady=(8,0))
        ttk.Entry(opts, textvariable=self.exclude_patterns, width=60).grid(row=2, column=1, columnspan=2, sticky=tk.W, pady=(8,0))
        ttk.Button(opts, text="Atualizar lista", command=self._refresh_programs).grid(row=2, column=3, pady=(8,0))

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
        ttk.Button(actions, text="Exportar TXT", command=lambda: self._export_list('txt')).grid(row=0, column=0, padx=6)
        ttk.Button(actions, text="Exportar CSV", command=lambda: self._export_list('csv')).grid(row=0, column=1, padx=6)
        ttk.Button(actions, text="Exportar JSON", command=lambda: self._export_list('json')).grid(row=0, column=2, padx=6)
        ttk.Button(actions, text="Backup ZIP selecionados", style='Accent.TButton', command=self._backup_selected).grid(row=0, column=3, padx=6)

        logf = ttk.LabelFrame(main, text="Log", padding="10")
        logf.grid(row=4, column=0, sticky=(tk.W, tk.E, tk.N, tk.S), pady=(8,0))
        pal = self._palette()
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
        p = filedialog.askdirectory(initialdir=self.dest.get())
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
                                if not name:
                                    continue
                                if name in seen:
                                    continue
                                seen.add(name)
                                version = self._reg_get(sub, 'DisplayVersion') or ''
                                publisher = self._reg_get(sub, 'Publisher') or ''
                                loc = self._reg_get(sub, 'InstallLocation') or ''
                                uninst = self._reg_get(sub, 'UninstallString') or ''
                                items.append({
                                    'name': name,
                                    'version': version,
                                    'publisher': publisher,
                                    'location': loc,
                                    'uninstall': uninst,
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

    def _export_list(self, fmt: str):
        if not self.programs:
            messagebox.showinfo("Exportar", "Nenhum programa detectado")
            return
        dest = filedialog.asksaveasfilename(title="Salvar lista", defaultextension=f".{fmt}", filetypes=[(fmt.upper(), f"*.{fmt}"),("Todos","*.*")])
        if not dest:
            return
        try:
            if fmt == 'txt':
                lines = []
                for p in self.programs:
                    lines.append(f"{p.get('name','')} | {p.get('version','')} | {p.get('publisher','')} | {p.get('location','')}")
                Path(dest).write_text("\n".join(lines), encoding='utf-8')
            elif fmt == 'csv':
                with open(dest, 'w', newline='', encoding='utf-8') as f:
                    w = csv.writer(f)
                    w.writerow(['Name','Version','Publisher','Location','Uninstall'])
                    for p in self.programs:
                        w.writerow([p.get('name',''), p.get('version',''), p.get('publisher',''), p.get('location',''), p.get('uninstall','')])
            else:
                Path(dest).write_text(json.dumps(self.programs, ensure_ascii=False, indent=2), encoding='utf-8')
            self.status.config(text=f"Lista exportada: {dest}")
        except Exception as e:
            messagebox.showerror("Erro", f"Falha ao exportar: {e}")

    def _backup_selected(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showinfo("Backup", "Selecione um ou mais programas na tabela")
            return
        rows = [self.tree.item(i)['values'] for i in sel]
        names = [r[0] for r in rows]
        targets = [p for p in self.programs if p.get('name') in names]
        threading.Thread(target=self._do_backup_selected, args=(targets,), daemon=True).start()

    def _do_backup_selected(self, targets):
        try:
            dest_dir = Path(self.dest.get())
            dest_dir.mkdir(parents=True, exist_ok=True)
            ts = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
            limit = max(1, int(self.size_limit_mb.get() or 1)) * 1024 * 1024
            excl = [s.strip().lower() for s in (self.exclude_patterns.get() or '').split(';') if s.strip()]
            for p in targets:
                name = p.get('name','')
                loc = p.get('location','')
                if not loc or not Path(loc).exists():
                    self._log(f"Ignorando (sem localização): {name}")
                    continue
                label = name.replace(' ','_').replace('/','_').replace('\\','_')
                out = dest_dir / f"program_{label}_{ts}.zip"
                self._log(f"Compactando: {name} -> {out}")
                try:
                    total = 0
                    with zipfile.ZipFile(out, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=max(0,min(9,int(self.compress_level.get())))) as zf:
                        for root, dirs, files in os.walk(loc):
                            rpath = Path(root)
                            skip_dir = False
                            for ex in excl:
                                if ex and ex in rpath.as_posix().lower():
                                    skip_dir = True
                                    break
                            if skip_dir:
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
                                try:
                                    zf.write(src, arcname=str(Path(Path(loc).name) / src.relative_to(loc)))
                                    total += sz
                                except Exception as e:
                                    self._log(f"Ignorado: {src} ({e})")
                    self._log(f"Concluído: {out}")
                except Exception as e:
                    self._log(f"Falha: {name} ({e})")
            self.status.config(text="Backup de programas finalizado")
        except Exception as e:
            self.status.config(text=f"Erro: {e}")


def main():
    root = tk.Tk()
    dark = tk.BooleanVar(value=True)
    apply_theme(root, dark.get())
    app = ProgramsBackupApp(root)
    attach_menubar(root, dark, lambda: apply_theme(root, dark.get()))
    root.mainloop()


if __name__ == "__main__":
    main()