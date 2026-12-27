import re, urllib.request, urllib.robotparser
from urllib.parse import urlsplit
UA = "Mozilla/5.0 (compatible; TododescuentosBot/1.0; +https://github.com/rvillalba1983/tododescuentos)"
def leer(u):
    try:
        with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": UA}), timeout=25) as r:
            return r.status, r.headers.get("Content-Type"), r.read().decode("utf-8", "replace")
    except Exception as e:
        return getattr(e, "code", 0), str(e)[:80], ""
for u in """https://chollero.es/
https://chollero.es/feed
https://chollero.es/sitemap.xml
https://soydechollos.com/precios/electronica
https://soydechollos.com/sitemap.xml
https://www.chollometro.com/rss
https://www.chollometro.com/rss/grupo/suscripciones
https://www.groupon.es/ofertas/granada/spa
https://store.steampowered.com/api/featuredcategories?cc=es&l=spanish
https://www.cheapshark.com/api/1.0/deals?pageSize=3
https://store-site-backend-static.ak.epicgames.com/freeGamesPromotions?locale=es-ES&country=ES
https://www.spotify.com/es/premium/
https://www.audible.es/
https://www.disneyplus.com/es-es
https://www.hbomax.com/es/es
https://protonvpn.com/es-es/pricing
https://nordvpn.com/es/pricing/
https://www.coursera.org/courseraplus
https://www.canva.com/es_es/precios/
https://www.granadadirect.com/transporte/metro-granada-precios/
https://www.hoygranada.app/que-hacer-esta-navidad-en-granada/""".split("\n"):
    p = urlsplit(u); s, t, robots = leer(f"{p.scheme}://{p.netloc}/robots.txt")
    rp = urllib.robotparser.RobotFileParser(); rp.parse(robots.splitlines())
    permitido = rp.can_fetch("TododescuentosBot", u) if s == 200 else f"robots {s}"
    if permitido is False:
        print(f"\n## {u}\nrobots: prohibido"); continue
    s, t, c = leer(u)
    print(f"\n## {u}\nrobots: {permitido} | {s} {t} {len(c)} | jsonld {c.count('application/ld+json')} | euros {len(re.findall(r'[0-9]+[.,][0-9]{2} ?(?:€|&euro;)', c))}")
    m = re.search(r"[0-9]+[.,][0-9]{2} ?€", c)
    if m: print("   ", re.sub(r"\s+", " ", c[max(0, m.start()-700):m.end()+300]))
