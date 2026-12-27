import json, re, urllib.request
UA = "Mozilla/5.0 (compatible; TododescuentosBot/1.0; +https://github.com/rvillalba1983/tododescuentos)"
def leer(u):
    try:
        with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": UA}), timeout=25) as r:
            return r.read().decode("utf-8", "replace")
    except Exception as e:
        return f"ERROR {e}"
def t(n): print(f"\n@@@@ {n}")
c = leer("https://www.chollometro.com/rss")
t("RSS items"); its = re.findall(r"<item>.*?</item>", c, re.S); print(len(its))
for i in its[:3]: print(re.sub(r"\s+", " ", i)[:1800]); print("--")
for i in its: print(re.findall(r"<title>(.*?)</title>", i, re.S)[:1], re.findall(r'merchant[^>]*', i), re.findall(r"<pubDate>.*?<", i))
for u in ("https://www.chollometro.com/rss/hot", "https://www.chollometro.com/rss/populares", "https://www.chollometro.com/rss/nuevos"):
    x = leer(u); t(u); print(len(x), x[:150])
for u in ("https://soydechollos.com/precios/electronica", "https://soydechollos.com/precios/informatica"):
    c = leer(u); t(u)
    for j in re.findall(r'<script[^>]*ld\+json[^>]*>(.*?)</script>', c, re.S): print(len(j), j[:1500]); print("--")
    i = c.find("Beats Solo 4"); print(re.sub(r"\s+", " ", c[max(0, i-1500):i+3000]))
t("sitemap"); print(leer("https://soydechollos.com/sitemap.xml")[:1500])
p = leer("https://soydechollos.com/productos/auriculares-inalambricos-beats-solo-4-supraaurales-bluetooth-50h-auton-bd70b864-1cd4-4135-9604-dae4a0a30d20")
t("producto"); print(len(p))
for j in re.findall(r'<script[^>]*ld\+json[^>]*>(.*?)</script>', p, re.S): print(j[:3000]); print("--")
for m in list(re.finditer(r"habitual|medio|mediana|media ", p))[:12]: print("..", re.sub(r"\s+", " ", p[max(0, m.start()-200):m.end()+200]))
s = json.loads(leer("https://store.steampowered.com/api/featuredcategories?cc=es&l=spanish"))
t("steam"); print([ (k, v.get("name"), len(v.get("items", []))) for k, v in s.items() if isinstance(v, dict)]); print(json.dumps(s["specials"]["items"][:2], ensure_ascii=False))
for x in s["specials"]["items"] + s["top_sellers"]["items"]: print(x["name"], x["discount_percent"], x["original_price"], x["final_price"], x["currency"], x.get("discount_expiration"))
t("epic"); print(leer("https://store-site-backend-static.ak.epicgames.com/freeGamesPromotions?locale=es-ES&country=ES")[:4400])
for u, r in (("https://www.spotify.com/es/premium/", "0 €|gratis|meses"), ("https://www.audible.es/", "0,99"), ("https://protonvpn.com/es-es/pricing", "%|€"), ("https://www.coursera.org/courseraplus", "€|%|\\$")):
    c = re.sub(r"<script.*?</script>|<style.*?</style>", "", leer(u), flags=re.S); c = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", c)); t(u); print(len(c))
    for m in list(re.finditer(r, c))[:6]: print("..", c[max(0, m.start()-100):m.end()+100])
