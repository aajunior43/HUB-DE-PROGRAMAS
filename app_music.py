#!/usr/bin/env python3
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import threading
import os
import sys
import re
from pathlib import Path
import json
import shutil
import logging
from logging.handlers import RotatingFileHandler
from ui_theme import palette, apply_theme, attach_menubar, set_scaling

try:
    import yt_dlp
except ImportError:
    print("Instale as dependências: pip install -r requirements.txt")
    sys.exit(1)


class MusicApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Baixador de Música (YouTube)")
        self.root.geometry("820x520")
        self.root.resizable(True, True)
        try:
            self.root.iconbitmap("video_downloader.ico")
        except:
            pass
        self.url = tk.StringVar()
        self.path = tk.StringVar(value=str(Path.home() / "Downloads"))
        self.codec = tk.StringVar(value="mp3")
        self.bitrate = tk.StringVar(value="192k")
        self.add_metadata = tk.BooleanVar(value=True)
        self.normalize = tk.BooleanVar(value=False)
        self.dark_mode = tk.BooleanVar(value=True)
        self.is_downloading = False
        self.logger = None
        self._init_logging()
        self._settings = Path.home() / ".app_music_config.json"
        self.load_settings()
        set_scaling(self.root, 1.15)
        self._build_ui()
        self._apply_theme()
        attach_menubar(self.root, self.dark_mode, self._on_theme_toggle)

    def _palette(self, dark):
        return palette(dark)

    def _apply_theme(self):
        pal = apply_theme(self.root, self.dark_mode.get())
        try:
            self.log_text.configure(bg=pal["panel"], fg=pal["text"])
        except Exception:
            pass

    def _on_theme_toggle(self):
        self._apply_theme()

    def _init_logging(self):
        try:
            logs_dir = Path.home() / ".app_music_logs"
            logs_dir.mkdir(parents=True, exist_ok=True)
            log_file = logs_dir / "app.log"
            logger = logging.getLogger("app_music")
            logger.setLevel(logging.INFO)
            handler = RotatingFileHandler(str(log_file), maxBytes=1_000_000, backupCount=3, encoding="utf-8")
            formatter = logging.Formatter("%(asctime)s %(levelname)s %(message)s")
            handler.setFormatter(formatter)
            if not logger.handlers:
                logger.addHandler(handler)
            self.logger = logger
        except:
            self.logger = None

    def log(self, msg):
        self.log_text.insert(tk.END, f"{msg}\n")
        self.log_text.see(tk.END)
        try:
            if self.logger:
                self.logger.info(msg)
        except:
            pass

    def load_settings(self):
        try:
            if self._settings.exists():
                data = json.loads(self._settings.read_text(encoding="utf-8"))
                self.path.set(data.get("path", self.path.get()))
                self.codec.set(data.get("codec", self.codec.get()))
                self.bitrate.set(data.get("bitrate", self.bitrate.get()))
                self.add_metadata.set(bool(data.get("add_metadata", True)))
                self.normalize.set(bool(data.get("normalize", False)))
        except:
            pass

    def save_settings(self):
        try:
            data = {
                "path": self.path.get(),
                "codec": self.codec.get(),
                "bitrate": self.bitrate.get(),
                "add_metadata": self.add_metadata.get(),
                "normalize": self.normalize.get(),
            }
            self._settings.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        except:
            pass

    def _build_ui(self):
        pal = self._palette(self.dark_mode.get())
        main = ttk.Frame(self.root, padding="16")
        main.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        banner = tk.Frame(main, bg=pal["primary"], padx=16, pady=12)
        banner.grid(row=0, column=0, sticky=(tk.W, tk.E), pady=(0, 12))
        tk.Label(banner, text="Baixador de Música (YouTube)", font=("Segoe UI", 18, "bold"), fg="white", bg=pal["primary"]).pack(anchor="w")
        tk.Label(banner, text="Cole a URL do YouTube e escolha o formato", font=("Segoe UI", 10), fg=pal["primary_fg"], bg=pal["primary"]).pack(anchor="w")
        url_box = ttk.LabelFrame(main, text="URL", padding="10")
        url_box.grid(row=1, column=0, sticky=(tk.W, tk.E))
        ttk.Entry(url_box, textvariable=self.url, width=80).grid(row=0, column=0, padx=(0,8), sticky=(tk.W, tk.E))
        ttk.Button(url_box, text="Colar", command=self._paste).grid(row=0, column=1)
        opts = ttk.LabelFrame(main, text="Opções", padding="10")
        opts.grid(row=2, column=0, sticky=(tk.W, tk.E), pady=(8,8))
        ttk.Label(opts, text="Formato").grid(row=0, column=0, sticky=tk.W)
        ttk.Combobox(opts, textvariable=self.codec, values=["mp3","m4a"], state="readonly", width=6).grid(row=0, column=1, padx=(6,16))
        ttk.Label(opts, text="Bitrate").grid(row=0, column=2, sticky=tk.W)
        ttk.Combobox(opts, textvariable=self.bitrate, values=["128k","192k","256k","320k"], state="readonly", width=6).grid(row=0, column=3, padx=(6,16))
        ttk.Checkbutton(opts, text="Adicionar metadados", variable=self.add_metadata).grid(row=1, column=0, sticky=tk.W, pady=(8,0))
        ttk.Checkbutton(opts, text="Normalizar áudio", variable=self.normalize).grid(row=1, column=1, sticky=tk.W, pady=(8,0))
        ttk.Label(opts, text="Salvar em:").grid(row=2, column=0, sticky=tk.W, pady=(8,0))
        ttk.Entry(opts, textvariable=self.path, width=50).grid(row=2, column=1, columnspan=2, padx=(6,0), pady=(8,0), sticky=(tk.W, tk.E))
        ttk.Button(opts, text="Procurar", command=self._browse).grid(row=2, column=3, pady=(8,0))
        actions = ttk.Frame(main)
        actions.grid(row=3, column=0, pady=(8,0))
        self.btn = ttk.Button(actions, text="Baixar Música", style='Accent.TButton', command=self._start)
        self.btn.grid(row=0, column=0, padx=6)
        ttk.Button(actions, text="Abrir Pasta", command=self._open_folder).grid(row=0, column=1, padx=6)
        ttk.Button(actions, text="Limpar", command=self._clear).grid(row=0, column=2, padx=6)
        progress = ttk.LabelFrame(main, text="Progresso", padding="10")
        progress.grid(row=4, column=0, sticky=(tk.W, tk.E), pady=(8,4))
        self.progress = ttk.Progressbar(progress, length=700, mode='determinate')
        self.progress.grid(row=0, column=0, sticky=(tk.W, tk.E), pady=(0,6))
        self.status = ttk.Label(progress, text="Pronto")
        self.status.grid(row=1, column=0, sticky=tk.W)
        logf = ttk.LabelFrame(main, text="Log", padding="10")
        logf.grid(row=5, column=0, sticky=(tk.W, tk.E, tk.N, tk.S), pady=(8,0))
        self.log_text = tk.Text(logf, height=10, width=95, wrap=tk.WORD, font=("Consolas", 9), bg=pal["panel"], fg=pal["text"])
        self.log_text.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        sb = ttk.Scrollbar(logf, orient=tk.VERTICAL, command=self.log_text.yview)
        sb.grid(row=0, column=1, sticky=(tk.N, tk.S))
        self.log_text.config(yscrollcommand=sb.set)
        try:
            self.root.bind('<Return>', lambda *_: self._start())
            self.root.bind('<Control-v>', lambda *_: self._paste())
            self.root.bind('<Escape>', lambda *_: self._clear())
        except Exception:
            pass
        try:
            self.root.columnconfigure(0, weight=1)
            self.root.rowconfigure(0, weight=1)
            main.columnconfigure(0, weight=1)
            main.rowconfigure(5, weight=1)
            url_box.columnconfigure(0, weight=1)
            opts.columnconfigure(1, weight=1)
            progress.columnconfigure(0, weight=1)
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
            self.save_settings()

    def _open_folder(self):
        try:
            p = self.path.get()
            if not p:
                return
            if sys.platform.startswith("win"):
                os.startfile(p)
            elif sys.platform == "darwin":
                os.system(f"open '{p}'")
            else:
                os.system(f"xdg-open '{p}'")
        except Exception as e:
            self.log(f"Erro ao abrir pasta: {e}")

    def _clear(self):
        self.url.set("")
        self.progress.config(value=0)
        self.status.config(text="Pronto")
        self.log_text.delete(1.0, tk.END)

    def _has_ffmpeg(self):
        try:
            return bool(shutil.which("ffmpeg"))
        except:
            return False

    def _progress(self, d):
        if d['status'] == 'downloading':
            total = d.get('total_bytes') or d.get('total_bytes_estimate') or 0
            downloaded = d.get('downloaded_bytes') or 0
            percent = (downloaded / total) * 100 if total else 0
            speed = d.get('speed') or 0
            eta = d.get('eta')
            if total:
                self.progress.config(value=max(0, min(100, percent)))
            size = f"{downloaded/(1024*1024):.1f}MB"
            if total:
                size += f"/{total/(1024*1024):.1f}MB"
            sp = f" | {speed/1024:.0f} KB/s" if speed else ""
            et = f" | ETA {int(eta)}s" if eta is not None else ""
            self.status.config(text=f"Baixando... {percent:.1f}% {size}{sp}{et}" if total else f"Baixando... {size}{sp}{et}")
        elif d['status'] == 'finished':
            self.progress.config(value=100)
            self.status.config(text="Convertendo...")

    def _start(self):
        if self.is_downloading:
            messagebox.showwarning("Aviso", "Já em andamento")
            return
        url = self.url.get().strip()
        if not url:
            messagebox.showwarning("Aviso", "Informe a URL do YouTube")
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
        self.save_settings()
        if not self._has_ffmpeg():
            messagebox.showwarning("FFmpeg", "FFmpeg não encontrado. A extração de áudio exige FFmpeg instalado.")
        def run():
            try:
                ydl_opts = {
                    'outtmpl': os.path.join(save_path, '%(title)s.%(ext)s'),
                    'format': 'bestaudio/best',
                    'progress_hooks': [self._progress],
                    'retries': 10,
                    'fragment_retries': 10,
                    'continuedl': True,
                    'concurrent_fragment_downloads': 1,
                    'prefer_ffmpeg': True,
                }
                pp = []
                pp.append({'key': 'FFmpegExtractAudio', 'preferredcodec': self.codec.get().lower(), 'preferredquality': re.sub('[^0-9]', '', self.bitrate.get()) or '192'})
                if self.add_metadata.get():
                    pp.append({'key': 'FFmpegMetadata'})
                if self.normalize.get():
                    ydl_opts['postprocessor_args'] = ['-af', 'loudnorm=I=-14:TP=-1.5:LRA=11']
                if pp:
                    ydl_opts['postprocessors'] = pp
                with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                    ydl.download([url])
                self.log("Concluído")
                self.root.after(0, lambda: messagebox.showinfo("Sucesso", "Música baixada com sucesso"))
            except Exception as e:
                self.log(f"Erro: {e}")
                self.root.after(0, lambda: messagebox.showerror("Erro", f"Erro: {e}"))
            finally:
                self.is_downloading = False
                self.btn.config(state="normal")
                self.status.config(text="Pronto")
        threading.Thread(target=run, daemon=True).start()


def main():
    root = tk.Tk()
    apply_theme(root, True)
    app = MusicApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()