"""Kullanıcının seçtiği CSV dosyalarıyla yalnızca yerelde çalışan başlatıcı."""
from datetime import datetime
from pathlib import Path
import os
import sys
import subprocess
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, simpledialog

ROOT = Path(__file__).resolve().parent


def command(mode, choose, ask):
    if mode == "demo":
        return [], "Denetim"
    if mode == "forward_demo":
        return ["--aktarim"], "Aktarim"
    if mode == "ledger":
        p = choose("İki modelin tahminleri")
        if p:
            t = choose("Gerçekleşen değerler ve düzeltmeler")
            if t:
                return ["--tahmin",p,"--gercek",t], "Karar"
        return None
    f = choose("Saatlik ölçümler")
    if not f:
        return None
    args = ["--veri",f]
    if mode == "delays":
        g = choose("Ölçüm dosyasıyla aynı düzende gecikme saatleri")
        if not g:
            return None
        args += ["--gecikme",g]
    n = ask()
    if mode == "forward":
        return (args + ["--aktarim","--gun",str(n)],"Aktarim") if n else None
    return (args + ["--gun",str(n)],"Ozel") if n else None


def main():
    root = tk.Tk()
    root.title("TKX-Lab   /   Tahmin denetimi")
    root.resizable(False,False)
    box = ttk.Frame(root,padding=26)
    box.grid()
    ttk.Label(box,text="TKX  /  LAB",foreground="#00675a",font=("Segoe UI",11,"bold")).pack(anchor="w")
    ttk.Label(box,text="Tahmin denetimi",font=("Segoe UI",21,"bold")).pack(anchor="w",pady=6)
    ttk.Label(box,text="Tüm işlemler bu bilgisayarda yapılır. Dosyalar dışarı gönderilmez.").pack(anchor="w",pady=(0,14))
    state = tk.StringVar(value="Hazır")
    buttons = []
    def open_file(p):
        try:
            os.startfile(str(p))
        except OSError as err:
            messagebox.showerror("Dosya açılamadı",str(err))
    def start(mode):
        params = command(mode,lambda title:filedialog.askopenfilename(title=title,filetypes=[("CSV","*.csv")]),
                         lambda:simpledialog.askinteger("Test süresi",
                         "Pencere kaç gün? İki pencereye ek 32 gün gerekir." if mode=="forward" else
                         "Kaç tam gün? Öncesinde 28 gün geçmiş gerekir.",initialvalue=90,minvalue=1))
        if not params:
            return
        args,name = params
        folder=ROOT/"raporlar"/datetime.now().strftime("%Y%m%d-%H%M%S-%f")
        folder.mkdir(parents=True)
        errfile = folder/"calisma.txt"
        with errfile.open("w",encoding="utf-8") as log:
            proc=subprocess.Popen([sys.executable,"-B",str(ROOT/"tkx.py"),*args,"--cikti",str(folder)],
                                  cwd=ROOT,env=dict(os.environ,PYTHONIOENCODING="utf-8"),
                                  stdout=log,stderr=log,creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
        state.set("Hesaplanıyor…")
        for b in buttons:
            b.state(["disabled"])
        def tick():
            if proc.poll() is None:
                root.after(150,tick)
                return
            for b in buttons:
                b.state(["!disabled"])
            if proc.returncode:
                state.set("Girdiler kontrol edilmeli.")
                messagebox.showerror("İşlem tamamlanamadı",errfile.read_text(encoding="utf-8",errors="replace")[-800:])
            else:
                state.set("Hazır • "+folder.name)
                open_file(folder/(name+".html"))
        tick()
    for label,mode in [("Örnek denetimi yeniden hesapla","demo"),("Ölçüm CSV'si ile gecikme deneyi","data"),
                       ("Kritik kanalları sonraki dönemlerde sına · Örnek","forward_demo"),
                       ("Kritik kanalları sonraki dönemlerde sına · CSV","forward"),
                       ("Ölçüm ve gecikme dosyalarını karşılaştır","delays"),("İki modelin tahmin geçmişini denetle","ledger")]:
        b=ttk.Button(box,text=label,command=lambda m=mode:start(m),padding=9)
        buttons.append(b)
        b.pack(fill="x",pady=3)
    ttk.Label(box,textvariable=state).pack(anchor="w",pady=12)
    for text,path in [("Hazır örneği aç","raporlar/Denetim.html"),("Rapor klasörünü aç","raporlar")]:
        if not (ROOT/path).exists():
            continue
        ttk.Button(box,text=text,command=lambda p=path:open_file(ROOT/p)).pack(side="left",padx=(0,6))
    root.mainloop()


if __name__ == "__main__":
    main()
