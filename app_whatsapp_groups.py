#!/usr/bin/env python3
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from ui_theme import attach_menubar
import subprocess
import sys
from pathlib import Path
import urllib.parse
import requests
import re
import time
try:
    from selenium import webdriver
    from selenium.webdriver.chrome.service import Service as ChromeService
    from selenium.webdriver.common.by import By
    from selenium.webdriver.support.ui import WebDriverWait
    from selenium.webdriver.support import expected_conditions as EC
    from webdriver_manager.chrome import ChromeDriverManager
    SELENIUM_AVAILABLE = True
except Exception:
    SELENIUM_AVAILABLE = False


class WhatsAppGroupsApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Busca de Grupos WhatsApp")
        self.root.geometry("820x560")
        self.root.resizable(True, True)
        try:
            self.root.iconbitmap("video_downloader.ico")
        except:
            pass
        self.keywords = tk.StringVar()
        self.language = tk.StringVar(value="pt-BR")
        self.time_range = tk.StringVar(value="")
        self.pages = tk.IntVar(value=3)
        self.only_invite = tk.BooleanVar(value=True)
        self.dark_mode = tk.BooleanVar(value=True)
        self.use_browser = tk.BooleanVar(value=True)
        self._driver = None
        self._build_ui()
        self._apply_theme()
        attach_menubar(self.root, self.dark_mode, self._on_theme_toggle)

    def _palette(self, dark):
        if dark:
            return {"bg":"#1e1e1e","panel":"#2a2a2a","text":"#e6e6e6","primary":"#25D366","accent":"#128C7E","border":"#3a3a3a","primary_fg":"#d8fff0"}
        return {"bg":"#ffffff","panel":"#f6f6f8","text":"#202124","primary":"#25D366","accent":"#128C7E","border":"#e0e0e0","primary_fg":"#003326"}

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
            style.configure('Accent.TButton', background=pal["primary"], foreground='white')
            style.map('Accent.TButton', background=[('active', pal["accent"]), ('pressed', pal["accent"])])
        except:
            pass

    def _build_ui(self):
        pal = self._palette(self.dark_mode.get())
        main = ttk.Frame(self.root, padding="16")
        main.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        banner = tk.Frame(main, bg=pal["primary"], padx=16, pady=12)
        banner.grid(row=0, column=0, sticky=(tk.W, tk.E), pady=(0, 12))
        tk.Label(banner, text="Busca de Grupos WhatsApp", font=("Segoe UI", 18, "bold"), fg="white", bg=pal["primary"]).pack(anchor="w")
        tk.Label(banner, text="Abra buscas no Google Chrome com filtros úteis", font=("Segoe UI", 10), fg=pal["primary_fg"], bg=pal["primary"]).pack(anchor="w")

        box = ttk.LabelFrame(main, text="Parâmetros", padding="10")
        box.grid(row=1, column=0, sticky=(tk.W, tk.E))
        ttk.Label(box, text="Palavras-chave").grid(row=0, column=0, sticky=tk.W)
        ttk.Entry(box, textvariable=self.keywords, width=60).grid(row=0, column=1, columnspan=3, padx=(6,0))
        ttk.Label(box, text="Idioma").grid(row=1, column=0, sticky=tk.W, pady=(8,0))
        ttk.Combobox(box, textvariable=self.language, values=["pt-BR","pt","en","es"], state="readonly", width=8).grid(row=1, column=1, sticky=tk.W, pady=(8,0))
        ttk.Label(box, text="Período").grid(row=1, column=2, sticky=tk.W, pady=(8,0))
        ttk.Combobox(box, textvariable=self.time_range, values=["","24h","semana","mês","ano"], state="readonly", width=8).grid(row=1, column=3, sticky=tk.W, pady=(8,0))
        ttk.Label(box, text="Páginas").grid(row=2, column=0, sticky=tk.W, pady=(8,0))
        ttk.Spinbox(box, from_=1, to=10, textvariable=self.pages, width=5).grid(row=2, column=1, sticky=tk.W, pady=(8,0))
        ttk.Checkbutton(box, text="Apenas convites chat.whatsapp.com", variable=self.only_invite).grid(row=2, column=2, columnspan=1, sticky=tk.W, pady=(8,0))
        ttk.Checkbutton(box, text="Abrir navegador (Chrome)", variable=self.use_browser).grid(row=2, column=3, columnspan=1, sticky=tk.W, pady=(8,0))

        actions = ttk.Frame(main)
        actions.grid(row=2, column=0, pady=(8,0), sticky=(tk.W, tk.E))
        ttk.Button(actions, text="Buscar e listar", style='Accent.TButton', command=self.search_and_list).grid(row=0, column=0, padx=6)
        ttk.Button(actions, text="Abrir selecionados no Chrome", command=self.open_selected).grid(row=0, column=1, padx=6)
        ttk.Button(actions, text="Copiar todos", command=self.copy_all).grid(row=0, column=2, padx=6)
        ttk.Button(actions, text="Fechar navegador", command=self.close_browser).grid(row=0, column=3, padx=6)
        ttk.Button(actions, text="Limpar", command=self.clear).grid(row=0, column=4, padx=6)
        ttk.Button(actions, text="Salvar TXT", command=self.save_all).grid(row=1, column=0, padx=6, pady=(6,0))

        results = ttk.LabelFrame(main, text="Resultados (links de convites)", padding="10")
        results.grid(row=3, column=0, sticky=(tk.N, tk.S, tk.E, tk.W), pady=(8,0))
        self.listbox = tk.Listbox(results, height=16, width=100)
        self.listbox.grid(row=0, column=0, sticky=(tk.N, tk.S, tk.E, tk.W))
        sb = ttk.Scrollbar(results, orient=tk.VERTICAL, command=self.listbox.yview)
        sb.grid(row=0, column=1, sticky=(tk.N, tk.S))
        self.listbox.config(yscrollcommand=sb.set)
        self.status = ttk.Label(main, text="Pronto")
        self.status.grid(row=4, column=0, sticky=(tk.W), pady=(8,0))
        footerf = ttk.Frame(main)
        footerf.grid(row=5, column=0, sticky=(tk.W, tk.E), pady=(8,0))
        footerf.columnconfigure(0, weight=1)
        ttk.Label(footerf, text="DEV ALEKSANDRO ALVES").grid(row=0, column=0, sticky=tk.E)

        # Responsividade
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main.columnconfigure(0, weight=1)
        main.rowconfigure(3, weight=1)
        results.columnconfigure(0, weight=1)

    def _on_theme_toggle(self):
        self._apply_theme()

    def _chrome_path(self):
        candidates = [
            Path("C:/Program Files/Google/Chrome/Application/chrome.exe"),
            Path("C:/Program Files (x86)/Google/Chrome/Application/chrome.exe"),
            Path(str(Path.home()/"AppData/Local/Google/Chrome/Application/chrome.exe")),
        ]
        for p in candidates:
            if p.exists():
                return str(p)
        return None

    def _google_url(self, query, lang, period, start=0):
        base = "https://www.google.com/search"
        params = {"q": query, "num": "50", "hl": lang or "pt-BR", "safe": "off"}
        tbs = ""
        if period == "24h":
            tbs = "qdr:d"
        elif period == "semana":
            tbs = "qdr:w"
        elif period == "mês":
            tbs = "qdr:m"
        elif period == "ano":
            tbs = "qdr:y"
        if tbs:
            params["tbs"] = tbs
        if start:
            params["start"] = str(start)
        return base + "?" + urllib.parse.urlencode(params, safe=':')

    

    def _ensure_driver(self):
        if not SELENIUM_AVAILABLE:
            messagebox.showwarning("Navegador", "Selenium não está instalado. Execute: pip install selenium webdriver-manager")
            return None
        if self._driver is not None:
            try:
                _ = self._driver.current_url
                return self._driver
            except Exception:
                self._driver = None
        options = webdriver.ChromeOptions()
        options.add_argument("--lang=" + (self.language.get() or "pt-BR"))
        options.add_argument("--disable-gpu")
        options.add_experimental_option("excludeSwitches", ["enable-automation"]) 
        options.add_experimental_option('useAutomationExtension', False)
        # manter a janela aberta
        options.add_experimental_option("detach", True)
        chrome_path = self._chrome_path()
        if chrome_path:
            options.binary_location = chrome_path
        service = ChromeService(ChromeDriverManager().install())
        self._driver = webdriver.Chrome(service=service, options=options)
        self._driver.maximize_window()
        return self._driver

    def _has_captcha(self, html: str, url: str = "") -> bool:
        try:
            text = (html or "").lower()
            url = (url or "").lower()
            if any(k in text for k in [
                "recaptcha",
                "g-recaptcha",
                "captcha",
                "i'm not a robot",
                "i am not a robot",
                "are you a robot",
                "unusual traffic",
                "verify you are human",
                "verifique se você é humano",
                "detected unusual traffic",
            ]):
                return True
            if "/sorry/" in url or "verify" in url or "consent" in url:
                # páginas de verificação/consentimento
                return True
        except:
            pass
        return False

    def _wait_user_verification(self, driver, eng: str) -> bool:
        try:
            t0 = time.time()
            self.status.config(text=f"{eng}: Captcha detectado — resolva no navegador…")
            while time.time() - t0 < 300:  # até 5 minutos
                try:
                    html = driver.page_source
                    cur = driver.current_url
                except Exception:
                    break
                if not self._has_captcha(html, cur):
                    self.status.config(text=f"{eng}: Verificação concluída, continuando…")
                    return True
                time.sleep(1.0)
            self.status.config(text=f"{eng}: Tempo esgotado aguardando captcha")
        except:
            pass
        return False

    def _extract_links(self, html: str):
        html = html.replace("&amp;", "&")
        links = set()
        # href direto
        for m in re.finditer(r"href=\"(https?://chat\.whatsapp\.com/[^\"\s<]+)\"", html, flags=re.I):
            links.add(m.group(1))
        # Google /url?q=
        for m in re.finditer(r"/url\?q=(https?://chat\.whatsapp\.com/[^&\"]+)", html, flags=re.I):
            try:
                links.add(urllib.parse.unquote(m.group(1)))
            except:
                pass
        # Percent-encoded (Bing/DDG)
        for m in re.finditer(r"https?%3A%2F%2Fchat\.whatsapp\.com%2F[\w%]+", html, flags=re.I):
            try:
                links.add(urllib.parse.unquote(m.group(0)))
            except:
                pass
        # Busca bruta adicional
        for m in re.finditer(r"https?://chat\.whatsapp\.com/[A-Za-z0-9_\-/]+", html, flags=re.I):
            links.add(m.group(0))
        # Normalizar http->https e limpar query
        norm = set()
        for u in links:
            try:
                p = urllib.parse.urlparse(u)
                if p.netloc.lower().endswith("chat.whatsapp.com"):
                    norm.add(urllib.parse.urlunparse(("https", p.netloc, p.path, '', '', '')))
            except:
                pass
        return sorted(norm)


    def search_and_list(self):
        kw = self.keywords.get().strip()
        if not kw:
            messagebox.showwarning("Aviso", "Informe palavras-chave")
            return
        query = f'"chat.whatsapp.com" {kw}'
        if self.use_browser.get():
            return self._search_and_list_browser(query)
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36",
            "Accept-Language": f"{self.language.get()},en;q=0.8",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
            "Referer": "https://www.google.com/",
        }
        self.listbox.delete(0, tk.END)
        found = set()
        max_pages = max(1, int(self.pages.get() or 1))
        engines = ["Google"]
        session = requests.Session()
        session.headers.update(headers)
        try:
            session.cookies.set("CONSENT", "YES+cb", domain=".google.com")
        except:
            pass
        for eng in engines:
            for p in range(max_pages):
                try:
                    start = p * 10
                    url = self._google_url(query, self.language.get(), self.time_range.get(), start=start)
                    r = session.get(url, timeout=20)
                    if r.status_code != 200:
                        self.status.config(text=f"{eng}: HTTP {r.status_code} pág {p+1}")
                        if eng != engines[-1]:
                            time.sleep(1)
                            break
                        else:
                            continue
                    links = self._extract_links(r.text)
                    for link in links:
                        if self.only_invite.get() and not link.lower().startswith("https://chat.whatsapp.com/"):
                            continue
                        if link not in found:
                            found.add(link)
                            self.listbox.insert(tk.END, link)
                    self.status.config(text=f"{eng} pág {p+1}: {len(found)} links")
                    time.sleep(2)
                except Exception as e:
                    self.status.config(text=f"{eng}: {e}")
                    break
            if found:
                break
        if not found:
            self.status.config(text="Nenhum link encontrado")
        else:
            self.status.config(text=f"Total: {len(found)} links")

    def _search_and_list_browser(self, query: str):
        drv = self._ensure_driver()
        if drv is None:
            return
        self.listbox.delete(0, tk.END)
        found = set()
        max_pages = max(1, int(self.pages.get() or 1))
        engines = ["Google"]
        for eng in engines:
            for p in range(max_pages):
                try:
                    start = p * 10
                    url = self._google_url(query, self.language.get(), self.time_range.get(), start=start)
                    drv.get(url)
                    try:
                        WebDriverWait(drv, 10).until(EC.presence_of_element_located((By.CSS_SELECTOR, 'a')))
                    except Exception:
                        pass
                    html = drv.page_source
                    if self._has_captcha(html, drv.current_url):
                        ok = self._wait_user_verification(drv, eng)
                        html = drv.page_source if ok else html
                    links = self._extract_links(html)
                    for link in links:
                        if self.only_invite.get() and not link.lower().startswith("https://chat.whatsapp.com/"):
                            continue
                        if link not in found:
                            found.add(link)
                            self.listbox.insert(tk.END, link)
                    self.status.config(text=f"{eng} pág {p+1}: {len(found)} links")
                    if p+1 < max_pages:
                        time.sleep(1.5)
                except Exception as e:
                    self.status.config(text=f"{eng}: {e}")
                    break
            if found:
                break
        if not found:
            self.status.config(text="Nenhum link encontrado (navegador)")
        else:
            self.status.config(text=f"Total: {len(found)} links (navegador)")

    def close_browser(self):
        try:
            if self._driver is not None:
                self._driver.quit()
                self._driver = None
                self.status.config(text="Navegador fechado")
        except Exception as e:
            self.status.config(text=f"Erro ao fechar navegador: {e}")

    def open_selected(self):
        sel = list(self.listbox.curselection())
        if not sel:
            messagebox.showinfo("Abrir", "Selecione um ou mais links na lista")
            return
        links = [self.listbox.get(i) for i in sel]
        chrome = self._chrome_path()
        try:
            if chrome:
                subprocess.Popen([chrome, "--new-window", *links])
            else:
                import webbrowser
                for u in links:
                    webbrowser.open(u)
        except Exception as e:
            messagebox.showerror("Erro", f"Falha ao abrir no Chrome: {e}")

    def copy_all(self):
        try:
            items = [self.listbox.get(i) for i in range(self.listbox.size())]
            if not items:
                return
            self.root.clipboard_clear()
            self.root.clipboard_append("\n".join(items))
            self.status.config(text=f"Copiados {len(items)} links para a área de transferência")
        except Exception as e:
            self.status.config(text=f"Erro ao copiar: {e}")

    def save_all(self):
        try:
            items = [self.listbox.get(i) for i in range(self.listbox.size())]
            if not items:
                messagebox.showinfo("Salvar", "Não há links na lista para salvar")
                return
            path = filedialog.asksaveasfilename(title="Salvar links", defaultextension=".txt", filetypes=[("Arquivo de texto","*.txt"),("Todos","*.*")])
            if not path:
                return
            Path(path).write_text("\n".join(items), encoding="utf-8")
            self.status.config(text=f"Salvo {len(items)} links em: {path}")
        except Exception as e:
            self.status.config(text=f"Erro ao salvar: {e}")

    def clear(self):
        self.keywords.set("")
        self.language.set("pt-BR")
        self.time_range.set("")
        self.only_invite.set(True)


def main():
    root = tk.Tk()
    app = WhatsAppGroupsApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()