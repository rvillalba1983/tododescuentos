import json, re, urllib.request
UA = "Mozilla/5.0 (compatible; TododescuentosBot/1.0; +https://github.com/rvillalba1983/tododescuentos)"
def leer(u):
    try:
        with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": UA}), timeout=25) as r:
            return r.read().decode("utf-8", "replace")
    except Exception as e:
        return f"ERROR {e}"
def t(n): print(f"\n@@@@ {n}")
def ns(x): return re.sub(r"\s+", " ", x)
t("robots"); print(leer("https://soydechollos.com/robots.txt")[:1500])
t("categorias"); c = leer("https://soydechollos.com/precios"); print(sorted(set(re.findall(r'href="(/precios/[^"?]+)"', c))))
t("listado"); c = leer("https://soydechollos.com/precios/electronica"); print(c.count("data-prod="), sorted(set(re.findall(r'href="(/precios/electronica[^"]*)"', c)))[:20])
i = c.find("self.__next_f"); fl = "".join(json.loads(f'"{x}"') for x in re.findall(r'self\.__next_f\.push\(\[1,"(.*?)"\]\)', c, re.S))
print(len(fl)); k = fl.find("Beats Solo 4"); print(fl.count('"slug"'), ns(fl[max(0,k-600):k+1200]))
t("producto"); p = leer("https://soydechollos.com/productos/auriculares-inalambricos-beats-solo-4-supraaurales-bluetooth-50h-auton-bd70b864-1cd4-4135-9604-dae4a0a30d20")
fl = "".join(json.loads(f'"{x}"') for x in re.findall(r'self\.__next_f\.push\(\[1,"(.*?)"\]\)', p, re.S)); print(len(fl))
for pal in ("histor", "2026-12-2", "2026-1", "229"):
    for m in list(re.finditer(pal, fl))[:4]: print(pal, "..", ns(fl[max(0,m.start()-250):m.start()+450])); print()
t("chollos"); s = leer("https://soydechollos.com/sitemap-chollos-1.xml"); us = re.findall(r"<loc>(.*?)</loc>", s); print(len(us), us[:5], s[:400])
for u in us[1:3]:
    q = leer(u); print("##", u, len(q))
    for j in re.findall(r'<script[^>]*ld\+json[^>]*>(.*?)</script>', q, re.S): print(j[:1500])
