# -*- coding: utf-8 -*-
"""Prepara el conjunto publico Online Retail II (UCI, CC BY 4.0) para el piloto de validacion del agente de inventarios.

Entrada: datos/online_retail_ii.csv (o el .xlsx original), descargado de
https://archive.ics.uci.edu/dataset/502/online+retail+ii
Salida:
  datos/ventas_diarias.csv  fecha, sku, ventas, ventas_atipicas (unidades por dia y producto; las atipicas ya estan
                            incluidas en ventas)
  datos/productos.csv       sku, descripcion, precio_mediano, primera_venta, ultima_venta, unidades, valor
  datos/limpieza.json       cuantas filas se descartaron y por que

Reglas de limpieza:
  - Se excluyen los codigos que no son productos (POST, DOT, M, BANK CHARGES, AMAZONFEE, ajustes, tarjetas de regalo...):
    los productos del catalogo tienen codigos de 5 digitos, a veces con una letra de variante (85123A).
  - Se excluyen las lineas con precio menor o igual a cero.
  - Las facturas que empiezan con C son cancelaciones. Cada una se empareja con la venta anterior mas cercana del mismo
    cliente, producto y cantidad, y se anulan las dos (el pedido no se entrego, asi que no hay demanda ni devolucion al
    stock). Las que no se pueden emparejar se descartan y se cuentan: sumarlas al stock crearia unidades que quiza nunca
    salieron.
  - Lineas atipicas: una linea de venta con mas de max(1000, 20 veces la mediana de las lineas de ese producto) unidades
    se marca como pedido mayorista atipico. Se conserva, pero el simulador puede excluirla para reportar ambos casos.
  - Se excluye diciembre de 2011, que llega solo hasta el dia 9.
"""
import json
import os
import sys

import pandas as pd

AQUI = os.path.dirname(os.path.abspath(__file__))
DATOS = os.path.join(AQUI, "datos")


def cargar():
    csv = os.path.join(DATOS, "online_retail_ii.csv")
    if os.path.exists(csv):
        df = pd.read_csv(csv, dtype={"Invoice": str, "StockCode": str})
    else:
        hojas = pd.read_excel(os.path.join(DATOS, "online_retail_II.xlsx"), sheet_name=None, dtype={"Invoice": str, "StockCode": str})
        df = pd.concat(hojas.values(), ignore_index=True)
        df.to_csv(csv, index=False)
    df["InvoiceDate"] = pd.to_datetime(df["InvoiceDate"])
    return df


def preparar(df):
    limpieza = {"filas_originales": int(len(df))}
    df = df.copy()
    df["StockCode"] = df["StockCode"].astype(str).str.strip().str.upper()
    es_producto = df["StockCode"].str.match(r"^\d{5}[A-Z]{0,2}$")
    limpieza["codigos_no_producto"] = int((~es_producto).sum())
    df = df[es_producto]
    limpieza["precio_no_positivo"] = int((df["Price"] <= 0).sum())
    df = df[df["Price"] > 0]
    df = df[df["Quantity"] != 0]
    fin = pd.Timestamp("2011-12-01")
    limpieza["diciembre_2011_parcial"] = int((df["InvoiceDate"] >= fin).sum())
    df = df[df["InvoiceDate"] < fin]
    cancel = df["Invoice"].astype(str).str.startswith("C")
    limpieza["lineas_venta"] = int((~cancel & (df["Quantity"] > 0)).sum())
    limpieza["lineas_cancelacion"] = int((cancel & (df["Quantity"] < 0)).sum())
    otras = ~((~cancel & (df["Quantity"] > 0)) | (cancel & (df["Quantity"] < 0)))
    limpieza["lineas_signo_inconsistente"] = int(otras.sum())
    df = df[~otras].reset_index(drop=True)
    df["fila"] = df.index

    # Emparejar cada cancelacion con la venta anterior mas cercana del mismo cliente, producto y cantidad
    ventas = df[~df["Invoice"].astype(str).str.startswith("C")].copy()
    cancel = df[df["Invoice"].astype(str).str.startswith("C")].copy()
    cancel["q"] = -cancel["Quantity"]
    ventas["q"] = ventas["Quantity"]
    con_cliente = cancel["Customer ID"].notna()
    a = cancel[con_cliente].sort_values("InvoiceDate")
    b = ventas[ventas["Customer ID"].notna()].sort_values("InvoiceDate")
    pares = pd.merge_asof(a[["fila", "InvoiceDate", "Customer ID", "StockCode", "q"]],
                          b[["fila", "InvoiceDate", "Customer ID", "StockCode", "q"]].rename(columns={"fila": "fila_venta", "InvoiceDate": "fecha_venta"}),
                          left_on="InvoiceDate", right_on="fecha_venta", by=["Customer ID", "StockCode", "q"], direction="backward")
    pares = pares.dropna(subset=["fila_venta"])
    pares = pares.drop_duplicates(subset=["fila_venta"])          # una venta se anula una sola vez
    anuladas = set(pares["fila_venta"].astype(int)) | set(pares["fila"].astype(int))
    limpieza["cancelaciones_emparejadas"] = int(len(pares))
    limpieza["cancelaciones_sin_pareja_descartadas"] = int(len(cancel) - len(pares))
    df = df[~df["fila"].isin(anuladas) & (df["Quantity"] > 0)].copy()

    # Lineas atipicas (pedidos mayoristas extremos)
    mediana = df.groupby("StockCode")["Quantity"].transform("median")
    df["atipica"] = df["Quantity"] > (20 * mediana).clip(lower=1000)
    limpieza["lineas_atipicas"] = int(df["atipica"].sum())
    limpieza["unidades_atipicas"] = int(df.loc[df["atipica"], "Quantity"].sum())
    limpieza["unidades_totales"] = int(df["Quantity"].sum())

    df["fecha"] = df["InvoiceDate"].dt.strftime("%Y-%m-%d")
    df["ventas"] = df["Quantity"]
    df["ventas_atipicas"] = df["Quantity"].where(df["atipica"], 0)
    diario = df.groupby(["fecha", "StockCode"], as_index=False)[["ventas", "ventas_atipicas"]].sum()
    diario = diario.rename(columns={"StockCode": "sku"}).sort_values(["fecha", "sku"])

    ventas = df
    prod = ventas.groupby("StockCode").agg(
        descripcion=("Description", lambda s: s.dropna().astype(str).mode().iat[0] if s.dropna().size else ""),
        precio_mediano=("Price", "median"),
        primera_venta=("fecha", "min"),
        ultima_venta=("fecha", "max"),
        unidades=("Quantity", "sum"),
    ).reset_index().rename(columns={"StockCode": "sku"})
    prod["valor"] = (ventas["Quantity"] * ventas["Price"]).groupby(ventas["StockCode"]).sum().reindex(prod["sku"]).values
    limpieza["productos"] = int(len(prod))
    limpieza["filas_diarias"] = int(len(diario))
    return diario, prod, limpieza


def main():
    df = cargar()
    diario, prod, limpieza = preparar(df)
    diario.to_csv(os.path.join(DATOS, "ventas_diarias.csv"), index=False)
    prod.to_csv(os.path.join(DATOS, "productos.csv"), index=False)
    with open(os.path.join(DATOS, "limpieza.json"), "w", encoding="utf-8") as f:
        json.dump(limpieza, f, indent=2, ensure_ascii=False)
    json.dump(limpieza, sys.stdout, indent=2, ensure_ascii=False)
    print()


if __name__ == "__main__":
    main()
