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
import requests
import time
from urllib.parse import urlparse
from ui_theme import palette, apply_theme, attach_menubar, set_scaling

try:
    import yt_dlp
except ImportError:
    print("Instale as dependências: pip install -r requirements.txt")
    sys.exit(1)


class VideoApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Baixador de Vídeo")
        self.root.geometry("900x640")
        self.root.resizable(True, True)
        try:
            self.root.iconbitmap("video_downloader.ico")
        except:
            pass
        self.download_path = tk.StringVar(value=str(Path.home() / "Downloads"))
        self.video_url = tk.StringVar()
        self.download_quality = tk.StringVar(value="best")
        self.audio_only = tk.BooleanVar(value=False)
        self.audio_format = tk.StringVar(value="mp3")
        self.audio_bitrate = tk.StringVar(value="192k")
        self.subtitles_enabled = tk.BooleanVar(value=False)
        self.embed_subtitles = tk.BooleanVar(value=False)
        self.subtitle_langs = tk.StringVar(value="pt,en")
        self.dark_mode = tk.BooleanVar(value=False)
        self.is_downloading = False
        self.logger = None
        self._init_logging()
        self._settings_path = Path.home() / ".app_video_config.json"
        self.load_settings()
        set_scaling(self.root, 1.15)
        self._build_ui()
        apply_theme(self.root, self.dark_mode.get())
        attach_menubar(self.root, self.dark_mode, self._on_theme_toggle)
        self.download_count = 0

    def _palette(self, dark):
        return palette(dark)

    def _apply_theme(self):
        apply_theme(self.root, self.dark_mode.get())

    def _init_logging(self):
        try:
            logs_dir = Path.home() / ".app_video_logs"
            logs_dir.mkdir(parents=True, exist_ok=True)
            log_file = logs_dir / "app.log"
            logger = logging.getLogger("app_video")
            logger.setLevel(logging.INFO)
            handler = RotatingFileHandler(str(log_file), maxBytes=1_000_000, backupCount=3, encoding="utf-8")
            formatter = logging.Formatter("%(asctime)s %(levelname)s %(message)s")
            handler.setFormatter(formatter)
            if not logger.handlers:
                logger.addHandler(handler)
            self.logger = logger
        except:
            self.logger = None

    def load_settings(self):
        try:
            if self._settings_path.exists():
                data = json.loads(self._settings_path.read_text(encoding="utf-8"))
                self.download_path.set(data.get("download_path", self.download_path.get()))
                self.download_quality.set(data.get("download_quality", self.download_quality.get()))
                self.audio_only.set(bool(data.get("audio_only", False)))
                self.audio_format.set(data.get("audio_format", self.audio_format.get()))
                self.audio_bitrate.set(data.get("audio_bitrate", self.audio_bitrate.get()))
                self.subtitles_enabled.set(bool(data.get("subtitles_enabled", False)))
                self.embed_subtitles.set(bool(data.get("embed_subtitles", False)))
                self.subtitle_langs.set(data.get("subtitle_langs", self.subtitle_langs.get()))
                self.dark_mode.set(bool(data.get("dark_mode", False)))
        except:
            pass

    def save_settings(self):
        try:
            data = {
                "download_path": self.download_path.get(),
                "download_quality": self.download_quality.get(),
                "audio_only": self.audio_only.get(),
                "audio_format": self.audio_format.get(),
                "audio_bitrate": self.audio_bitrate.get(),
                "subtitles_enabled": self.subtitles_enabled.get(),
                "embed_subtitles": self.embed_subtitles.get(),
                "subtitle_langs": self.subtitle_langs.get(),
                "dark_mode": self.dark_mode.get(),
            }
            self._settings_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        except:
            pass

    def _build_ui(self):
        pal = self._palette(self.dark_mode.get())
        main = ttk.Frame(self.root, padding="16")
        main.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        banner = tk.Frame(main, bg=pal["primary"], padx=16, pady=12)
        banner.grid(row=0, column=0, sticky=(tk.W, tk.E), pady=(0, 12))
        tk.Label(banner, text="Baixador de Vídeo", font=("Segoe UI", 20, "bold"), fg="white", bg=pal["primary"]).pack(anchor="w")
        tk.Label(banner, text="YT-DLP", font=("Segoe UI", 10), fg=pal["primary_fg"], bg=pal["primary"]).pack(anchor="w")
        url_box = ttk.LabelFrame(main, text="🔗 URL", padding="10")
        url_box.grid(row=1, column=0, sticky=(tk.W, tk.E))
        ttk.Entry(url_box, textvariable=self.video_url, width=85, font=("Arial", 11)).grid(row=0, column=0, padx=(0, 8), sticky=(tk.W, tk.E))
        ttk.Button(url_box, text="📋 Colar", command=self.paste_url).grid(row=0, column=1)
        opts = ttk.LabelFrame(main, text="⚙️ Opções", padding="10")
        opts.grid(row=2, column=0, sticky=(tk.W, tk.E), pady=(8, 8))
        ttk.Label(opts, text="🎯 Qualidade:").grid(row=0, column=0, sticky=tk.W)
        ttk.Combobox(opts, textvariable=self.download_quality, values=["best","worst","720p","480p","360p"], state="readonly", width=15).grid(row=0, column=1, padx=(6,16))
        ttk.Label(opts, text="📁 Salvar em:").grid(row=1, column=0, sticky=tk.W, pady=(8,0))
        ttk.Entry(opts, textvariable=self.download_path, width=60).grid(row=1, column=1, columnspan=2, padx=(6,8), pady=(8,0), sticky=(tk.W, tk.E))
        ttk.Button(opts, text="📂 Procurar", command=self.browse_path).grid(row=1, column=3, pady=(8,0))
        ttk.Button(opts, text="📁 Abrir pasta", command=self.open_folder).grid(row=1, column=4, padx=(8,0), pady=(8,0))
        ttk.Label(opts, text="🎵 Áudio:").grid(row=2, column=0, sticky=tk.W, pady=(8,0))
        ttk.Checkbutton(opts, text="Apenas áudio", variable=self.audio_only).grid(row=2, column=1, pady=(8,0))
        ttk.Combobox(opts, textvariable=self.audio_format, values=["mp3","m4a"], state="readonly", width=6).grid(row=2, column=2, padx=(6,0), pady=(8,0))
        ttk.Combobox(opts, textvariable=self.audio_bitrate, values=["128k","192k","256k","320k"], state="readonly", width=6).grid(row=2, column=3, padx=(6,0), pady=(8,0))
        ttk.Label(opts, text="💬 Legendas:").grid(row=3, column=0, sticky=tk.W, pady=(8,0))
        ttk.Checkbutton(opts, text="Baixar legendas", variable=self.subtitles_enabled).grid(row=3, column=1, pady=(8,0))
        ttk.Checkbutton(opts, text="Embutir", variable=self.embed_subtitles).grid(row=3, column=2, pady=(8,0))
        ttk.Entry(opts, textvariable=self.subtitle_langs, width=15).grid(row=3, column=3, padx=(6,0), pady=(8,0))
        ttk.Label(opts, text="ex: pt,en").grid(row=3, column=4, padx=(6,0), pady=(8,0))
        actions = ttk.Frame(main)
        actions.grid(row=3, column=0, pady=(4,0))
        self.download_btn = ttk.Button(actions, text="⬇️ BAIXAR VÍDEO", command=self.start_download, style="Accent.TButton")
        self.download_btn.grid(row=0, column=0, padx=6)
        self.download_image_btn = ttk.Button(actions, text="🖼️ BAIXAR IMAGEM", command=self.start_image_download)
        self.download_image_btn.grid(row=0, column=1, padx=6)
        self.info_btn = ttk.Button(actions, text="ℹ️ VER INFORMAÇÕES", command=self.get_video_info)
        self.info_btn.grid(row=0, column=2, padx=6)
        self.clear_btn = ttk.Button(actions, text="🗑️ LIMPAR", command=self.clear_fields)
        self.clear_btn.grid(row=0, column=3, padx=6)
        progress = ttk.LabelFrame(main, text="📊 Progresso", padding="10")
        progress.grid(row=4, column=0, sticky=(tk.W, tk.E), pady=(12, 8))
        self.progress_bar = ttk.Progressbar(progress, length=700, mode='determinate', style="Accent.Horizontal.TProgressbar")
        self.progress_bar.grid(row=0, column=0, sticky=(tk.W, tk.E), pady=(0, 6))
        self.status_label = ttk.Label(progress, text="🚀 Pronto")
        self.status_label.grid(row=1, column=0, sticky=(tk.W))
        log = ttk.LabelFrame(main, text="📝 Log", padding="10")
        log.grid(row=5, column=0, sticky=(tk.W, tk.E, tk.N, tk.S), pady=(8,0))
        pal = self._palette(self.dark_mode.get())
        self.log_text = tk.Text(log, height=10, width=95, wrap=tk.WORD, font=("Consolas", 9), bg=pal["panel"], fg=pal["text"])
        self.log_text.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        sb = ttk.Scrollbar(log, orient=tk.VERTICAL, command=self.log_text.yview)
        sb.grid(row=0, column=1, sticky=(tk.N, tk.S))
        self.log_text.config(yscrollcommand=sb.set)
        try:
            self.root.columnconfigure(0, weight=1)
            self.root.rowconfigure(0, weight=1)
            main.columnconfigure(0, weight=1)
            url_box.columnconfigure(0, weight=1)
            opts.columnconfigure(1, weight=1)
            progress.columnconfigure(0, weight=1)
            main.rowconfigure(5, weight=1)
            log.columnconfigure(0, weight=1)
            log.rowconfigure(0, weight=1)
        except:
            pass
        footerf = ttk.Frame(main)
        footerf.grid(row=6, column=0, sticky=(tk.W, tk.E), pady=(8,0))
        footerf.columnconfigure(0, weight=1)
        ttk.Label(footerf, text="DEV ALEKSANDRO ALVES").grid(row=0, column=0, sticky=tk.E)
        self._apply_theme()
        self.log_message("Pronto")
        try:
            self.root.bind('<Return>', lambda *_: self.start_download())
            self.root.bind('<Control-v>', lambda *_: self.paste_url())
            self.root.bind('<Escape>', lambda *_: self.clear_fields())
        except Exception:
            pass

    def _on_theme_toggle(self):
        pal = apply_theme(self.root, self.dark_mode.get())
        try:
            self.log_text.configure(bg=pal["panel"], fg=pal["text"])
        except Exception:
            pass

    def paste_url(self):
        try:
            url = self.root.clipboard_get()
            self.video_url.set(url)
            self.log_message(f"URL colada: {url[:80]}...")
        except:
            self.log_message("Não foi possível acessar a área de transferência")

    def browse_path(self):
        path = filedialog.askdirectory(initialdir=self.download_path.get())
        if path:
            self.download_path.set(path)
            self.save_settings()

    def open_folder(self):
        try:
            p = self.download_path.get()
            if not p:
                return
            if sys.platform.startswith("win"):
                os.startfile(p)
            elif sys.platform == "darwin":
                os.system(f"open '{p}'")
            else:
                os.system(f"xdg-open '{p}'")
        except Exception as e:
            self.log_message(f"Erro ao abrir pasta: {e}")

    def log_message(self, message):
        self.log_text.insert(tk.END, f"{message}\n")
        self.log_text.see(tk.END)
        try:
            if self.logger:
                self.logger.info(message)
        except:
            pass

    def progress_hook(self, d):
        if d['status'] == 'downloading':
            total = d.get('total_bytes') or d.get('total_bytes_estimate') or 0
            downloaded = d.get('downloaded_bytes') or 0
            percent = (downloaded / total) * 100 if total else 0
            speed = d.get('speed') or 0
            eta = d.get('eta')
            if total:
                self.progress_bar.config(value=max(0, min(100, percent)))
            size_str = f"{downloaded/(1024*1024):.1f}MB"
            if total:
                size_str += f"/{total/(1024*1024):.1f}MB"
            speed_str = f" | {speed/1024:.0f} KB/s" if speed else ""
            eta_str = f" | ETA {int(eta)}s" if eta is not None else ""
            if total:
                self.status_label.config(text=f"Baixando... {percent:.1f}% {size_str}{speed_str}{eta_str}")
            else:
                self.status_label.config(text=f"Baixando... {size_str}{speed_str}{eta_str}")
        elif d['status'] == 'finished':
            self.progress_bar.config(value=100)
            self.status_label.config(text="Concluído")
            self.log_message("Concluído")

    def get_video_info(self):
        url = self.video_url.get().strip()
        if not url:
            messagebox.showwarning("Aviso", "Insira uma URL")
            return
        def run():
            try:
                with yt_dlp.YoutubeDL({'quiet': True, 'no_warnings': True}) as ydl:
                    info = ydl.extract_info(url, download=False, process=False)
                title = info.get('title')
                dur = info.get('duration_string')
                upl = info.get('uploader')
                self.log_message(f"Título: {title}")
                self.log_message(f"Duração: {dur}")
                self.log_message(f"Uploader: {upl}")
            except Exception as e:
                self.log_message(f"Erro ao obter info: {e}")
        threading.Thread(target=run, daemon=True).start()

    def start_download(self):
        if self.is_downloading:
            messagebox.showwarning("Aviso", "Um download já está em andamento")
            return
        url = self.video_url.get().strip()
        if not url:
            messagebox.showwarning("Aviso", "Insira uma URL")
            return
        save_path = self.download_path.get()
        if not save_path:
            messagebox.showwarning("Aviso", "Selecione uma pasta")
            return
        os.makedirs(save_path, exist_ok=True)
        self.is_downloading = True
        self.download_btn.config(state="disabled")
        self.progress_bar.config(value=0)
        self.status_label.config(text="Preparando...")
        self.save_settings()
        def run():
            try:
                ydl_opts = {
                    'outtmpl': os.path.join(save_path, '%(title)s.%(ext)s'),
                    'format': self.download_quality.get(),
                    'progress_hooks': [self.progress_hook],
                    'ignoreerrors': True,
                    'retries': 10,
                    'fragment_retries': 10,
                    'continuedl': True,
                    'concurrent_fragment_downloads': 1,
                }
                if self.download_quality.get() == "720p":
                    ydl_opts['format'] = 'best[height<=720]'
                elif self.download_quality.get() == "480p":
                    ydl_opts['format'] = 'best[height<=480]'
                elif self.download_quality.get() == "360p":
                    ydl_opts['format'] = 'best[height<=360]'
                postprocessors = []
                if self.subtitles_enabled.get():
                    langs = [l.strip() for l in self.subtitle_langs.get().split(',') if l.strip()]
                    if langs:
                        ydl_opts['writesubtitles'] = True
                        ydl_opts['subtitleslangs'] = langs
                        ydl_opts['subtitlesformat'] = 'best'
                        if self.embed_subtitles.get():
                            ydl_opts['embedsubtitles'] = True
                if self.audio_only.get():
                    fmt = self.audio_format.get().lower()
                    abr = self.audio_bitrate.get().lower()
                    ydl_opts['format'] = 'bestaudio/best'
                    ydl_opts['prefer_ffmpeg'] = True
                    postprocessors.append({'key': 'FFmpegExtractAudio','preferredcodec': fmt,'preferredquality': re.sub('[^0-9]', '', abr) or '192'})
                if postprocessors:
                    ydl_opts['postprocessors'] = postprocessors
                with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                    ydl.download([url])
                self.download_count += 1
                self.log_message("Download concluído")
                self.root.after(0, lambda: messagebox.showinfo("Sucesso", "Download concluído"))
            except Exception as e:
                self.log_message(f"Erro no download: {e}")
                self.root.after(0, lambda: messagebox.showerror("Erro", f"Erro: {e}"))
            finally:
                self.is_downloading = False
                self.download_btn.config(state="normal")
                self.root.after(0, self.reset_ui)
        threading.Thread(target=run, daemon=True).start()

    def start_image_download(self):
        if self.is_downloading:
            messagebox.showwarning("Aviso", "Um download já está em andamento")
            return
        url = self.video_url.get().strip()
        if not url:
            messagebox.showwarning("Aviso", "Insira uma URL de imagem")
            return
        save_path = self.download_path.get()
        if not save_path:
            messagebox.showwarning("Aviso", "Selecione uma pasta")
            return
        os.makedirs(save_path, exist_ok=True)
        self.is_downloading = True
        self.download_btn.config(state="disabled")
        self.download_image_btn.config(state="disabled")
        self.progress_bar.config(value=0)
        self.status_label.config(text="Preparando...")
        def run():
            try:
                headers = {"User-Agent": "Mozilla/5.0"}
                head = None
                try:
                    head = requests.head(url, allow_redirects=True, timeout=10, headers=headers)
                except:
                    head = None
                ct = (head.headers.get('content-type') if head else '')
                disposition = head.headers.get('content-disposition') if head else None
                filename = None
                if disposition:
                    m = re.search(r"filename\\*=UTF-8''([^']+)|filename=\"?([^\";]+)\"?", disposition)
                    if m:
                        filename = m.group(1) or m.group(2)
                if not filename:
                    path = urlparse(url).path
                    base = os.path.basename(path) or 'imagem'
                    if not os.path.splitext(base)[1]:
                        ext = ''
                        if ct.startswith('image/'):
                            ext = '.' + ct.split('/')[-1].split(';')[0]
                        base = base + ext
                    filename = base
                fullpath = os.path.join(save_path, filename)
                rootname, ext = os.path.splitext(fullpath)
                i = 1
                while os.path.exists(fullpath):
                    fullpath = f"{rootname} ({i}){ext}"
                    i += 1
                with requests.get(url, stream=True, timeout=30, headers=headers) as r:
                    r.raise_for_status()
                    total = int(r.headers.get('content-length') or 0)
                    downloaded = 0
                    t0 = time.time()
                    with open(fullpath, 'wb') as f:
                        for chunk in r.iter_content(chunk_size=65536):
                            if not chunk:
                                continue
                            f.write(chunk)
                            downloaded += len(chunk)
                            percent = (downloaded/total)*100 if total else 0
                            if total:
                                self.progress_bar.config(value=max(0,min(100,percent)))
                            elapsed = max(1e-6, time.time()-t0)
                            speed = downloaded/elapsed
                            size_str = f"{downloaded/(1024*1024):.1f}MB"
                            if total:
                                size_str += f"/{total/(1024*1024):.1f}MB"
                            speed_str = f" | {speed/1024:.0f} KB/s" if speed else ""
                            self.status_label.config(text=f"Baixando imagem... {percent:.1f}% {size_str}{speed_str}" if total else f"Baixando imagem... {size_str}{speed_str}")
                            self.root.update_idletasks()
                self.download_count += 1
                self.log_message(f"Imagem salva em: {fullpath}")
                self.root.after(0, lambda: messagebox.showinfo("Sucesso", "Imagem baixada"))
            except Exception as e:
                self.log_message(f"Erro ao baixar imagem: {e}")
                self.root.after(0, lambda: messagebox.showerror("Erro", f"Erro: {e}"))
            finally:
                self.is_downloading = False
                self.download_btn.config(state="normal")
                self.download_image_btn.config(state="normal")
                self.root.after(0, self.reset_ui)
        threading.Thread(target=run, daemon=True).start()

    def reset_ui(self):
        self.progress_bar.config(value=0)
        self.status_label.config(text="🚀 Pronto")


def main():
    root = tk.Tk()
    apply_theme(root, True)
    app = VideoApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()