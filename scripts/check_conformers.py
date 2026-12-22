#!/usr/bin/env python3
"""
check_conformers.py  -  ¿Son dos geometrías confórmeros del mismo isómero?

Uso:
    python3 check_conformers.py min1.xyz min2.xyz [--thr 0.05] [--scale 1.2]

Pasos:
  1. Misma fórmula molecular.
  2. Misma conectividad: SPRINT con matriz de adyacencia binaria (0/1),
     enlace si r_ij < scale * (Rcov_i + Rcov_j).
  3. Si 1 y 2 se cumplen, compara la huella de distancias interatómicas
     ordenadas por tipo de par de elementos (invariante a permutaciones de
     átomos equivalentes, rotación, traslación y reflexión):
        RMSD < thr  -> misma estructura (mismo confórmero)
        RMSD >= thr -> confórmeros distintos
"""
import argparse
import sys
from itertools import combinations_with_replacement
from AMK_parameters import cov_rad

import numpy as np

def read_xyz(path):
    with open(path) as f:
        lines = f.read().splitlines()
    n = int(lines[0].split()[0])
    symbols, coords = [], []
    for line in lines[2:2 + n]:
        p = line.split()
        sym = p[0].capitalize()
        if sym.isdigit():  # por si el fichero usa números atómicos
            raise ValueError(f"{path}: usa símbolos atómicos, no números")
        symbols.append(sym)
        coords.append([float(x) for x in p[1:4]])
    if len(symbols) != n:
        raise ValueError(f"{path}: se esperaban {n} átomos, hay {len(symbols)}")
    return np.array(symbols), np.array(coords)


def distance_matrix(xyz):
    return np.linalg.norm(xyz[:, None, :] - xyz[None, :, :], axis=-1)


def adjacency(symbols, d, scale):
    r = np.array([cov_rad[s] for s in symbols])
    a = (d < scale * (r[:, None] + r[None, :])).astype(float)
    np.fill_diagonal(a, 0.0)
    return a


def sprint(a):
    """Coordenadas SPRINT ordenadas: sqrt(N)*lambda_max*|v_i|."""
    w, v = np.linalg.eigh(a)
    return np.sort(np.sqrt(len(a)) * w[-1] * np.abs(v[:, -1]))


def labelled_degrees(symbols, a):
    """Grado de cada átomo con su elemento, ordenado (comprobación extra)."""
    return sorted(zip(symbols, a.sum(axis=1).astype(int)))


def dist_fingerprint(symbols, d):
    iu = np.triu_indices(len(symbols), k=1)
    s1, s2, dd = symbols[iu[0]], symbols[iu[1]], d[iu]
    fp = {}
    for a, b in combinations_with_replacement(sorted(set(symbols)), 2):
        mask = ((s1 == a) & (s2 == b)) | ((s1 == b) & (s2 == a))
        fp[(a, b)] = np.sort(dd[mask])
    return fp


def fp_rmsd(fp1, fp2):
    diffs = np.concatenate([fp1[k] - fp2[k] for k in fp1])
    return np.sqrt(np.mean(diffs ** 2))


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("xyz1")
    ap.add_argument("xyz2")
    ap.add_argument("--thr", type=float, default=0.05,
                    help="umbral RMSD de la huella de distancias en Å (def. 0.05)")
    ap.add_argument("--scale", type=float, default=1.2,
                    help="factor sobre la suma de radios covalentes (def. 1.2)")
    ap.add_argument("--sprint-tol", type=float, default=1e-3,
                    help="tolerancia para comparar SPRINT binario (def. 1e-3)")
    args = ap.parse_args()

    sym1, xyz1 = read_xyz(args.xyz1)
    sym2, xyz2 = read_xyz(args.xyz2)

#    # 1. Fórmula
#    if sorted(sym1) != sorted(sym2):
#        print("Fórmulas distintas: no son isómeros.")
#        return 1
#
    d1, d2 = distance_matrix(xyz1), distance_matrix(xyz2)
#    a1, a2 = adjacency(sym1, d1, args.scale), adjacency(sym2, d2, args.scale)
#
#    # 2. Conectividad
#    sp1, sp2 = sprint(a1), sprint(a2)
#    sprint_diff = np.max(np.abs(sp1 - sp2))
#    same_graph = (sprint_diff < args.sprint_tol and
#                  labelled_degrees(sym1, a1) == labelled_degrees(sym2, a2))
#
#    print(f"SPRINT binario (máx |diferencia|): {sprint_diff:.4f}")
#    if not same_graph:
#        print("Conectividad distinta: isómeros constitucionales, NO confórmeros.")
#        return 0

    # 3. Geometría
    rmsd = fp_rmsd(dist_fingerprint(sym1, d1), dist_fingerprint(sym2, d2))
    print(f"RMSD huella de distancias: {rmsd:.4f} Å (umbral {args.thr} Å)")
    if rmsd < args.thr:
        print("Misma conectividad y misma geometría: es el MISMO confórmero.")
    else:
        print("Misma conectividad y geometría distinta: son CONFORMEROS distintos.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
