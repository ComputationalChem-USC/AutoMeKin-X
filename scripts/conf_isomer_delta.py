#!/usr/bin/env python3
"""
conf_isomer_delta.py  -  Pares de isómeros conformacionales entre MINs (regla delta).

Uso: conf_isomer_delta.py <mins.db> <salida_conf_isomer> [delta=0.05] [factor=1.32]

Para cada par de átomos se usa r = d / (rcov_i + rcov_j); el corte de enlace es r < factor
(el mismo de createMat.py modo 1). Dos MINs tienen la misma conectividad si existe un
emparejamiento de átomos que respete los elementos tal que ningún par cambie de lado del
corte con |r1 - r2| > delta. Es decir: cruzar el corte por muy poco no cuenta como cambio
de conectividad (p.ej. Si···Si a 3.155 frente a 3.199 Å con corte 3.168 Å).
Con delta=0 equivale a la comparación de conectividad actual.

Salida: una línea "j i" por MIN i que es isómero conformacional de un MIN anterior;
j es el primer MIN de su grupo (mismo formato que el awk de rxn_network1.sh).
El orden de los MINs es el de 'select ... from mins' (el mismo del bucle de rxn_network1.sh).
"""
import os
import sqlite3
import sys

import numpy as np
import networkx as nx

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from AMK_parameters import cov_rad

db, out = sys.argv[1], sys.argv[2]
delta = float(sys.argv[3]) if len(sys.argv) > 3 else 0.05
fac = float(sys.argv[4]) if len(sys.argv) > 4 else 1.32


def ratio_graph(geom):
    L = [l.split() for l in geom.strip().splitlines() if len(l.split()) == 4]
    s = [l[0] for l in L]
    X = np.array([[float(v) for v in l[1:]] for l in L])
    g = nx.complete_graph(len(s))
    for k, e in enumerate(s):
        g.nodes[k]['el'] = e
    for a in range(len(s)):
        for b in range(a + 1, len(s)):
            g.edges[a, b]['r'] = np.linalg.norm(X[a] - X[b]) / (cov_rad[s[a]] + cov_rad[s[b]])
    return g, tuple(sorted(s))


def edge_ok(e1, e2):
    if (e1['r'] < fac) == (e2['r'] < fac):
        return True
    return abs(e1['r'] - e2['r']) <= delta


def node_ok(n1, n2):
    return n1['el'] == n2['el']


rows = sqlite3.connect(db).execute('select geom from mins').fetchall()
G = [ratio_graph(r[0]) for r in rows]
root = {}
with open(out, 'w') as f:
    for i in range(len(G)):
        for j in range(i):
            if G[i][1] != G[j][1]:          # fórmula distinta
                continue
            if nx.is_isomorphic(G[i][0], G[j][0], node_match=node_ok, edge_match=edge_ok):
                root[i] = root.get(j, j)
                f.write(f'{root[i] + 1} {i + 1}\n')
                break
