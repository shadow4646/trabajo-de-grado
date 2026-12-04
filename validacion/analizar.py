# -*- coding: utf-8 -*-
"""Resume los resultados del simulador en tablas (Markdown) y figuras (PNG, con Pillow).

Lee resultados/resultados.json (agente corregido, con TSB), resultados/v1_croston_resultados.json (version anterior) y sus
variantes sin pedidos atipicos. Escribe resultados/resumen.md y resultados/figuras/*.png.
"""
import json
import os

from PIL import Image, ImageDraw, ImageFont

AQUI = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(AQUI, "resultados")
FIG = os.path.join(RES, "figuras")


def cargar(nombre):
    with open(os.path.join(RES, nombre), encoding="utf-8") as f:
        return json.load(f)


def esc(r, politica, L, p):
    return next(e for e in r["escenarios"] if e["politica"] == politica and e["L"] == L and abs(e["parametro"] - p) < 1e-9)


NOMBRE = {"agente": "Agente", "reponer_mes": "Reponer lo vendido", "rs_ingenuo": "Ingenuo con cobertura fija"}


def pct(x):
    return "-" if x is None else ("%.1f %%" % (100 * x)).replace(".", ",")


def num(x, d=0):
    return ("%." + str(d) + "f") % x if d else "{:,.0f}".format(x).replace(",", " ")


def tabla_politicas(r, clave=None):
    filas = ["| Política | L | Parámetro | Fill rate (valor) | Tasa de quiebre | Días de inventario | Servicio por ciclo A / B / C | Pedidos |",
             "|---|---|---|---|---|---|---|---|"]
    for e in r["escenarios"]:
        m = e if clave is None else e[clave]
        sc = m["servicio_ciclo"]
        filas.append("| %s | %d | ×%s | %s | %s | %s | %s / %s / %s | %s |" % (
            NOMBRE[e["politica"]], e["L"], str(e["parametro"]).replace(".", ","), pct(m["fill_rate_valor"]), pct(m["tasa_quiebre"]),
            num(m["dias_inventario"]), pct(sc["A"]), pct(sc["B"]), pct(sc["C"]), num(e["pedidos"]) if clave is None else "-"))
    return "\n".join(filas)


def tabla_backtest(r):
    filas = ["| Horizonte | Clase | WAPE agente | WAPE ingenuo | WAPE ingenuo estacional | Sesgo agente | Sesgo ingenuo |", "|---|---|---|---|---|---|---|"]
    for h, m in r["backtest"].items():
        for c in ("A", "B", "C", "todos"):
            x = m[c]
            filas.append("| %s | %s | %s | %s | %s | %s | %s |" % (h, c, num(x["agente"]["wape"], 3), num(x["ingenuo"]["wape"], 3), num(x["estacional"]["wape"], 3),
                                                              pct(x["agente"]["sesgo"]), pct(x["ingenuo"]["sesgo"])))
    return "\n".join(filas)


# ---------- graficas con Pillow ----------
def fuente(tam, negrita=False):
    for f in (("arialbd.ttf" if negrita else "arial.ttf"), "DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(os.path.join("C:/Windows/Fonts", f) if os.name == "nt" else f, tam)
        except OSError:
            continue
    return ImageFont.load_default()


COLORES = {"Agente corregido (TSB)": (31, 78, 121), "Agente anterior (Croston)": (150, 150, 150),
           "Reponer lo vendido": (197, 90, 17), "Ingenuo con cobertura fija": (84, 130, 53)}


def grafica(series, titulo, eje_x, eje_y, archivo, xr, yr, etiquetas=True, xticks=None):
    W, H = 1700, 1050
    m_izq, m_der, m_sup, m_inf = 170, 470, 110, 140
    img = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(img)
    f, fb, fs = fuente(30), fuente(34, True), fuente(26)
    d.text((m_izq, 12), titulo, fill="black", font=fb)
    x0, x1, y0, y1 = m_izq, W - m_der, H - m_inf, m_sup

    def px(x, y):
        return x0 + (x - xr[0]) / (xr[1] - xr[0]) * (x1 - x0), y0 - (y - yr[0]) / (yr[1] - yr[0]) * (y0 - y1)

    marcas_x = xticks or [xr[0] + k * (xr[1] - xr[0]) / 5 for k in range(6)]
    for gx in marcas_x:
        X, _ = px(gx, yr[0])
        d.line([(X, y0), (X, y1)], fill=(225, 225, 225), width=2)
        d.text((X - 12, y0 + 12), ("%.0f" % gx), fill="black", font=fs)
    for k in range(6):
        gy = yr[0] + k * (yr[1] - yr[0]) / 5
        _, Y = px(xr[0], gy)
        d.line([(x0, Y), (x1, Y)], fill=(225, 225, 225), width=2)
        d.text((x0 - 95, Y - 15), ("%.0f %%" % (gy * 100)) if yr[1] <= 1.0 else "%.0f" % gy, fill="black", font=fs)
    d.rectangle([x0, y1, x1, y0], outline="black", width=3)
    d.text(((x0 + x1) / 2 - 140, y0 + 60), eje_x, fill="black", font=f)
    d.text((20, y1 - 45), eje_y, fill="black", font=f)
    ly = y1 + 10
    for nombre, puntos in series.items():
        col = COLORES.get(nombre, (0, 0, 0))
        pts = [px(x, y) for x, y, _ in puntos]
        if len(pts) > 1:
            d.line(pts, fill=col, width=5)
        for (X, Y), (_, _, et) in zip(pts, puntos):
            d.ellipse([X - 10, Y - 10, X + 10, Y + 10], fill=col)
            if etiquetas and et:
                d.text((X + 12, Y + 6), et, fill=col, font=fs)
        d.line([(x1 + 30, ly + 18), (x1 + 80, ly + 18)], fill=col, width=6)
        d.text((x1 + 90, ly), nombre, fill="black", font=fs)
        ly += 50
    os.makedirs(FIG, exist_ok=True)
    img.save(os.path.join(FIG, archivo))


def frontera(r2, r1, clave, titulo, archivo):
    def pts(r, politica, params, etq):
        out = []
        for p in params:
            e = esc(r, politica, 30, p)
            m = e if clave is None else e[clave]
            out.append((m["dias_inventario"], m["fill_rate_valor"], etq % str(p).replace(".", ",") if etq else ""))
        return out
    series = {"Agente corregido (TSB)": pts(r2, "agente", (0.5, 1.0, 1.5), "Z×%s"),
              "Reponer lo vendido": pts(r2, "reponer_mes", (1.0, 1.5), "×%s"),
              "Ingenuo con cobertura fija": pts(r2, "rs_ingenuo", (1.0, 1.5, 2.0), "×%s")}
    if r1 is not None and clave is None:
        series["Agente anterior (Croston)"] = pts(r1, "agente", (0.5, 1.0, 1.5), "")
    xs = [x for s in series.values() for x, _, _ in s]
    ys = [y for s in series.values() for _, y, _ in s]
    grafica(series, titulo, "Días de inventario promedio", "Fill rate en valor",
            archivo, (max(0, (min(xs) // 20) * 20 - 20), (max(xs) // 20 + 1) * 20), (max(0, round(min(ys) - 0.05, 1)), 1.0))


def mensual(r2, archivo):
    def serie(e):
        return [(i + 1, m["fill_rate_valor"], m["mes"][2:]) for i, m in enumerate(e["por_mes"])]
    series = {"Agente corregido (TSB)": serie(esc(r2, "agente", 30, 1.5)),
              "Ingenuo con cobertura fija": serie(esc(r2, "rs_ingenuo", 30, 1.5)),
              "Reponer lo vendido": serie(esc(r2, "reponer_mes", 30, 1.5))}
    ys = [y for s in series.values() for _, y, _ in s]
    grafica({k: [(x, y, "") for x, y, _ in v] for k, v in series.items()}, "Fill rate mensual en valor (L = 30 días)",
            "Mes de la simulación (1 = feb 2011, 10 = nov 2011)", "Fill rate en valor", archivo,
            (1, len(series["Agente corregido (TSB)"])), (max(0, round(min(ys) - 0.05, 1)), 1.0),
            xticks=list(range(1, len(series["Agente corregido (TSB)"]) + 1)))


def main():
    r2, r2s = cargar("resultados.json"), cargar("resultados_sin_atipicas.json")
    r1 = cargar("v1_croston_resultados.json")
    L = ["# Resultados del piloto (generado por analizar.py)", ""]
    L += ["## Backtest de origen móvil, agente corregido (con pedidos atípicos)", "", tabla_backtest(r2), ""]
    L += ["## Backtest, versión anterior con Croston (con pedidos atípicos)", "", tabla_backtest(r1), ""]
    L += ["## Políticas, agente corregido, todos los productos (con pedidos atípicos)", "", tabla_politicas(r2), ""]
    if "esporadicos" in r2:
        e = r2["esporadicos"]
        L += ["Productos que el agente marcó como demanda esporádica en el escenario base: %d (%s de los productos, %s de la demanda en valor)." % (
            e["productos"], pct(e["pct_productos"]), pct(e["pct_demanda_valor"])), ""]
        L += ["## Políticas sin los productos de demanda esporádica (mismo conjunto para todas)", "", tabla_politicas(r2, "sin_esporadicos"), ""]
    L += ["## Políticas sin pedidos atípicos", "", tabla_politicas(r2s), ""]
    L += ["## Versión anterior del agente (Croston), todos los productos", "", tabla_politicas(r1), ""]
    with open(os.path.join(RES, "resumen.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(L))
    frontera(r2, r1, None, "Servicio frente a capital, todos los productos (L = 30 días)", "frontera_todos.png")
    if "esporadicos" in r2:
        frontera(r2, None, "sin_esporadicos", "Servicio frente a capital, sin demanda esporádica (L = 30 días)", "frontera_sin_esporadicos.png")
    mensual(r2, "fill_rate_mensual.png")
    print("\n".join(L[:12]))
    print("figuras en", FIG)


if __name__ == "__main__":
    main()
