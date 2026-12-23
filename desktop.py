"""Offline Windows launcher for local CSV files."""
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
        return [], "Audit"
    if mode == "forward_demo":
        return ["--transfer"], "Transfer"
    if mode == "sources_demo":
        return ["--sources"], "Sources"
    if mode == "weekly":
        path = choose("Hourly CSV or K16 archive")
        return (["--weekly", path], "Weekly") if path else None
    if mode == "receipts":
        path = choose("Request log")
        return (["--receipts", path], "Receipts") if path else None
    if mode == "agws":
        first = choose("2025 AGWS hourly CSV")
        second = choose("2026 AGWS hourly CSV") if first else None
        return (["--optimize", first, second, "--daily-source", "Solar"], "Access") if second else None
    if mode == "arrivals":
        path = choose("Hourly arrival log")
        n = ask() if path else None
        return (["--arrivals", path, "--days", str(n)], "Arrivals") if n else None
    if mode == "ledger":
        p = choose("Paired forecasts")
        if p:
            t = choose("Outcomes and revisions")
            if t:
                return ["--forecasts",p,"--outcomes",t], "Decision"
        return None
    f = choose("Hourly measurements")
    if not f:
        return None
    args = ["--data",f]
    if mode == "delays":
        g = choose("Matching CSV of delays in hours")
        if not g:
            return None
        args += ["--delay",g]
    n = ask()
    if mode == "sources":
        return (args + ["--sources", "--days", str(n)], "Sources") if n else None
    if mode == "forward":
        return (args + ["--transfer","--days",str(n)],"Transfer") if n else None
    return (args + ["--days",str(n)],"Custom") if n else None


def main():
    root = tk.Tk()
    root.title("TKX-Lab   /   Forecast audit")
    root.resizable(False,False)
    box = ttk.Frame(root,padding=26)
    box.grid()
    ttk.Label(box,text="TKX  /  LAB",foreground="#00675a",font=("Segoe UI",11,"bold")).pack(anchor="w")
    ttk.Label(box,text="Forecast audit",font=("Segoe UI",21,"bold")).pack(anchor="w",pady=6)
    ttk.Label(box,text="All calculations and files stay on this computer.").pack(anchor="w",pady=(0,14))
    state = tk.StringVar(value="Ready")
    buttons = []
    def open_file(p):
        try:
            os.startfile(str(p))
        except OSError as err:
            messagebox.showerror("Cannot open file",str(err))
    def start(mode):
        params = command(mode,lambda title:filedialog.askopenfilename(title=title,filetypes=[("JSONL","*.jsonl")] if mode=="receipts" else [("Weekly panel","*.csv *.zip")] if mode=="weekly" else [("CSV","*.csv")]),
                         lambda:simpledialog.askinteger("Test duration",
                         "Days per window? Allow two windows plus 32 days." if mode in ("forward", "sources") else
                         "How many full days? Allow 28 days of prior history.",initialvalue=90,minvalue=1))
        if not params:
            return
        args,name = params
        folder=ROOT/"reports"/datetime.now().strftime("%Y%m%d-%H%M%S-%f")
        folder.mkdir(parents=True)
        errfile = folder/"run.txt"
        with errfile.open("w",encoding="utf-8") as log:
            proc=subprocess.Popen([sys.executable,"-B",str(ROOT/"tkx.py"),*args,"--output",str(folder)],
                                  cwd=ROOT,env=dict(os.environ,PYTHONIOENCODING="utf-8"),
                                  stdout=log,stderr=log,creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
        state.set("Computing…")
        for b in buttons:
            b.state(["disabled"])
        def tick():
            if proc.poll() is None:
                root.after(150,tick)
                return
            for b in buttons:
                b.state(["!disabled"])
            if proc.returncode:
                state.set("Check inputs.")
                messagebox.showerror("Could not finish",errfile.read_text(encoding="utf-8",errors="replace")[-800:])
            else:
                state.set("Ready • "+folder.name)
                open_file(folder/(name+".html"))
        tick()
    for label,mode in [("Recalculate example audit","demo"),("Simulate delays · CSV","data"),
                       ("Test raw savings in later periods · Example","forward_demo"),
                       ("Test raw savings in later periods · CSV","forward"),
                       ("Scale-free rankings and source links · Example","sources_demo"),
                       ("Scale-free rankings and source links · CSV","sources"),
                       ("Weekly reliability and abstention · CSV or ZIP","weekly"),
                       ("Replay hourly arrivals and polling · CSV","arrivals"),
                       ("Compare request costs · JSONL","receipts"),
                       ("Optimize shared polling · AGWS 2025 and 2026","agws"),
                       ("Compare measurements and delays","delays"),("Audit paired forecast history","ledger")]:
        b=ttk.Button(box,text=label,command=lambda m=mode:start(m),padding=6)
        buttons.append(b)
        b.pack(fill="x",pady=3)
    ttk.Label(box,textvariable=state).pack(anchor="w",pady=12)
    for text,path in [("Open existing audit","reports/Audit.html"),("Open reports folder","reports")]:
        if not (ROOT/path).exists():
            continue
        ttk.Button(box,text=text,command=lambda p=path:open_file(ROOT/p)).pack(side="left",padx=(0,6))
    root.mainloop()


if __name__ == "__main__":
    main()
