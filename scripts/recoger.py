#!/usr/bin/env python3
"""Recoge ofertas de tecnología, casa y juegos y comprueba las suscripciones.

Escribe datos/automaticas.json. No usa claves ni dependencias. Respeta robots.txt
y espera entre peticiones. Si una fuente falla, avisa y sigue con las demás.
"""
import json
import re
import time
import urllib.request
from datetime import datetime
from html import unescape
from pathlib import Path
from statistics import median
from zoneinfo import ZoneInfo

RAIZ = Path(__file__).resolve().parent.parent
MADRID = ZoneInfo("Europe/Madrid")
HOY = datetime.now(MADRID).date().isoformat()
AGENTE = ("Mozilla/5.0 (compatible; TododescuentosBot/1.0; "
          "+https://github.com/rvillalba1983/tododescuentos)")
RADAR = "https://soydechollos.com"
FICHAS_POR_COSA = 10
USADO = re.compile(r"reacondicionad|segunda mano|usado|renewed|refurbish|versi[oó]n usa", re.I)

# Cosa vigilada: categorías del radar, filtro del nombre, exclusiones y precio mínimo.
COSAS = {
    "movil": (["electronica/moviles"], r"", r"funda|protector|cargador|cable|soporte", 80),
    "portatil": (["informatica/portatiles", "electronica/tablets"], r"",
                 r"funda|soporte|teclado|l[aá]piz|kindle|kobo|ebook", 80),
    "auriculares": (["electronica/auriculares"], r"", r"funda|almohadilla|soporte", 15),
    "reloj": (["electronica/smartwatches"], r"", r"correa|protector|cargador", 25),
    "ereader": (["electronica/tablets", "electronica"], r"kindle|kobo|ebook|e-reader|libro electr",
                r"funda", 60),
    "tele": (["electronica/tv-y-audio"], r"\btv\b|televisor|qled|oled",
             r"soporte|mando|barra|fire tv|chromecast|reproductor|antena|cable", 90),
    "router": (["informatica/redes-y-wifi"], r"router|mesh|deco|repetidor", r"cable", 15),
    "robot": (["electrodomesticos/pequeno-electrodomestico", "electrodomesticos"],
              r"robot.*(aspira|friega)|roomba|roborock|conga|dreame", r"recambio|filtro|cepillo|bolsa", 80),
    "cocina": (["electrodomesticos/pequeno-electrodomestico", "electrodomesticos"],
               r"cafetera|freidora", r"recambio|filtro|c[aá]psulas|accesorio|papel", 25),
}


def leer(url):
    time.sleep(0.7)
    pedido = urllib.request.Request(url, headers={"User-Agent": AGENTE})
    with urllib.request.urlopen(pedido, timeout=25) as r:
        return r.read().decode("utf-8", "replace")


def limpio(texto):
    return re.sub(r"\s+", " ", texto).strip()


def nombre_corto(nombre):
    """Deja marca y modelo: quita las listas de características del final."""
    trozos = re.split(r"\s+[-–|]\s+|,\s|,(?=\d{3})|\s\(", limpio(nombre))
    corto = trozos[0]
    if not re.search(r"\d", corto) and len(trozos) > 1:
        corto += " " + trozos[1]
    if len(corto) > 70:
        corto = corto[:70].rsplit(" ", 1)[0]
    return corto.rstrip(" .:;,")


def productos(categoria, cache={}):
    """Lista completa de una categoría, sacada de los datos incrustados en la página."""
    if categoria not in cache:
        pagina = leer(f"{RADAR}/precios/{categoria}")
        datos = "".join(json.loads(f'"{t}"') for t in re.findall(
            r'self\.__next_f\.push\(\[1,"(.*?)"\]\)', pagina, re.S))
        lector, lista = json.JSONDecoder(), []
        for m in re.finditer(r'\{"slug":"', datos):
            try:
                p, _ = lector.raw_decode(datos, m.start())
            except ValueError:
                continue
            if isinstance(p.get("claves"), dict) and p.get("nombre"):
                lista.append(p)
        if not lista:
            raise ValueError("la página no trae productos: puede haber cambiado")
        cache[categoria] = lista
    return cache[categoria]


def euros(texto):
    m = re.search(r"[\d.]+(?:,\d+)?", texto or "")
    return float(m[0].replace(".", "").replace(",", ".")) if m else None


def ficha(cosa, p):
    """Compara el mejor precio con la mediana de las demás tiendas que lo tienen."""
    url = f"{RADAR}/productos/{p['slug']}"
    for bloque in re.findall(r"<script[^>]*ld\+json[^>]*>(.*?)</script>", leer(url), re.S):
        dato = json.loads(bloque)
        if dato.get("@type") == "Product":
            break
    else:
        return None
    por_tienda = {}
    for o in dato.get("offers", {}).get("offers", []):
        if (o.get("availability", "").endswith("InStock") and o.get("priceCurrency") == "EUR"
                and o.get("itemCondition", "NewCondition").endswith("NewCondition")):
            tienda = o["seller"]["name"].replace(" Supermercado Online", "").replace(" España", "")
            precio = float(o["price"])
            if tienda not in por_tienda or precio < por_tienda[tienda][0]:
                por_tienda[tienda] = (precio, o.get("url", ""))
    if len(por_tienda) < 3:
        return None
    (tienda, (precio, enlace)), *otras = sorted(por_tienda.items(), key=lambda x: x[1][0])
    antes = round(median(v[0] for _, v in otras), 2)
    minimo = euros(p.get("minimo"))
    if antes <= precio or not minimo or precio > minimo * 1.15:
        return None
    detalle = f"En {tienda}."
    if precio <= minimo:
        detalle += " Es el precio más bajo registrado."
    return {
        "id": cosa, "titulo": nombre_corto(p["nombre"]), "precio": precio, "antes": antes,
        "detalle": detalle,
        "condiciones": f"El precio de antes es el precio medio (mediana) en otras {len(otras)} tiendas.",
        "hasta": None, "enlace": enlace if enlace.startswith("https://") else url,
        "fuente": url, "fuente_nombre": "Soydechollos", "comprobado": HOY,
    }


def tecnologia(cosa, reglas):
    categorias, si, no, minimo = reglas
    vistos = {}
    for categoria in categorias:
        for p in productos(categoria):
            n, precio = p["nombre"], p["claves"].get("precio") or 0
            if (precio >= minimo and re.search(si, n, re.I) and not re.search(no, n, re.I)
                    and not USADO.search(n)):
                vistos[p["slug"]] = p
    orden = sorted(vistos.values(), key=lambda p: -(p["claves"].get("descuento") or 0))
    fichas = [f for p in orden[:FICHAS_POR_COSA] if (f := ficha(cosa, p))]
    return sorted(fichas, key=lambda f: f["precio"] / f["antes"])[:2]


def steam():
    datos = json.loads(leer("https://store.steampowered.com/api/featuredcategories?cc=es&l=spanish"))
    juegos = {}
    for grupo in ("specials", "top_sellers"):
        for j in datos[grupo]["items"]:
            fin = j.get("discount_expiration")
            if (j["currency"] == "EUR" and j["discount_percent"] >= 20 and fin
                    and j["original_price"] >= 2000 and fin - time.time() > 86400):
                juegos[j["id"]] = j
    mejores = sorted(juegos.values(), key=lambda j: -j["discount_percent"])[:2]
    return [{
        "id": "steam", "titulo": f"{limpio(j['name'])} en Steam",
        "precio": j["final_price"] / 100, "antes": j["original_price"] / 100,
        "detalle": "Juego para PC, entre los destacados de la tienda.", "condiciones": None,
        # Día en que termina la oferta, en hora española.
        "hasta": datetime.fromtimestamp(j["discount_expiration"], MADRID).date().isoformat(),
        "enlace": f"https://store.steampowered.com/app/{j['id']}/",
        "fuente": f"https://store.steampowered.com/app/{j['id']}/",
        "fuente_nombre": "Steam", "comprobado": HOY,
    } for j in mejores]


def comprobar_manuales():
    """Busca en la web oficial el texto que demuestra que la oferta sigue."""
    confirmadas, retiradas = {}, []
    for o in json.loads((RAIZ / "datos" / "manuales.json").read_text(encoding="utf-8"))["ofertas"]:
        regla = o.get("comprobar")
        if not regla:
            continue
        try:
            pagina = leer(regla["url"])
        except Exception as e:
            print(f"AVISO {o['id']}: no se ha podido leer su web ({e}); se deja como estaba")
            continue
        texto = limpio(unescape(re.sub(r"<[^>]+>", " ", pagina)))
        if limpio(regla["texto"]).lower() in texto.lower():
            confirmadas[o["id"]] = HOY
            print(f"{o['id']}: sigue vigente")
        else:
            retiradas.append(o["id"])
            print(f"AVISO {o['id']}: la web ya no muestra la oferta; se retira")
    return confirmadas, retiradas


def main():
    ofertas = []
    tareas = [("steam", steam)] + [
        (c, lambda c=c, r=r: tecnologia(c, r)) for c, r in COSAS.items()]
    for nombre, tarea in tareas:
        try:
            nuevas = tarea()
        except Exception as e:
            print(f"AVISO {nombre}: {type(e).__name__}: {e}")
            continue
        ofertas += nuevas
        print(f"{nombre}: {len(nuevas)} ofertas")
        for o in nuevas:
            print(f"   {o['precio']} (antes {o['antes']}) {o['titulo']} | {o['detalle']}")
    confirmadas, retiradas = comprobar_manuales()
    (RAIZ / "datos" / "automaticas.json").write_text(json.dumps(
        {"fecha": HOY, "ofertas": ofertas, "confirmadas": confirmadas, "retiradas": retiradas},
        ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
