# -*- coding: utf-8 -*-
"""Simulador de la politica de reposicion para el piloto de validacion (Fase 6).

Reproduce 12 meses de operacion (dic 2010 a nov 2011) con la demanda observada del conjunto Online Retail II y compara
la politica del agente de inventarios contra lineas base. El agente no se reimplementa: en cada revision mensual se llama
al motor de la Variante A (variante_python/agente_inventarios) con el kardex que veria la empresa simulada.

Diseno (revisado por el experto de inventarios, ver validacion/README.md):
  - Entrenamiento: dic 2009 a nov 2010. Simulacion: 365 dias desde el 1 dic 2010, revision el dia 1 de cada mes.
  - Productos: los que vendieron en el entrenamiento.
  - Cada dia la demanda observada se atiende con el stock simulado; lo que no alcanza es venta perdida y no se registra
    como venta, asi que el agente ve la demanda censurada como la veria en una empresa real.
  - Plazo de entrega fijo L para todos los productos (sensibilidad 15, 30, 45 dias); sin MOQ.
  - Stock inicial igual para todas las politicas: un mes de demanda promedio del entrenamiento.
  - Politicas: agente (con multiplicador de Z), reponer lo vendido el mes anterior, y (R,S) con pronostico ingenuo
    y cobertura fija (sin stock de seguridad por clase).
  - Las metricas excluyen el arranque (los primeros L + R dias).
Uso: python simulador.py [--rapido]   (--rapido: solo el escenario base, para probar)
"""
import argparse
import json
import math
import os
import sys
import time
from datetime import date, timedelta

import numpy as np
import pandas as pd

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, "..", "variante_python"))
from agente_inventarios.motor import calcular_inventario  # noqa: E402
from agente_inventarios.normalizar import normalizar  # noqa: E402

DATOS = os.path.join(AQUI, "datos")
SALIDA = os.path.join(AQUI, "resultados")
INICIO_ENT = date(2009, 12, 1)
INICIO_SIM = date(2010, 12, 1)
DIAS_SIM = 365
R = 30
Z_BASE = {"A": 2.05, "B": 1.645, "C": 1.28, "N": 1.645}
OBJETIVO = {"A": 0.98, "B": 0.95, "C": 0.90}
ACCIONES_COMPRA = ("COMPRAR", "COMPRAR URGENTE")


def ym(d):
    return "%04d-%02d" % (d.year, d.month)


def mes_anterior(d):
    return (d.replace(day=1) - timedelta(days=1)).replace(day=1)


def cargar(excluir_atipicas):
    v = pd.read_csv(os.path.join(DATOS, "ventas_diarias.csv"), dtype={"sku": str})
    if excluir_atipicas:
        v["ventas"] = v["ventas"] - v["ventas_atipicas"]
        v = v[v["ventas"] > 0]
    v["fecha"] = pd.to_datetime(v["fecha"]).dt.date
    prod = pd.read_csv(os.path.join(DATOS, "productos.csv"), dtype={"sku": str}).set_index("sku")
    ent = v[(v["fecha"] >= INICIO_ENT) & (v["fecha"] < INICIO_SIM)]
    skus = sorted(ent["sku"].unique())
    idx = {s: i for i, s in enumerate(skus)}
    precio = prod.loc[skus, "precio_mediano"].to_numpy(float)
    # Demanda diaria del entrenamiento y de la simulacion (matrices producto x dia)
    dias_ent = (INICIO_SIM - INICIO_ENT).days
    d_ent = np.zeros((len(skus), dias_ent))
    d_sim = np.zeros((len(skus), DIAS_SIM))
    for f, s, q in zip(v["fecha"], v["sku"], v["ventas"]):
        i = idx.get(s)
        if i is None:
            continue
        t = (f - INICIO_ENT).days
        if t < dias_ent:
            d_ent[i, t] += q
        elif t - dias_ent < DIAS_SIM:
            d_sim[i, t - dias_ent] += q
    # Clase ABC fija (valor del entrenamiento) para reportar por clase, igual en todas las politicas
    valor = d_ent.sum(axis=1) * precio
    orden = np.argsort(-valor)
    acum = np.cumsum(valor[orden]) / valor.sum()
    antes = np.concatenate([[0.0], acum[:-1]])
    clase = np.empty(len(skus), dtype=object)
    clase[orden] = np.where(antes < 0.8, "A", np.where(antes < 0.95, "B", "C"))
    meses_hist = (pd.Series([f for f in v["fecha"]]).map(lambda f: (f.year, f.month)))
    hist_meses = v.assign(m=meses_hist.values).groupby("sku")["m"].nunique()
    larga = np.array([hist_meses.get(s, 0) >= 18 for s in skus])
    return {"skus": skus, "precio": precio, "d_ent": d_ent, "d_sim": d_sim, "clase": clase, "larga": larga}


def filas_entrenamiento(D):
    filas = []
    dias = D["d_ent"].shape[1]
    nz = np.nonzero(D["d_ent"])
    for i, t in zip(*nz):
        filas.append({"fecha": INICIO_ENT + timedelta(days=int(t)), "sku": D["skus"][i], "tipo": "venta", "cantidad": float(D["d_ent"][i, t])})
    filas.sort(key=lambda f: f["fecha"])
    return filas, dias


def pedidos_agente(D, base_filas, filas_sim, stock, transito, L, zmult, dia):
    """Llama al motor del agente con el kardex simulado hasta el dia anterior a la revision."""
    hoy = INICIO_SIM + timedelta(days=dia)
    filas = base_filas + filas_sim
    maestro = [{"sku": s, "stock_actual": float(stock[i]), "costo_unitario": float(D["precio"][i]),
                "lead_time_dias": L, "en_transito": float(transito[i])} for i, s in enumerate(D["skus"])]
    datos = normalizar(filas, maestro, {"mapeo": {}, "mapeo_maestro": {}})
    if "error" in datos:
        raise RuntimeError(datos["error"])
    z = {k: v * zmult for k, v in Z_BASE.items()}
    res = calcular_inventario(datos, {"mes": ym(mes_anterior(hoy))}, {"lead_time_defecto": L, "R_dias": R, "z_por_clase": z})
    q = np.zeros(len(D["skus"]))
    pron = np.full(len(D["skus"]), np.nan)
    esporadico = np.zeros(len(D["skus"]), bool)
    pos = {s: i for i, s in enumerate(D["skus"])}
    for r in res["resultados"]:
        i = pos.get(r["sku"])
        if i is None:
            continue
        esporadico[i] = r["accion"] == "DEMANDA ESPORADICA"
        if r["accion"] in ACCIONES_COMPRA:
            q[i] = max(0, r["cantidad"])
        p = r.get("pron") or {}
        if p.get("demanda") is not None:
            pron[i] = p["demanda"]
    return q, pron, esporadico


def simular(D, politica, L, param, excluir_info=""):
    n = len(D["skus"])
    d = D["d_sim"]
    inicial = np.ceil(D["d_ent"].sum(axis=1) / 12)
    stock = inicial.copy()
    llegadas = np.zeros((n, DIAS_SIM + L + 2))
    transito = np.zeros(n)
    atendida = np.zeros((n, DIAS_SIM))
    perdida = np.zeros((n, DIAS_SIM))
    stock_dia = np.zeros((n, DIAS_SIM))
    pedidos = 0
    pronosticos = {}
    esporadicos = np.zeros(n, bool)
    base_filas, filas_sim = [], []
    if politica == "agente":
        # Saldo de apertura: como no se sabe si la empresa real tuvo quiebres, se supone que no los tuvo durante el
        # entrenamiento. Se registra una entrada el dia de la primera venta de cada producto por el total vendido en el
        # entrenamiento mas el stock inicial de la simulacion, asi el saldo nunca llega a cero antes del 1 dic 2010 y
        # termina exactamente en el stock inicial (si se fechara el 1 dic 2010, el agente veria un quiebre falso al cierre).
        ventas_ent = D["d_ent"].sum(axis=1)
        primera = np.argmax(D["d_ent"] > 0, axis=1)
        apertura = [{"fecha": INICIO_ENT + timedelta(days=int(primera[i])), "sku": D["skus"][i], "tipo": "compra",
                     "cantidad": float(ventas_ent[i] + inicial[i])} for i in range(n)]
        entren, _ = filas_entrenamiento(D)
        base_filas = apertura + entren
        base_filas.sort(key=lambda f: f["fecha"])  # orden estable: la apertura queda antes de las ventas del mismo dia
    revisiones = [t for t in range(DIAS_SIM) if (INICIO_SIM + timedelta(days=t)).day == 1]
    t0 = time.perf_counter()
    for t in range(DIAS_SIM):
        hoy = INICIO_SIM + timedelta(days=t)
        if t in revisiones:
            if politica == "agente":
                q, pron, esp = pedidos_agente(D, base_filas, filas_sim, stock, transito, L, param, t)
                pronosticos[t] = pron
                esporadicos |= esp
            else:
                # Demanda que la empresa simulada vio el mes anterior (ventas atendidas; en la primera revision, el entrenamiento)
                ini = (mes_anterior(hoy) - INICIO_SIM).days
                vendido = atendida[:, max(0, ini):t].sum(axis=1) if t > 0 else D["d_ent"][:, -30:].sum(axis=1)
                if politica == "reponer_mes":
                    q = vendido * param
                else:  # (R,S) con pronostico ingenuo y cobertura fija
                    S = vendido / 30 * (L + R) * param
                    q = np.maximum(0, np.ceil(S - stock - transito))
            q = np.ceil(q)
            pedidos += int((q > 0).sum())
            llegadas[:, t + L] += q
            transito += q
        rec = llegadas[:, t]
        if rec.any():
            stock += rec
            transito -= rec
            if politica == "agente":
                for i in np.nonzero(rec)[0]:
                    filas_sim.append({"fecha": hoy, "sku": D["skus"][i], "tipo": "compra", "cantidad": float(rec[i])})
        servida = np.minimum(stock, d[:, t])
        stock -= servida
        atendida[:, t] = servida
        perdida[:, t] = d[:, t] - servida
        stock_dia[:, t] = stock
        if politica == "agente":
            for i in np.nonzero(servida)[0]:
                filas_sim.append({"fecha": hoy, "sku": D["skus"][i], "tipo": "venta", "cantidad": float(servida[i])})
    return {"atendida": atendida, "perdida": perdida, "stock": stock_dia, "pedidos": pedidos, "pronosticos": pronosticos, "esporadicos": esporadicos,
            "revisiones": revisiones, "segundos": round(time.perf_counter() - t0, 1)}


def metricas_basicas(D, sim, L, sel):
    """Fill rate, quiebre, dias de inventario y servicio por ciclo sobre los productos sel."""
    ini = L + R
    p = D["precio"][sel][:, None]
    d = D["d_sim"][sel][:, ini:]
    at = sim["atendida"][sel][:, ini:]
    pe = sim["perdida"][sel][:, ini:]
    st = sim["stock"][sel][:, ini:]
    con_dem = d.sum(axis=1) > 0
    meses = [t for t in sim["revisiones"] if t >= ini] + [DIAS_SIM]
    ciclos = {c: [0, 0] for c in "ABC"}
    for a, b in zip(meses[:-1], meses[1:]):
        dm = D["d_sim"][sel][:, a:b].sum(axis=1)
        pm = sim["perdida"][sel][:, a:b].sum(axis=1)
        for c in "ABC":
            m = (D["clase"][sel] == c) & (dm > 0)
            ciclos[c][0] += int((m & (pm == 0)).sum())
            ciclos[c][1] += int(m.sum())
    return {"productos": int(sel.sum()), "fill_rate_unidades": float(at.sum() / d.sum()), "fill_rate_valor": float((at * p).sum() / (d * p).sum()),
            "tasa_quiebre": float(((pe > 0).any(axis=1) & con_dem).sum() / con_dem.sum()),
            "dias_inventario": float((st * p).sum(axis=0).mean() / ((d * p).sum(axis=0).mean())),
            "servicio_ciclo": {c: (ciclos[c][0] / ciclos[c][1] if ciclos[c][1] else None) for c in "ABC"}}


def metricas(D, sim, L):
    ini = L + R
    p = D["precio"][:, None]
    d = D["d_sim"][:, ini:]
    at = sim["atendida"][:, ini:]
    pe = sim["perdida"][:, ini:]
    st = sim["stock"][:, ini:]
    con_dem = d.sum(axis=1) > 0
    out = {
        "fill_rate_unidades": float(at.sum() / d.sum()),
        "fill_rate_valor": float((at * p).sum() / (d * p).sum()),
        "tasa_quiebre": float(((pe > 0).any(axis=1) & con_dem).sum() / con_dem.sum()),
        "capital_promedio": float((st * p).sum(axis=0).mean()),
        "dias_inventario": float((st * p).sum(axis=0).mean() / ((d * p).sum(axis=0).mean())),
        "pedidos": sim["pedidos"],
        "productos": int(len(D["skus"])),
    }
    # Servicio por ciclo: % de meses (ciclos de revision) sin venta perdida, entre los meses con demanda, por clase
    meses = [t for t in sim["revisiones"] if t >= ini] + [DIAS_SIM]
    ciclos = {c: [0, 0] for c in "ABC"}
    por_mes = []
    for a, b in zip(meses[:-1], meses[1:]):
        dm = D["d_sim"][:, a:b].sum(axis=1)
        pm = sim["perdida"][:, a:b].sum(axis=1)
        for c in "ABC":
            sel = (D["clase"] == c) & (dm > 0)
            ciclos[c][0] += int((sel & (pm == 0)).sum())
            ciclos[c][1] += int(sel.sum())
        dv = (D["d_sim"][:, a:b] * p).sum()
        por_mes.append({"mes": ym(INICIO_SIM + timedelta(days=a)),
                        "fill_rate_valor": float((sim["atendida"][:, a:b] * p).sum() / dv) if dv else None,
                        "stock_valor_promedio": float((sim["stock"][:, a:b] * p).sum(axis=0).mean())})
    out["servicio_ciclo"] = {c: (ciclos[c][0] / ciclos[c][1] if ciclos[c][1] else None) for c in "ABC"}
    out["servicio_ciclo_objetivo"] = OBJETIVO
    out["fill_rate_valor_por_clase"] = {c: float((at[D["clase"] == c] * p[D["clase"] == c]).sum() / max(1e-9, (d[D["clase"] == c] * p[D["clase"] == c]).sum())) for c in "ABC"}
    sel = D["larga"]
    out["fill_rate_valor_historia_18m"] = float((at[sel] * p[sel]).sum() / (d[sel] * p[sel]).sum())
    out["por_mes"] = por_mes
    return out


def pronosticos_origen_movil(D, L):
    """Pronostico del agente en cada corte mensual con TODA la demanda observada hasta el corte y sin quiebres (stock de
    apertura holgado), para comparar metodos con la misma informacion. No depende de la simulacion."""
    total = np.concatenate([D["d_ent"], D["d_sim"]], axis=1)
    n = len(D["skus"])
    apertura_q = total.sum(axis=1) + 1
    primera = np.argmax(total > 0, axis=1)
    apertura = [{"fecha": INICIO_ENT + timedelta(days=int(primera[i])), "sku": D["skus"][i], "tipo": "compra",
                 "cantidad": float(apertura_q[i])} for i in range(n)]
    nz = np.nonzero(total)
    ventas = sorted(({"fecha": INICIO_ENT + timedelta(days=int(t)), "sku": D["skus"][i], "tipo": "venta", "cantidad": float(total[i, t])}
                     for i, t in zip(*nz)), key=lambda f: f["fecha"])
    dias_ent = D["d_ent"].shape[1]
    out = {}
    for t in [t for t in range(DIAS_SIM) if (INICIO_SIM + timedelta(days=t)).day == 1]:
        corte = INICIO_SIM + timedelta(days=t)
        filas = sorted(apertura + [f for f in ventas if f["fecha"] < corte], key=lambda f: f["fecha"])
        stock = apertura_q - total[:, :dias_ent + t].sum(axis=1)
        maestro = [{"sku": s, "stock_actual": float(stock[i]), "costo_unitario": float(D["precio"][i]), "lead_time_dias": L}
                   for i, s in enumerate(D["skus"])]
        datos = normalizar(filas, maestro, {"mapeo": {}, "mapeo_maestro": {}})
        res = calcular_inventario(datos, {"mes": ym(mes_anterior(corte))}, {"lead_time_defecto": L, "R_dias": R})
        pos = {s: i for i, s in enumerate(D["skus"])}
        pron = np.full(n, np.nan)
        for r in res["resultados"]:
            p = r.get("pron") or {}
            if r["sku"] in pos and p.get("demanda") is not None:
                pron[pos[r["sku"]]] = p["demanda"]
        out[t] = pron
    return out


def backtest(D, pronosticos, L):
    """WAPE y sesgo del pronostico del agente frente al ingenuo (ultimos 30 dias) y al ingenuo estacional (misma ventana
    del ano anterior), sobre la demanda observada de los 30 dias siguientes y del horizonte L + R. Todos los metodos usan
    la misma informacion (la demanda observada hasta el corte)."""
    dias_ent = D["d_ent"].shape[1]
    total = np.concatenate([D["d_ent"], D["d_sim"]], axis=1)
    res = {}
    for h_nombre, h in (("mes", 30), ("L+R", L + R)):
        err = {c: {"agente": [0.0, 0.0, 0.0], "ingenuo": [0.0, 0.0, 0.0], "estacional": [0.0, 0.0, 0.0]} for c in ("A", "B", "C", "todos")}
        for t, pron in pronosticos.items():
            if t + h > DIAS_SIM:
                continue
            g = dias_ent + t
            real = total[:, g:g + h].sum(axis=1)
            ingenuo = total[:, g - 30:g].sum(axis=1) / 30 * h
            estacional = total[:, g - 365:g - 365 + h].sum(axis=1)
            agente = np.nan_to_num(pron) / 30 * h
            for c in ("A", "B", "C", "todos"):
                sel = np.ones(len(real), bool) if c == "todos" else (D["clase"] == c)
                for nombre, f in (("agente", agente), ("ingenuo", ingenuo), ("estacional", estacional)):
                    err[c][nombre][0] += float(np.abs(f[sel] - real[sel]).sum())
                    err[c][nombre][1] += float(real[sel].sum())
                    err[c][nombre][2] += float((f[sel] - real[sel]).sum())
        res[h_nombre] = {c: {k: {"wape": (v[0] / v[1] if v[1] else None), "sesgo": (v[2] / v[1] if v[1] else None)}
                             for k, v in m.items()} for c, m in err.items()}
    return res


def escenarios(rapido):
    base = [("agente", 30, 1.0)]
    if rapido:
        return base
    return base + [("agente", 30, 0.5), ("agente", 30, 1.5), ("agente", 15, 1.0), ("agente", 45, 1.0),
                   ("reponer_mes", 30, 1.0), ("reponer_mes", 30, 1.5),
                   ("rs_ingenuo", 30, 1.0), ("rs_ingenuo", 30, 1.5), ("rs_ingenuo", 30, 2.0),
                   ("reponer_mes", 15, 1.0), ("reponer_mes", 45, 1.0), ("rs_ingenuo", 15, 1.5), ("rs_ingenuo", 45, 1.5)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rapido", action="store_true")
    ap.add_argument("--sin-atipicas", action="store_true", help="excluye los pedidos mayoristas atipicos de la demanda")
    a = ap.parse_args()
    os.makedirs(SALIDA, exist_ok=True)
    D = cargar(a.sin_atipicas)
    print("productos:", len(D["skus"]), "| clase A/B/C:", {c: int((D["clase"] == c).sum()) for c in "ABC"}, flush=True)
    todo = {"atipicas_excluidas": a.sin_atipicas, "escenarios": []}
    t0 = time.perf_counter()
    todo["backtest"] = backtest(D, pronosticos_origen_movil(D, 30), 30)
    print("backtest de origen movil (%.0fs):" % (time.perf_counter() - t0),
          {h: {k: round(v["wape"], 3) for k, v in m["todos"].items()} for h, m in todo["backtest"].items()}, flush=True)
    excluir = None
    for politica, L, param in escenarios(a.rapido):
        sim = simular(D, politica, L, param)
        m = metricas(D, sim, L)
        if excluir is None and politica == "agente":
            # Productos que el agente marco como demanda esporadica en alguna revision del escenario base: se compran
            # contra pedido, proceso que el simulador no modela (su demanda cuenta como perdida). Se reporta tambien sin ellos.
            excluir = sim["esporadicos"].copy()
            p = D["precio"]
            dem_valor = (D["d_sim"] * p[:, None]).sum(axis=1)
            todo["esporadicos"] = {"productos": int(excluir.sum()), "pct_productos": float(excluir.mean()),
                                   "pct_demanda_valor": float(dem_valor[excluir].sum() / dem_valor.sum())}
        if excluir is not None:
            m["sin_esporadicos"] = metricas_basicas(D, sim, L, ~excluir)
        fila = {"politica": politica, "L": L, "parametro": param, **m}
        todo["escenarios"].append(fila)
        print("%-12s L=%-3d p=%-4s fill valor %.3f | quiebre %.3f | dias inv %.1f | ciclo A/B/C %s | %ss" % (
            politica, L, param, m["fill_rate_valor"], m["tasa_quiebre"], m["dias_inventario"],
            "/".join("%.3f" % (m["servicio_ciclo"][c] or 0) for c in "ABC"), sim["segundos"]), flush=True)
        nombre = "resultados_sin_atipicas.json" if a.sin_atipicas else "resultados.json"
        with open(os.path.join(SALIDA, nombre), "w", encoding="utf-8") as f:
            json.dump(todo, f, indent=1, ensure_ascii=False)


if __name__ == "__main__":
    main()
