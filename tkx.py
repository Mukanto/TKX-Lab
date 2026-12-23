"""TKX-Lab yerel komut satırı."""
from argparse import ArgumentParser
from pathlib import Path
from html import escape
import json
from motor import run
from kayit import audit

ROOT = Path(__file__).resolve().parent


def evidence_html(result):
    def cell(v):
        return escape(str(v)) if v is not None else "—"
    rows = []
    for h in result["history"]:
        row = [h["time"], h["pending"], h["observed"]]
        row += [f"{m:.5g}" for m in h["mae"]] if h["mae"] else [None,None]
        row += [h["status"], h["preferred"], ", ".join(str(x["row"]) for x in h["events"])]
        rows.append("<tr>"+"".join("<td>"+cell(v)+"</td>" for v in row)+"</tr>")
    cols = ["An (UTC)", "Bekleyen", "Gelen", *[s+" MAE" for s in result["models"]], "Durum", "Düşük hata", "Gerçekleşme satırları"]
    return f"""<!doctype html><html lang="tr"><meta charset="utf-8"><title>TKX • Karar geçmişi</title>
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <style>body{{margin:5% auto;width:90%;max-width:1150px;font:16px/1.55 Segoe UI,sans-serif;background:#f5f6f2;color:#153739}}
    table{{border-collapse:collapse;width:100%;background:white}}th,td{{text-align:left;padding:12px;border-bottom:1px solid #dae2dc}}
    th{{background:#123e3c;color:white}}div{{overflow:auto}}p{{max-width:83ch}}b{{color:#006758}}</style>
    <b>TKX / LAB &nbsp; · &nbsp; HARİCİ TAHMİNLER</b><h1>Karar geçmişi</h1>
    <p>{result["total"]} eşleşmiş tahmin çifti. İlk görünüm son tahminin üretildiği anda başlar. Her yeni ölçüm veya düzeltme ayrı bir görünüm oluşturur. Eksik sonuç varken hata geçicidir. Zaman ihlali veya eksik girdi beyanı tüm karşılaştırmayı durdurur.</p>
    <div><table><tr>{''.join('<th>'+cell(k)+'</th>' for k in cols)}</tr>{''.join(rows)}</table></div>
    <p><b>İhlaller</b> {cell(result['violations'])} · <b>Son girdi zamanı belirsiz satırlar</b> {cell(result['unknown'])}</p>
    <p>Girdi saatleri beyana dayanır. Bu denetim eğitim verisini incelemez. Aynı anda gelen sonuçlar birlikte uygulanır. Dosyadaki olaylarla geçmiş yeniden hesaplanır.</p></html>"""


def main():
    p = ArgumentParser(description="Yerel tahmin denetimi")
    p.add_argument("--veri", type=Path, help="Saatlik ölçüm CSV")
    p.add_argument("--gecikme", type=Path, help="Aynı düzende gecikme saatleri")
    p.add_argument("--gun", type=int, default=90)
    p.add_argument("--tahmin", type=Path)
    p.add_argument("--gercek", type=Path)
    p.add_argument("--cikti", type=Path, default=ROOT / "raporlar")
    args = p.parse_args()
    if bool(args.tahmin) != bool(args.gercek) or (args.tahmin and (args.veri or args.gecikme)):
        p.error("--tahmin ve --gercek birlikte, ölçüm kipinden ayrı kullanılmalı.")
    if args.gecikme and not args.veri:
        p.error("--gecikme için --veri gerekli.")
    try:
        out = args.cikti
        out.mkdir(exist_ok=True, parents=True)
        if args.tahmin:
            data = audit(args.tahmin, args.gercek)
            html = evidence_html(data)
            stem = "Karar"
        else:
            paths = [args.veri] if args.veri else [ROOT.parent/"psc"/"data"/f"{n}.csv" for n in ("ECL","ETTh2")]
            data = [run(path, args.gun, args.gecikme) for path in paths]
            payload = json.dumps(data, ensure_ascii=False, allow_nan=False).replace("<", r"\u003c")
            html = (ROOT/"rapor.html").read_text(encoding="utf-8").replace("__RESULTS__", payload)
            stem = "Denetim" if not args.veri else "Ozel"
        for suffix, content in ((".html", html), (".json", json.dumps(data, ensure_ascii=False, allow_nan=False, indent=2))):
            dest = out / (stem + suffix)
            if dest.resolve() in {i.resolve() for i in (args.veri,args.gecikme,args.tahmin,args.gercek) if i}:
                p.error("Girdi ve çıktı aynı olamaz.")
            dest.write_text(content, encoding="utf-8")
            print(dest)
    except (ValueError, OSError, OverflowError) as problem:
        p.error(str(problem))


if __name__ == "__main__":
    main()
