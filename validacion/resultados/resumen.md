# Resultados del piloto (generado por analizar.py)

## Backtest de origen móvil, agente corregido (con pedidos atípicos)

| Horizonte | Clase | WAPE agente | WAPE ingenuo | WAPE ingenuo estacional | Sesgo agente | Sesgo ingenuo |
|---|---|---|---|---|---|---|
| mes | A | 0.620 | 0.596 | 0.945 | 12,8 % | 5,7 % |
| mes | B | 0.819 | 0.738 | 1.281 | 4,0 % | 2,3 % |
| mes | C | 0.853 | 0.865 | 1.243 | -19,8 % | -1,7 % |
| mes | todos | 0.686 | 0.656 | 1.045 | 7,1 % | 4,1 % |
| L+R | A | 0.585 | 0.605 | 0.854 | 19,0 % | 9,6 % |
| L+R | B | 0.798 | 0.758 | 1.207 | 11,1 % | 4,2 % |
| L+R | C | 0.812 | 0.881 | 1.138 | -18,2 % | -1,0 % |
| L+R | todos | 0.653 | 0.669 | 0.956 | 12,8 % | 7,2 % |

## Backtest, versión anterior con Croston (con pedidos atípicos)

| Horizonte | Clase | WAPE agente | WAPE ingenuo | WAPE ingenuo estacional | Sesgo agente | Sesgo ingenuo |
|---|---|---|---|---|---|---|
| mes | A | 0.769 | 0.596 | 0.945 | 31,7 % | 5,7 % |
| mes | B | 1.051 | 0.738 | 1.281 | 35,2 % | 2,3 % |
| mes | C | 1.095 | 0.865 | 1.243 | 18,4 % | -1,7 % |
| mes | todos | 0.863 | 0.656 | 1.045 | 30,7 % | 4,1 % |
| L+R | A | 0.749 | 0.605 | 0.854 | 39,1 % | 9,6 % |
| L+R | B | 1.050 | 0.758 | 1.207 | 44,3 % | 4,2 % |
| L+R | C | 1.061 | 0.881 | 1.138 | 21,2 % | -1,0 % |
| L+R | todos | 0.845 | 0.669 | 0.956 | 37,8 % | 7,2 % |

## Políticas, agente corregido, todos los productos (con pedidos atípicos)

| Política | L | Parámetro | Fill rate (valor) | Tasa de quiebre | Días de inventario | Servicio por ciclo A / B / C | Pedidos |
|---|---|---|---|---|---|---|---|
| Agente | 30 | ×1,0 | 85,9 % | 54,0 % | 101 | 92,4 % / 83,6 % / 65,8 % | 13 951 |
| Agente | 30 | ×0,5 | 80,8 % | 67,6 % | 78 | 86,3 % / 77,8 % / 60,5 % | 15 544 |
| Agente | 30 | ×1,5 | 88,6 % | 44,1 % | 127 | 94,9 % / 87,0 % / 69,3 % | 12 655 |
| Agente | 15 | ×1,0 | 87,1 % | 55,3 % | 87 | 91,8 % / 83,2 % / 65,3 % | 13 916 |
| Agente | 45 | ×1,0 | 86,2 % | 48,1 % | 123 | 91,9 % / 83,7 % / 64,6 % | 13 372 |
| Reponer lo vendido | 30 | ×1,0 | 80,4 % | 58,5 % | 70 | 85,2 % / 81,1 % / 62,9 % | 27 872 |
| Reponer lo vendido | 30 | ×1,5 | 93,3 % | 31,8 % | 167 | 97,4 % / 94,2 % / 81,5 % | 28 082 |
| Ingenuo con cobertura fija | 30 | ×1,0 | 70,5 % | 77,1 % | 66 | 70,0 % / 72,9 % / 66,3 % | 12 189 |
| Ingenuo con cobertura fija | 30 | ×1,5 | 89,2 % | 53,6 % | 130 | 91,1 % / 89,4 % / 81,1 % | 11 054 |
| Ingenuo con cobertura fija | 30 | ×2,0 | 94,4 % | 32,8 % | 203 | 96,7 % / 94,3 % / 87,9 % | 10 065 |
| Reponer lo vendido | 15 | ×1,0 | 87,2 % | 50,0 % | 81 | 90,9 % / 85,5 % / 67,0 % | 28 089 |
| Reponer lo vendido | 45 | ×1,0 | 76,2 % | 63,0 % | 62 | 77,9 % / 74,2 % / 56,6 % | 27 637 |
| Ingenuo con cobertura fija | 15 | ×1,5 | 88,7 % | 61,0 % | 94 | 86,7 % / 85,8 % / 79,2 % | 12 663 |
| Ingenuo con cobertura fija | 45 | ×1,5 | 89,9 % | 43,1 % | 167 | 92,0 % / 89,5 % / 81,2 % | 10 149 |

Productos que el agente marcó como demanda esporádica en el escenario base: 579 (14,3 % de los productos, 4,0 % de la demanda en valor).

## Políticas sin los productos de demanda esporádica (mismo conjunto para todas)

| Política | L | Parámetro | Fill rate (valor) | Tasa de quiebre | Días de inventario | Servicio por ciclo A / B / C | Pedidos |
|---|---|---|---|---|---|---|---|
| Agente | 30 | ×1,0 | 88,1 % | 47,3 % | 104 | 94,1 % / 88,0 % / 75,0 % | - |
| Agente | 30 | ×0,5 | 83,1 % | 63,3 % | 80 | 87,9 % / 81,9 % / 68,9 % | - |
| Agente | 30 | ×1,5 | 90,8 % | 36,2 % | 130 | 96,7 % / 91,4 % / 78,7 % | - |
| Agente | 15 | ×1,0 | 89,1 % | 49,2 % | 89 | 93,6 % / 87,1 % / 74,2 % | - |
| Agente | 45 | ×1,0 | 88,5 % | 40,9 % | 126 | 93,8 % / 88,0 % / 74,0 % | - |
| Reponer lo vendido | 30 | ×1,0 | 81,2 % | 56,8 % | 69 | 85,2 % / 80,8 % / 65,6 % | - |
| Reponer lo vendido | 30 | ×1,5 | 94,0 % | 27,7 % | 167 | 97,6 % / 94,4 % / 85,2 % | - |
| Ingenuo con cobertura fija | 30 | ×1,0 | 70,8 % | 77,4 % | 63 | 69,6 % / 72,6 % / 68,6 % | - |
| Ingenuo con cobertura fija | 30 | ×1,5 | 89,7 % | 51,7 % | 127 | 91,2 % / 89,8 % / 84,0 % | - |
| Ingenuo con cobertura fija | 30 | ×2,0 | 94,9 % | 29,1 % | 198 | 96,9 % / 94,6 % / 90,5 % | - |
| Reponer lo vendido | 15 | ×1,0 | 87,9 % | 47,0 % | 80 | 91,0 % / 85,5 % / 70,1 % | - |
| Reponer lo vendido | 45 | ×1,0 | 77,0 % | 61,7 % | 61 | 77,7 % / 73,3 % / 58,8 % | - |
| Ingenuo con cobertura fija | 15 | ×1,5 | 89,1 % | 59,9 % | 91 | 86,7 % / 85,9 % / 81,8 % | - |
| Ingenuo con cobertura fija | 45 | ×1,5 | 90,5 % | 40,0 % | 163 | 92,2 % / 89,9 % / 84,1 % | - |

## Políticas sin pedidos atípicos

| Política | L | Parámetro | Fill rate (valor) | Tasa de quiebre | Días de inventario | Servicio por ciclo A / B / C | Pedidos |
|---|---|---|---|---|---|---|---|
| Agente | 30 | ×1,0 | 86,3 % | 54,2 % | 101 | 92,3 % / 83,7 % / 65,3 % | 14 099 |
| Agente | 30 | ×0,5 | 81,3 % | 68,1 % | 77 | 86,1 % / 78,1 % / 60,0 % | 15 701 |
| Agente | 30 | ×1,5 | 88,9 % | 44,2 % | 126 | 95,0 % / 87,1 % / 68,7 % | 12 775 |
| Agente | 15 | ×1,0 | 87,5 % | 55,5 % | 86 | 91,8 % / 83,3 % / 64,9 % | 14 062 |
| Agente | 45 | ×1,0 | 86,8 % | 48,3 % | 123 | 92,0 % / 83,8 % / 64,1 % | 13 506 |
| Reponer lo vendido | 30 | ×1,0 | 80,7 % | 58,8 % | 68 | 84,6 % / 81,3 % / 62,7 % | 27 870 |
| Reponer lo vendido | 30 | ×1,5 | 93,5 % | 31,9 % | 166 | 97,2 % / 94,2 % / 81,3 % | 28 080 |
| Ingenuo con cobertura fija | 30 | ×1,0 | 70,9 % | 77,6 % | 64 | 69,1 % / 73,3 % / 66,4 % | 12 310 |
| Ingenuo con cobertura fija | 30 | ×1,5 | 89,4 % | 53,6 % | 128 | 90,7 % / 89,7 % / 81,0 % | 11 175 |
| Ingenuo con cobertura fija | 30 | ×2,0 | 94,5 % | 32,8 % | 200 | 96,5 % / 94,5 % / 87,8 % | 10 187 |
| Reponer lo vendido | 15 | ×1,0 | 87,5 % | 50,1 % | 80 | 90,7 % / 85,5 % / 66,8 % | 28 085 |
| Reponer lo vendido | 45 | ×1,0 | 76,5 % | 63,4 % | 60 | 77,1 % / 74,3 % / 56,3 % | 27 629 |
| Ingenuo con cobertura fija | 15 | ×1,5 | 89,2 % | 61,4 % | 92 | 86,4 % / 85,9 % / 79,2 % | 12 785 |
| Ingenuo con cobertura fija | 45 | ×1,5 | 90,2 % | 43,1 % | 164 | 91,8 % / 89,7 % / 81,0 % | 10 265 |

## Versión anterior del agente (Croston), todos los productos

| Política | L | Parámetro | Fill rate (valor) | Tasa de quiebre | Días de inventario | Servicio por ciclo A / B / C | Pedidos |
|---|---|---|---|---|---|---|---|
| Agente | 30 | ×1,0 | 89,8 % | 41,3 % | 141 | 95,6 % / 91,9 % / 76,6 % | 13 952 |
| Agente | 30 | ×0,5 | 84,5 % | 56,9 % | 101 | 90,0 % / 86,3 % / 70,3 % | 16 037 |
| Agente | 30 | ×1,5 | 92,6 % | 31,4 % | 185 | 97,8 % / 94,7 % / 80,7 % | 12 428 |
| Agente | 15 | ×1,0 | 91,1 % | 43,0 % | 121 | 95,2 % / 91,4 % / 76,3 % | 13 669 |
| Agente | 45 | ×1,0 | 90,3 % | 36,1 % | 171 | 95,3 % / 92,0 % / 76,2 % | 13 522 |
| Reponer lo vendido | 30 | ×1,0 | 80,4 % | 58,5 % | 70 | 85,2 % / 81,1 % / 62,9 % | 27 872 |
| Reponer lo vendido | 30 | ×1,5 | 93,3 % | 31,8 % | 167 | 97,4 % / 94,2 % / 81,5 % | 28 082 |
| Ingenuo con cobertura fija | 30 | ×1,0 | 70,5 % | 77,1 % | 66 | 70,0 % / 72,9 % / 66,3 % | 12 189 |
| Ingenuo con cobertura fija | 30 | ×1,5 | 89,2 % | 53,6 % | 130 | 91,1 % / 89,4 % / 81,1 % | 11 054 |
| Ingenuo con cobertura fija | 30 | ×2,0 | 94,4 % | 32,8 % | 203 | 96,7 % / 94,3 % / 87,9 % | 10 065 |
| Reponer lo vendido | 15 | ×1,0 | 87,2 % | 50,0 % | 81 | 90,9 % / 85,5 % / 67,0 % | 28 089 |
| Reponer lo vendido | 45 | ×1,0 | 76,2 % | 63,0 % | 62 | 77,9 % / 74,2 % / 56,6 % | 27 637 |
| Ingenuo con cobertura fija | 15 | ×1,5 | 88,7 % | 61,0 % | 94 | 86,7 % / 85,8 % / 79,2 % | 12 663 |
| Ingenuo con cobertura fija | 45 | ×1,5 | 89,9 % | 43,1 % | 167 | 92,0 % / 89,5 % / 81,2 % | 10 149 |
