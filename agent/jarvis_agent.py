# -*- coding: utf-8 -*-
"""
JARVIS Agent Core v1
Bilgisayarında arka planda çalışan yardımcı. JARVIS sayfası (GitHub Pages) ona
yerel ağ üzerinden komut gönderir. Güvenlik:
  * Sadece 127.0.0.1 üzerinde dinler (dışarıdan erişilemez).
  * Her istek eşleşme kodu (X-Jarvis-Token) ister.
  * Sadece izin verilen sitelerden (Origin) gelen istekleri kabul eder.
  * Riskli işlemler sayfada onaylanmadan çalışmaz ("confirmed": true).
  * Her işlem %APPDATA%\\JARVIS\\history.jsonl dosyasına yazılır.
  * Acil durdurma: Ctrl+Alt+End ya da sayfadaki kırmızı buton.
Bağımlılıklar isteğe bağlıdır: psutil (sistem durumu), pillow (ekran görüntüsü),
sounddevice + numpy (el şaklatma), openwakeword + onnxruntime ("Hey JARVIS").
"""
import os, sys, json, time, secrets, threading, subprocess, re, html, base64, io, shutil
import zipfile, urllib.request, urllib.parse, datetime, glob, socket, webbrowser, unicodedata
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler

VERSION = "1.4.0"
WIN = os.name == "nt"
HOME = os.path.expanduser("~")
APP = os.path.join(os.environ.get("APPDATA", HOME), "JARVIS")
os.makedirs(APP, exist_ok=True)
CFG_PATH = os.path.join(APP, "config.json")
HIST_PATH = os.path.join(APP, "history.jsonl")
STATE_PATH = os.path.join(APP, "state.json")
LOG_PATH = os.path.join(APP, "agent.log")


def known_folder(csidl, fallback):
    """Windows'un gerçek klasör yolunu sorar (OneDrive'a taşınmış Masaüstü/Belgeler dahil)."""
    if WIN:
        try:
            import ctypes
            buf = ctypes.create_unicode_buffer(260)
            if ctypes.windll.shell32.SHGetFolderPathW(None, csidl, None, 0, buf) == 0 and buf.value:
                return buf.value
        except Exception:
            pass
    return fallback


DESKTOP = known_folder(0x10, os.path.join(HOME, "Desktop"))
DOCS = known_folder(0x05, os.path.join(HOME, "Documents"))
WORK = os.path.join(DOCS, "JARVIS")
VERS = os.path.join(WORK, ".surumler")
BACKUPS = os.path.join(WORK, "Yedekler")

DEFAULT = {
    "port": 8770,
    "token": "",
    "origins": ["https://duygusalbilal-cyber.github.io", "http://localhost", "http://127.0.0.1", "null"],
    "page": "https://duygusalbilal-cyber.github.io/J.A.R.V.I.S./",
    "open_on_start": True,
    "start_ollama": True,
    "ollama_origins": "https://duygusalbilal-cyber.github.io",
    "listen": True,            # "Hey JARVIS"
    "wake_threshold": 0.5,
    "clap": True,              # çift el şaklatma
    "clap_sensitivity": 1,     # 0 düşük, 1 orta, 2 yüksek
    "apps": {},                # kullanıcıya özel: {"isim": ["yol", "arg1", ...]}
}

LOCK = threading.Lock()
STATE = {"estop": False, "last_poll": 0.0, "events": [], "undo": [], "quit": False}


def log(*a):
    line = time.strftime("%Y-%m-%d %H:%M:%S ") + " ".join(str(x) for x in a)
    try:
        print(line, flush=True)
    except Exception:
        pass
    try:
        with open(LOG_PATH, "a", encoding="utf-8") as f:
            f.write(line + "\n")
    except Exception:
        pass


def load_cfg():
    cfg = dict(DEFAULT)
    try:
        with open(CFG_PATH, encoding="utf-8") as f:
            cfg.update(json.load(f))
    except Exception:
        pass
    if not cfg.get("token"):
        alphabet = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
        cfg["token"] = "".join(secrets.choice(alphabet) for _ in range(8))
    save_cfg(cfg)
    return cfg


def save_cfg(cfg):
    with open(CFG_PATH, "w", encoding="utf-8") as f:
        json.dump(cfg, f, ensure_ascii=False, indent=2)


CFG = load_cfg()


def hist(name, args, ok, result):
    rec = {"t": time.time(), "action": name, "args": {k: v for k, v in (args or {}).items() if k != "confirmed"},
           "ok": ok, "result": (result if isinstance(result, str) else json.dumps(result, ensure_ascii=False))[:300]}
    try:
        with open(HIST_PATH, "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    except Exception:
        pass


def norm(s):
    """Türkçe karakterleri sadeleştirip küçük harfe çevirir (eşleştirme için)."""
    s = (s or "").replace("İ", "i").replace("I", "ı").lower()
    s = s.translate(str.maketrans("ıçğöşü", "icgosu"))
    s = unicodedata.normalize("NFKD", s)
    return re.sub(r"[^a-z0-9 ]+", " ", "".join(c for c in s if not unicodedata.combining(c))).strip()


class AgentError(Exception):
    pass


def run(cmd, timeout=20, **kw):
    flags = 0x08000000 if WIN else 0  # CREATE_NO_WINDOW
    return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, creationflags=flags, **kw)


# ---------------------------------------------------------------- uygulamalar
PF = os.environ.get("ProgramFiles", r"C:\Program Files")
PF86 = os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")
KNOWN_APPS = {
    "edge": ["msedge"], "chrome": ["chrome"], "not defteri": ["notepad"], "notepad": ["notepad"],
    "hesap makinesi": ["calc"], "dosya gezgini": ["explorer"], "gorev yoneticisi": ["taskmgr"],
    "ayarlar": ["ms-settings:"], "jarvis klasoru": [WORK],
}
PROC_ALIASES = {
    "gameloop": ["AppMarket.exe", "AndroidEmulatorEx.exe", "AndroidEmulatorEn.exe", "aow_exe.exe"],
    "pubg": ["AndroidEmulatorEx.exe", "AndroidEmulatorEn.exe", "aow_exe.exe"],
    "edge": ["msedge.exe"], "chrome": ["chrome.exe"], "spotify": ["Spotify.exe"], "discord": ["Discord.exe"],
    "steam": ["steam.exe"], "obs": ["obs64.exe"], "not defteri": ["notepad.exe"],
}
PROTECTED = {"csrss.exe", "winlogon.exe", "svchost.exe", "lsass.exe", "services.exe", "system", "smss.exe",
             "dwm.exe", "wininit.exe", "explorer.exe", "pythonw.exe", "python.exe", "ollama.exe", "ollama app.exe"}


def shortcut_dirs():
    dirs = [known_folder(0x02, os.path.join(os.environ.get("APPDATA", ""), r"Microsoft\Windows\Start Menu\Programs")),
            known_folder(0x17, os.path.join(os.environ.get("ProgramData", r"C:\ProgramData"), r"Microsoft\Windows\Start Menu\Programs")),
            DESKTOP, known_folder(0x19, os.path.join(os.environ.get("PUBLIC", r"C:\Users\Public"), "Desktop")),
            os.path.join(HOME, "Desktop"), os.path.join(HOME, "OneDrive", "Desktop"), os.path.join(HOME, "OneDrive", "Masaüstü"),
            os.path.join(os.environ.get("APPDATA", ""), r"Microsoft\Internet Explorer\Quick Launch\User Pinned\TaskBar"),
            os.path.join(os.environ.get("APPDATA", ""), r"Microsoft\Internet Explorer\Quick Launch\User Pinned\StartMenu"),
            os.path.join(os.environ.get("APPDATA", ""), r"Microsoft\Internet Explorer\Quick Launch")]
    out = []
    for d in dirs:
        if d and os.path.isdir(d) and os.path.abspath(d) not in out:
            out.append(os.path.abspath(d))
    return out


_GL = {"path": None, "t": 0}


def lnk_target(p):
    """Bir .lnk kısayolunun gösterdiği program yolunu ve argümanlarını okur."""
    if not WIN or not p.lower().endswith(".lnk"):
        return None, ""
    try:
        ps = "$s=(New-Object -ComObject WScript.Shell).CreateShortcut($env:JLNK);Write-Output $s.TargetPath;Write-Output $s.Arguments"
        out = run(["powershell", "-NoProfile", "-Command", ps], timeout=10, env=dict(os.environ, JLNK=p)).stdout.splitlines()
        return (out[0].strip() if out else None), (out[1].strip() if len(out) > 1 else "")
    except Exception:
        return None, ""


def all_shortcuts():
    res = []
    for d in shortcut_dirs():
        res += glob.glob(os.path.join(d, "**", "*.lnk"), recursive=True)
    return res


def gameloop_exe():
    """GameLoop'un AppMarket.exe yolunu bulur: kayıt defteri + tüm sürücüler."""
    if _GL["path"] and os.path.exists(_GL["path"]):
        return _GL["path"]
    cands = []
    if WIN:
        try:
            import winreg
            for root in (winreg.HKEY_LOCAL_MACHINE, winreg.HKEY_CURRENT_USER):
                for base in (r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall", r"SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall"):
                    try:
                        k = winreg.OpenKey(root, base)
                    except OSError:
                        continue
                    for i in range(winreg.QueryInfoKey(k)[0]):
                        try:
                            sk = winreg.OpenKey(k, winreg.EnumKey(k, i))
                            name = str(winreg.QueryValueEx(sk, "DisplayName")[0])
                            if not re.search(r"gameloop|tencent|txgameassistant", name, re.I):
                                continue
                            for v in ("InstallLocation", "DisplayIcon", "UninstallString"):
                                try:
                                    val = str(winreg.QueryValueEx(sk, v)[0]).strip('"').split('",')[0].split(",")[0]
                                    d = val if os.path.isdir(val) else os.path.dirname(val)
                                    for up in (d, os.path.dirname(d)):
                                        cands += [os.path.join(up, "ui", "AppMarket.exe"), os.path.join(up, "AppMarket.exe")]
                                except OSError:
                                    pass
                        except OSError:
                            pass
        except Exception:
            pass
        for drv in "CDEFGH":
            for pf in ("Program Files", "Program Files (x86)", "", "Games", "Oyunlar"):
                cands.append(os.path.join(drv + ":\\", pf, "TxGameAssistant", "ui", "AppMarket.exe"))
    for c in cands:
        if c and os.path.exists(c):
            _GL["path"] = c
            return c
    # Kısayolların hedeflerine bak (görev çubuğu, masaüstü, Başlat)
    for lp in all_shortcuts():
        n = norm(os.path.basename(lp))
        if any(k in n for k in ("gameloop", "game loop", "pubg", "appmarket", "tencent")):
            t, _ = lnk_target(lp)
            if t and os.path.exists(t) and re.search(r"appmarket|gameloop|txgameassistant|androidemulator", t, re.I):
                exe = t if t.lower().endswith("appmarket.exe") else os.path.join(os.path.dirname(t), "AppMarket.exe")
                if os.path.exists(exe):
                    _GL["path"] = exe
                    return exe
    return None


def find_shortcut(name):
    q = norm(name)
    best = None
    for d in shortcut_dirs():
        for p in glob.glob(os.path.join(d, "**", "*.lnk"), recursive=True) + glob.glob(os.path.join(d, "**", "*.url"), recursive=True):
            n = norm(os.path.splitext(os.path.basename(p))[0])
            if "uninstall" in n or "kaldir" in n:
                continue
            if n == q:
                return p
            if q in n and (best is None or len(n) < len(norm(os.path.basename(best)))):
                best = p
    return best


def act_open_app(a):
    name = (a.get("uygulama") or a.get("name") or "").strip()
    if not name:
        raise AgentError("Uygulama adı gerekli.")
    q = norm(name)
    custom = {norm(k): v for k, v in CFG.get("apps", {}).items()}
    cmd = custom.get(q) or next((v for k, v in custom.items() if q and (q in k or k in q)), None) or KNOWN_APPS.get(q)
    if not cmd and q in ("gameloop", "game loop", "pubg", "pubg mobile", "pubg mobil"):
        lnk = find_shortcut("pubg mobile" if "pubg" in q else "gameloop") or (find_shortcut("pubg") if "pubg" in q else None)
        if lnk:
            if WIN:
                os.startfile(lnk)
            return f"{os.path.splitext(os.path.basename(lnk))[0]} açılıyor."
        gl = gameloop_exe()
        if gl:
            cmd = [gl] + (["-startpkg", "com.tencent.ig", "-from", "DesktopLink"] if "pubg" in q else [])
    if cmd:
        target = cmd[0]
        if WIN and (target.startswith("ms-") or os.path.isdir(target) or target.lower().endswith((".lnk", ".url"))):
            os.startfile(target)
        elif target in ("msedge", "chrome", "notepad", "calc", "explorer", "taskmgr") and not os.path.exists(target):
            subprocess.Popen(["cmd", "/c", "start", "", target], creationflags=0x08000000 if WIN else 0)
        elif os.path.exists(target):
            subprocess.Popen(cmd, cwd=os.path.dirname(target) or None)
        else:
            raise AgentError(f"Kayıtlı yol artık yok: {target}")
        return f"{name} açılıyor."
    lnk = find_shortcut(name)
    if lnk:
        if WIN:
            os.startfile(lnk)
        return f"{os.path.splitext(os.path.basename(lnk))[0]} açıldı."
    raise AgentError(f"'{name}' bulunamadı. JARVIS > Sistem > Uygulama tanıt bölümünden yolunu bir kez göster.")


def act_add_app(a):
    isim = (a.get("isim") or "").strip()
    yol = os.path.expandvars((a.get("yol") or "").strip().strip('"'))
    if not isim or not yol:
        raise AgentError("İsim ve yol gerekli.")
    if not os.path.exists(yol):
        raise AgentError("Bu yol bulunamadı: " + yol)
    if not (os.path.isdir(yol) or yol.lower().endswith((".exe", ".lnk", ".url", ".bat"))):
        raise AgentError("Sadece .exe, .lnk, .url, .bat ya da klasör tanıtılabilir.")
    args = [x for x in re.split(r"\s+", (a.get("arguman") or "").strip()) if x]
    CFG.setdefault("apps", {})[isim] = [yol] + args
    save_cfg(CFG)
    return f"'{isim}' tanıtıldı. Artık '{isim} aç' diyebilirsin."


def act_list_apps(a=None):
    names = set()
    for d in shortcut_dirs():
        for p in glob.glob(os.path.join(d, "**", "*.lnk"), recursive=True)[:600]:
            n = os.path.splitext(os.path.basename(p))[0]
            if not re.search(r"uninstall|kaldır|readme|help|yardım", n, re.I):
                names.add(n)
    return {"tanitilan": CFG.get("apps", {}), "kisayollar": sorted(names)[:300], "gameloop": gameloop_exe(), "masaustu": DESKTOP}


def running_procs():
    if not WIN:
        return []
    out = run(["tasklist", "/fo", "csv", "/nh"]).stdout
    names = []
    for line in out.splitlines():
        m = re.match(r'^"([^"]+)"', line)
        if m:
            names.append(m.group(1))
    return sorted(set(names))


def act_close_app(a):
    name = (a.get("uygulama") or "").strip()
    q = norm(name)
    targets = PROC_ALIASES.get(q, [])
    procs = running_procs()
    if not targets:
        targets = [p for p in procs if q and q.replace(" ", "") in norm(p).replace(" ", "")]
    targets = [t for t in targets if t.lower() not in PROTECTED and t in procs]
    if not targets:
        raise AgentError(f"'{name}' çalışmıyor ya da kapatılmasına izin verilmiyor.")
    for t in targets:
        run(["taskkill", "/IM", t, "/T"])
    return "Kapatıldı: " + ", ".join(targets)


def act_open_url(a):
    url = (a.get("url") or "").strip()
    if not re.match(r"^https?://", url):
        raise AgentError("Sadece http/https adresleri açılabilir.")
    webbrowser.open(url)
    return "Açıldı: " + url


# ---------------------------------------------------------------- web araştırma
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"


def http_get(url, data=None, limit=1_500_000, timeout=15):
    req = urllib.request.Request(url, data=data, headers={"User-Agent": UA, "Accept-Language": "tr-TR,tr;q=0.9,en;q=0.6"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        raw = r.read(limit)
        cs = r.headers.get_content_charset() or "utf-8"
        return raw.decode(cs, "replace"), r.geturl()


def strip_tags(s):
    s = re.sub(r"(?is)<(script|style|noscript|svg|header|footer|nav|form)[^>]*>.*?</\1>", " ", s)
    s = re.sub(r"(?s)<br\s*/?>|</p>|</div>|</li>|</h\d>", "\n", s)
    s = re.sub(r"(?s)<[^>]+>", " ", s)
    s = html.unescape(s)
    s = re.sub(r"[ \t\r\f\v]+", " ", s)
    return re.sub(r"\n\s*\n+", "\n", s).strip()


def parse_ddg(page):
    results = []
    for m in re.finditer(r'(?s)<a[^>]+class="result__a"[^>]+href="([^"]+)"[^>]*>(.*?)</a>(.*?)(?=<a[^>]+class="result__a"|\Z)', page):
        href, title, rest = m.group(1), m.group(2), m.group(3)
        href = html.unescape(href)
        q = urllib.parse.urlparse(href)
        if "uddg" in urllib.parse.parse_qs(q.query):
            href = urllib.parse.parse_qs(q.query)["uddg"][0]
        if href.startswith("//"):
            href = "https:" + href
        sn = re.search(r'(?s)class="result__snippet"[^>]*>(.*?)</(?:a|div|td)>', rest)
        if "duckduckgo.com/y.js" in href:  # reklam
            continue
        results.append({"baslik": strip_tags(title), "url": href, "ozet": strip_tags(sn.group(1)) if sn else ""})
        if len(results) >= 8:
            break
    return results


def parse_ddg_lite(page):
    res = []
    for m in re.finditer(r"""(?s)<a[^>]+href=["']([^"']+)["'][^>]*class=["']result-link["'][^>]*>(.*?)</a>(.*?)(?=class=["']result-link|\Z)""", page):
        href = html.unescape(m.group(1))
        q = urllib.parse.urlparse(href)
        if "uddg" in urllib.parse.parse_qs(q.query):
            href = urllib.parse.parse_qs(q.query)["uddg"][0]
        if href.startswith("//"):
            href = "https:" + href
        sn = re.search(r"(?s)class=[\"']result-snippet[\"'][^>]*>(.*?)</td>", m.group(3))
        res.append({"baslik": strip_tags(m.group(2)), "url": href, "ozet": strip_tags(sn.group(1)) if sn else ""})
        if len(res) >= 8:
            break
    return res


def parse_bing(page):
    res = []
    for m in re.finditer(r'(?s)<li class="b_algo"(.*?)</li>', page):
        blk = m.group(1)
        a = re.search(r'(?s)<h2[^>]*>\s*<a[^>]+href="([^"]+)"[^>]*>(.*?)</a>', blk)
        if not a:
            continue
        p = re.search(r'(?s)<p[^>]*>(.*?)</p>', blk)
        res.append({"baslik": strip_tags(a.group(2)), "url": html.unescape(a.group(1)), "ozet": strip_tags(p.group(1)) if p else ""})
        if len(res) >= 8:
            break
    return res


def act_search_web(a):
    q = (a.get("sorgu") or a.get("query") or "").strip()
    if not q:
        raise AgentError("Arama sorgusu gerekli.")
    tried = []
    engines = [
        ("DuckDuckGo", lambda: parse_ddg(http_get("https://html.duckduckgo.com/html/", data=urllib.parse.urlencode({"q": q, "kl": "tr-tr"}).encode())[0])),
        ("DuckDuckGo Lite", lambda: parse_ddg_lite(http_get("https://lite.duckduckgo.com/lite/", data=urllib.parse.urlencode({"q": q, "kl": "tr-tr"}).encode())[0])),
        ("Bing", lambda: parse_bing(http_get("https://www.bing.com/search?" + urllib.parse.urlencode({"q": q, "setlang": "tr", "cc": "TR"}))[0])),
    ]
    for name, fn in engines:
        try:
            res = fn()
            if res:
                return {"sorgu": q, "kaynak": name, "sonuclar": res, "tarih": time.strftime("%Y-%m-%d %H:%M")}
            tried.append(name + ": sonuç yok")
        except Exception as e:
            tried.append(f"{name}: {e}")
    raise AgentError("Arama sonuç vermedi (" + "; ".join(tried) + ").")


def act_fetch_page(a):
    url = (a.get("url") or "").strip()
    if not re.match(r"^https?://", url):
        raise AgentError("Geçerli bir adres gerekli.")
    page, final = http_get(url)
    t = re.search(r"(?is)<title[^>]*>(.*?)</title>", page)
    text = strip_tags(page)
    return {"url": final, "baslik": strip_tags(t.group(1)) if t else "", "metin": text[:8000]}


# ---------------------------------------------------------------- sistem
def gpu_info():
    try:
        out = run(["nvidia-smi", "--query-gpu=name,utilization.gpu,memory.used,memory.total,temperature.gpu",
                   "--format=csv,noheader,nounits"], timeout=5).stdout.strip().splitlines()
        if out:
            n, u, mu, mt, tc = [x.strip() for x in out[0].split(",")]
            return {"ad": n, "kullanim": float(u), "vram_mb": float(mu), "vram_toplam_mb": float(mt), "sicaklik": float(tc)}
    except Exception:
        pass
    return None


def act_system_info(a=None):
    info = {"bilgisayar": platform_name(), "zaman": time.strftime("%Y-%m-%d %H:%M:%S")}
    try:
        import psutil
        info["cpu"] = psutil.cpu_percent(interval=0.4)
        vm = psutil.virtual_memory()
        info["ram"] = {"yuzde": vm.percent, "kullanilan_gb": round(vm.used / 2**30, 1), "toplam_gb": round(vm.total / 2**30, 1)}
        du = psutil.disk_usage("C:\\" if WIN else "/")
        info["disk"] = {"yuzde": du.percent, "bos_gb": round(du.free / 2**30, 1), "toplam_gb": round(du.total / 2**30, 1)}
        info["acik_kalma_saat"] = round((time.time() - psutil.boot_time()) / 3600, 1)
        b = psutil.sensors_battery()
        if b:
            info["pil"] = {"yuzde": b.percent, "sarjda": b.power_plugged}
        top = sorted(psutil.process_iter(["name", "memory_info"]), key=lambda p: (p.info["memory_info"].rss if p.info["memory_info"] else 0), reverse=True)[:6]
        info["en_cok_bellek"] = [{"ad": p.info["name"], "mb": round(p.info["memory_info"].rss / 2**20)} for p in top if p.info["memory_info"]]
    except ImportError:
        info["not"] = "psutil kurulu değil; ayrıntılı bilgi yok."
    g = gpu_info()
    if g:
        info["gpu"] = g
    return info


def platform_name():
    try:
        import platform
        return f"{platform.node()} · {platform.system()} {platform.release()}"
    except Exception:
        return "bilinmiyor"


# ---------------------------------------------------------------- klavye / ses / medya
VK = {"up": 0xAF, "down": 0xAE, "mute": 0xAD, "play": 0xB3, "next": 0xB0, "prev": 0xB1, "stop": 0xB2}


def key(vk, n=1):
    if not WIN:
        return
    import ctypes
    for _ in range(n):
        ctypes.windll.user32.keybd_event(vk, 0, 0, 0)
        ctypes.windll.user32.keybd_event(vk, 0, 2, 0)
        time.sleep(0.01)


def act_volume(a):
    op = norm(a.get("islem", ""))
    if op in ("ac", "artir", "yukselt", "up"):
        key(VK["up"], 5); return "Ses açıldı."
    if op in ("kis", "azalt", "dusur", "down"):
        key(VK["down"], 5); return "Ses kısıldı."
    if op in ("sessiz", "kapat", "mute"):
        key(VK["mute"]); return "Ses kapatıldı/açıldı."
    if op in ("ayarla", "set"):
        lvl = max(0, min(100, int(a.get("seviye", 50))))
        key(VK["down"], 50); key(VK["up"], lvl // 2)
        return f"Ses %{lvl} yapıldı."
    raise AgentError("İşlem: ac, kis, sessiz ya da ayarla.")


def act_media(a):
    op = norm(a.get("islem", ""))
    m = {"oynat": "play", "duraklat": "play", "devam": "play", "sonraki": "next", "onceki": "prev", "durdur": "stop"}
    if op not in m:
        raise AgentError("İşlem: oynat, duraklat, sonraki, onceki, durdur.")
    key(VK[m[op]])
    return "Tamam: " + op


def act_type_text(a):
    text = a.get("metin") or ""
    if not text or not WIN:
        raise AgentError("Yazılacak metin gerekli.")
    run(["powershell", "-NoProfile", "-Command", "$input | Set-Clipboard"], input=text)
    import ctypes
    u = ctypes.windll.user32
    time.sleep(0.2)
    u.keybd_event(0x11, 0, 0, 0); u.keybd_event(0x56, 0, 0, 0); u.keybd_event(0x56, 0, 2, 0); u.keybd_event(0x11, 0, 2, 0)
    return f"{len(text)} karakter aktif pencereye yazıldı."


def act_screenshot(a=None):
    try:
        from PIL import ImageGrab
    except ImportError:
        raise AgentError("Ekran görüntüsü için pillow paketi gerekli (kurulum betiği yükler).")
    img = ImageGrab.grab(all_screens=False).convert("RGB")
    img.thumbnail((1280, 1280))
    buf = io.BytesIO()
    img.save(buf, "JPEG", quality=80)
    return {"image": base64.b64encode(buf.getvalue()).decode(), "boyut": list(img.size)}


# ---------------------------------------------------------------- dosyalar
def safe_name(n):
    n = re.sub(r'[\\/:*?"<>|]+', " ", (n or "").strip()).strip(". ")[:80]
    return n or "not"


def act_write_file(a):
    os.makedirs(WORK, exist_ok=True)
    name = safe_name(a.get("ad"))
    if not os.path.splitext(name)[1]:
        name += ".txt"
    path = os.path.join(WORK, name)
    if os.path.exists(path):
        os.makedirs(VERS, exist_ok=True)
        bak = os.path.join(VERS, f"{name}.{time.strftime('%Y%m%d-%H%M%S')}")
        shutil.copy2(path, bak)
        STATE["undo"].append(("restore", path, bak))
    else:
        STATE["undo"].append(("delete_new", path, None))
    with open(path, "w", encoding="utf-8") as f:
        f.write(a.get("icerik") or "")
    return "Kaydedildi: " + path


def act_list_files(a=None):
    os.makedirs(WORK, exist_ok=True)
    items = []
    for p in sorted(glob.glob(os.path.join(WORK, "*")), key=os.path.getmtime, reverse=True)[:40]:
        items.append({"ad": os.path.basename(p), "klasor": os.path.isdir(p), "kb": round(os.path.getsize(p) / 1024) if os.path.isfile(p) else None,
                      "tarih": time.strftime("%Y-%m-%d %H:%M", time.localtime(os.path.getmtime(p)))})
    return {"klasor": WORK, "dosyalar": items}


def act_read_file(a):
    name = safe_name(a.get("ad"))
    path = os.path.join(WORK, name)
    if not os.path.isfile(path):
        raise AgentError("Dosya JARVIS klasöründe yok.")
    with open(path, encoding="utf-8", errors="replace") as f:
        return {"ad": name, "icerik": f.read(20000)}


def act_backup(a):
    src = os.path.expandvars(os.path.expanduser((a.get("klasor") or "").strip()))
    aliases = {"belgeler": os.path.join(HOME, "Documents"), "masaustu": os.path.join(HOME, "Desktop"),
               "resimler": os.path.join(HOME, "Pictures"), "indirilenler": os.path.join(HOME, "Downloads")}
    src = aliases.get(norm(src), src)
    if not os.path.isdir(src):
        raise AgentError("Yedeklenecek klasör bulunamadı.")
    if os.path.abspath(src).startswith(os.path.abspath(BACKUPS)):
        raise AgentError("Yedek klasörü kendini yedekleyemez.")
    os.makedirs(BACKUPS, exist_ok=True)
    dest = os.path.join(BACKUPS, f"{safe_name(os.path.basename(src.rstrip(os.sep)))}-{time.strftime('%Y%m%d-%H%M')}.zip")

    def job():
        n = 0
        try:
            with zipfile.ZipFile(dest, "w", zipfile.ZIP_DEFLATED) as z:
                for root, dirs, files in os.walk(src):
                    if os.path.abspath(root).startswith(os.path.abspath(BACKUPS)):
                        continue
                    for fn in files:
                        fp = os.path.join(root, fn)
                        try:
                            z.write(fp, os.path.relpath(fp, src)); n += 1
                        except Exception:
                            pass
            hist("backup_done", {"klasor": src}, True, f"{n} dosya → {dest}")
            push_event({"type": "info", "text": f"Yedekleme bitti: {n} dosya."})
        except Exception as e:
            hist("backup_done", {"klasor": src}, False, str(e))
    threading.Thread(target=job, daemon=True).start()
    return f"Yedekleme başladı: {src} → {dest}"


# ---------------------------------------------------------------- güç / performans
def act_power(a):
    op = norm(a.get("islem", ""))
    mins = max(0, min(240, int(a.get("dakika", 1) or 1)))
    if op in ("iptal", "vazgec"):
        run(["shutdown", "/a"]); return "Kapatma/yeniden başlatma iptal edildi."
    if op == "kilitle":
        if WIN:
            import ctypes; ctypes.windll.user32.LockWorkStation()
        return "Bilgisayar kilitlendi."
    if op in ("kapat", "yeniden baslat"):
        flag = "/s" if op == "kapat" else "/r"
        run(["shutdown", flag, "/t", str(mins * 60), "/c", "JARVIS: " + ("kapatma" if flag == "/s" else "yeniden başlatma") + " zamanlandı"])
        STATE["undo"].append(("shutdown_cancel", None, None))
        return f"Bilgisayar {mins} dakika sonra {'kapanacak' if flag == '/s' else 'yeniden başlayacak'}. İptal için 'iptal' de."
    raise AgentError("İşlem: kilitle, kapat, yeniden baslat ya da iptal.")


def act_optimize(a):
    op = norm(a.get("islem", ""))
    if op in ("guc plani", "performans"):
        r = run(["powercfg", "/setactive", "8c5e7fda-e8bf-4a96-9a85-a6e23a8c635c"])
        return "Yüksek performans güç planı açıldı." if r.returncode == 0 else "Güç planı değiştirilemedi: " + (r.stderr or r.stdout).strip()
    if op in ("temp temizle", "temizle"):
        tmp = os.environ.get("TEMP") or "/tmp"
        cut, freed, n = time.time() - 86400, 0, 0
        for root, dirs, files in os.walk(tmp, topdown=False):
            for fn in files:
                fp = os.path.join(root, fn)
                try:
                    if os.path.getmtime(fp) < cut:
                        s = os.path.getsize(fp); os.remove(fp); freed += s; n += 1
                except Exception:
                    pass
        return f"Geçici dosyalar temizlendi: {n} dosya, {round(freed / 2**20)} MB."
    if op in ("durum", "analiz"):
        return act_system_info()
    raise AgentError("İşlem: guc plani, temp temizle ya da durum.")


def act_undo(a=None):
    if not STATE["undo"]:
        raise AgentError("Geri alınacak işlem yok.")
    kind, path, bak = STATE["undo"].pop()
    if kind == "restore":
        shutil.copy2(bak, path); return "Dosyanın önceki hali geri yüklendi: " + path
    if kind == "delete_new":
        if os.path.exists(path):
            os.makedirs(VERS, exist_ok=True)
            shutil.move(path, os.path.join(VERS, os.path.basename(path) + ".silinen"))
        return "Yeni oluşturulan dosya geri alındı."
    if kind == "shutdown_cancel":
        run(["shutdown", "/a"]); return "Kapatma iptal edildi."
    raise AgentError("Geri alınamadı.")


# ---------------------------------------------------------------- işlem tablosu
ACTIONS = {
    # ad: (fonksiyon, riskli_mi, açıklama)
    "open_app": (act_open_app, False, "Uygulama ya da oyun açar"),
    "close_app": (act_close_app, True, "Uygulamayı kapatır"),
    "open_url": (act_open_url, False, "Tarayıcıda adres açar"),
    "search_web": (act_search_web, False, "İnternette arar"),
    "fetch_page": (act_fetch_page, False, "Web sayfasını okur"),
    "system_info": (act_system_info, False, "Sistem durumu"),
    "volume": (act_volume, False, "Ses seviyesi"),
    "media": (act_media, False, "Medya kontrolü"),
    "screenshot": (act_screenshot, False, "Ekran görüntüsü alır"),
    "type_text": (act_type_text, True, "Aktif pencereye yazı yazar"),
    "write_file": (act_write_file, False, "JARVIS klasörüne dosya yazar"),
    "list_files": (act_list_files, False, "JARVIS klasörünü listeler"),
    "read_file": (act_read_file, False, "JARVIS klasöründen dosya okur"),
    "open_folder": (lambda a: (os.makedirs(WORK, exist_ok=True), os.startfile(WORK) if WIN else None, "JARVIS klasörü açıldı.")[-1], False, "JARVIS klasörünü açar"),
    "backup": (act_backup, True, "Klasörü yedekler"),
    "power": (act_power, True, "Kilitle / kapat / yeniden başlat"),
    "optimize": (act_optimize, True, "Performans ayarları"),
    "undo": (act_undo, False, "Son işlemi geri alır"),
    "add_app": (act_add_app, True, "Uygulama tanıtır"),
    "list_apps": (act_list_apps, False, "Bulunan uygulamaları listeler"),
}
SAFE_DURING_ESTOP = {"system_info", "undo"}


def dispatch(name, args):
    if name not in ACTIONS:
        raise AgentError("Bilinmeyen işlem: " + name)
    fn, risky, _ = ACTIONS[name]
    if STATE["estop"] and name not in SAFE_DURING_ESTOP and not (name == "power" and norm(args.get("islem", "")) == "iptal"):
        raise AgentError("ACİL DURDURMA aktif. Sayfadan ya da Ctrl+Alt+End ile kaldır.")
    if risky and not (name == "power" and norm(args.get("islem", "")) == "iptal") and args.get("confirmed") is not True:
        raise AgentError("Bu işlem için onay gerekli.")
    return fn(args)


def push_event(ev):
    ev["t"] = time.time()
    with LOCK:
        STATE["events"].append(ev)
        STATE["events"] = STATE["events"][-50:]


# ---------------------------------------------------------------- HTTP
class H(BaseHTTPRequestHandler):
    server_version = "JARVIS-Agent/" + VERSION

    def log_message(self, *a):
        pass

    def origin_ok(self):
        o = self.headers.get("Origin")
        if o is None:
            return True  # yerel program (curl, PowerShell)
        return any(o == x or o.startswith(x + ":") or o.startswith(x + "/") for x in CFG["origins"])

    def cors(self):
        o = self.headers.get("Origin")
        if o and self.origin_ok():
            self.send_header("Access-Control-Allow-Origin", o)
            self.send_header("Vary", "Origin")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, X-Jarvis-Token")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Private-Network", "true")
        self.send_header("Access-Control-Max-Age", "600")

    def reply(self, code, obj):
        body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.cors()
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def proxy_ollama(self, method):
        """Telefon (Tailscale) için: /ollama/... isteklerini yerel Ollama'ya iletir, akışı bozmadan geri yollar."""
        if not self.authed():
            return
        target = "http://127.0.0.1:11434" + self.path[len("/ollama"):]
        data = None
        if method == "POST":
            n = int(self.headers.get("Content-Length") or 0)
            if n > 30_000_000:
                return self.reply(413, {"ok": False, "error": "İstek çok büyük."})
            data = self.rfile.read(n)
        req = urllib.request.Request(target, data=data, method=method, headers={"Content-Type": self.headers.get("Content-Type", "application/json")})
        try:
            r = urllib.request.urlopen(req, timeout=600)
            code = r.status
        except urllib.error.HTTPError as e:
            r, code = e, e.code
        except Exception as e:
            return self.reply(502, {"ok": False, "error": "Ollama'ya ulaşılamadı: " + str(e)})
        self.send_response(code)
        self.cors()
        self.send_header("Content-Type", r.headers.get("Content-Type", "application/json"))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.close_connection = True
        try:
            while True:
                chunk = r.read1(65536) if hasattr(r, "read1") else r.read(65536)
                if not chunk:
                    break
                self.wfile.write(chunk)
                self.wfile.flush()
        except (BrokenPipeError, ConnectionResetError):
            pass

    def do_OPTIONS(self):
        self.send_response(204 if self.origin_ok() else 403)
        self.cors()
        self.end_headers()

    def authed(self):
        if not self.origin_ok():
            self.reply(403, {"ok": False, "error": "Bu siteye izin verilmiyor."}); return False
        if not secrets.compare_digest(self.headers.get("X-Jarvis-Token", ""), CFG["token"]):
            self.reply(401, {"ok": False, "error": "Eşleşme kodu yanlış."}); return False
        return True

    def body(self):
        n = int(self.headers.get("Content-Length") or 0)
        if n > 2_000_000:
            raise AgentError("İstek çok büyük.")
        return json.loads(self.rfile.read(n) or b"{}")

    def do_GET(self):
        u = urllib.parse.urlparse(self.path)
        if u.path.startswith("/ollama/"):
            return self.proxy_ollama("GET")
        if u.path == "/ping":
            return self.reply(200, {"ok": True, "name": "JARVIS Agent Core", "version": VERSION})
        if not self.authed():
            return
        if u.path == "/status":
            return self.reply(200, {"ok": True, "estop": STATE["estop"], "version": VERSION,
                                    "actions": {k: {"riskli": v[1], "aciklama": v[2]} for k, v in ACTIONS.items()},
                                    "listen": WAKE["status"], "system": act_system_info()})
        if u.path == "/events":
            since = float(urllib.parse.parse_qs(u.query).get("since", ["0"])[0] or 0)
            STATE["last_poll"] = time.time()
            with LOCK:
                ev = [e for e in STATE["events"] if e["t"] > since]
            return self.reply(200, {"ok": True, "events": ev, "now": time.time()})
        if u.path == "/state":
            try:
                with open(STATE_PATH, encoding="utf-8") as f:
                    return self.reply(200, {"ok": True, "state": json.load(f)})
            except Exception:
                return self.reply(200, {"ok": True, "state": None})
        if u.path == "/history":
            n = int(urllib.parse.parse_qs(u.query).get("n", ["50"])[0])
            rows = []
            try:
                with open(HIST_PATH, encoding="utf-8") as f:
                    rows = [json.loads(x) for x in f.readlines()[-n:]]
            except Exception:
                pass
            return self.reply(200, {"ok": True, "history": rows[::-1]})
        self.reply(404, {"ok": False, "error": "Bulunamadı"})

    def do_POST(self):
        u = urllib.parse.urlparse(self.path)
        if u.path.startswith("/ollama/"):
            return self.proxy_ollama("POST")
        if not self.authed():
            return
        if u.path == "/state":
            try:
                n = int(self.headers.get("Content-Length") or 0)
                if n > 8_000_000:
                    return self.reply(413, {"ok": False, "error": "Durum çok büyük."})
                new = json.loads(self.rfile.read(n) or b"{}")
                cur = None
                try:
                    with open(STATE_PATH, encoding="utf-8") as f:
                        cur = json.load(f)
                except Exception:
                    pass
                if cur and (cur.get("updated") or 0) > (new.get("updated") or 0):
                    return self.reply(200, {"ok": True, "newer": True, "state": cur})
                tmp = STATE_PATH + ".tmp"
                with open(tmp, "w", encoding="utf-8") as f:
                    json.dump(new, f, ensure_ascii=False)
                os.replace(tmp, STATE_PATH)
                return self.reply(200, {"ok": True, "saved": True})
            except Exception as e:
                return self.reply(400, {"ok": False, "error": str(e)})
        try:
            data = self.body()
        except Exception as e:
            return self.reply(400, {"ok": False, "error": str(e)})
        if u.path == "/estop":
            STATE["estop"] = bool(data.get("on", True))
            hist("estop", {"on": STATE["estop"]}, True, "Acil durdurma " + ("AÇIK" if STATE["estop"] else "kapalı"))
            return self.reply(200, {"ok": True, "estop": STATE["estop"]})
        if u.path == "/quit":
            self.reply(200, {"ok": True}); STATE["quit"] = True
            threading.Thread(target=lambda: (time.sleep(0.3), os._exit(0)), daemon=True).start(); return
        if u.path == "/action":
            name, args = data.get("name", ""), data.get("args") or {}
            try:
                res = dispatch(name, args)
                hist(name, args, True, res if isinstance(res, str) else {k: v for k, v in res.items() if k != "image"} if isinstance(res, dict) else res)
                return self.reply(200, {"ok": True, "result": res})
            except AgentError as e:
                hist(name, args, False, str(e)); return self.reply(200, {"ok": False, "error": str(e)})
            except Exception as e:
                log("action error", name, repr(e)); hist(name, args, False, repr(e))
                return self.reply(200, {"ok": False, "error": "Hata: " + str(e)})
        self.reply(404, {"ok": False, "error": "Bulunamadı"})


# ---------------------------------------------------------------- uyandırma (Hey JARVIS + el şaklatma)
WAKE = {"status": "kapalı", "last": 0.0}


def open_page(reason):
    url = CFG["page"] + ("?wake=" + reason if reason else "")
    edge = [p for p in (os.path.join(PF86, r"Microsoft\Edge\Application\msedge.exe"), os.path.join(PF, r"Microsoft\Edge\Application\msedge.exe")) if os.path.exists(p)]
    try:
        if edge:
            subprocess.Popen([edge[0], "--app=" + url])
        else:
            webbrowser.open(url)
    except Exception as e:
        log("sayfa açılamadı", e)


def fire_wake(kind):
    now = time.time()
    if now - WAKE["last"] < 4 or STATE["estop"]:
        return
    WAKE["last"] = now
    log("uyandırma:", kind)
    hist("wake", {"by": kind}, True, "Uyandırıldı")
    if now - STATE["last_poll"] < 8:
        push_event({"type": "wake", "by": kind})
    else:
        open_page(kind)


def listener():
    if not (CFG.get("listen") or CFG.get("clap")):
        return
    try:
        import numpy as np
        import sounddevice as sd
    except Exception as e:
        WAKE["status"] = "mikrofon paketleri yok (sounddevice/numpy)"; log(WAKE["status"], e); return
    oww = None
    if CFG.get("listen"):
        try:
            import openwakeword
            from openwakeword.model import Model
            try:
                openwakeword.utils.download_models(model_names=["hey_jarvis"])
            except TypeError:
                openwakeword.utils.download_models()
            oww = Model(wakeword_models=["hey_jarvis"], inference_framework="onnx")
        except Exception as e:
            log("Hey JARVIS modeli yüklenemedi:", repr(e))
    WAKE["status"] = ("Hey JARVIS + " if oww else "") + ("el şaklatma" if CFG.get("clap") else "") or "kapalı"
    thr = [0.55, 0.35, 0.2][int(CFG.get("clap_sensitivity", 1))]
    bg, last, first = 0.01, 0.0, 0.0
    while not STATE["quit"]:
        try:
            with sd.InputStream(samplerate=16000, channels=1, dtype="int16", blocksize=1280) as st:
                log("dinleyici başladı:", WAKE["status"])
                while not STATE["quit"]:
                    data, _ = st.read(1280)
                    x = data[:, 0]
                    if oww is not None:
                        p = oww.predict(x)
                        if p and max(p.values()) >= float(CFG.get("wake_threshold", 0.5)):
                            fire_wake("jarvis")
                    if CFG.get("clap"):
                        f = x.astype("float32") / 32768.0
                        # 1280 örneği 4 parçada incele (keskin vuruşu kaçırmamak için)
                        for seg in f.reshape(4, 320):
                            pk = float(np.abs(seg).max()); rms = float(np.sqrt((seg * seg).mean())); now = time.time()
                            if pk > thr and rms > bg * 5 and now - last > 0.14:
                                last = now
                                if first and 0.16 < now - first < 0.9:
                                    first = 0.0; fire_wake("clap")
                                else:
                                    first = now
                            elif rms < bg * 3:
                                bg = max(0.002, bg * 0.985 + rms * 0.015)
                            if first and now - first > 0.9:
                                first = 0.0
        except Exception as e:
            WAKE["status"] = "mikrofon hatası"; log("dinleyici hatası:", repr(e)); time.sleep(5)


def hotkey_thread():
    """Ctrl+Alt+End: acil durdurma aç/kapat."""
    if not WIN:
        return
    import ctypes
    from ctypes import wintypes
    u = ctypes.windll.user32
    if not u.RegisterHotKey(None, 1, 0x0002 | 0x0001, 0x23):  # MOD_CONTROL|MOD_ALT, VK_END
        log("Acil durdurma kısayolu kaydedilemedi."); return
    msg = wintypes.MSG()
    while u.GetMessageW(ctypes.byref(msg), None, 0, 0) != 0:
        if msg.message == 0x0312:
            STATE["estop"] = not STATE["estop"]
            hist("estop", {"on": STATE["estop"], "by": "kısayol"}, True, "Acil durdurma " + ("AÇIK" if STATE["estop"] else "kapalı"))
            push_event({"type": "estop", "on": STATE["estop"]})
            try:
                u.MessageBeep(0x10 if STATE["estop"] else 0x40)
            except Exception:
                pass


# ---------------------------------------------------------------- başlangıç
def port_open(port):
    s = socket.socket(); s.settimeout(0.5)
    try:
        return s.connect_ex(("127.0.0.1", port)) == 0
    finally:
        s.close()


def ensure_ollama():
    if not CFG.get("start_ollama") or port_open(11434):
        return
    env = dict(os.environ, OLLAMA_ORIGINS=CFG.get("ollama_origins", ""))
    app = os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs", "Ollama", "ollama app.exe")
    try:
        if os.path.exists(app):
            subprocess.Popen([app], env=env)
        else:
            subprocess.Popen(["ollama", "serve"], env=env, creationflags=0x08000000 if WIN else 0)
        log("Ollama başlatıldı.")
    except Exception as e:
        log("Ollama başlatılamadı:", e)


def main():
    port = int(CFG.get("port", 8770))
    if port_open(port):
        log("JARVIS Agent zaten çalışıyor."); return
    srv = ThreadingHTTPServer(("127.0.0.1", port), H)
    log(f"JARVIS Agent Core {VERSION} hazır → http://localhost:{port}")
    log(f"EŞLEŞME KODU: {CFG['token']}   (JARVIS > Ayarlar > Agent Core bölümüne yaz)")
    threading.Thread(target=ensure_ollama, daemon=True).start()
    threading.Thread(target=listener, daemon=True).start()
    threading.Thread(target=hotkey_thread, daemon=True).start()
    if CFG.get("open_on_start") and "--no-open" not in sys.argv:
        threading.Timer(4.0, lambda: open_page("")).start()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
