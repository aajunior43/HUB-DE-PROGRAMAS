#!/usr/bin/env python3
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import threading
import os
import sys
from pathlib import Path
import json
import time
import logging
from logging.handlers import RotatingFileHandler
from ui_theme import palette, apply_theme, attach_menubar, make_banner, set_scaling

try:
    import yt_dlp
except ImportError:
    print("Instale as dependências: pip install -r requirements.txt")
    sys.exit(1)


class InstagramApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Baixador Instagram")
        self.root.geometry("880x560")
        self.root.resizable(True, True)
        try:
            self.root.iconbitmap("video_downloader.ico")
        except:
            pass
        self.url = tk.StringVar()
        self.path = tk.StringVar(value=str(Path.home() / "Downloads"))
        self.photos = tk.BooleanVar(value=True)
        self.videos = tk.BooleanVar(value=True)
        self.profile_mode = tk.BooleanVar(value=False)
        self.delay = tk.IntVar(value=2)
        self.dark_mode = tk.BooleanVar(value=True)
        
        self.is_downloading = False
        self.logger = None
        self.cache_path = Path.home() / ".app_ig_cache.json"
        self.cache = set()
        self._init_logging()
        self._settings = Path.home() / ".app_ig_config.json"
        self._load()
        self._load_cache()
        set_scaling(self.root, 1.15)
        self._build_ui()
        apply_theme(self.root, self.dark_mode.get())
        attach_menubar(self.root, self.dark_mode, self._on_theme_toggle)

    def _init_logging(self):
        try:
            logs_dir = Path.home() / ".app_ig_logs"
            logs_dir.mkdir(parents=True, exist_ok=True)
            log_file = logs_dir / "app.log"
            logger = logging.getLogger("app_ig")
            logger.setLevel(logging.INFO)
            handler = RotatingFileHandler(str(log_file), maxBytes=1_000_000, backupCount=3, encoding="utf-8")
            formatter = logging.Formatter("%(asctime)s %(levelname)s %(message)s")
            handler.setFormatter(formatter)
            if not logger.handlers:
                logger.addHandler(handler)
            self.logger = logger
        except:
            self.logger = None

    def _log(self, msg):
        self.log_text.insert(tk.END, f"{msg}\n")
        self.log_text.see(tk.END)
        try:
            if self.logger:
                self.logger.info(msg)
        except:
            pass

    def _build_ui(self):
        pal = palette(self.dark_mode.get())
        main = ttk.Frame(self.root, padding="16")
        main.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        banner = make_banner(main, "Baixador Instagram", "Cole a URL do post ou perfil", pal)
        banner.grid(row=0, column=0, sticky=(tk.W, tk.E), pady=(0, 12))
        url_box = ttk.LabelFrame(main, text="URL do Instagram (post ou perfil)", padding="10")
        url_box.grid(row=1, column=0, sticky=(tk.W, tk.E))
        ttk.Entry(url_box, textvariable=self.url, width=80).grid(row=0, column=0, padx=(0,8), sticky=(tk.W, tk.E))
        ttk.Button(url_box, text="Colar", command=self._paste).grid(row=0, column=1)
        opts = ttk.LabelFrame(main, text="Opções", padding="10")
        opts.grid(row=2, column=0, sticky=(tk.W, tk.E), pady=(8,8))
        ttk.Checkbutton(opts, text="Fotos", variable=self.photos).grid(row=0, column=0, sticky=tk.W)
        ttk.Checkbutton(opts, text="Vídeos", variable=self.videos).grid(row=0, column=1, sticky=tk.W)
        ttk.Checkbutton(opts, text="Perfil completo", variable=self.profile_mode).grid(row=0, column=2, sticky=tk.W)
        ttk.Label(opts, text="Delay (s)").grid(row=1, column=0, sticky=tk.E, pady=(8,0))
        ttk.Spinbox(opts, from_=0, to=30, textvariable=self.delay, width=6).grid(row=1, column=1, sticky=tk.W, pady=(8,0))
        
        ttk.Label(opts, text="Salvar em:").grid(row=3, column=0, sticky=tk.W, pady=(8,0))
        ttk.Entry(opts, textvariable=self.path, width=50).grid(row=3, column=1, padx=(6,0), pady=(8,0), sticky=(tk.W, tk.E))
        ttk.Button(opts, text="Procurar", command=self._browse).grid(row=3, column=2, pady=(8,0))
        actions = ttk.Frame(main)
        actions.grid(row=3, column=0, pady=(8,0))
        self.btn = ttk.Button(actions, text="Baixar", command=self._start)
        self.btn.grid(row=0, column=0, padx=6)
        self.progress = ttk.Progressbar(main, length=700, mode='determinate', style="Accent.Horizontal.TProgressbar")
        self.progress.grid(row=4, column=0, sticky=(tk.W, tk.E), pady=(8,4))
        self.status = ttk.Label(main, text="Pronto")
        self.status.grid(row=5, column=0, sticky=tk.W)
        logf = ttk.LabelFrame(main, text="Log", padding="10")
        logf.grid(row=6, column=0, sticky=(tk.W, tk.E, tk.N, tk.S), pady=(8,0))
        self.log_text = tk.Text(logf, height=10, width=95, wrap=tk.WORD, font=("Consolas", 9), bg=pal["panel"], fg=pal["text"]) 
        self.log_text.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        sb = ttk.Scrollbar(logf, orient=tk.VERTICAL, command=self.log_text.yview)
        sb.grid(row=0, column=1, sticky=(tk.N, tk.S))
        self.log_text.config(yscrollcommand=sb.set)
        try:
            self.root.columnconfigure(0, weight=1)
            self.root.rowconfigure(0, weight=1)
            main.columnconfigure(0, weight=1)
            main.rowconfigure(6, weight=1)
            url_box.columnconfigure(0, weight=1)
            opts.columnconfigure(1, weight=1)
            logf.columnconfigure(0, weight=1)
            logf.rowconfigure(0, weight=1)
        except Exception:
            pass
        try:
            self.root.columnconfigure(0, weight=1)
            self.root.rowconfigure(0, weight=1)
            main.columnconfigure(0, weight=1)
            main.rowconfigure(5, weight=1)
            url_box.columnconfigure(0, weight=1)
            opts.columnconfigure(1, weight=1)
            logf.columnconfigure(0, weight=1)
            logf.rowconfigure(0, weight=1)
        except:
            pass
        footerf = ttk.Frame(main)
        footerf.grid(row=7, column=0, sticky=(tk.W, tk.E), pady=(8,0))
        footerf.columnconfigure(0, weight=1)
        ttk.Label(footerf, text="DEV ALEKSANDRO ALVES").grid(row=0, column=0, sticky=tk.E)

    def _on_theme_toggle(self):
        pal = apply_theme(self.root, self.dark_mode.get())
        try:
            self.log_text.configure(bg=pal["panel"], fg=pal["text"]) 
        except Exception:
            pass

    def _paste(self):
        try:
            self.url.set(self.root.clipboard_get())
        except:
            pass

    def _browse(self):
        path = filedialog.askdirectory(initialdir=self.path.get())
        if path:
            self.path.set(path)
            self._save()

    

    def _save(self):
        try:
            data = {"path": self.path.get(), "photos": self.photos.get(), "videos": self.videos.get(), "profile_mode": self.profile_mode.get(), "delay": int(self.delay.get())}
            Path(self._settings).write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        except:
            pass

    def _load(self):
        try:
            if Path(self._settings).exists():
                data = json.loads(Path(self._settings).read_text(encoding="utf-8"))
                self.path.set(data.get("path", self.path.get()))
                self.photos.set(bool(data.get("photos", True)))
                self.videos.set(bool(data.get("videos", True)))
                self.profile_mode.set(bool(data.get("profile_mode", False)))
                self.delay.set(int(data.get("delay", self.delay.get())))
                
        except:
            pass

    def _load_cache(self):
        try:
            if self.cache_path.exists():
                data = json.loads(self.cache_path.read_text(encoding="utf-8"))
                self.cache = set(data.get("downloaded", []))
        except:
            self.cache = set()

    def _save_cache(self):
        try:
            data = {"downloaded": sorted(self.cache)}
            self.cache_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        except:
            pass

    def _progress(self, d):
        if d['status'] == 'downloading':
            total = d.get('total_bytes') or d.get('total_bytes_estimate') or 0
            downloaded = d.get('downloaded_bytes') or 0
            percent = (downloaded / total) * 100 if total else 0
            self.progress.config(value=max(0, min(100, percent)))
        elif d['status'] == 'finished':
            self.progress.config(value=100)

    def _start(self):
        if self.is_downloading:
            messagebox.showwarning("Aviso", "Já em andamento")
            return
        url = self.url.get().strip()
        if not url:
            messagebox.showwarning("Aviso", "Informe a URL do Instagram")
            return
        save_path = self.path.get()
        if not save_path:
            messagebox.showwarning("Aviso", "Selecione a pasta")
            return
        os.makedirs(save_path, exist_ok=True)
        self.is_downloading = True
        self.btn.config(state="disabled")
        self.progress.config(value=0)
        self.status.config(text="Preparando...")
        threading.Thread(target=self._worker, args=(url, save_path), daemon=True).start()

    def _worker(self, url, save_path):
        report = {"started_at": time.time(), "items": []}
        try:
            ydl_base = {'quiet': True, 'no_warnings': False, 'continuedl': True, 'progress_hooks': [self._progress], 'retries': 10, 'fragment_retries': 10, 'concurrent_fragment_downloads': 1, 'writeinfojson': True}
            
            with yt_dlp.YoutubeDL(ydl_base) as ydl:
                info = ydl.extract_info(url, download=False, process=False)
            entries = []
            if info.get('_type') == 'playlist' and 'entries' in info:
                entries = info['entries']
            else:
                entries = [info]
            total = len(entries)
            done = 0
            for entry in entries:
                try:
                    with yt_dlp.YoutubeDL(ydl_base) as ydl:
                        item = ydl.extract_info(entry.get('url') or url, download=False)
                    uploader = item.get('uploader') or item.get('uploader_id') or 'instagram'
                    upload_date = item.get('upload_date') or ''
                    ext = item.get('ext') or ''
                    is_video = ext.lower() in ('mp4','mov','webm') or bool(item.get('formats'))
                    is_photo = ext.lower() in ('jpg','jpeg','png') or (not is_video)
                    if is_video and not self.videos.get():
                        done += 1
                        continue
                    if is_photo and not self.photos.get():
                        done += 1
                        continue
                    user_dir = os.path.join(save_path, uploader)
                    os.makedirs(user_dir, exist_ok=True)
                    outtmpl = os.path.join(user_dir, '%(upload_date)s_%(uploader)s.%(ext)s')
                    ydl_opts = dict(ydl_base)
                    ydl_opts['outtmpl'] = outtmpl
                    ydl_opts['format'] = 'best/bestvideo+bestaudio' if is_video else 'b'
                    cache_key = item.get('id') or (item.get('webpage_url') or '')
                    if cache_key and cache_key in self.cache:
                        self._log(f"Já baixado (cache): {cache_key}")
                        report['items'].append({"url": item.get('webpage_url'), "status": "skipped-cached"})
                        done += 1
                        self.progress.config(value=(done/total)*100 if total else 0)
                        continue
                    self._log(f"Baixando: {item.get('webpage_url') or entry.get('url')}")
                    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                        ydl.download([item.get('webpage_url') or entry.get('url') or url])
                    self.cache.add(cache_key)
                    self._save_cache()
                    report['items'].append({"url": item.get('webpage_url'), "status": "ok", "uploader": uploader, "upload_date": upload_date, "ext": ext, "title": item.get('title')})
                except yt_dlp.DownloadError as e:
                    msg = str(e)
                    if 'login' in msg or 'private' in msg.lower():
                        self._log("Conteúdo privado ou requer login")
                    else:
                        self._log(f"Erro: {msg}")
                    report['items'].append({"url": entry.get('url'), "status": "error", "error": msg})
                except Exception as e:
                    msg = str(e)
                    self._log(f"Erro: {msg}")
                    report['items'].append({"url": entry.get('url'), "status": "error", "error": msg})
                finally:
                    done += 1
                    self.progress.config(value=(done/total)*100 if total else 0)
                    self.status.config(text=f"{done}/{total}")
                    delay = max(0, int(self.delay.get() or 0))
                    if delay:
                        time.sleep(delay)
            ts = int(time.time())
            report['finished_at'] = ts
            try:
                rp = os.path.join(save_path, f"instagram_report_{ts}.json")
                Path(rp).write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
                self._log(f"Relatório salvo em: {rp}")
            except Exception as e:
                self._log(f"Falha ao salvar relatório: {e}")
        finally:
            self.is_downloading = False
            self.btn.config(state="normal")
            self.status.config(text="Pronto")


def main():
    root = tk.Tk()
    apply_theme(root, True)
    app = InstagramApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()