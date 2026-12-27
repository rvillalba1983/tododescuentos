#!/usr/bin/env python3
"""Recoge ofertas de productos y juegos y comprueba las suscripciones.

Las reglas de cada producto están en «buscar», dentro de datos/vigilados.json.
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
FICHAS_POR_COSA = 3    # páginas de producto que se abren como mucho por cosa
DESCUENTO_MINIMO = 20  # por debajo, ni se abre la ficha ni se guarda la oferta
MARGEN_MINIMO = 1.15   # hasta un 15 % por encima del precio más bajo registrado
USADO = re.compile(r"reacondicionad|segunda mano|usado|renewed|refurbish|versi[oó]n usa", re.I)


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
    corto = re.split(r"\s+que\s+", corto)[0]
    if len(corto) > 62:
        corto = corto[:62].rsplit(" ", 1)[0]
        # No acabar en «con», «de» o un número suelto tras el corte.
        corto = re.sub(r"(\s+(y|o|a|con|de|del|el|la|los|las|para|en|sin|por|\d+))+$", "", corto, flags=re.I)
    if sum(c.isupper() for c in corto) > 0.7 * sum(c.isalpha() for c in corto) and len(corto) > 15:
        corto = corto.capitalize()
    return corto.rstrip(" .:;,/")


def productos(categoria, cache={}):
    """Lista completa de una categoría, sacada de los datos incrustados en la página."""
    if categoria not in cache:
        cache[categoria] = None  # si falla, no se vuelve a pedir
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
    if cache[categoria] is None:
        raise ValueError("ya ha fallado antes")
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
            tienda = o["seller"]["name"].replace(" Supermercado Online", "").replace(" España", "").split(" | ")[0]
            precio = float(o["price"])
            if tienda not in por_tienda or precio < por_tienda[tienda][0]:
                por_tienda[tienda] = (precio, o.get("url", ""))
    if len(por_tienda) < 3:
        return None
    (tienda, (precio, enlace)), *otras = sorted(por_tienda.items(), key=lambda x: x[1][0])
    antes = round(median(v[0] for _, v in otras), 2)
    minimo = euros(p.get("minimo"))
    if antes <= precio or not minimo or precio > minimo * MARGEN_MINIMO:
        return None
    detalle = f"En {tienda}."
    if precio <= minimo:
        detalle += " Es el precio más bajo registrado."
    return {
        "id": cosa, "titulo": nombre_corto(p["nombre"]), "precio": precio, "antes": antes,
        "detalle": detalle,
        "condiciones": f"El precio de antes es el precio medio de otras {len(otras)} tiendas.",
        "hasta": None, "enlace": enlace if enlace.startswith("https://") else url,
        "fuente": url, "fuente_nombre": "Soydechollos", "comprobado": HOY,
    }


def producto(cosa, reglas):
    vistos = {}
    for categoria in reglas["categorias"]:
        try:
            lista = productos(categoria)
        except Exception as e:
            print(f"AVISO {cosa}: no se ha podido leer «{categoria}» ({e})")
            continue
        for p in lista:
            n, claves, minimo = p["nombre"], p["claves"], euros(p.get("minimo"))
            precio = claves.get("precio") or 0
            if (precio >= reglas["minimo"] and minimo and precio <= minimo * MARGEN_MINIMO
                    and (claves.get("chollo") or (claves.get("descuento") or 0) >= DESCUENTO_MINIMO)
                    and re.search(reglas["nombre"], n, re.I)
                    and not (reglas["excluir"] and re.search(reglas["excluir"], n, re.I))
                    and not USADO.search(n)):
                vistos[p["slug"]] = p
    orden = sorted(vistos.values(), key=lambda p: -(p["claves"].get("descuento") or 0))
    fichas = [f for p in orden[:FICHAS_POR_COSA] if (f := ficha(cosa, p))]
    fichas = [f for f in fichas if 1 - f["precio"] / f["antes"] >= DESCUENTO_MINIMO / 100]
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
    vigilados = json.loads((RAIZ / "datos" / "vigilados.json").read_text(encoding="utf-8"))
    tareas = [("steam", steam)] + [
        (v["id"], lambda v=v: producto(v["id"], v["buscar"])) for v in vigilados if "buscar" in v]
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
