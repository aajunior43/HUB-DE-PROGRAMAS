#!/usr/bin/env python3
"""
Super Baixador de Vídeos - Python GUI Video Downloader v2.1
Suporta downloads de praticamente qualquer site de vídeo
Agora com PROTEÇÃO ABSOLUTA contra downloads duplicados!
"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import threading
import os
import sys
import re
from pathlib import Path
from urllib.parse import urlparse
import time
import requests
import json
import shutil
import logging
from logging.handlers import RotatingFileHandler

try:
    import yt_dlp
except ImportError:
    print("yt-dlp não está instalado. Por favor, execute: pip install yt-dlp")
    sys.exit(1)


class VideoDownloader:
    def __init__(self, root):
        self.root = root
        self.root.title("Super Baixador de Vídeos v2.1 - ANTI-DUPLICADO")
        self.root.geometry("900x700")
        self.root.resizable(False, False)
        
        # Configurar ícone (se existir)
        try:
            self.root.iconbitmap("video_downloader.ico")
        except:
            pass
            
        self.download_path = tk.StringVar(value=str(Path.home() / "Downloads"))
        self.video_url = tk.StringVar()
        self.download_quality = tk.StringVar(value="best")
        self.force_single_video = tk.BooleanVar(value=True)  # FORÇAR APENAS 1 VÍDEO
        self.is_downloading = False
        self.downloaded_files = set()
        self.current_download_url = None
        self.audio_only = tk.BooleanVar(value=False)
        self.audio_format = tk.StringVar(value="mp3")
        self.audio_bitrate = tk.StringVar(value="192k")
        self.subtitles_enabled = tk.BooleanVar(value=False)
        self.embed_subtitles = tk.BooleanVar(value=False)
        self.subtitle_langs = tk.StringVar(value="pt,en")
        self.dark_mode = tk.BooleanVar(value=False)
        self.trim_start = tk.StringVar(value="")
        self.trim_end = tk.StringVar(value="")
        self.remux_enable = tk.BooleanVar(value=False)
        self.remux_container = tk.StringVar(value="mp4")
        self.audio_normalize = tk.BooleanVar(value=False)
        self.lufs_target = tk.StringVar(value="-14")
        self.true_peak = tk.StringVar(value="-1.5")
        self.lra = tk.StringVar(value="11")
        self.fb_hd = tk.BooleanVar(value=True)
        self.fb_live_from_start = tk.BooleanVar(value=True)
        self.fb_use_cookies = tk.BooleanVar(value=False)
        self.fb_cookies_file = tk.StringVar(value="")
        self.ig_photos = tk.BooleanVar(value=True)
        self.ig_videos = tk.BooleanVar(value=True)
        self.ig_profile_mode = tk.BooleanVar(value=False)
        self.ig_delay = tk.IntVar(value=2)
        self.ig_use_cookies = tk.BooleanVar(value=False)
        self.ig_cookies_file = tk.StringVar(value="")
        self.logger = None
        self._init_logging()
        self._settings_path = Path.home() / ".super_baixador_config.json"
        self._cache_path = Path.home() / ".super_baixador_cache.json"
        self.download_cache = set()
        self.load_settings()
        self._load_cache()

        self.setup_ui()
        self.queue = []
        self.queue_running = False
        self.queue_thread = None

    def _is_facebook_url(self, url: str) -> bool:
        try:
            u = (url or "").lower()
            return ("facebook.com" in u) or ("fb.watch" in u)
        except:
            return False

    def _is_instagram_url(self, url: str) -> bool:
        try:
            u = (url or "").lower()
            return "instagram.com" in u
        except:
            return False
        
    def setup_ui(self):
        pal = self._palette(self.dark_mode.get())
        main = ttk.Frame(self.root, padding="16")
        main.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        banner = tk.Frame(main, bg=pal["primary"], padx=16, pady=12)
        banner.grid(row=0, column=0, sticky=(tk.W, tk.E), pady=(0, 12))
        tk.Label(banner, text="🎬 Super Baixador de Vídeos v2.1", font=("Segoe UI", 20, "bold"), fg="white", bg=pal["primary"]).pack(anchor="w")
        tk.Label(banner, text="Anti-duplicado ativo", font=("Segoe UI", 10), fg=pal["primary_fg"], bg=pal["primary"]).pack(anchor="w")

        notebook = ttk.Notebook(main)
        notebook.grid(row=1, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))

        tab_main = ttk.Frame(notebook, padding="10")
        tab_fb = ttk.Frame(notebook, padding="10")
        tab_ig = ttk.Frame(notebook, padding="10")
        tab_queue = ttk.Frame(notebook, padding="10")
        tab_adv = ttk.Frame(notebook, padding="10")
        tab_logs = ttk.Frame(notebook, padding="10")
        notebook.add(tab_main, text="Principal")
        notebook.add(tab_fb, text="Facebook")
        notebook.add(tab_ig, text="Instagram")
        notebook.add(tab_queue, text="Fila")
        notebook.add(tab_adv, text="Avançado")
        notebook.add(tab_logs, text="Logs")

        self._build_tab_main(tab_main)
        self._build_tab_facebook(tab_fb)
        self._build_tab_instagram(tab_ig)
        self._build_tab_queue(tab_queue)
        self._build_tab_advanced(tab_adv)
        self._build_tab_logs(tab_logs, pal)

        progress = ttk.LabelFrame(main, text="📊 Progresso", padding="10")
        progress.grid(row=2, column=0, sticky=(tk.W, tk.E), pady=(12, 8))
        self.progress_bar = ttk.Progressbar(progress, length=700, mode='determinate', style="Accent.Horizontal.TProgressbar")
        self.progress_bar.grid(row=0, column=0, sticky=(tk.W, tk.E), pady=(0, 6))
        self.status_label = ttk.Label(progress, text="🚀 Pronto para download")
        self.status_label.grid(row=1, column=0, sticky=(tk.W))

        stats = ttk.LabelFrame(main, text="📈 Estatísticas", padding="10")
        stats.grid(row=3, column=0, sticky=(tk.W, tk.E), pady=(0, 8))
        self.stats_label = ttk.Label(stats, text="✅ Downloads realizados: 0 | 🛡️ Duplicados bloqueados: 0")
        self.stats_label.grid(row=0, column=0, sticky=tk.W)
        footerf = ttk.Frame(main)
        footerf.grid(row=4, column=0, sticky=(tk.W, tk.E), pady=(8,0))
        footerf.columnconfigure(0, weight=1)
        ttk.Label(footerf, text="DEV ALEKSANDRO ALVES").grid(row=0, column=0, sticky=tk.E)

        main.columnconfigure(0, weight=1)
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        self.download_count = 0
        self.duplicate_blocked = 0
        self._apply_theme()
        self.log_message("🚀 Super Baixador de Vídeos v2.1 iniciado!")
        self.log_message("🛡️ MODO ANTI-DUPLICADO está ATIVADO")
        self.log_message("✅ Você tem controle total sobre os downloads!")

    def _build_tab_main(self, tab):
        url_box = ttk.LabelFrame(tab, text="🔗 URL", padding="10")
        url_box.grid(row=0, column=0, sticky=(tk.W, tk.E))
        ttk.Entry(url_box, textvariable=self.video_url, width=85, font=("Arial", 11)).grid(row=0, column=0, padx=(0, 8))
        ttk.Button(url_box, text="📋 Colar", command=self.paste_url).grid(row=0, column=1)

        opts = ttk.LabelFrame(tab, text="⚙️ Opções", padding="10")
        opts.grid(row=1, column=0, sticky=(tk.W, tk.E), pady=(8, 8))
        ttk.Label(opts, text="🎯 Qualidade:").grid(row=0, column=0, sticky=tk.W)
        ttk.Combobox(opts, textvariable=self.download_quality, values=["best","worst","720p","480p","360p"], state="readonly", width=15).grid(row=0, column=1, padx=(6,16))
        self.single_video_check = ttk.Checkbutton(opts, text="🔒 Apenas 1 vídeo", variable=self.force_single_video)
        self.single_video_check.grid(row=0, column=2)
        ttk.Label(opts, text="📁 Salvar em:").grid(row=1, column=0, sticky=tk.W, pady=(8,0))
        ttk.Entry(opts, textvariable=self.download_path, width=60).grid(row=1, column=1, columnspan=2, padx=(6,8), pady=(8,0))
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

        actions = ttk.Frame(tab)
        actions.grid(row=2, column=0, pady=(4,0))
        self.download_btn = ttk.Button(actions, text="⬇️ BAIXAR VÍDEO", command=self.start_download, style="Accent.TButton")
        self.download_btn.grid(row=0, column=0, padx=6)
        self.download_image_btn = ttk.Button(actions, text="🖼️ BAIXAR IMAGEM", command=self.start_image_download)
        self.download_image_btn.grid(row=0, column=1, padx=6)
        self.info_btn = ttk.Button(actions, text="ℹ️ VER INFORMAÇÕES", command=self.get_video_info)
        self.info_btn.grid(row=0, column=2, padx=6)
        self.clear_btn = ttk.Button(actions, text="🗑️ LIMPAR", command=self.clear_fields)
        self.clear_btn.grid(row=0, column=3, padx=6)

        tab.columnconfigure(0, weight=1)

    def _build_tab_facebook(self, tab):
        box = ttk.LabelFrame(tab, text="📘 Facebook", padding="10")
        box.grid(row=0, column=0, sticky=(tk.W, tk.E))
        ttk.Checkbutton(box, text="Preferir HD", variable=self.fb_hd).grid(row=0, column=0, sticky=tk.W)
        ttk.Checkbutton(box, text="Live do início", variable=self.fb_live_from_start).grid(row=0, column=1, sticky=tk.W)
        ttk.Checkbutton(box, text="Usar cookies", variable=self.fb_use_cookies).grid(row=1, column=0, sticky=tk.W, pady=(8,0))
        ttk.Entry(box, textvariable=self.fb_cookies_file, width=40).grid(row=1, column=1, padx=(6,0), pady=(8,0))
        ttk.Button(box, text="Selecionar cookies", command=self.browse_cookies_file).grid(row=1, column=2, padx=(6,0), pady=(8,0))
        ttk.Button(tab, text="📘 BAIXAR FACEBOOK", command=self.start_download_facebook).grid(row=1, column=0, pady=(12,0))

    def _build_tab_instagram(self, tab):
        box = ttk.LabelFrame(tab, text="📸 Instagram", padding="10")
        box.grid(row=0, column=0, sticky=(tk.W, tk.E))
        ttk.Checkbutton(box, text="Fotos", variable=self.ig_photos).grid(row=0, column=0, sticky=tk.W)
        ttk.Checkbutton(box, text="Vídeos", variable=self.ig_videos).grid(row=0, column=1, sticky=tk.W)
        ttk.Checkbutton(box, text="Perfil completo", variable=self.ig_profile_mode).grid(row=0, column=2, sticky=tk.W)
        ttk.Label(box, text="Delay (s)").grid(row=1, column=0, sticky=tk.E, pady=(8,0))
        ttk.Spinbox(box, from_=0, to=30, textvariable=self.ig_delay, width=6).grid(row=1, column=1, sticky=tk.W, pady=(8,0))
        ttk.Checkbutton(box, text="Usar cookies", variable=self.ig_use_cookies).grid(row=2, column=0, sticky=tk.W, pady=(8,0))
        ttk.Entry(box, textvariable=self.ig_cookies_file, width=40).grid(row=2, column=1, padx=(6,0), pady=(8,0))
        ttk.Button(box, text="Selecionar cookies", command=self.browse_ig_cookies_file).grid(row=2, column=2, padx=(6,0), pady=(8,0))
        ttk.Button(tab, text="📸 BAIXAR INSTAGRAM", command=self.start_download_instagram).grid(row=1, column=0, pady=(12,0))

    def _build_tab_queue(self, tab):
        q = ttk.LabelFrame(tab, text="📜 Fila de Downloads", padding="10")
        q.grid(row=0, column=0, sticky=(tk.W, tk.E))
        self.queue_list = tk.Listbox(q, height=8, width=95)
        self.queue_list.grid(row=0, column=0, columnspan=5, sticky=(tk.W, tk.E))
        q_scroll = ttk.Scrollbar(q, orient=tk.VERTICAL, command=self.queue_list.yview)
        q_scroll.grid(row=0, column=5, sticky=(tk.N, tk.S))
        self.queue_list.config(yscrollcommand=q_scroll.set)
        row2 = ttk.Frame(q)
        row2.grid(row=1, column=0, columnspan=6, sticky=(tk.W, tk.E), pady=(8,0))
        ttk.Button(row2, text="➕ Adicionar URL", command=self.add_to_queue).grid(row=0, column=0, padx=4)
        ttk.Button(row2, text="⬆️ Subir", command=self.move_up).grid(row=0, column=1, padx=4)
        ttk.Button(row2, text="⬇️ Descer", command=self.move_down).grid(row=0, column=2, padx=4)
        ttk.Button(row2, text="🗑️ Remover", command=self.remove_selected).grid(row=0, column=3, padx=4)
        ttk.Button(row2, text="🧹 Limpar", command=self.clear_queue).grid(row=0, column=4, padx=4)
        ttk.Button(row2, text="▶️ Iniciar Fila", command=self.start_queue).grid(row=0, column=5, padx=10)
        ttk.Button(row2, text="⏹️ Parar Fila", command=self.stop_queue).grid(row=0, column=6, padx=4)
        p = ttk.Frame(q)
        p.grid(row=2, column=0, columnspan=6, sticky=(tk.W, tk.E), pady=(8,0))
        self.allow_playlist = tk.BooleanVar(value=False)
        ttk.Checkbutton(p, text="Permitir playlist", variable=self.allow_playlist).grid(row=0, column=0, padx=(0,10))
        ttk.Label(p, text="Limite itens:").grid(row=0, column=1)
        self.playlist_limit = tk.IntVar(value=5)
        self.playlist_limit_spin = ttk.Spinbox(p, from_=1, to=999, textvariable=self.playlist_limit, width=6)
        self.playlist_limit_spin.grid(row=0, column=2, padx=(4,10))

    def _build_tab_advanced(self, tab):
        adv = ttk.LabelFrame(tab, text="Pós-processamento", padding="10")
        adv.grid(row=0, column=0, sticky=(tk.W, tk.E))
        ttk.Label(adv, text="✂️ Início (HH:MM:SS)").grid(row=0, column=0, sticky=tk.W)
        ttk.Entry(adv, textvariable=self.trim_start, width=10).grid(row=0, column=1, padx=(6,16))
        ttk.Label(adv, text="Fim (HH:MM:SS)").grid(row=0, column=2, sticky=tk.W)
        ttk.Entry(adv, textvariable=self.trim_end, width=10).grid(row=0, column=3, padx=(6,0))
        ttk.Checkbutton(adv, text="Remux para", variable=self.remux_enable).grid(row=1, column=0, sticky=tk.W, pady=(8,0))
        ttk.Combobox(adv, textvariable=self.remux_container, values=["mp4","mkv","webm","mov"], state="readonly", width=6).grid(row=1, column=1, pady=(8,0))
        ttk.Checkbutton(adv, text="Normalizar áudio (áudio-only)", variable=self.audio_normalize).grid(row=1, column=2, sticky=tk.W, pady=(8,0))
        ttk.Label(adv, text="LUFS").grid(row=1, column=3, sticky=tk.E, pady=(8,0))
        ttk.Entry(adv, textvariable=self.lufs_target, width=5).grid(row=1, column=4, sticky=tk.W, pady=(8,0))

        app = ttk.LabelFrame(tab, text="Aplicativo", padding="10")
        app.grid(row=1, column=0, sticky=(tk.W, tk.E), pady=(8,0))
        ttk.Checkbutton(app, text="🌓 Modo escuro", variable=self.dark_mode, command=self.toggle_dark_mode).grid(row=0, column=0, sticky=tk.W)

    def _build_tab_logs(self, tab, pal):
        alert = ttk.LabelFrame(tab, text="🚨 Proteção", padding="10")
        alert.grid(row=0, column=0, sticky=(tk.W, tk.E))
        txt = tk.Text(alert, height=4, width=85, wrap=tk.WORD, font=("Arial", 9), bg=pal["panel"], fg=pal["text"]) 
        txt.grid(row=0, column=0, sticky=(tk.W, tk.E))
        txt.insert(tk.END, "🔒 MODO ANTI-DUPLICADO ATIVADO!\n\n✅ Apenas 1 vídeo por vez (exceto se habilitar playlist)\n🛡️ Evita baixas em massa não intencionais\n🎯 Controle total sobre o que baixar")
        txt.config(state=tk.DISABLED)
        log = ttk.LabelFrame(tab, text="📝 Log", padding="10")
        log.grid(row=1, column=0, sticky=(tk.W, tk.E, tk.N, tk.S), pady=(8,0))
        self.log_text = tk.Text(log, height=12, width=95, wrap=tk.WORD, font=("Consolas", 9), bg=pal["panel"], fg=pal["text"])
        self.log_text.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        sb = ttk.Scrollbar(log, orient=tk.VERTICAL, command=self.log_text.yview)
        sb.grid(row=0, column=1, sticky=(tk.N, tk.S))
        self.log_text.config(yscrollcommand=sb.set)

    def paste_url(self):
        try:
            url = self.root.clipboard_get()
            self.video_url.set(url)
            self.log_message(f"📋 URL colada: {url[:60]}...")
        except:
            self.log_message("❌ Não foi possível acessar a área de transferência")
            
    def browse_path(self):
        path = filedialog.askdirectory(initialdir=self.download_path.get())
        if path:
            self.download_path.set(path)
            self.log_message(f"📁 Pasta de destino alterada: {path}")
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
            self.log_message(f"❌ Não foi possível abrir a pasta: {str(e)}")
    
    def toggle_dark_mode(self):
        self.save_settings()
        self._apply_theme()

    def browse_cookies_file(self):
        try:
            path = filedialog.askopenfilename(title="Selecionar arquivo de cookies", filetypes=[("Cookies txt", "*.txt"), ("Todos", "*.*")])
            if path:
                self.fb_cookies_file.set(path)
                self.save_settings()
                self.log_message(f"🍪 Cookies selecionados: {path}")
        except Exception as e:
            self.log_message(f"❌ Erro ao selecionar cookies: {str(e)}")

    def browse_ig_cookies_file(self):
        try:
            path = filedialog.askopenfilename(title="Selecionar cookies Instagram", filetypes=[("Cookies txt", "*.txt"), ("Todos", "*.*")])
            if path:
                self.ig_cookies_file.set(path)
                self.save_settings()
                self.log_message(f"🍪 Cookies Instagram selecionados: {path}")
        except Exception as e:
            self.log_message(f"❌ Erro ao selecionar cookies Instagram: {str(e)}")
            
    def clear_fields(self):
        self.video_url.set("")
        self.status_label.config(text="🚀 Pronto para download")
        self.progress_bar.config(value=0)
        self.log_text.delete(1.0, tk.END)
        self.log_message("🗑️ Campos limpos. Pronto para novo download.")
        self.log_message("🛡️ MODO ANTI-DUPLICADO continua ativado!")
        
    def log_message(self, message):
        timestamp = ""
        try:
            import datetime
            timestamp = datetime.datetime.now().strftime("[%H:%M:%S] ")
        except:
            pass
        
        self.log_text.insert(tk.END, f"{timestamp}{message}\n")
        self.log_text.see(tk.END)
        self.root.update_idletasks()
        try:
            if self.logger:
                self.logger.info(message)
        except:
            pass
        
    def extract_single_video_url(self, url):
        """
        MÉTODO CRÍTICO: Extrai apenas um vídeo da URL, mesmo que seja playlist
        """
        self.log_message("🔍 Analisando URL para garantir apenas 1 vídeo...")
        
        try:
            # Para sites de playlist, tentar extrair apenas o primeiro vídeo
            if "erome.com" in url.lower():
                self.log_message("🎯 Site Erome detectado - Aplicando proteção especial")
                # Para Erome, modificar a URL para pegar apenas o primeiro vídeo
                if "/a/" in url:
                    # Manter a URL original mas forçar apenas 1 download
                    return url, True
                    
            return url, False
            
        except Exception as e:
            self.log_message(f"⚠️ Erro ao analisar URL: {str(e)}")
            return url, False
            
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
                self.status_label.config(text=f"⬇️ Baixando... {percent:.1f}% {size_str}{speed_str}{eta_str}")
            else:
                self.status_label.config(text=f"⬇️ Baixando... {size_str}{speed_str}{eta_str}")
        
        elif d['status'] == 'finished':
            self.progress_bar.config(value=100)
            self.status_label.config(text="✅ Download concluído!")
            self.log_message("🎉 Download finalizado com sucesso!")
            
    def get_video_info(self):
        url = self.video_url.get().strip()
        if not url:
            messagebox.showwarning("⚠️ Aviso", "Por favor, insira uma URL de vídeo")
            return
            
        def get_info():
            try:
                self.log_message(f"🔍 Obtendo informações do vídeo: {url}")
                
                ydl_opts = {
                    'quiet': True,
                    'no_warnings': True,
                    'playlist_items': '1' if self.force_single_video.get() else None,  # 🔒 CRÍTICO: Apenas 1 vídeo!
                }
                
                with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                    info = ydl.extract_info(url, download=False, process=False)  # process=False para mais rapidez
                    
                # Detectar se é playlist
                is_playlist = info.get('_type') == 'playlist' or 'entries' in info
                entries = info.get('entries', [])
                
                playlist_info = ""
                if is_playlist and entries:
                    playlist_info = f"""
📝 TIPO: PLAYLIST
📊 Vídeos na playlist: {len(entries)}
🛡️ MODO ANTI-DUPLICADO: {'ATIVADO - Apenas 1 vídeo será baixado' if self.force_single_video.get() else 'DESATIVADO'}
"""
                else:
                    playlist_info = f"""
📝 TIPO: VÍDEO ÚNICO
✅ Este é um vídeo individual
"""
                
                info_text = f"""
🎬 Título: {info.get('title', 'Desconhecido')}
⏱️ Duração: {info.get('duration_string', 'Desconhecida')}
👁️ Visualizações: {info.get('view_count', 0):,}
📺 Canal/Autor: {info.get('uploader', 'Desconhecido')}
{playlist_info}
"""
                
                self.log_message("=" * 60)
                self.log_message("📋 INFORMAÇÕES DETALHADAS DO VÍDEO")
                self.log_message("=" * 60)
                self.log_message(info_text)
                
                # Alerta especial para playlists
                if is_playlist and len(entries) > 1 and self.force_single_video.get():
                    self.log_message("🛡️ PROTEÇÃO ATIVA: Apenas 1 vídeo será baixado mesmo com playlist!")
                    
            except Exception as e:
                error_msg = str(e)
                self.log_message(f"❌ Erro ao obter informações: {error_msg}")
                messagebox.showerror("❌ Erro", f"Erro ao obter informações: {error_msg}")
        
        threading.Thread(target=get_info, daemon=True).start()
        
    def start_download(self):
        if self.is_downloading:
            messagebox.showwarning("⚠️ Aviso", "Um download já está em andamento")
            return
            
        url = self.video_url.get().strip()
        if not url:
            messagebox.showwarning("⚠️ Aviso", "Por favor, insira uma URL de vídeo")
            return
            
        save_path = self.download_path.get()
        if not save_path:
            messagebox.showwarning("⚠️ Aviso", "Por favor, selecione um diretório para salvar")
            return
            
        # Criar diretório se não existir
        os.makedirs(save_path, exist_ok=True)
        
        self.is_downloading = True
        self.download_btn.config(state="disabled")
        self.progress_bar.config(value=0)
        self.status_label.config(text="🔄 Preparando download...")
        self.current_download_url = url
        self.save_settings()
        
        def download():
            try:
                allow_pl = self.allow_playlist.get()
                playlist_items = None
                if allow_pl:
                    n = max(1, int(self.playlist_limit.get() or 1))
                    playlist_items = f"1-{n}"
                elif self.force_single_video.get():
                    playlist_items = '1'
                
                self.log_message("=" * 70)
                self.log_message("🚀 INICIANDO DOWNLOAD")
                self.log_message("=" * 70)
                self.log_message(f"🔗 URL: {url}")
                self.log_message(f"📁 Pasta: {save_path}")
                self.log_message(f"🎯 Qualidade: {self.download_quality.get()}")
                self.log_message(f"🛡️ FORÇAR 1 VÍDEO: {'SIM' if (self.force_single_video.get() and not allow_pl) else 'NÃO'}")
                self.log_message(f"📋 Playlist Items: {playlist_items}")
                
                ydl_opts = {
                    'outtmpl': os.path.join(save_path, '%(title)s.%(ext)s'),
                    'format': self.download_quality.get(),
                    'progress_hooks': [self.progress_hook],
                    'noplaylist': not allow_pl,
                    'playlist_items': playlist_items,
                    'ignoreerrors': True,
                    'no_warnings': False,
                    'extract_flat': False,
                    'max_downloads': 1 if not allow_pl else None,
                    'retries': 10,
                    'fragment_retries': 10,
                    'continuedl': True,
                    'concurrent_fragment_downloads': 1,
                }
                
                # Configurações específicas por qualidade
                if self.download_quality.get() == "720p":
                    ydl_opts['format'] = 'best[height<=720]'
                elif self.download_quality.get() == "480p":
                    ydl_opts['format'] = 'best[height<=480]'
                elif self.download_quality.get() == "360p":
                    ydl_opts['format'] = 'best[height<=360]'

                if self.subtitles_enabled.get():
                    langs = [l.strip() for l in self.subtitle_langs.get().split(',') if l.strip()]
                    if langs:
                        ydl_opts['writesubtitles'] = True
                        ydl_opts['subtitleslangs'] = langs
                        ydl_opts['subtitlesformat'] = 'best'
                        if self.embed_subtitles.get():
                            ydl_opts['embedsubtitles'] = True

                postprocessors = []
                pp_args = []
                # Recorte por tempo (aplicado em pós-processamento)
                if self.trim_start.get().strip():
                    pp_args += ['-ss', self.trim_start.get().strip()]
                if self.trim_end.get().strip():
                    pp_args += ['-to', self.trim_end.get().strip()]

                if self.audio_only.get():
                    fmt = self.audio_format.get().lower()
                    abr = self.audio_bitrate.get().lower()
                    ydl_opts['format'] = 'bestaudio/best'
                    ydl_opts['prefer_ffmpeg'] = True
                    postprocessors.append({
                        'key': 'FFmpegExtractAudio',
                        'preferredcodec': fmt,
                        'preferredquality': re.sub('[^0-9]', '', abr) or '192',
                    })
                    if self.audio_normalize.get():
                        try:
                            target = float(self.lufs_target.get())
                            tp = float(self.true_peak.get())
                            lra = float(self.lra.get())
                            pp_args += ['-af', f'loudnorm=I={target}:TP={tp}:LRA={lra}']
                        except:
                            pass
                    if not self._has_ffmpeg():
                        self.root.after(0, lambda: messagebox.showwarning("FFmpeg", "FFmpeg não encontrado. Instale o FFmpeg para extração de áudio e legendas embutidas."))

                # Remux de contêiner (vídeo)
                if self.remux_enable.get():
                    postprocessors.append({
                        'key': 'FFmpegVideoRemuxer',
                        'preferedformat': self.remux_container.get().lower(),
                    })

                if postprocessors:
                    ydl_opts['postprocessors'] = postprocessors
                if pp_args:
                    ydl_opts['postprocessor_args'] = pp_args

                if self._is_facebook_url(url):
                    extractor_args = {}
                    if self.fb_hd.get():
                        extractor_args['facebook'] = {'hd': ['1']}
                    if extractor_args:
                        ydl_opts['extractor_args'] = extractor_args
                    if self.fb_live_from_start.get():
                        ydl_opts['live_from_start'] = True
                    if self.fb_use_cookies.get() and self.fb_cookies_file.get().strip():
                        ydl_opts['cookiefile'] = self.fb_cookies_file.get().strip()

                self.log_message("⏳ Iniciando download com yt-dlp...")
                
                with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                    if not allow_pl:
                        ydl.params['max_downloads'] = 1
                    ydl.download([url])
                    
                self.download_count += 1
                self.update_stats()
                self.log_message("🎉 DOWNLOAD CONCLUÍDO COM SUCESSO!")
                self.log_message("🛡️ Proteção anti-duplicado funcionou perfeitamente!")
                
                # Notificação de sucesso
                self.root.after(0, lambda: messagebox.showinfo("🎉 SUCESSO!", 
                    "Download concluído com sucesso!\n\n"
                    "🛡️ Proteção anti-duplicado ativa - apenas 1 vídeo foi baixado!"))
                
            except yt_dlp.DownloadError as e:
                if "Max downloads reached" in str(e):
                    self.log_message("✅ Proteção funcionando: Limite de downloads atingido (1 vídeo)")
                else:
                    raise e
            except Exception as e:
                error_msg = str(e)
                self.log_message(f"❌ Erro no download: {error_msg}")
                self.root.after(0, lambda: messagebox.showerror("❌ Erro", f"Erro no download: {error_msg}"))
                
            finally:
                self.is_downloading = False
                self.download_btn.config(state="normal")
                self.root.after(0, self.reset_ui)
        
        threading.Thread(target=download, daemon=True).start()

    def start_image_download(self):
        if self.is_downloading:
            messagebox.showwarning("⚠️ Aviso", "Um download já está em andamento")
            return
        url = self.video_url.get().strip()
        if not url:
            messagebox.showwarning("⚠️ Aviso", "Por favor, insira uma URL de imagem")
            return
        save_path = self.download_path.get()
        if not save_path:
            messagebox.showwarning("⚠️ Aviso", "Por favor, selecione um diretório para salvar")
            return
        os.makedirs(save_path, exist_ok=True)
        self.is_downloading = True
        self.download_btn.config(state="disabled")
        self.download_image_btn.config(state="disabled")
        self.progress_bar.config(value=0)
        self.status_label.config(text="🔄 Preparando download...")
        self.current_download_url = url
        self.save_settings()

        def image_download():
            try:
                headers = {"User-Agent": "Mozilla/5.0"}
                head = None
                try:
                    head = requests.head(url, allow_redirects=True, timeout=10, headers=headers)
                except Exception as e:
                    head = None
                content_type = (head.headers.get('content-type') if head else None) or ''
                is_image = content_type.startswith('image/') or re.search(r"\.(jpg|jpeg|png|gif|webp|bmp|svg)(\?.*)?$", url, re.I)
                if not is_image:
                    self.log_message("⚠️ A URL não parece ser de uma imagem. Tentando mesmo assim...")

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
                        if content_type.startswith('image/'):
                            ext = '.' + content_type.split('/')[-1].split(';')[0]
                        base = base + ext
                    filename = base

                fullpath = os.path.join(save_path, filename)
                root_name, ext = os.path.splitext(fullpath)
                i = 1
                while os.path.exists(fullpath):
                    fullpath = f"{root_name} ({i}){ext}"
                    i += 1

                self.log_message("⏳ Iniciando download de imagem...")
                with requests.get(url, stream=True, timeout=30, headers=headers) as r:
                    r.raise_for_status()
                    total = int(r.headers.get('content-length') or 0)
                    downloaded = 0
                    chunk_size = 64 * 1024
                    t0 = time.time()
                    with open(fullpath, 'wb') as f:
                        for chunk in r.iter_content(chunk_size=chunk_size):
                            if not chunk:
                                continue
                            f.write(chunk)
                            downloaded += len(chunk)
                            percent = (downloaded / total) * 100 if total else 0
                            if total:
                                self.progress_bar.config(value=max(0, min(100, percent)))
                            elapsed = max(1e-6, time.time() - t0)
                            speed = downloaded / elapsed
                            size_str = f"{downloaded/(1024*1024):.1f}MB"
                            if total:
                                size_str += f"/{total/(1024*1024):.1f}MB"
                            speed_str = f" | {speed/1024:.0f} KB/s" if speed else ""
                            self.status_label.config(text=f"🖼️ Baixando imagem... {percent:.1f}% {size_str}{speed_str}" if total else f"🖼️ Baixando imagem... {size_str}{speed_str}")
                            self.root.update_idletasks()

                self.download_count += 1
                self.update_stats()
                self.progress_bar.config(value=100)
                self.status_label.config(text="✅ Imagem baixada!")
                self.log_message(f"🎉 Imagem salva em: {fullpath}")
                self.root.after(0, lambda: messagebox.showinfo("Sucesso", "Imagem baixada com sucesso!"))
            except Exception as e:
                error_msg = str(e)
                self.log_message(f"❌ Erro ao baixar imagem: {error_msg}")
                self.root.after(0, lambda: messagebox.showerror("Erro", f"Erro ao baixar imagem: {error_msg}"))
            finally:
                self.is_downloading = False
                self.download_btn.config(state="normal")
                self.download_image_btn.config(state="normal")
                self.root.after(0, self.reset_ui)

        threading.Thread(target=image_download, daemon=True).start()

    def start_download_facebook(self):
        url = self.video_url.get().strip()
        if not url:
            messagebox.showwarning("⚠️ Aviso", "Insira a URL do Facebook")
            return
        if not self._is_facebook_url(url):
            self.log_message("ℹ️ URL não parece do Facebook. Prosseguindo com download padrão.")
        self.start_download()

    def start_download_instagram(self):
        if self.is_downloading:
            messagebox.showwarning("⚠️ Aviso", "Um download já está em andamento")
            return
        url = self.video_url.get().strip()
        if not url:
            messagebox.showwarning("⚠️ Aviso", "Insira a URL do Instagram (post ou perfil)")
            return
        if not self._is_instagram_url(url):
            messagebox.showwarning("⚠️ Aviso", "A URL não parece do Instagram")
            return
        save_path = self.download_path.get()
        if not save_path:
            messagebox.showwarning("⚠️ Aviso", "Selecione um diretório para salvar")
            return
        os.makedirs(save_path, exist_ok=True)
        self.is_downloading = True
        self.ig_btn.config(state="disabled")
        self.progress_bar.config(value=0)
        self.status_label.config(text="🔄 Preparando Instagram...")
        threading.Thread(target=self._instagram_worker, args=(url, save_path), daemon=True).start()

    def _instagram_worker(self, url, save_path):
        report = {"started_at": time.time(), "items": []}
        try:
            ydl_base = {
                'quiet': True,
                'no_warnings': False,
                'continuedl': True,
                'progress_hooks': [self.progress_hook],
                'retries': 10,
                'fragment_retries': 10,
                'concurrent_fragment_downloads': 1,
                'writeinfojson': True,
            }
            if self.ig_use_cookies.get() and self.ig_cookies_file.get().strip():
                ydl_base['cookiefile'] = self.ig_cookies_file.get().strip()

            with yt_dlp.YoutubeDL(ydl_base) as ydl:
                info = ydl.extract_info(url, download=False, process=False)

            entries = []
            if info.get('_type') == 'playlist' and 'entries' in info:
                entries = info['entries']
            else:
                entries = [info]

            # Se modo perfil completo estiver ativo mas a URL for de perfil, forçar expandir entradas
            if self.ig_profile_mode.get() and entries and entries[0].get('_type') == 'url' and 'instagram.com' in entries[0].get('url',''):
                pass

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
                    if is_video and not self.ig_videos.get():
                        done += 1
                        continue
                    if is_photo and not self.ig_photos.get():
                        done += 1
                        continue

                    user_dir = os.path.join(save_path, uploader)
                    os.makedirs(user_dir, exist_ok=True)
                    outtmpl = os.path.join(user_dir, '%(upload_date)s_%(uploader)s.%(ext)s')
                    ydl_opts = dict(ydl_base)
                    ydl_opts['outtmpl'] = outtmpl
                    ydl_opts['format'] = 'best/bestvideo+bestaudio' if is_video else 'b'
                    # Cache/duplicatas
                    cache_key = item.get('id') or (item.get('webpage_url') or '')
                    if cache_key and cache_key in self.download_cache:
                        self.log_message(f"🟡 Já baixado (cache): {cache_key}")
                        report['items'].append({"url": item.get('webpage_url'), "status": "skipped-cached"})
                        done += 1
                        self.progress_bar.config(value=(done/total)*100 if total else 0)
                        continue

                    self.log_message(f"⬇️ Instagram: {item.get('webpage_url') or entry.get('url')}")
                    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                        ydl.download([item.get('webpage_url') or entry.get('url') or url])

                    self.download_cache.add(cache_key)
                    self._save_cache()
                    self.download_count += 1
                    self.update_stats()
                    report['items'].append({
                        "url": item.get('webpage_url'),
                        "status": "ok",
                        "uploader": uploader,
                        "upload_date": upload_date,
                        "ext": ext,
                        "title": item.get('title'),
                    })
                except yt_dlp.DownloadError as e:
                    msg = str(e)
                    if 'login' in msg or 'private' in msg.lower():
                        self.log_message("🔒 Conteúdo privado ou requer login.")
                    else:
                        self.log_message(f"❌ Erro Instagram: {msg}")
                    report['items'].append({"url": entry.get('url'), "status": "error", "error": msg})
                except Exception as e:
                    msg = str(e)
                    self.log_message(f"❌ Erro Instagram: {msg}")
                    report['items'].append({"url": entry.get('url'), "status": "error", "error": msg})
                finally:
                    done += 1
                    self.progress_bar.config(value=(done/total)*100 if total else 0)
                    self.status_label.config(text=f"📸 Instagram: {done}/{total}")
                    delay = max(0, int(self.ig_delay.get() or 0))
                    if delay:
                        time.sleep(delay)

            # Salvar relatório JSON na pasta base
            ts = int(time.time())
            report['finished_at'] = ts
            try:
                report_path = os.path.join(save_path, f"instagram_report_{ts}.json")
                Path(report_path).write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
                self.log_message(f"📝 Relatório salvo em: {report_path}")
            except Exception as e:
                self.log_message(f"⚠️ Falha ao salvar relatório: {e}")
        finally:
            self.is_downloading = False
            self.ig_btn.config(state="normal")
            self.reset_ui()
        
    def update_stats(self):
        """Atualiza as estatísticas na interface"""
        self.stats_label.config(text=f"✅ Downloads realizados: {self.download_count} | 🛡️ Duplicados bloqueados: {self.duplicate_blocked}")
        
    def reset_ui(self):
        self.progress_bar.config(value=0)
        self.status_label.config(text="🚀 Pronto para download")
        self.log_message("🔄 Interface resetada. Pronto para novo download.")
        self.log_message("🛡️ Proteção anti-duplicado continua ativa!")

    def _init_logging(self):
        try:
            logs_dir = Path.home() / ".super_baixador_logs"
            logs_dir.mkdir(parents=True, exist_ok=True)
            log_file = logs_dir / "app.log"
            logger = logging.getLogger("super_baixador")
            logger.setLevel(logging.INFO)
            handler = RotatingFileHandler(str(log_file), maxBytes=1_000_000, backupCount=3, encoding="utf-8")
            formatter = logging.Formatter("%(asctime)s %(levelname)s %(message)s")
            handler.setFormatter(formatter)
            if not logger.handlers:
                logger.addHandler(handler)
            self.logger = logger
        except:
            self.logger = None

    def _has_ffmpeg(self):
        try:
            return bool(shutil.which("ffmpeg"))
        except:
            return False

    def _palette(self, dark):
        if dark:
            return {
                "bg": "#1e1e1e",
                "panel": "#2a2a2a",
                "text": "#e6e6e6",
                "subtext": "#bbbbbb",
                "primary": "#FF6B35",
                "primary_fg": "#ffd9cc",
                "accent": "#F7931E",
                "border": "#3a3a3a",
            }
        else:
            return {
                "bg": "#ffffff",
                "panel": "#f6f6f8",
                "text": "#202124",
                "subtext": "#5f6368",
                "primary": "#FF6B35",
                "primary_fg": "#ffe6dd",
                "accent": "#F7931E",
                "border": "#e0e0e0",
            }

    def _apply_theme(self):
        try:
            style = ttk.Style()
            try:
                style.theme_use('clam')
            except:
                pass
            pal = self._palette(self.dark_mode.get())
            self.root.configure(bg=pal["bg"])
            style.configure('TFrame', background=pal["bg"])
            style.configure('TLabelframe', background=pal["bg"], foreground=pal["text"], bordercolor=pal["border"])
            style.configure('TLabelframe.Label', background=pal["bg"], foreground=pal["text"])
            style.configure('TLabel', background=pal["bg"], foreground=pal["text"])
            style.configure('TCheckbutton', background=pal["bg"], foreground=pal["text"])
            style.configure('TEntry', fieldbackground=pal["panel"], foreground=pal["text"], bordercolor=pal["border"])
            style.configure('TCombobox', fieldbackground=pal["panel"], foreground=pal["text"], background=pal["panel"], bordercolor=pal["border"])
            style.configure('TButton', background=pal["panel"], foreground=pal["text"])
            style.configure('Accent.TButton', background=pal["primary"], foreground='white')
            style.map('Accent.TButton', background=[('active', pal["accent"]), ('pressed', pal["accent"])])
            style.configure('Accent.Horizontal.TProgressbar', troughcolor=pal["panel"], background=pal["primary"], bordercolor=pal["border"])
        except:
            pass

    def load_settings(self):
        try:
            if self._settings_path.exists():
                data = json.loads(self._settings_path.read_text(encoding="utf-8"))
                self.download_path.set(data.get("download_path", self.download_path.get()))
                self.download_quality.set(data.get("download_quality", self.download_quality.get()))
                self.force_single_video.set(bool(data.get("force_single_video", True)))
                self.audio_only.set(bool(data.get("audio_only", False)))
                self.audio_format.set(data.get("audio_format", self.audio_format.get()))
                self.audio_bitrate.set(data.get("audio_bitrate", self.audio_bitrate.get()))
                self.subtitles_enabled.set(bool(data.get("subtitles_enabled", False)))
                self.embed_subtitles.set(bool(data.get("embed_subtitles", False)))
                self.subtitle_langs.set(data.get("subtitle_langs", self.subtitle_langs.get()))
                self.dark_mode.set(bool(data.get("dark_mode", False)))
                self.trim_start.set(data.get("trim_start", ""))
                self.trim_end.set(data.get("trim_end", ""))
                self.remux_enable.set(bool(data.get("remux_enable", False)))
                self.remux_container.set(data.get("remux_container", self.remux_container.get()))
                self.audio_normalize.set(bool(data.get("audio_normalize", False)))
                self.lufs_target.set(data.get("lufs_target", self.lufs_target.get()))
                self.true_peak.set(data.get("true_peak", self.true_peak.get()))
                self.lra.set(data.get("lra", self.lra.get()))
                self.fb_hd.set(bool(data.get("fb_hd", True)))
                self.fb_live_from_start.set(bool(data.get("fb_live_from_start", True)))
                self.fb_use_cookies.set(bool(data.get("fb_use_cookies", False)))
                self.fb_cookies_file.set(data.get("fb_cookies_file", self.fb_cookies_file.get()))
                self.ig_photos.set(bool(data.get("ig_photos", True)))
                self.ig_videos.set(bool(data.get("ig_videos", True)))
                self.ig_profile_mode.set(bool(data.get("ig_profile_mode", False)))
                self.ig_delay.set(int(data.get("ig_delay", self.ig_delay.get())))
                self.ig_use_cookies.set(bool(data.get("ig_use_cookies", False)))
                self.ig_cookies_file.set(data.get("ig_cookies_file", self.ig_cookies_file.get()))
        except:
            pass

    def save_settings(self):
        try:
            data = {
                "download_path": self.download_path.get(),
                "download_quality": self.download_quality.get(),
                "force_single_video": self.force_single_video.get(),
                "audio_only": self.audio_only.get(),
                "audio_format": self.audio_format.get(),
                "audio_bitrate": self.audio_bitrate.get(),
                "subtitles_enabled": self.subtitles_enabled.get(),
                "embed_subtitles": self.embed_subtitles.get(),
                "subtitle_langs": self.subtitle_langs.get(),
                "dark_mode": self.dark_mode.get(),
                "trim_start": self.trim_start.get(),
                "trim_end": self.trim_end.get(),
                "remux_enable": self.remux_enable.get(),
                "remux_container": self.remux_container.get(),
                "audio_normalize": self.audio_normalize.get(),
                "lufs_target": self.lufs_target.get(),
                "true_peak": self.true_peak.get(),
                "lra": self.lra.get(),
                "fb_hd": self.fb_hd.get(),
                "fb_live_from_start": self.fb_live_from_start.get(),
                "fb_use_cookies": self.fb_use_cookies.get(),
                "fb_cookies_file": self.fb_cookies_file.get(),
                "ig_photos": self.ig_photos.get(),
                "ig_videos": self.ig_videos.get(),
                "ig_profile_mode": self.ig_profile_mode.get(),
                "ig_delay": int(self.ig_delay.get()),
                "ig_use_cookies": self.ig_use_cookies.get(),
                "ig_cookies_file": self.ig_cookies_file.get(),
            }
            self._settings_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        except:
            pass

    def _load_cache(self):
        try:
            if self._cache_path.exists():
                data = json.loads(self._cache_path.read_text(encoding="utf-8"))
                items = data.get("downloaded", [])
                self.download_cache = set(items)
        except:
            self.download_cache = set()

    def _save_cache(self):
        try:
            data = {"downloaded": sorted(self.download_cache)}
            self._cache_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        except:
            pass

    # ====== Fila de downloads ======
    def _refresh_queue_view(self):
        try:
            self.queue_list.delete(0, tk.END)
            for i, item in enumerate(self.queue, start=1):
                self.queue_list.insert(tk.END, f"{i}. {item}")
        except:
            pass

    def add_to_queue(self):
        url = self.video_url.get().strip()
        if not url:
            messagebox.showwarning("⚠️ Aviso", "Informe uma URL para adicionar à fila")
            return
        self.queue.append(url)
        self._refresh_queue_view()
        self.log_message(f"➕ Adicionado à fila: {url}")

    def remove_selected(self):
        sel = list(self.queue_list.curselection())
        if not sel:
            return
        for idx in reversed(sel):
            try:
                self.log_message(f"🗑️ Removido da fila: {self.queue[idx]}")
                del self.queue[idx]
            except:
                pass
        self._refresh_queue_view()

    def move_up(self):
        sel = list(self.queue_list.curselection())
        if not sel:
            return
        for idx in sel:
            if idx > 0:
                self.queue[idx-1], self.queue[idx] = self.queue[idx], self.queue[idx-1]
        self._refresh_queue_view()
        for idx in [i-1 for i in sel if i>0]:
            self.queue_list.selection_set(idx)

    def move_down(self):
        sel = list(self.queue_list.curselection())
        if not sel:
            return
        for idx in reversed(sel):
            if idx < len(self.queue)-1:
                self.queue[idx+1], self.queue[idx] = self.queue[idx], self.queue[idx+1]
        self._refresh_queue_view()
        for idx in [i+1 for i in sel if i < len(self.queue)-1]:
            self.queue_list.selection_set(idx)

    def clear_queue(self):
        self.queue.clear()
        self._refresh_queue_view()
        self.log_message("🧹 Fila limpa")

    def start_queue(self):
        if self.queue_running:
            messagebox.showinfo("Fila", "A fila já está em execução")
            return
        if not self.queue:
            messagebox.showwarning("Fila", "Nenhum item na fila")
            return
        if self.is_downloading:
            messagebox.showwarning("Fila", "Aguarde o download atual finalizar")
            return
        self.queue_running = True
        self.queue_thread = threading.Thread(target=self._queue_worker, daemon=True)
        self.queue_thread.start()
        self.log_message("▶️ Fila iniciada")

    def stop_queue(self):
        if self.queue_running:
            self.queue_running = False
            self.log_message("⏹️ Fila será interrompida após o item atual")

    def _queue_worker(self):
        while self.queue_running and self.queue:
            url = self.queue.pop(0)
            self._refresh_queue_view()
            self.video_url.set(url)
            self.root.after(0, lambda: self.status_label.config(text="▶️ Processando item da fila"))
            self._perform_download(url)
            if not self.queue_running:
                break
        self.queue_running = False
        self.root.after(0, lambda: self.status_label.config(text="✅ Fila finalizada"))

    def _perform_download(self, url):
        save_path = self.download_path.get()
        os.makedirs(save_path, exist_ok=True)
        self.is_downloading = True
        try:
            allow_pl = self.allow_playlist.get()
            playlist_items = None
            if allow_pl:
                n = max(1, int(self.playlist_limit.get() or 1))
                playlist_items = f"1-{n}"
            elif self.force_single_video.get():
                playlist_items = '1'

            ydl_opts = {
                'outtmpl': os.path.join(save_path, '%(title)s.%(ext)s'),
                'format': self.download_quality.get(),
                'progress_hooks': [self.progress_hook],
                'noplaylist': not allow_pl,
                'playlist_items': playlist_items,
                'ignoreerrors': True,
                'no_warnings': False,
                'extract_flat': False,
                'max_downloads': 1 if not allow_pl else None,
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

            if self.subtitles_enabled.get():
                langs = [l.strip() for l in self.subtitle_langs.get().split(',') if l.strip()]
                if langs:
                    ydl_opts['writesubtitles'] = True
                    ydl_opts['subtitleslangs'] = langs
                    ydl_opts['subtitlesformat'] = 'best'
                    if self.embed_subtitles.get():
                        ydl_opts['embedsubtitles'] = True

            postprocessors = []
            pp_args = []
            if self.trim_start.get().strip():
                pp_args += ['-ss', self.trim_start.get().strip()]
            if self.trim_end.get().strip():
                pp_args += ['-to', self.trim_end.get().strip()]

            if self.audio_only.get():
                fmt = self.audio_format.get().lower()
                abr = self.audio_bitrate.get().lower()
                ydl_opts['format'] = 'bestaudio/best'
                ydl_opts['prefer_ffmpeg'] = True
                postprocessors.append({
                    'key': 'FFmpegExtractAudio',
                    'preferredcodec': fmt,
                    'preferredquality': re.sub('[^0-9]', '', abr) or '192',
                })
                if self.audio_normalize.get():
                    try:
                        target = float(self.lufs_target.get())
                        tp = float(self.true_peak.get())
                        lra = float(self.lra.get())
                        pp_args += ['-af', f'loudnorm=I={target}:TP={tp}:LRA={lra}']
                    except:
                        pass
                if not self._has_ffmpeg():
                    self.root.after(0, lambda: messagebox.showwarning("FFmpeg", "FFmpeg não encontrado. Instale o FFmpeg para extração de áudio e legendas embutidas."))

            if self.remux_enable.get():
                postprocessors.append({
                    'key': 'FFmpegVideoRemuxer',
                    'preferedformat': self.remux_container.get().lower(),
                })

            if postprocessors:
                ydl_opts['postprocessors'] = postprocessors
            if pp_args:
                ydl_opts['postprocessor_args'] = pp_args

            if self._is_facebook_url(url):
                extractor_args = {}
                if self.fb_hd.get():
                    extractor_args['facebook'] = {'hd': ['1']}
                if extractor_args:
                    ydl_opts['extractor_args'] = extractor_args
                if self.fb_live_from_start.get():
                    ydl_opts['live_from_start'] = True
                if self.fb_use_cookies.get() and self.fb_cookies_file.get().strip():
                    ydl_opts['cookiefile'] = self.fb_cookies_file.get().strip()

            self.log_message(f"▶️ Baixando da fila: {url}")
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                if not allow_pl:
                    ydl.params['max_downloads'] = 1
                ydl.download([url])
            self.download_count += 1
            self.update_stats()
        except Exception as e:
            self.log_message(f"❌ Erro na fila: {e}")
        finally:
            self.is_downloading = False


def main():
    root = tk.Tk()
    
    # Configurar estilo visual
    style = ttk.Style()
    try:
        style.theme_use('clam')
    except:
        pass
        
    app = VideoDownloader(root)
    root.mainloop()


if __name__ == "__main__":
    main()