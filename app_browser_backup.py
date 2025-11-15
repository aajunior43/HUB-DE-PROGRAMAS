#!/usr/bin/env python3
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from ui_theme import apply_theme, attach_menubar
import os
import sys
from pathlib import Path
import zipfile
import shutil
import datetime
import threading


class BrowserBackupApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Backup de Navegadores")
        self.root.geometry("860x580")
        self.root.resizable(True, True)
        try:
            self.root.iconbitmap("video_downloader.ico")
        except:
            pass
        self.dest = tk.StringVar(value=str(Path.home() / "Desktop"))
        self.include_password_db = tk.BooleanVar(value=True)
        self.include_history_cookies = tk.BooleanVar(value=True)
        self.compress_level = tk.IntVar(value=8)
        self.output_format = tk.StringVar(value="ZIP")
        self.browsers = {}
        self._detect_browsers()
        self.selected = {name: tk.BooleanVar(value=True) for name in self.browsers.keys()}
        self._build_ui()

    def _palette(self):
        return {"bg":"#1e1e1e","panel":"#2a2a2a","text":"#e6e6e6","primary":"#6C5CE7","accent":"#00CEC9","border":"#3a3a3a","primary_fg":"#dcd7ff"}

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

    def _detect_browsers(self):
        home = Path.home()
        local = Path(os.environ.get('LOCALAPPDATA', home / 'AppData' / 'Local'))
        roaming = Path(os.environ.get('APPDATA', home / 'AppData' / 'Roaming'))
        candidates = {
            'Google Chrome': local / 'Google' / 'Chrome' / 'User Data',
            'Microsoft Edge': local / 'Microsoft' / 'Edge' / 'User Data',
            'Brave': local / 'BraveSoftware' / 'Brave-Browser' / 'User Data',
            'Vivaldi': local / 'Vivaldi' / 'User Data',
            'Opera': roaming / 'Opera Software' / 'Opera Stable',
            'Opera GX': roaming / 'Opera Software' / 'Opera GX Stable',
            'Firefox': roaming / 'Mozilla' / 'Firefox' / 'Profiles',
        }
        found = {}
        for name, path in candidates.items():
            try:
                if path.exists():
                    if name == 'Firefox':
                        profiles = [p for p in path.glob('*') if p.is_dir()]
                        if profiles:
                            found[name] = profiles
                    else:
                        found[name] = [path]
            except:
                pass
        self.browsers = found

    def _build_ui(self):
        pal = self._palette()
        main = ttk.Frame(self.root, padding="16")
        main.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        banner = tk.Frame(main, bg=pal["primary"], padx=16, pady=12)
        banner.grid(row=0, column=0, sticky=(tk.W, tk.E), pady=(0, 12))
        tk.Label(banner, text="Backup de Históricos, Favoritos e Bases Protegidas", font=("Segoe UI", 16, "bold"), fg="white", bg=pal["primary"]).pack(anchor="w")
        tk.Label(banner, text="As senhas são copiadas apenas como bases protegidas do sistema. Para exportar CSV, use o próprio navegador.", font=("Segoe UI", 9), fg=pal["primary_fg"], bg=pal["primary"]).pack(anchor="w")

        box = ttk.LabelFrame(main, text="Navegadores detectados", padding="10")
        box.grid(row=1, column=0, sticky=(tk.W, tk.E))
        r = 0
        for name in sorted(self.browsers.keys()):
            ttk.Checkbutton(box, text=name, variable=self.selected[name]).grid(row=r, column=0, sticky=tk.W, pady=2)
            r += 1

        opts = ttk.LabelFrame(main, text="Opções", padding="10")
        opts.grid(row=2, column=0, sticky=(tk.W, tk.E), pady=(8,0))
        ttk.Label(opts, text="Destino").grid(row=0, column=0, sticky=tk.W)
        ttk.Entry(opts, textvariable=self.dest, width=60).grid(row=0, column=1, padx=(6,8))
        ttk.Button(opts, text="Procurar", command=self._browse).grid(row=0, column=2)
        ttk.Checkbutton(opts, text="Incluir bases de senhas encriptadas", variable=self.include_password_db).grid(row=1, column=0, columnspan=1, sticky=tk.W, pady=(8,0))
        ttk.Checkbutton(opts, text="Incluir históricos e cookies", variable=self.include_history_cookies).grid(row=1, column=1, sticky=tk.W, pady=(8,0))
        ttk.Label(opts, text="Formato").grid(row=1, column=2, sticky=tk.E, pady=(8,0))
        ttk.Combobox(opts, textvariable=self.output_format, values=["ZIP","TXT"], state="readonly", width=6).grid(row=1, column=3, sticky=tk.W, pady=(8,0))

        actions = ttk.Frame(main)
        actions.grid(row=3, column=0, pady=(8,0))
        ttk.Button(actions, text="Gerar backup", style='Accent.TButton', command=self.start_backup).grid(row=0, column=0, padx=6)
        ttk.Button(actions, text="Abrir pasta", command=self._open_dest).grid(row=0, column=1, padx=6)
        ttk.Button(actions, text="Atualizar lista", command=self._refresh).grid(row=0, column=2, padx=6)

        logf = ttk.LabelFrame(main, text="Log", padding="10")
        logf.grid(row=4, column=0, sticky=(tk.W, tk.E, tk.N, tk.S), pady=(8,0))
        self.log = tk.Text(logf, height=12, width=98, wrap=tk.WORD, font=("Consolas", 9), bg=pal["panel"], fg=pal["text"])
        self.log.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        sb = ttk.Scrollbar(logf, orient=tk.VERTICAL, command=self.log.yview)
        sb.grid(row=0, column=1, sticky=(tk.N, tk.S))
        self.log.config(yscrollcommand=sb.set)
        self.status = ttk.Label(main, text="Pronto")
        self.status.grid(row=5, column=0, sticky=tk.W, pady=(8,0))
        footerf = ttk.Frame(main)
        footerf.grid(row=6, column=0, sticky=(tk.W, tk.E), pady=(8,0))
        footerf.columnconfigure(0, weight=1)
        ttk.Label(footerf, text="DEV ALEKSANDRO ALVES").grid(row=0, column=0, sticky=tk.E)

        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main.columnconfigure(0, weight=1)
        main.rowconfigure(4, weight=1)
        self._apply_theme()

    def _browse(self):
        p = filedialog.askdirectory(initialdir=self.dest.get())
        if p:
            self.dest.set(p)

    def _open_dest(self):
        try:
            p = self.dest.get()
            if not p:
                return
            if sys.platform.startswith('win'):
                os.startfile(p)
            elif sys.platform == 'darwin':
                os.system(f"open '{p}'")
            else:
                os.system(f"xdg-open '{p}'")
        except Exception as e:
            self._log(f"Erro ao abrir pasta: {e}")

    def _refresh(self):
        self._detect_browsers()
        self.selected = {name: tk.BooleanVar(value=True) for name in self.browsers.keys()}
        messagebox.showinfo("Atualizado", "Navegadores reavaliados. Reabra a janela para ver alterações.")

    def _log(self, msg):
        try:
            self.log.insert(tk.END, msg + "\n")
            self.log.see(tk.END)
        except:
            pass

    def start_backup(self):
        threading.Thread(target=self._do_backup, daemon=True).start()

    def _do_backup(self):
        try:
            dest_dir = Path(self.dest.get())
            dest_dir.mkdir(parents=True, exist_ok=True)
            ts = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
            for name, paths in self.browsers.items():
                if not self.selected.get(name, tk.BooleanVar(value=False)).get():
                    continue
                try:
                    label = name.lower().replace(' ', '_')
                    if self.output_format.get() == "TXT":
                        out = dest_dir / f"report_{label}_{ts}.txt"
                        self._log(f"Gerando TXT: {name} -> {out}")
                        report = self._build_txt_report(name, paths)
                        out.write_text(report, encoding='utf-8')
                        self._log(f"Concluído: {out}")
                    else:
                        out = dest_dir / f"backup_{label}_{ts}.zip"
                        self._log(f"Compactando ZIP: {name} -> {out}")
                        with zipfile.ZipFile(out, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=max(0, min(9, int(self.compress_level.get())))) as zf:
                            for base in paths:
                                if name == 'Firefox':
                                    self._zip_firefox_profile(zf, base)
                                else:
                                    self._zip_chromium_user_data(zf, base)
                        self._log(f"Concluído: {out}")
                except Exception as e:
                    self._log(f"Falha em {name}: {e}")
            self.status.config(text="Backup finalizado")
        except Exception as e:
            self.status.config(text=f"Erro: {e}")

    def _build_txt_report(self, name: str, paths: list[Path]) -> str:
        lines = []
        ts = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        lines.append(f"Relatório de Navegador: {name}")
        lines.append(f"Gerado em: {ts}")
        lines.append("")
        for base in paths:
            try:
                lines.append(f"Perfil: {base}")
                if name == 'Firefox':
                    lines.extend(self._report_firefox_profile(base))
                else:
                    lines.extend(self._report_chromium_user_data(base))
                lines.append("")
            except Exception as e:
                lines.append(f"[ERRO] {base}: {e}")
        return "\n".join(lines)

    def _should_include(self, relpath: Path, is_firefox=False):
        p = str(relpath).replace('\\', '/')
        skip_dirs = ['Cache', 'Code Cache', 'GPUCache', 'ShaderCache', 'Service Worker/CacheStorage', 'Crashpad', 'GrShaderCache', 'Platform Notifications']
        for d in skip_dirs:
            if f"/{d}/" in f"/{p}/":
                return False
        if not self.include_history_cookies.get():
            names = ['History', 'Cookies', 'Network Persistent State', 'Session Storage', 'Local Storage']
            if any(p.endswith(x) for x in names):
                return False
        if not self.include_password_db.get():
            if is_firefox and (p.endswith('logins.json') or p.endswith('key4.db')):
                return False
            if not is_firefox and p.endswith('Login Data'):
                return False
        return True

    def _zip_chromium_user_data(self, zf: zipfile.ZipFile, user_data: Path):
        core_files = ['Bookmarks', 'History', 'Cookies', 'Login Data', 'Favicons', 'Top Sites', 'Preferences']
        for root, dirs, files in os.walk(user_data):
            try:
                rpath = Path(root)
                for f in files:
                    src = rpath / f
                    rel = src.relative_to(user_data)
                    if f in core_files or self._should_include(rel, is_firefox=False):
                        try:
                            zf.write(src, arcname=str(Path(user_data.name) / rel))
                        except Exception as e:
                            self._log(f"Ignorado: {src} ({e})")
            except Exception as e:
                self._log(f"Ignorado: {root} ({e})")

    def _zip_firefox_profile(self, zf: zipfile.ZipFile, profile_dir: Path):
        for root, dirs, files in os.walk(profile_dir):
            try:
                rpath = Path(root)
                for f in files:
                    src = rpath / f
                    rel = src.relative_to(profile_dir)
                    if self._should_include(rel, is_firefox=True) or f in ['places.sqlite', 'favicons.sqlite', 'logins.json', 'key4.db', 'cookies.sqlite']:
                        try:
                            zf.write(src, arcname=str(Path(profile_dir.parent.name) / profile_dir.name / rel))
                        except Exception as e:
                            self._log(f"Ignorado: {src} ({e})")
            except Exception as e:
                self._log(f"Ignorado: {root} ({e})")

    # ---------- Relatórios TXT (legível) ----------
    def _report_chromium_user_data(self, user_data: Path) -> list[str]:
        out = []
        # Bookmarks (JSON)
        try:
            import json
            bk = user_data / 'Default' / 'Bookmarks'
            if not bk.exists():
                # alguns perfis usam 'Profile 1'
                for p in user_data.glob('Profile*'):
                    if (p / 'Bookmarks').exists():
                        bk = p / 'Bookmarks'
                        break
            if bk.exists():
                try:
                    data = json.loads(bk.read_text(encoding='utf-8', errors='ignore'))
                    out.append("[Favoritos]")
                    def walk(node, prefix=""):
                        if isinstance(node, dict):
                            if node.get('type') == 'url':
                                url = node.get('url','')
                                name = node.get('name','')
                                out.append(f"- {name} -> {url}")
                            for k in ('children','roots'):
                                if k in node:
                                    if isinstance(node[k], list):
                                        for c in node[k]:
                                            walk(c, prefix)
                                    elif isinstance(node[k], dict):
                                        for c in node[k].values():
                                            walk(c, prefix)
                        elif isinstance(node, list):
                            for c in node:
                                walk(c, prefix)
                    walk(data)
                    out.append("")
                except Exception as e:
                    out.append(f"[Favoritos] erro: {e}")
        except Exception as e:
            out.append(f"[Favoritos] erro: {e}")

        # History (SQLite)
        try:
            import sqlite3
            hist_db = None
            candidates = [user_data / 'Default' / 'History'] + [p / 'History' for p in user_data.glob('Profile*')]
            for c in candidates:
                if c.exists():
                    hist_db = c
                    break
            if hist_db:
                tmp = hist_db.with_suffix('.copy')
                try:
                    shutil.copy2(hist_db, tmp)
                    conn = sqlite3.connect(str(tmp))
                    cur = conn.cursor()
                    cur.execute("SELECT url, title, last_visit_time FROM urls ORDER BY last_visit_time DESC LIMIT 100")
                    out.append("[Histórico - últimos 100]")
                    for url, title, ts in cur.fetchall():
                        dt = self._chrome_time_to_datetime(ts)
                        out.append(f"- {dt} | {title or ''} -> {url}")
                    conn.close()
                finally:
                    try:
                        tmp.unlink(missing_ok=True)
                    except Exception:
                        pass
                out.append("")
        except Exception as e:
            out.append(f"[Histórico] erro: {e}")

        # Logins (SQLite) – apenas origem/usuário, sem senha
        try:
            import sqlite3
            logins_db = None
            candidates = [user_data / 'Default' / 'Login Data'] + [p / 'Login Data' for p in user_data.glob('Profile*')]
            for c in candidates:
                if c.exists():
                    logins_db = c
                    break
            if logins_db and self.include_password_db.get():
                tmp = logins_db.with_suffix('.copy')
                try:
                    shutil.copy2(logins_db, tmp)
                    conn = sqlite3.connect(str(tmp))
                    cur = conn.cursor()
                    cur.execute("SELECT origin_url, username_value FROM logins ORDER BY date_created DESC LIMIT 100")
                    out.append("[Logins (origem e usuário) - até 100]")
                    for origin, user in cur.fetchall():
                        out.append(f"- {origin} | {user or ''}")
                    conn.close()
                finally:
                    try:
                        tmp.unlink(missing_ok=True)
                    except Exception:
                        pass
                out.append("")
        except Exception as e:
            out.append(f"[Logins] erro: {e}")

        return out

    def _report_firefox_profile(self, profile_dir: Path) -> list[str]:
        out = []
        # Bookmarks + History (places.sqlite)
        try:
            import sqlite3
            db = profile_dir / 'places.sqlite'
            if db.exists():
                tmp = db.with_suffix('.copy')
                try:
                    shutil.copy2(db, tmp)
                    conn = sqlite3.connect(str(tmp))
                    cur = conn.cursor()
                    out.append("[Histórico - últimos 100]")
                    cur.execute("SELECT url, title, last_visit_date FROM moz_places ORDER BY last_visit_date DESC LIMIT 100")
                    for url, title, ts in cur.fetchall():
                        dt = self._moz_time_to_datetime(ts)
                        out.append(f"- {dt} | {title or ''} -> {url}")
                    out.append("")
                    out.append("[Favoritos - até 100]")
                    cur.execute("SELECT p.url, p.title FROM moz_bookmarks b JOIN moz_places p ON p.id=b.fk ORDER BY b.dateAdded DESC LIMIT 100")
                    for url, title in cur.fetchall():
                        out.append(f"- {title or ''} -> {url}")
                    conn.close()
                finally:
                    try:
                        tmp.unlink(missing_ok=True)
                    except Exception:
                        pass
        except Exception as e:
            out.append(f"[Firefox] erro: {e}")

        # Logins (logins.json) – apenas hostname
        try:
            import json
            lj = profile_dir / 'logins.json'
            if lj.exists() and self.include_password_db.get():
                data = json.loads(lj.read_text(encoding='utf-8', errors='ignore'))
                out.append("[Logins (hostnames) - até 100]")
                for i, login in enumerate(data.get('logins', [])[:100], start=1):
                    host = login.get('hostname') or login.get('origin') or ''
                    out.append(f"- {host}")
                out.append("")
        except Exception as e:
            out.append(f"[Logins] erro: {e}")

        return out

    def _chrome_time_to_datetime(self, chrome_ts: int):
        try:
            # Chrome: microseconds since 1601-01-01
            epoch_start = datetime.datetime(1601, 1, 1)
            return epoch_start + datetime.timedelta(microseconds=int(chrome_ts))
        except Exception:
            return ''

    def _moz_time_to_datetime(self, moz_ts: int):
        try:
            # Firefox: microseconds since Unix epoch
            return datetime.datetime.utcfromtimestamp(int(moz_ts or 0)/1_000_000)
        except Exception:
            return ''


def main():
    root = tk.Tk()
    dark = tk.BooleanVar(value=True)
    apply_theme(root, dark.get())
    app = BrowserBackupApp(root)
    attach_menubar(root, dark, lambda: apply_theme(root, dark.get()))
    root.mainloop()


if __name__ == "__main__":
    main()