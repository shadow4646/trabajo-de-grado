# -*- coding: utf-8 -*-
"""Auditoria de las corridas del Agente Cotizador de Proveedores (validacion, Resultado 6).

Para cada corrida en proveedores/<etiqueta>/ lee el informe sourcing_*.md y:
  - extrae las ofertas del cuadro de precios (proveedor, cantidad, precio publicado, URL);
  - vuelve a descargar cada pagina y comprueba si el precio y los numeros de la cantidad siguen apareciendo en el texto;
  - extrae los finalistas (fichas por proveedor), los buscadores que respondieron y los campos NO ENCONTRADO.
Luego calcula la repetibilidad (Jaccard de finalistas entre corridas rapidas del mismo producto).
Salida: proveedores/auditoria.csv (una fila por oferta, con columnas para el veredicto manual) y proveedores/auditoria.md.
Criterio del perfil experto en compras: correcto si coinciden precio, cantidad, unidad y moneda; error de cantidad o
unidad si el precio existe pero se asocio a otra presentacion; fabricado si el dato no aparece en la pagina; pagina
cambiada o no accesible se reporta aparte y sale del denominador. La verificacion automatica solo comprueba presencia;
las ofertas no confirmadas y las de cantidad dudosa se revisan a mano.
Uso: python auditar_proveedores.py
"""
import csv
import glob
import html
import itertools
import os
import re
import ssl
import urllib.request

AQUI = os.path.dirname(os.path.abspath(__file__))
PROV = os.path.join(AQUI, "proveedores")
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"


def leer_informe(ruta):
    t = open(ruta, encoding="utf-8").read()
    ofertas, seccion, grupo = [], None, None
    for linea in t.splitlines():
        if linea.startswith("## "):
            seccion = linea[3:].strip()
        if linea.startswith("### ") and seccion and seccion.lower().startswith("cuadro de precios"):
            grupo = linea[4:].strip()
        if seccion and seccion.lower().startswith("cuadro de precios") and linea.startswith("| ") and not linea.startswith("| #"):
            c = [x.strip() for x in linea.strip("|").split("|")]
            if len(c) >= 6 and c[0].isdigit():
                url = re.search(r"\((https?://[^)]+)\)", c[5])
                ofertas.append({"grupo": grupo, "proveedor": c[1], "cantidad": c[2], "precio_publicado": c[3],
                                "precio_comparable": c[4].replace("*", ""), "url": url.group(1) if url else ""})
    finalistas = re.findall(r"^### \d+\. (.+)$", t.split("## Ficha por proveedor")[1].split("\n## ")[0], re.M) if "## Ficha por proveedor" in t else []
    buscadores = re.search(r"Buscadores que respondieron: (.+)", t)
    return {"ofertas": ofertas, "finalistas": [f.strip() for f in finalistas],
            "buscadores": buscadores.group(1).strip() if buscadores else "",
            "no_encontrado": t.count("NO ENCONTRADO"), "texto": t}


def texto_pagina(url):
    ctx = ssl.create_default_context()
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "es-CO,es;q=0.9"})
    with urllib.request.urlopen(req, timeout=25, context=ctx) as r:
        crudo = r.read(3_000_000).decode(r.headers.get_content_charset() or "utf-8", errors="replace")
    crudo = re.sub(r"(?is)<(script|style|noscript)[^>]*>.*?</\1>", " ", crudo)
    return html.unescape(re.sub(r"\s+", " ", re.sub(r"(?s)<[^>]+>", " ", crudo)))


def variantes_precio(precio):
    """'222.000 COP' -> {'222.000', '222,000', '222000'}; '2,05 USD' -> {'2,05', '2.05'}"""
    m = re.search(r"\d[\d.,]*", precio)
    if not m:
        return set()
    p = m.group(0).rstrip(".,")
    solo = re.sub(r"\D", "", p)
    v = {p, p.replace(".", ","), p.replace(",", ".")}
    if len(solo) >= 4:
        v.add(solo)
        v.add("{:,}".format(int(solo)).replace(",", "."))
        v.add("{:,}".format(int(solo)))
    return {x for x in v if x}


def presente(textop, variantes):
    norm = textop.replace(" ", " ")
    return any(re.search(r"(?<![\d])" + re.escape(x) + r"(?![\d])", norm) for x in variantes)


def main():
    filas, resumen, finalistas = [], [], {}
    for carpeta in sorted(glob.glob(os.path.join(PROV, "*"))):
        md = glob.glob(os.path.join(carpeta, "sourcing_*.md"))
        if not md:
            continue
        et = os.path.basename(carpeta)
        inf = leer_informe(md[0])
        finalistas[et] = inf["finalistas"]
        confirmadas = 0
        for o in inf["ofertas"]:
            estado, cant_ok = "", ""
            try:
                tp = texto_pagina(o["url"]) if o["url"] else ""
                if not tp.strip():
                    estado = "pagina vacia o dinamica"
                elif presente(tp, variantes_precio(o["precio_publicado"])):
                    estado = "precio presente"
                    confirmadas += 1
                    nums = re.findall(r"\d+(?:[.,]\d+)?", o["cantidad"])
                    cant_ok = "si" if nums and all(presente(tp, {n, n.replace(",", "."), n.replace(".", ",")}) for n in nums) else ("sin numeros" if not nums else "no")
                else:
                    estado = "precio no encontrado"
            except Exception as e:  # noqa: BLE001
                estado = "no accesible (%s)" % str(e)[:50]
            filas.append({"corrida": et, **{k: o[k] for k in ("grupo", "proveedor", "cantidad", "precio_publicado", "precio_comparable", "url")},
                          "verificacion_automatica": estado, "cantidad_en_pagina": cant_ok, "veredicto_manual": "", "nota": ""})
        resumen.append({"corrida": et, "ofertas": len(inf["ofertas"]), "confirmadas": confirmadas, "finalistas": len(inf["finalistas"]),
                        "no_encontrado": inf["no_encontrado"], "buscadores": inf["buscadores"]})
    with open(os.path.join(PROV, "auditoria.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(filas[0].keys()) if filas else ["corrida"], delimiter=";")
        w.writeheader()
        w.writerows(filas)
    L = ["# Auditoria de las corridas de proveedores", "", "| Corrida | Ofertas | Precio presente en la pagina | Finalistas | NO ENCONTRADO | Buscadores que respondieron |", "|---|---|---|---|---|---|"]
    for r in resumen:
        L.append("| %s | %d | %d | %d | %d | %s |" % (r["corrida"], r["ofertas"], r["confirmadas"], r["finalistas"], r["no_encontrado"], r["buscadores"][:90]))
    L += ["", "## Repetibilidad (Jaccard de finalistas entre corridas rapidas del mismo producto)", ""]
    for prod in ("papel", "tinta"):
        rap = sorted(k for k in finalistas if k.startswith(prod + "_rapida_") and k[-1].isdigit() and k != prod + "_rapida_0_antes_de_corregir")
        for a, b in itertools.combinations(rap, 2):
            A = {x.lower() for x in finalistas[a]}
            B = {x.lower() for x in finalistas[b]}
            j = len(A & B) / len(A | B) if A | B else None
            L.append("- %s vs %s: %s (comunes: %s)" % (a, b, "-" if j is None else "%.2f" % j, ", ".join(sorted(A & B)) or "ninguno"))
    L += ["", "## Finalistas por corrida", ""] + ["- %s: %s" % (k, "; ".join(v)) for k, v in finalistas.items()]
    open(os.path.join(PROV, "auditoria.md"), "w", encoding="utf-8").write("\n".join(L))
    print("\n".join(L))


if __name__ == "__main__":
    main()
