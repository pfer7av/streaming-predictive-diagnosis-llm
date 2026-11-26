"""Descarga N-CMAPSS completo en flujo, reduce cada .h5 a vectores por ciclo (por unidad, poca memoria)
y guarda también los modificadores de salud al inicio y al final de cada unidad. Borra cada .h5 al terminar."""
import os, sys, json, time
sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parents[2] / 'src'))
import httpx, h5py, numpy as np, pandas as pd
from stream_unzip import stream_unzip
from turbofan.datos import caracteristicas_por_ciclo, ENTRADAS
U = "https://phm-datasets.s3.amazonaws.com/NASA/17.+Turbofan+Engine+Degradation+Simulation+Data+Set+2.zip"
OUT = __import__('os').environ.get('AMPLIACION_DIR', 'ampliacion_datos') + '/'; TMP = __import__('os').environ.get('AMPLIACION_TMP', '/tmp/ampliacion') + '/_tmp.h5'
t0 = time.time()
def nombres(f, k): return [x.decode().strip() if isinstance(x, bytes) else str(x).strip() for x in np.array(f[f"{k}_var"]).ravel()]
def procesar(ruta, nombre):
    res = {}
    with h5py.File(ruta, "r") as f:
        nW, nX, nA, nT = nombres(f, "W"), nombres(f, "X_s"), nombres(f, "A"), nombres(f, "T")
        for part in ("dev", "test"):
            A = np.array(f[f"A_{part}"]); unit = A[:, nA.index("unit")]
            cortes = np.flatnonzero(np.diff(unit)) + 1
            ini = np.r_[0, cortes]; fin = np.r_[cortes, len(unit)]
            bloques, salud = [], []
            for a, b in zip(ini, fin):
                df = pd.concat([pd.DataFrame(A[a:b], columns=nA), pd.DataFrame(np.array(f[f"W_{part}"][a:b]), columns=nW),
                                pd.DataFrame(np.array(f[f"X_s_{part}"][a:b]), columns=nX)], axis=1)
                df["RUL"] = np.array(f[f"Y_{part}"][a:b]).ravel()
                bloques.append(caracteristicas_por_ciclo(df))
                T = np.array(f[f"T_{part}"][a:b])
                salud.append({"unit": int(unit[a]), **{f"d_{n}": float(T[-1, i] - T[0, i]) for i, n in enumerate(nT)}})
            feats = pd.concat(bloques, ignore_index=True)
            feats.to_pickle(f"{OUT}/{nombre}_{part}.pkl")
            res[part] = {"unidades": sorted(int(u) for u in np.unique(unit)), "ciclos": len(feats), "filas": int(len(unit)), "salud": salud}
    json.dump(res, open(f"{OUT}/{nombre}.json", "w"), indent=1)
    print(nombre, {p: (len(v["unidades"]), v["ciclos"]) for p, v in res.items()}, round(time.time() - t0), "s", flush=True)
def externo():
    with httpx.stream("GET", U, timeout=300) as r:
        r.raise_for_status()
        yield from r.iter_bytes(chunk_size=4 << 20)
for nom, tam, tr in stream_unzip(externo()):
    nom = nom.decode()
    if not nom.endswith("data_set.zip"):
        for _ in tr: pass
        continue
    for n2, t2, tr2 in stream_unzip(tr):
        n2 = n2.decode()
        if not n2.endswith(".h5"):
            for _ in tr2: pass
            continue
        base = os.path.basename(n2).replace(".h5", "")
        print("descargando", base, t2, round(time.time() - t0), "s", flush=True)
        if base == "N-CMAPSS_DS02-006":
            for _ in tr2: pass
            pass
            continue
        with open(TMP, "wb") as fh:
            for c in tr2: fh.write(c)
        procesar(TMP, base); os.remove(TMP)
    break
print("FIN", round(time.time() - t0), "s", flush=True)
