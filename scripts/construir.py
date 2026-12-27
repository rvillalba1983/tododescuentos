#!/usr/bin/env python3
"""Une las ofertas manuales y automáticas, calcula el top 25 y genera index.html.

Uso: python3 scripts/construir.py          (genera la web)
     python3 scripts/construir.py --probar (solo valida, con fecha de hoy, y muestra el ranking)
"""
import json
import re
import sys
from datetime import date, datetime, timedelta
from html import escape
from pathlib import Path
from string import Template
from zoneinfo import ZoneInfo

RAIZ = Path(__file__).resolve().parent.parent
# Días del mes en que se actualiza. Debe coincidir con .github/workflows/actualizar.yml.
DIAS = range(3, 31, 3)
MESES = ("enero febrero marzo abril mayo junio julio agosto septiembre "
         "octubre noviembre diciembre").split()
MAX_AUTOMATICA = 3   # días desde la última comprobación de una oferta
MAX_MANUAL = 14      # las manuales se repasan cada domingo; deja margen si falla uno
COSAS = 200          # cuántas cosas debe haber en vigilados.json
TOTAL = 25           # ofertas en portada
MINIMO = 15          # con menos, no se publica
GRANDES = 10         # las primeras llevan ficha completa; el resto, compacta
MAX_POR_CATEGORIA = 5
MIN_DESCUENTO = 20


def fecha(texto):
    return date.fromisoformat(texto)


def en_letra(d, con_anio=False):
    return f"{d.day} de {MESES[d.month - 1]}" + (f" de {d.year}" if con_anio else "")


def euros(n):
    if n == 0:
        return "Gratis"
    texto = f"{n:,.2f}".replace(",", "_").replace(".", ",").replace("_", ".")
    return texto.removesuffix(",00") + "\u00a0€"


def descuento(o):
    return round(100 * (1 - o["precio"] / o["antes"]))


def puntos(o, vigilado):
    """60 % descuento, 30 % utilidad y 10 % ahorro en euros (con tope en 100 €)."""
    ahorro = min(o["antes"] - o["precio"], 100)
    return round(0.6 * descuento(o) + 6 * vigilado["utilidad"] + ahorro / 10, 1)


def siguiente(d):
    d += timedelta(days=1)
    while d.day not in DIAS:
        d += timedelta(days=1)
    return d


def revisar(o, edicion, errores, max_dias=MAX_MANUAL):
    """Anota los datos incorrectos y dice si la oferta sigue siendo publicable."""
    nombre = o.get("titulo", "(sin título)")
    antes = len(errores)
    for campo in ("titulo", "detalle", "enlace", "fuente", "fuente_nombre", "comprobado"):
        if not o.get(campo):
            errores.append(f"{nombre}: falta «{campo}»")
    for campo in ("enlace", "fuente"):
        if not re.match(r"https://[^\s\"<>]+$", o.get(campo) or ""):
            errores.append(f"{nombre}: «{campo}» no es una dirección https")
    p, a = o.get("precio"), o.get("antes")
    if not isinstance(p, (int, float)) or not isinstance(a, (int, float)) or not 0 <= p < a:
        errores.append(f"{nombre}: hacen falta «precio» y «antes», y que baje de verdad")
    if len(errores) > antes:
        return False
    if o.get("hasta") and fecha(o["hasta"]) < edicion:
        return False
    return 0 <= (edicion - fecha(o["comprobado"])).days <= max_dias


def elegir(ofertas, vigilados, edicion, errores):
    """Una oferta por cosa y con tope por categoría; si no llegan a TOTAL, relaja el tope."""
    mejores, validas, fuentes = {}, [], set()
    for o in ofertas:
        if o["fuente"] in fuentes:  # el mismo producto puede encajar en dos cosas
            continue
        if o.get("id") not in vigilados:
            errores.append(f"{o.get('titulo')}: «{o.get('id')}» no está en vigilados.json")
            continue
        if not revisar(o, edicion, errores, o.get("max_dias", MAX_MANUAL)) or descuento(o) < MIN_DESCUENTO:
            continue
        o["puntos"] = puntos(o, vigilados[o["id"]])
        validas.append(o)
        fuentes.add(o["fuente"])
        if o["id"] not in mejores or o["puntos"] > mejores[o["id"]]["puntos"]:
            mejores[o["id"]] = o
    top, usadas = [], {}
    for o in sorted(mejores.values(), key=lambda x: -x["puntos"]):
        categoria = vigilados[o["id"]]["categoria"]
        if usadas.get(categoria, 0) < MAX_POR_CATEGORIA and len(top) < TOTAL:
            usadas[categoria] = usadas.get(categoria, 0) + 1
            top.append(o)
    resto = sorted((o for o in validas if o not in top), key=lambda x: -x["puntos"])
    top += resto[:TOTAL - len(top)]
    return sorted(top, key=lambda x: -x["puntos"]), mejores


def cartel(o):
    return "Gratis" if o["precio"] == 0 else f"−{descuento(o)}\u00a0%"


def precios(o):
    ahora = "0\u00a0€" if o["precio"] == 0 else euros(o["precio"])
    return (f'<p class="precio"><strong>{ahora}</strong> '
            f'<s><span class="oculto">antes </span>{euros(o["antes"])}</s></p>')


def pie(o):
    plazo = f'Hasta el {en_letra(fecha(o["hasta"]), True)}. ' if o.get("hasta") else ""
    condiciones = f'<p class="condiciones">{escape(o["condiciones"])}</p>' if o.get("condiciones") else ""
    return (f'{condiciones}<p class="plazo">{plazo}Comprobado el {en_letra(fecha(o["comprobado"]))} en '
            f'<a href="{escape(o["fuente"])}" rel="noopener">{escape(o["fuente_nombre"])}</a>.</p>')


def atributo_fin(o):
    return f' data-hasta="{o["hasta"]}"' if o.get("hasta") else ""


def anillo(o):
    """Medidor circular: el arco recorrido es el porcentaje de descuento."""
    return (f'<div class="anillo"><svg viewBox="0 0 100 100" aria-hidden="true">'
            f'<circle cx="50" cy="50" r="46"/>'
            f'<circle class="arco" cx="50" cy="50" r="46" pathLength="100" '
            f'stroke-dasharray="{descuento(o)} 100"/></svg>'
            f'<span class="rebaja">{cartel(o)}</span></div>')


def boton(o):
    return (f'<a class="boton" href="{escape(o["enlace"])}" rel="noopener">Ver oferta'
            f'<span class="oculto">: {escape(o["titulo"])}</span></a>')


def html_oferta(o, puesto):
    clase = "primera" if puesto == 1 else "media" if puesto <= GRANDES else "compacta"
    return f"""<li class="oferta {clase}"{atributo_fin(o)}>
  {anillo(o)}
  <div class="ficha">
    <h3><span class="puesto"><span class="oculto">Puesto </span>{puesto}</span> {escape(o["titulo"])}</h3>
    {precios(o)}
    <p>{escape(o["detalle"])}</p>
    {pie(o)}
    {boton(o)}
  </div>
</li>"""


def html_granada(o):
    return f"""<li class="oferta local"{atributo_fin(o)}>
  <p class="estrella rebaja">{cartel(o)}</p>
  <div class="ficha">
    <h3>{escape(o["titulo"])}</h3>
    <p class="zona">{escape(o.get("zona", "Granada"))}</p>
    {precios(o)}
    <p>{escape(o["detalle"])}</p>
    {pie(o)}
    {boton(o)}
  </div>
</li>"""


def html_siempre(o):
    return (f'<li><h4><a href="{escape(o["enlace"])}" rel="noopener">{escape(o["titulo"])}</a></h4>'
            f'<p>{escape(o["detalle"])}</p></li>')


def html_vigilados(vigilados, con_oferta):
    grupos = {}
    for v in vigilados.values():
        grupos.setdefault(v["categoria"], []).append(v)
    partes = []
    for categoria, cosas in grupos.items():
        filas = "".join(
            f'<li>{escape(v["nombre"])}'
            + (f' <b>{cartel(con_oferta[v["id"]])}</b>' if v["id"] in con_oferta else "")
            + "</li>" for v in cosas)
        n = sum(v["id"] in con_oferta for v in cosas)
        cuantas = f"{len(cosas)} cosas" + (f", {n} con oferta" if n else "")
        partes.append(f"<details{' open' if n else ''}><summary>{escape(categoria)} "
                      f"<span>{cuantas}</span></summary><ul>{filas}</ul></details>")
    return "\n".join(partes)


def main():
    leer = lambda f: json.loads((RAIZ / "datos" / f).read_text(encoding="utf-8"))
    vigilados = {v["id"]: v for v in leer("vigilados.json")}
    datos, auto = leer("manuales.json"), leer("automaticas.json")
    probar = "--probar" in sys.argv
    edicion = datetime.now(ZoneInfo("Europe/Madrid")).date() if probar else fecha(auto["fecha"])
    errores = []
    # La recogida confirma o retira las ofertas manuales que llevan «comprobar».
    manuales = [o | {"comprobado": max(o["comprobado"], auto["confirmadas"].get(o["id"], ""))}
                for o in datos["ofertas"] if o["id"] not in auto["retiradas"]
                or o["comprobado"] > auto["fecha"]]
    automaticas = [o | {"max_dias": MAX_AUTOMATICA} for o in auto["ofertas"]]
    if len(vigilados) != COSAS:
        errores.append(f"vigilados.json debe tener {COSAS} cosas y tiene {len(vigilados)}")

    top, mejores = elegir(manuales + automaticas, vigilados, edicion, errores)
    granada = [o for o in datos["granada"] if revisar(o, edicion, errores)]
    granada.sort(key=lambda o: -descuento(o))
    if len(top) < MINIMO:
        errores.append(f"Solo hay {len(top)} ofertas válidas; hacen falta al menos {MINIMO}")
    elif len(top) < TOTAL:
        print(f"AVISO: solo hay {len(top)} ofertas válidas de {TOTAL}")
    if len(granada) < 3:
        print(f"AVISO: solo hay {len(granada)} ofertas vigentes de Granada; toca repaso manual")

    for n, o in enumerate(top, 1):
        print(f"{n:2}. {o['puntos']:5}  {cartel(o):>7}  {o['titulo']}")
    if errores:
        sys.exit("\nNo se genera la web:\n- " + "\n- ".join(errores))
    if probar:
        return

    plantilla = Template((RAIZ / "scripts" / "plantilla.html").read_text(encoding="utf-8"))
    (RAIZ / "index.html").write_text(plantilla.substitute(
        edicion=en_letra(edicion, True),
        edicion_iso=edicion.isoformat(),
        siguiente=en_letra(siguiente(edicion)),
        total=len(top),
        cosas=len(vigilados),
        por_categoria=MAX_POR_CATEGORIA,
        primera=html_oferta(top[0], 1),
        medias="\n".join(html_oferta(o, n) for n, o in enumerate(top[1:GRANDES], 2)),
        desde=GRANDES + 1,
        compactas="\n".join(html_oferta(o, n) for n, o in enumerate(top[GRANDES:], GRANDES + 1)),
        granada="\n".join(map(html_granada, granada)),
        granada_siempre="\n".join(map(html_siempre, datos["granada_siempre"])),
        vigilados=html_vigilados(vigilados, mejores),
    ), encoding="utf-8")
    print("\nindex.html generado")


if __name__ == "__main__":
    main()
