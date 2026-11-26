"""Recalifica los diagnósticos de la Fase 4 con el comprobador corregido (D-22).

No vuelve a generar texto: lee reports/04_diagnosticos.csv, recalcula la componente c
con el comprobador corregido y escribe 04_diagnosticos_recalculado.csv y actualiza
04_resumen_fidelidad.json conservando la calificación anterior.

Reconstrucción del 2026-11-17 del script perdido con el servidor.

    python scripts/06_recalcular_fidelidad.py [--entrada reports] [--salida reports]
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from turbofan import fidelidad  # noqa: E402
from turbofan.paths import load_config, reports_dir  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--entrada", type=Path, default=None)
    ap.add_argument("--salida", type=Path, default=None)
    args = ap.parse_args()
    ent = args.entrada or reports_dir()
    sal = args.salida or ent
    sal.mkdir(parents=True, exist_ok=True)
    cfg = load_config()["diagnostico"]
    betas, umbral = cfg["betas_fidelidad"], float(cfg["umbral_alerta_ciclos"])

    df = pd.read_csv(ent / "04_diagnosticos.csv")
    nuevos = [fidelidad.componente_c(t, lo, hi, umbral) for t, lo, hi in zip(df.texto, df.lo, df.hi)]
    df["c_nuevo"] = [c for c, _ in nuevos]
    df["motivos_c_nuevo"] = [";".join(m) if m else None for _, m in nuevos]
    c_anterior = df.c.mean()
    df["F_caso"] = [fidelidad.F(c, g, r, betas) for c, g, r in zip(df.c_nuevo, df.g, df.r)]
    df.to_csv(sal / "04_diagnosticos_recalculado.csv", index=False)

    ruta_res = ent / "04_resumen_fidelidad.json"
    res = json.loads(ruta_res.read_text(encoding="utf-8")) if ruta_res.exists() else {}
    if not res.get("recalculado"):
        res["componente_c_anterior"] = c_anterior
        res["F_fidelidad_anterior"] = round(fidelidad.F(c_anterior, df.g.mean(), df.r.mean(), betas), 4)
    res["componente_c_preserva_incertidumbre"] = df.c_nuevo.mean()
    res["componente_g_anclaje"] = df.g.mean()
    res["componente_r_estabilidad"] = df.r.mean()
    res["F_fidelidad"] = round(fidelidad.F(df.c_nuevo.mean(), df.g.mean(), df.r.mean(), betas), 4)
    res["recalculado"] = True
    (sal / "04_resumen_fidelidad.json").write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"c: {c_anterior:.4f} -> {df.c_nuevo.mean():.4f}   F: {res['F_fidelidad_anterior']} -> {res['F_fidelidad']}")


if __name__ == "__main__":
    main()
