#!/usr/bin/env python3
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import os
import sys
from pathlib import Path
import threading
import subprocess
import shlex
import math
from ui_theme import apply_theme, attach_menubar, make_banner, palette, set_scaling


class Slideshow916App:
    def __init__(self, root):
        self.root = root
        self.root.title("Vídeo 9:16 (Áudio + Imagens)")
        self.root.geometry("980x680")
        self.root.minsize(880, 620)
        self.root.resizable(True, True)
        try:
            self.root.iconbitmap("video_downloader.ico")
        except Exception:
            pass
        self.dark_mode = tk.BooleanVar(value=True)
        self.audio_path = tk.StringVar()
        self.output_path = tk.StringVar(value=str(Path.home()/"Videos"/"slideshow_916.mp4"))
        self.resolution = tk.StringVar(value="1080x1920")
        self.fps = tk.IntVar(value=30)
        self.fit_mode = tk.StringVar(value="contain")
        self.images = []
        self.proc = None
        set_scaling(self.root, 1.15)
        self._build_ui()
        apply_theme(self.root, self.dark_mode.get())
        attach_menubar(self.root, self.dark_mode, self._on_theme_toggle)

    def _on_theme_toggle(self):
        pal = apply_theme(self.root, self.dark_mode.get())
        try:
            self.log.configure(bg=pal["panel"], fg=pal["text"]) 
        except Exception:
            pass

    def _build_ui(self):
        pal = palette(self.dark_mode.get())
        main = ttk.Frame(self.root, padding="16")
        main.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        banner = make_banner(main, "Vídeo 9:16 de Áudio + Imagens", "Divide o áudio igualmente entre as imagens", pal)
        banner.grid(row=0, column=0, sticky=(tk.W, tk.E), pady=(0, 12))
        src = ttk.LabelFrame(main, text="Fonte", padding="10")
        src.grid(row=1, column=0, sticky=(tk.W, tk.E))
        ttk.Label(src, text="Áudio").grid(row=0, column=0, sticky=tk.W)
        ttk.Entry(src, textvariable=self.audio_path, width=70).grid(row=0, column=1, padx=(6,8))
        ttk.Button(src, text="Escolher", command=self._pick_audio).grid(row=0, column=2)
        imgs = ttk.LabelFrame(main, text="Imagens (ordem de exibição)", padding="10")
        imgs.grid(row=2, column=0, sticky=(tk.W, tk.E, tk.N, tk.S), pady=(8,0))
        self.listbox = tk.Listbox(imgs, height=12, width=100, selectmode=tk.EXTENDED, bg=pal["panel"], fg=pal["text"], activestyle='dotbox')
        self.listbox.grid(row=0, column=0, sticky=(tk.N, tk.S, tk.E, tk.W))
        sb = ttk.Scrollbar(imgs, orient=tk.VERTICAL, command=self.listbox.yview)
        sb.grid(row=0, column=1, sticky=(tk.N, tk.S))
        self.listbox.config(yscrollcommand=sb.set)
        ibar = ttk.Frame(imgs)
        ibar.grid(row=1, column=0, columnspan=2, sticky=(tk.W))
        ttk.Button(ibar, text="Adicionar", command=self._add_images).grid(row=0, column=0, padx=4, pady=(6,0))
        ttk.Button(ibar, text="Remover", command=self._remove_selected).grid(row=0, column=1, padx=4, pady=(6,0))
        ttk.Button(ibar, text="Limpar", command=self._clear_images).grid(row=0, column=2, padx=4, pady=(6,0))
        updown = ttk.Frame(imgs)
        updown.grid(row=1, column=1, sticky=(tk.E), padx=(0,4))
        ttk.Button(updown, text="↑", width=3, command=self._move_up).grid(row=0, column=0, padx=2, pady=(6,0))
        ttk.Button(updown, text="↓", width=3, command=self._move_down).grid(row=0, column=1, padx=2, pady=(6,0))
        opts = ttk.LabelFrame(main, text="Opções", padding="10")
        opts.grid(row=3, column=0, sticky=(tk.W, tk.E), pady=(8,0))
        ttk.Label(opts, text="Resolução").grid(row=0, column=0, sticky=tk.W)
        ttk.Combobox(opts, textvariable=self.resolution, values=["1080x1920","720x1280"], state="readonly", width=10).grid(row=0, column=1, padx=(6,16))
        ttk.Label(opts, text="FPS").grid(row=0, column=2, sticky=tk.W)
        ttk.Combobox(opts, textvariable=self.fps, values=[24,25,30,60], state="readonly", width=6).grid(row=0, column=3, padx=(6,16))
        ttk.Label(opts, text="Ajuste").grid(row=0, column=4, sticky=tk.W)
        ttk.Combobox(opts, textvariable=self.fit_mode, values=["contain","cover"], state="readonly", width=8).grid(row=0, column=5, padx=(6,0))
        outf = ttk.LabelFrame(main, text="Saída", padding="10")
        outf.grid(row=4, column=0, sticky=(tk.W, tk.E), pady=(8,0))
        ttk.Label(outf, text="Arquivo").grid(row=0, column=0, sticky=tk.W)
        ttk.Entry(outf, textvariable=self.output_path, width=70).grid(row=0, column=1, padx=(6,8))
        ttk.Button(outf, text="Escolher", command=self._pick_output).grid(row=0, column=2)
        actions = ttk.Frame(main)
        actions.grid(row=5, column=0, pady=(8,0))
        self.btn_render = ttk.Button(actions, text="Gerar Vídeo", style='Accent.TButton', command=self._start)
        self.btn_render.grid(row=0, column=0, padx=6)
        self.btn_stop = ttk.Button(actions, text="Parar", command=self._stop, state='disabled')
        self.btn_stop.grid(row=0, column=1, padx=6)
        prog = ttk.LabelFrame(main, text="Progresso", padding="10")
        prog.grid(row=6, column=0, sticky=(tk.W, tk.E), pady=(8,0))
        self.progress = ttk.Progressbar(prog, length=700, mode='determinate', style="Accent.Horizontal.TProgressbar")
        self.progress.grid(row=0, column=0, sticky=(tk.W, tk.E))
        self.status = ttk.Label(prog, text="Pronto")
        self.status.grid(row=1, column=0, sticky=tk.W, pady=(6,0))
        logf = ttk.LabelFrame(main, text="Log", padding="10")
        logf.grid(row=7, column=0, sticky=(tk.W, tk.E, tk.N, tk.S), pady=(8,0))
        self.log = tk.Text(logf, height=10, width=110, wrap=tk.WORD, font=("Consolas", 9), bg=pal["panel"], fg=pal["text"])
        self.log.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        sblog = ttk.Scrollbar(logf, orient=tk.VERTICAL, command=self.log.yview)
        sblog.grid(row=0, column=1, sticky=(tk.N, tk.S))
        self.log.config(yscrollcommand=sblog.set)
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main.columnconfigure(0, weight=1)
        imgs.columnconfigure(0, weight=1)
        imgs.rowconfigure(0, weight=1)
        logf.columnconfigure(0, weight=1)
        logf.rowconfigure(0, weight=1)
        try:
            self.root.bind('<Return>', lambda *_: self._start())
            self.root.bind('<Escape>', lambda *_: self._stop())
        except Exception:
            pass

    def _pick_audio(self):
        p = filedialog.askopenfilename(title="Escolher áudio", filetypes=[("Áudio","*.mp3;*.m4a;*.aac;*.wav;*.flac;*.ogg;*.opus"),("Todos","*.*")])
        if p:
            self.audio_path.set(p)

    def _add_images(self):
        paths = filedialog.askopenfilenames(title="Escolher imagens", filetypes=[("Imagens","*.jpg;*.jpeg;*.png;*.webp"),("Todos","*.*")])
        if not paths:
            return
        for p in paths:
            self.images.append(p)
            self.listbox.insert(tk.END, p)

    def _remove_selected(self):
        sel = list(self.listbox.curselection())
        if not sel:
            return
        for idx in reversed(sel):
            self.listbox.delete(idx)
            del self.images[idx]

    def _clear_images(self):
        self.images = []
        self.listbox.delete(0, tk.END)

    def _move_up(self):
        sel = list(self.listbox.curselection())
        if not sel:
            return
        for i in sel:
            if i == 0:
                continue
            self.images[i-1], self.images[i] = self.images[i], self.images[i-1]
        self._reload_list()
        self.listbox.selection_clear(0, tk.END)
        for i in [max(0, s-1) for s in sel]:
            self.listbox.selection_set(i)

    def _move_down(self):
        sel = list(self.listbox.curselection())
        if not sel:
            return
        for i in reversed(sel):
            if i >= len(self.images)-1:
                continue
            self.images[i+1], self.images[i] = self.images[i], self.images[i+1]
        self._reload_list()
        self.listbox.selection_clear(0, tk.END)
        for i in [min(len(self.images)-1, s+1) for s in sel]:
            self.listbox.selection_set(i)

    def _reload_list(self):
        self.listbox.delete(0, tk.END)
        for p in self.images:
            self.listbox.insert(tk.END, p)

    def _pick_output(self):
        p = filedialog.asksaveasfilename(title="Salvar vídeo", defaultextension=".mp4", filetypes=[("MP4","*.mp4"),("Todos","*.*")])
        if p:
            self.output_path.set(p)

    def _has_ffmpeg(self):
        try:
            return bool(shutil.which("ffmpeg")) and bool(shutil.which("ffprobe"))
        except Exception:
            return False

    def _probe_duration(self, audio: str) -> float:
        try:
            cmd = ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", audio]
            out = subprocess.check_output(cmd, stderr=subprocess.STDOUT, text=True)
            return max(0.0, float(out.strip()))
        except Exception as e:
            self._log(f"ffprobe: {e}")
            return 0.0

    def _start(self):
        if not self.audio_path.get().strip():
            messagebox.showwarning("Áudio", "Escolha um arquivo de áudio")
            return
        if not self.images:
            messagebox.showwarning("Imagens", "Adicione uma ou mais imagens")
            return
        if len(self.images) == 0:
            return
        out = self.output_path.get().strip()
        if not out:
            messagebox.showwarning("Saída", "Informe o arquivo de saída")
            return
        Path(Path(out).parent).mkdir(parents=True, exist_ok=True)
        self.btn_render.config(state='disabled')
        self.btn_stop.config(state='normal')
        self.progress.config(value=0)
        self.status.config(text="Preparando...")
        threading.Thread(target=self._render, daemon=True).start()

    def _stop(self):
        try:
            if self.proc and self.proc.poll() is None:
                self.proc.terminate()
                self.status.config(text="Cancelado")
        except Exception:
            pass
        self.btn_render.config(state='normal')
        self.btn_stop.config(state='disabled')

    def _build_cmd(self, audio: str, images: list[str], out: str, res: str, fps: int, fit: str, dur: float):
        w, h = map(int, res.split('x'))
        n = len(images)
        per = dur / n if n > 0 else 0
        if per <= 0:
            per = 1
        args = []
        for img in images:
            args += ["-loop", "1", "-t", f"{per:.3f}", "-i", img]
        args += ["-i", audio]
        filters = []
        for i in range(n):
            base = f"[{i}:v]"
            if fit == "cover":
                sc = f"scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h}"
            else:
                sc = f"scale={w}:{h}:force_original_aspect_ratio=decrease,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2"
            filters.append(f"{base}{sc},setsar=1,format=yuv420p[v{i}]")
        concat_in = ''.join([f"[v{i}]" for i in range(n)])
        filters.append(f"{concat_in}concat=n={n}:v=1:a=0[vout]")
        filter_complex = ';'.join(filters)
        cmd = ["ffmpeg", "-y"] + args + ["-filter_complex", filter_complex, "-map", "[vout]", "-map", f"{n}:a", "-r", str(fps), "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "veryfast", "-crf", "18", "-shortest", out]
        return cmd, per, dur

    def _render(self):
        try:
            audio = self.audio_path.get().strip()
            images = list(self.images)
            out = self.output_path.get().strip()
            res = self.resolution.get()
            fps = int(self.fps.get())
            fit = self.fit_mode.get()
            dur = self._probe_duration(audio)
            if dur <= 0:
                self.status.config(text="Não foi possível obter a duração do áudio")
                self.btn_render.config(state='normal')
                self.btn_stop.config(state='disabled')
                return
            cmd, per, total = self._build_cmd(audio, images, out, res, fps, fit, dur)
            self._log(' '.join(shlex.quote(x) for x in cmd))
            self.progress.config(maximum=max(1, int(total)))
            self.status.config(text=f"Gerando... {res} @ {fps}fps")
            self.proc = subprocess.Popen(cmd, stderr=subprocess.PIPE, stdout=subprocess.DEVNULL, text=True, universal_newlines=True)
            for line in self.proc.stderr:
                if "time=" in line:
                    try:
                        tpos = line.split("time=")[-1].split(" ")[0]
                        h, m, s = tpos.split(":")
                        sec = float(h)*3600 + float(m)*60 + float(s)
                        p = min(total, sec)
                        self.progress.config(value=p)
                        self.status.config(text=f"{p:.1f}s/{total:.1f}s")
                        self.root.update_idletasks()
                    except Exception:
                        pass
                if "Error" in line or "error" in line:
                    self._log(line.strip())
            rc = self.proc.wait()
            if rc == 0:
                self.progress.config(value=self.progress.cget('maximum'))
                self.status.config(text="Concluído")
                messagebox.showinfo("Sucesso", "Vídeo gerado com sucesso")
            else:
                self.status.config(text=f"Falhou ({rc})")
                messagebox.showerror("Erro", "Falha ao gerar o vídeo")
        except Exception as e:
            self.status.config(text=f"Erro: {e}")
            self._log(str(e))
        finally:
            self.btn_render.config(state='normal')
            self.btn_stop.config(state='disabled')

    def _log(self, msg: str):
        try:
            self.log.insert(tk.END, msg + "\n")
            self.log.see(tk.END)
        except Exception:
            pass


def main():
    root = tk.Tk()
    apply_theme(root, True)
    app = Slideshow916App(root)
    root.mainloop()


if __name__ == "__main__":
    main()