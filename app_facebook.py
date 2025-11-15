#!/usr/bin/env python3
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import threading
import os
import sys
from pathlib import Path
import json
import logging
from logging.handlers import RotatingFileHandler
from ui_theme import apply_theme, attach_menubar, palette

try:
    import yt_dlp
except ImportError:
    print("Instale as dependências: pip install -r requirements.txt")
    sys.exit(1)


class FacebookApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Baixador Facebook")
        self.root.geometry("820x520")
        self.root.resizable(True, True)
        try:
            self.root.iconbitmap("video_downloader.ico")
        except:
            pass
        self.url = tk.StringVar()
        self.path = tk.StringVar(value=str(Path.home() / "Downloads"))
        self.hd = tk.BooleanVar(value=True)
        self.live_from_start = tk.BooleanVar(value=True)
        
        self.is_downloading = False
        self.logger = None
        self._init_logging()
        self._settings = Path.home() / ".app_fb_config.json"
        self._load()
        self._build_ui()

    def _init_logging(self):
        try:
            logs_dir = Path.home() / ".app_fb_logs"
            logs_dir.mkdir(parents=True, exist_ok=True)
            log_file = logs_dir / "app.log"
            logger = logging.getLogger("app_fb")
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
        main = ttk.Frame(self.root, padding="16")
        main.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        url_box = ttk.LabelFrame(main, text="URL", padding="10")
        url_box.grid(row=0, column=0, sticky=(tk.W, tk.E))
        ttk.Entry(url_box, textvariable=self.url, width=80).grid(row=0, column=0, padx=(0,8), sticky=(tk.W, tk.E))
        ttk.Button(url_box, text="Colar", command=self._paste).grid(row=0, column=1)
        opts = ttk.LabelFrame(main, text="Opções", padding="10")
        opts.grid(row=1, column=0, sticky=(tk.W, tk.E), pady=(8,8))
        ttk.Checkbutton(opts, text="Preferir HD", variable=self.hd).grid(row=0, column=0, sticky=tk.W)
        ttk.Checkbutton(opts, text="Live do início", variable=self.live_from_start).grid(row=0, column=1, sticky=tk.W)
        
        ttk.Label(opts, text="Salvar em:").grid(row=2, column=0, sticky=tk.W, pady=(8,0))
        ttk.Entry(opts, textvariable=self.path, width=50).grid(row=2, column=1, padx=(6,0), pady=(8,0), sticky=(tk.W, tk.E))
        ttk.Button(opts, text="Procurar", command=self._browse).grid(row=2, column=2, pady=(8,0))
        actions = ttk.Frame(main)
        actions.grid(row=2, column=0, pady=(8,0))
        self.btn = ttk.Button(actions, text="Baixar", command=self._start)
        self.btn.grid(row=0, column=0, padx=6)
        self.progress = ttk.Progressbar(main, length=700, mode='determinate')
        self.progress.grid(row=3, column=0, sticky=(tk.W, tk.E), pady=(8,4))
        self.status = ttk.Label(main, text="Pronto")
        self.status.grid(row=4, column=0, sticky=tk.W)
        logf = ttk.LabelFrame(main, text="Log", padding="10")
        logf.grid(row=5, column=0, sticky=(tk.W, tk.E, tk.N, tk.S), pady=(8,0))
        self.log_text = tk.Text(logf, height=10, width=95, wrap=tk.WORD, font=("Consolas", 9))
        self.log_text.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        sb = ttk.Scrollbar(logf, orient=tk.VERTICAL, command=self.log_text.yview)
        sb.grid(row=0, column=1, sticky=(tk.N, tk.S))
        self.log_text.config(yscrollcommand=sb.set)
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
        footerf.grid(row=6, column=0, sticky=(tk.W, tk.E), pady=(8,0))
        footerf.columnconfigure(0, weight=1)
        ttk.Label(footerf, text="DEV ALEKSANDRO ALVES").grid(row=0, column=0, sticky=tk.E)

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
            data = {"path": self.path.get(), "hd": self.hd.get(), "live_from_start": self.live_from_start.get()}
            self._settings.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        except:
            pass

    def _load(self):
        try:
            if self._settings.exists():
                data = json.loads(self._settings.read_text(encoding="utf-8"))
                self.path.set(data.get("path", self.path.get()))
                self.hd.set(bool(data.get("hd", True)))
                self.live_from_start.set(bool(data.get("live_from_start", True)))
                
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
            messagebox.showwarning("Aviso", "Informe a URL")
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
        def run():
            try:
                ydl_opts = {
                    'outtmpl': os.path.join(save_path, '%(title)s.%(ext)s'),
                    'format': 'best',
                    'progress_hooks': [self._progress],
                    'retries': 10,
                    'fragment_retries': 10,
                    'continuedl': True,
                    'concurrent_fragment_downloads': 1,
                }
                extractor_args = {}
                extractor_args['facebook'] = {}
                if self.hd.get():
                    extractor_args['facebook']['hd'] = ['1']
                if extractor_args.get('facebook'):
                    ydl_opts['extractor_args'] = extractor_args
                if self.live_from_start.get():
                    ydl_opts['live_from_start'] = True
                
                with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                    ydl.download([url])
                self._log("Concluído")
                self.root.after(0, lambda: messagebox.showinfo("Sucesso", "Download concluído"))
            except Exception as e:
                self._log(f"Erro: {e}")
                self.root.after(0, lambda: messagebox.showerror("Erro", f"Erro: {e}"))
            finally:
                self.is_downloading = False
                self.btn.config(state="normal")
                self.status.config(text="Pronto")
        threading.Thread(target=run, daemon=True).start()


def main():
    root = tk.Tk()
    dark = tk.BooleanVar(value=True)
    apply_theme(root, dark.get())
    app = FacebookApp(root)
    attach_menubar(root, dark, lambda: (apply_theme(root, dark.get()), getattr(app, 'log_text', None) and app.log_text.configure(bg=palette(dark.get())['panel'], fg=palette(dark.get())['text'])))
    root.mainloop()


if __name__ == "__main__":
    main()