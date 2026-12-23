"""Self-contained report; local HTML, no remote fonts, scripts or data calls."""
from collections import Counter
from html import escape


def num(v):
    return f"{v:,.3f}".translate(str.maketrans(".,", ",."))


def table(head, rows):
    header = "".join(f"<th>{s}</th>" for s in head)
    body = "".join("<tr>"+"".join(f"<td>{s}</td>" for s in row)+"</tr>" for row in rows)
    return f"<div class='scroll'><table><thead><tr>{header}</tr></thead><tbody>{body}</tbody></table></div>"


def report(data):
    names = [escape(s) for s in data["names"]]
    def channels(ids):
        return ", ".join(names[i] for i in ids) or "—"
    def delta(x):
        ci = x["ci"]
        return (num(x["delta"]) + f" [{num(ci[0])}, {num(ci[1])}]" if ci else "Tek dönem")
    groups = data["results"]
    main = groups["12-1"]
    info = main["summary"]
    n = info["n"]
    top, freq = Counter(row["chosen"][0] for row in main["rows"]).most_common(1)[0]
    same = sum(r["chosen"]==r["volume"] for r in main["rows"])
    summary = []
    details = []
    for key, group in groups.items():
        delay, size = key.split("-")
        label = delay + " sa · " + ("En büyük hariç" if size=="ex" else size+" kanal")
        s = group["summary"]
        vol = s["comparisons"]["by_volume"]
        rnd = s["comparisons"]["random"]
        summary.append([f'<a href="#d{key}">{label}</a>',f'{s["hits"]}/{s["slots"]}',
            num(s["mean"]),num(vol["mean"]),num(rnd["mean"]),delta(vol),
            "Geçti" if s["supported"] else "Geçmedi"])
        rows = []
        for row in group["rows"]:
            rows.append([row["train"]+" – "+row["train_end"], row["start"]+" – "+row["end"],
                         channels(row["chosen"]),channels(row["volume"]), channels(row["oracle"]),
                         num(row["gain"]), num(row["gain"]-row["by_volume"])])
        detail = table(["Seçim","Sınama","Geçmişten seçilen","Hacim kuralı","Sonradan en iyi",
                        "Katkı","Hacme göre fark"],rows)
        details.append(f"""<section id="d{key}"><h2>{label}</h2>
        <p>{s['positive']}/{n} dönemde katkı pozitif. Rastgele seçime göre fark ve aralığı {delta(rnd)}.</p>
        {detail}<a href="#ozet">Özete dön ↑</a></section>""")
    restore = []
    for lag in (12,24,48):
        s = groups[f"{lag}-1"]["summary"]
        restore.append([f"{lag} saat",s["old_sets"],s["eligible"],s["restored"] if s["eligible"] else "Belirsiz"])
    primary = table(["Gecikme ve bütçe","İsabet","Katkı","Hacim","Rastgele","Hacme göre fark [%95]","Eşik"],summary)
    repaired = table(["Gecikme","Önceden liste var","Aynı yön tekrarlandı","Tercih geri geldi"],restore)
    return f"""<!doctype html><html lang="tr"><meta charset="utf-8">
    <meta name="viewport" content="width=device-width,initial-scale=1"><title>TKX • İleri dönem sınaması</title>
    <style>
    *{{box-sizing:border-box}}body{{margin:0;background:#f3f5f2;color:#133435;font:15px/1.55 'Segoe UI',sans-serif}}
    header{{background:#0e3435;color:white;padding:26px 4%}}h1{{font-size:clamp(24px,4vw,37px);letter-spacing:-1px}}
    main,.inner{{max-width:1190px;margin:auto}}main{{padding:18px}}h1,h2,p{{margin:6px 0 12px}}h2{{font-size:20px}}
    section{{margin:0 0 17px;border:1px solid #dbe5df;border-radius:14px;background:white;padding:22px;scroll-margin:12px}}
    .lead{{background:#dcf0e9}}.stats{{display:flex;flex-wrap:wrap;gap:16px 45px}}strong{{display:block;font-size:26px}}
    .scroll{{overflow:auto;margin:14px 0}}table{{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums;font-size:14px}}
    td,th{{text-align:right;white-space:nowrap;border-bottom:1px solid #dee9e4;padding:10px}}th{{background:#edf4f0}}
    tr:hover{{background:#edf7f1}}td:first-child,th:first-child{{text-align:left}}a{{color:#006659}}small{{overflow-wrap:anywhere}}
    @media print{{section{{break-inside:avoid}}td,th{{white-space:normal;font-size:9px;padding:2px}}}}
    </style><header><div class="inner">TKX / LAB &nbsp; · &nbsp; {escape(data['file'])}
    <h1>Kritik kanallar sonraki dönemde de etkili mi?</h1>
    {data['channels']} kanal · {n} sınama dönemi · {data['days']} gün seçim ve {data['days']} gün sınama · {data['gap']} gün ara</div></header>
    <main><section class="lead"><h2>12 saat gecikme · Tek kanal</h2>
    <div class="stats"><div>En sık seçilen<strong>{names[top]} · {freq}/{n}</strong></div>
    <div>En iyi kanalla eşleşme<strong>{info['hits']}/{n}</strong></div>
    <div>Hacim kuralıyla aynı seçim<strong>{same}/{n}</strong></div>
    <div>Ortalama katkı<strong>{num(info['mean'])}</strong></div></div>
    <p>{'Her dönemde hacim kuralıyla aynı kanal seçildi. Ek fayda gösterilmedi.' if same==n else
    'İki kıyas için belirlenen eşik geçildi.' if info['supported'] else 'İki kıyasa karşı üstünlük gösterilmedi.'}</p>
    <b>Gecikmeler varsayımsaldır.</b> Bu, geçmiş ölçümlerle yapılan bir sınamadır. Gelecekteki performansı garanti etmez.</section>
    <section id="ozet"><h2>Seçim yöntemlerinin karşılaştırması</h2>
    <p>Katkı, seçilen kanallar zamanında ulaştığında günlük yöntemin tüm kanallardaki ortalama mutlak hatasının ne kadar azaldığını gösterir. Daha yüksek katkı daha iyi. Hacim kuralı geçmiş mutlak ortalaması en yüksek kanalları seçer.</p>
    {primary}
    <p>İsabet, geçmişte seçilenlerle sonraki dönemin en çok kazandıran listesinde ortak olan kanal sayısıdır. Eşit katkılar dosya sırasına göre çözülür. “En büyük hariç” satırlarında en büyük kanal aday listesinden çıkarıldı, tüm hedefler korundu.</p>
    <p>Eşik, dönemlerin en az %70'inde pozitif katkı ve iki kıyasa göre farkların %95 aralıklarının sıfırın üzerinde kalmasıdır. Aralıklar eşleştirilmiş 10.000 yeniden örneklemeye dayanır. Örtüşen geçmiş ve az dönem nedeniyle yalnızca betimseldir. Birden çok deneme için düzeltme yapılmadı.</p></section>
    <section><h2>Eski liste model tercihini de geri getiriyor mu?</h2>
    <p>Günlük ve haftalık yöntemlerin sıralaması geçmişte gecikmeyle tersine döndüğünde, ilk tercihi geri getiren en küçük listeyi sabitledik. Gelecekte aynı yönlü değişim görüldüğünde bu listeyi yeniden denedik. Burada bütçe serbesttir.</p>
    {repaired}</section><h2>Dönem kayıtları</h2>{''.join(details)}
    <small>TKX-Lab {data['version']} · SHA-256 {data['sha256']}</small></main></html>"""
