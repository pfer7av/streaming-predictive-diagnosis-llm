#!/usr/bin/env python3
"""
Firmas de falla en los residuos respecto del estado sano (D-35, prueba de factibilidad).

Para cada unidad de desarrollo, sus residuos se calculan con un normalizador ajustado sin
ella (los diez primeros ciclos de las otras cinco); para las de prueba, con el normalizador
de las seis de desarrollo. La firma de una unidad en un ciclo es el residuo medio de cada
señal en ese ciclo, en unidades de la desviación típica del residuo en estado sano. Se
compara la firma al final de la vida entre los dos modos de DS02: solo turbina de alta
(HPT; unidades 2, 5, 10) y turbina de alta y de baja (HPT + LPT; el resto).

Salidas: 17_firmas_por_unidad.csv (firma final por unidad y señal) y 17_firmas_resumen.json
(separación entre modos y acierto de una regla de una señal con validación dejando una
unidad fuera).

    python scripts/17_firmas_falla.py [carpeta_de_salida]
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from turbofan.datos import CICLOS_REFERENCIA, NormalizadorSano, XS_VARS, leer_particion  # noqa: E402
from turbofan.paths import REPO_ROOT, subset_path  # noqa: E402

FINAL = 10          # ciclos finales de vida que definen la firma


def firma_ciclos(nz: NormalizadorSano, obs: pd.DataFrame, escala: pd.Series) -> pd.DataFrame:
    r = nz.aplicar_obs(obs)
    f = r.groupby(["unit", "cycle"])[XS_VARS].mean().reset_index()
    f[XS_VARS] = f[XS_VARS] / escala[XS_VARS].to_numpy()
    f["ciclos_al_final"] = f.groupby("unit").cycle.transform("max") - f.cycle
    return f


def main() -> None:
    salida = Path(sys.argv[1]) if len(sys.argv) > 1 else REPO_ROOT / "reports" / "reconstruccion"
    modos = json.loads((REPO_ROOT / "reports" / "reconstruccion" / "11_analisis_motor.json").read_text(encoding="utf-8"))["modos_por_unidad"]
    ruta = subset_path("accuracy")
    dev, test = leer_particion(ruta, "dev"), leer_particion(ruta, "test")
    bloques = []
    for u in sorted(dev.unit.unique()):
        ent = dev[dev.unit != u]
        nz = NormalizadorSano().ajustar(ent)
        ref = nz.aplicar_obs(ent[ent.cycle <= CICLOS_REFERENCIA])
        escala = ref.groupby(["unit", "cycle"])[XS_VARS].mean().std()
        bloques.append(firma_ciclos(nz, dev[dev.unit == u], escala).assign(particion="dev"))
    nz = NormalizadorSano().ajustar(dev)
    ref = nz.aplicar_obs(dev[dev.cycle <= CICLOS_REFERENCIA])
    escala = ref.groupby(["unit", "cycle"])[XS_VARS].mean().std()
    bloques.append(firma_ciclos(nz, test, escala).assign(particion="test"))
    f = pd.concat(bloques, ignore_index=True)
    f["modo"] = f.unit.astype(int).astype(str).map(modos)
    f.to_csv(salida / "17_firmas_por_ciclo.csv", index=False)

    fin = f[f.ciclos_al_final < FINAL].groupby(["unit", "particion", "modo"])[XS_VARS].mean().reset_index()
    fin.to_csv(salida / "17_firmas_por_unidad.csv", index=False)
    d = fin[fin.particion == "dev"]
    a, b = d[d.modo == "HPT"], d[d.modo != "HPT"]
    sep = {}
    for s in XS_VARS:
        # separación: diferencia de medias entre modos sobre la dispersión dentro de los modos
        dentro = np.sqrt((a[s].var(ddof=1) + b[s].var(ddof=1)) / 2)
        sep[s] = {"HPT": float(a[s].mean()), "HPT_LPT": float(b[s].mean()),
                  "d": float((b[s].mean() - a[s].mean()) / dentro) if dentro > 0 else None,
                  "separan_sin_solape": bool(min(a[s].max(), b[s].max()) < max(a[s].min(), b[s].min()))}
    # regla de una señal con umbral, validación dejando una unidad fuera (6 unidades)
    aciertos = {}
    for s in XS_VARS:
        ok = 0
        for u in d.unit:
            tr, ev = d[d.unit != u], d[d.unit == u].iloc[0]
            ma, mb = tr[tr.modo == "HPT"][s].mean(), tr[tr.modo != "HPT"][s].mean()
            pred = "HPT" if abs(ev[s] - ma) < abs(ev[s] - mb) else "HPT y LPT"
            ok += pred == ev.modo
        aciertos[s] = ok
    # componente dominante: el de mayor pérdida de eficiencia entre HPT y LPT (matriz T del conjunto)
    salud = pd.read_csv(REPO_ROOT / "reports" / "reconstruccion" / "11_parametros_salud.csv").set_index("unit")
    dom = {int(u): ("turbina de alta" if abs(r.HPT_eff_mod) >= abs(r.LPT_eff_mod) else "turbina de baja")
           for u, r in salud.iterrows()}
    # línea base sin modelo de lenguaje: centroide más cercano sobre las 14 señales; centroides de las
    # unidades de desarrollo por componente dominante (dejando fuera la unidad evaluada si es de desarrollo)
    fin["dominante"] = fin.unit.astype(int).map(dom)
    base = {}
    for r in fin.itertuples():
        tr = fin[(fin.particion == "dev") & (fin.unit != r.unit)]
        c = tr.groupby("dominante")[XS_VARS].mean()
        dist = ((c - fin.loc[r.Index, XS_VARS].astype(float)) ** 2).sum(axis=1)
        base[str(int(r.unit))] = {"real": r.dominante, "centroide": dist.idxmin()}
    orden = sorted(XS_VARS, key=lambda s: -abs(sep[s]["d"] or 0))
    r = {"ciclos_finales": FINAL, "separacion_por_senal": sep, "orden_por_separacion": orden,
         "aciertos_dejando_una_fuera_de_6": aciertos,
         "firma_comun_sano_a_final": {s: float(d[s].mean()) for s in XS_VARS},
         "componente_dominante": {str(k): v for k, v in dom.items()},
         "linea_base_centroide": base,
         "aciertos_linea_base": sum(v["real"] == v["centroide"] for v in base.values())}
    (salida / "17_firmas_resumen.json").write_text(json.dumps(r, indent=2, ensure_ascii=False), encoding="utf-8")
    print(fin.round(2).to_string(index=False))
    print(json.dumps(base, ensure_ascii=False))
    for s in orden:
        print(f"{s:5s} HPT {sep[s]['HPT']:7.2f}  HPT+LPT {sep[s]['HPT_LPT']:7.2f}  d {sep[s]['d']:6.2f}  "
              f"sin solape {sep[s]['separan_sin_solape']}  aciertos {aciertos[s]}/6")


if __name__ == "__main__":
    main()
