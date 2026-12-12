# -*- coding: utf-8 -*-
"""JARVIS masaüstü uygulaması (JARVIS.exe).

Agent Core'u kendi içinde çalıştırır, sistem tepsisine simge koyar ve
JARVIS arayüzünü Edge uygulama penceresinde açar. Python kurmaya gerek yoktur.
"""
import os
import sys
import time
import json
import threading
import subprocess
import urllib.request

HERE = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "agent"))

import jarvis_agent as A  # noqa: E402

TITLE = "JARVIS"
STARTUP_DIR = os.path.join(os.environ.get("APPDATA", ""), r"Microsoft\Windows\Start Menu\Programs\Startup")
LNK = os.path.join(STARTUP_DIR, "JARVIS.lnk")
OLD_LNK = os.path.join(STARTUP_DIR, "JARVIS Agent.lnk")
DESK_LNK = os.path.join(os.path.join(os.environ.get("USERPROFILE", ""), "Desktop"), "JARVIS.lnk")
NOWIN = 0x08000000


def msgbox(text, title=TITLE, flags=0x40):
    try:
        import ctypes
        return ctypes.windll.user32.MessageBoxW(None, text, title, flags | 0x40000)
    except Exception:
        return 0


def ps(cmd):
    try:
        subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", cmd],
                       capture_output=True, timeout=30, creationflags=NOWIN)
    except Exception as e:
        A.log("powershell hatası", e)


def make_shortcut(path, args=""):
    exe = sys.executable
    ps("$w=New-Object -ComObject WScript.Shell;$s=$w.CreateShortcut('%s');$s.TargetPath='%s';$s.Arguments='%s';"
       "$s.WorkingDirectory='%s';$s.IconLocation='%s,0';$s.Description='JARVIS';$s.Save()"
       % (path.replace("'", "''"), exe.replace("'", "''"), args, os.path.dirname(exe).replace("'", "''"), exe.replace("'", "''")))


def first_run():
    """Bir kez: eski Python Agent kısayolunu kaldır, başlangıç/masaüstü kısayolu, OLLAMA_ORIGINS."""
    if not getattr(sys, "frozen", False):
        return
    if os.path.exists(OLD_LNK):
        try:
            os.remove(OLD_LNK); A.log("Eski 'JARVIS Agent' başlangıç kısayolu kaldırıldı (artık JARVIS.exe çalışıyor).")
        except Exception:
            pass
    if A.CFG.get("exe_setup_done") != sys.executable:
        if A.CFG.get("autostart", True):
            make_shortcut(LNK, "--tray")
        make_shortcut(DESK_LNK)
        if A.CFG.get("ollama_origins"):
            subprocess.run(["setx", "OLLAMA_ORIGINS", A.CFG["ollama_origins"]], capture_output=True, creationflags=NOWIN)
        A.CFG["exe_setup_done"] = sys.executable
        A.save_cfg(A.CFG)
        msgbox("JARVIS kuruldu.\n\n• Sağ alttaki tepsi simgesinden yönetebilirsin.\n• Bilgisayar açılınca kendiliğinden başlar.\n"
               "• Masaüstüne JARVIS kısayolu eklendi.\n\nEşleşme kodun: %s\n(Tepsi menüsünden kopyalayabilirsin.)" % A.CFG["token"])


def stop_old_agent(port):
    """Eski pythonw Agent çalışıyorsa kapat ki port bize kalsın."""
    try:
        req = urllib.request.Request("http://127.0.0.1:%d/quit" % port, data=b"{}", method="POST",
                                     headers={"X-Jarvis-Token": A.CFG["token"], "Content-Type": "application/json"})
        urllib.request.urlopen(req, timeout=3)
    except Exception:
        pass
    ps("Get-CimInstance Win32_Process | ? { $_.CommandLine -match 'jarvis_agent\\.py' } | % { Stop-Process -Id $_.ProcessId -Force }")
    for _ in range(20):
        if not A.port_open(port):
            return True
        time.sleep(0.3)
    return not A.port_open(port)


def running_is_exe(port):
    try:
        with urllib.request.urlopen("http://127.0.0.1:%d/ping" % port, timeout=2) as r:
            return json.loads(r.read()).get("desktop") is True
    except Exception:
        return False


def start_agent():
    port = int(A.CFG.get("port", 8770))
    if A.port_open(port):
        if running_is_exe(port):
            A.open_page(""); return None  # JARVIS.exe zaten açık: sadece pencereyi aç
        stop_old_agent(port)
    A.DESKTOP = True
    srv = A.ThreadingHTTPServer(("127.0.0.1", port), A.H)
    A.log("JARVIS masaüstü %s · Agent Core %s hazır → http://localhost:%d" % (A.VERSION, A.VERSION, port))
    threading.Thread(target=A.ensure_ollama, daemon=True).start()
    threading.Thread(target=A.listener, daemon=True).start()
    threading.Thread(target=A.hotkey_thread, daemon=True).start()
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


def toggle_autostart(icon=None, item=None):
    on = not os.path.exists(LNK)
    if on:
        make_shortcut(LNK, "--tray")
    else:
        try:
            os.remove(LNK)
        except Exception:
            pass
    A.CFG["autostart"] = on; A.save_cfg(A.CFG)


def tray(srv):
    import pystray
    from PIL import Image
    img = Image.open(os.path.join(HERE, "icon-192.png"))

    def copy_token(icon, item):
        subprocess.run("clip", input=A.CFG["token"].encode("utf-16-le"), creationflags=NOWIN)
        icon.notify("Eşleşme kodu panoya kopyalandı.", TITLE)

    def show_token(icon, item):
        msgbox("Eşleşme kodun:\n\n%s\n\nJARVIS > Ayarlar > Agent Core (ya da Telefon / uzak bağlantı) kutusuna yaz.\nKimseyle paylaşma." % A.CFG["token"])

    def estop(icon, item):
        A.STATE["estop"] = not A.STATE["estop"]
        A.push_event({"type": "estop", "on": A.STATE["estop"]})
        icon.notify("Acil durdurma " + ("AÇIK: JARVIS bilgisayara dokunamaz." if A.STATE["estop"] else "kapalı."), TITLE)

    def openf(path):
        def f(icon, item):
            os.makedirs(path, exist_ok=True); os.startfile(path)
        return f

    def quit_(icon, item):
        A.STATE["quit"] = True
        try:
            A.act_clip_stop({})
        except Exception:
            pass
        icon.stop()
        try:
            srv.shutdown()
        except Exception:
            pass

    menu = pystray.Menu(
        pystray.MenuItem("JARVIS'i aç", lambda i, it: A.open_page(""), default=True),
        pystray.MenuItem("Eşleşme kodunu kopyala", copy_token),
        pystray.MenuItem("Eşleşme kodunu göster", show_token),
        pystray.Menu.SEPARATOR,
        pystray.MenuItem("Klipler klasörü", openf(A.CLIPS)),
        pystray.MenuItem("JARVIS dosyaları", openf(A.WORK)),
        pystray.MenuItem("Kayıt dosyası (log)", openf(A.APP)),
        pystray.Menu.SEPARATOR,
        pystray.MenuItem("Acil durdurma", estop, checked=lambda it: A.STATE["estop"]),
        pystray.MenuItem("Bilgisayar açılınca başlasın", toggle_autostart, checked=lambda it: os.path.exists(LNK)),
        pystray.Menu.SEPARATOR,
        pystray.MenuItem("Çıkış", quit_),
    )
    icon = pystray.Icon("JARVIS", img, "JARVIS · Agent %s" % A.VERSION, menu)

    def ready(ic):
        ic.visible = True
        try:
            ic.notify("JARVIS çalışıyor. Simgeye çift tıklayınca açılır.", TITLE)
        except Exception:
            pass
    icon.run(setup=ready)


def selftest():
    out = os.path.join(os.environ.get("TEMP", "."), "jarvis_selftest.txt")
    res = {"agent": A.VERSION}
    for m in ("pystray", "PIL", "numpy", "sounddevice", "psutil"):
        try:
            mod = __import__(m); res[m] = getattr(mod, "__version__", "ok")
        except Exception as e:
            res[m] = "HATA: %r" % e
    res["icon"] = os.path.exists(os.path.join(HERE, "icon-192.png"))
    res["ffmpeg"] = A.ffmpeg_path() or "yok"
    with open(out, "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False)


def main():
    if "--selftest" in sys.argv:
        return selftest()
    first_run()
    srv = start_agent()
    if srv is None:
        return
    if "--tray" not in sys.argv or A.CFG.get("open_on_start"):
        threading.Timer(2.5, lambda: A.open_page("")).start()
    try:
        tray(srv)
    except Exception as e:
        A.log("tepsi simgesi açılamadı:", repr(e))
        while not A.STATE["quit"]:
            time.sleep(1)


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        A.log("JARVIS.exe hatası:", repr(e))
        msgbox("JARVIS başlatılamadı:\n\n%s\n\nAyrıntı: %%APPDATA%%\\JARVIS klasöründeki kayıt dosyası." % e, flags=0x10)
