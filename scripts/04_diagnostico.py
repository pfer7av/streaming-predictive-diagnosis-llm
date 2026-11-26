"""Fase 4 — Diagnóstico en lenguaje natural anclado en la base de conocimiento.

Reconstrucción (2026-11-17) del script perdido con el servidor; diseño híbrido desde D-35.

    python scripts/04_diagnostico.py --predicciones reports/reconstruccion/02_predicciones_test.csv \
        --salida reports/fase4_50_d35 --n-casos 50                       # híbrido (oficial)
    python scripts/04_diagnostico.py ... --modo libre --salida reports/fase4_50_d35_libre   # comparación

Modos:
  hibrido  la plantilla escribe el intervalo y la decisión de aviso; el modelo de lenguaje
           explica qué componente señalan los síntomas y qué acciones corresponden.
           Recuperación híbrida (BM25 + Qdrant) y reglas de decisión fijas en el contexto.
  libre    el diseño anterior: el modelo de lenguaje redacta todo, recuperación léxica,
           sin reglas fijas. Se conserva como comparación.

Calificación (M14, sin cambios de definición): c — el texto completo expresa los dos
extremos y no afirma un cruce del umbral que el intervalo desmiente; g — toda entidad
técnica que cita el modelo de lenguaje aparece en los fragmentos recuperados (en el modo
híbrido se califica solo la explicación, que es lo que el modelo redacta); r — las
repeticiones declaran el mismo intervalo. Además, en el modo híbrido, métrica exploratoria
declarada antes de la corrida: acierto del componente frente al componente dominante de la
matriz de salud del conjunto, con una línea base sin modelo de lenguaje (centroide).

Proveedor: interfaz compatible con OpenAI (por defecto, Gemini). Temperatura 0, tres
repeticiones por caso. Sin clave, `--sin-llm` ejecuta todo salvo la generación.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from turbofan import agente, fidelidad  # noqa: E402
from turbofan.paths import REPO_ROOT, load_config, reports_dir  # noqa: E402
from turbofan.rag import cargar_corpus, estadisticos_flota  # noqa: E402

N_CASOS = 12
TITULO_REGLA = "Umbral de aviso"
ENTIDADES = ["inspección boroscópica", "turbina de alta presión", "turbina de baja", "T48", "T50", "T30",
             "compresor de alta", "compresor de baja", "ventilador", "decil inferior", "tendencia de los últimos diez ciclos",
             "límite inferior del intervalo", "valor puntual", "umbral operativo", "margen de bombeo",
             "velocidad de degradación", "posición relativa", "flujo de combustible", "eficiencia",
             "combustor", "eje de baja", "sección caliente"]
# símbolos de señal: se buscan como palabra completa (D-35)
SIMBOLOS = ["T24", "P15", "P21", "P24", "Ps30", "P40", "P50", "Nf", "Nc", "Wf"]
RECONS = REPO_ROOT / "reports" / "reconstruccion"


def casos(pred: pd.DataFrame, umbral: float, n_casos: int = N_CASOS) -> tuple[pd.DataFrame, int, float]:
    disparados = int((pred.hi < umbral).sum())
    sel = pred.nsmallest(n_casos, "hi", keep="first")
    return sel, disparados, float(sel.hi.max())


def intervalo_declarado(texto: str, lo: float, hi: float) -> tuple[float, float]:
    nums = fidelidad.numeros(texto)
    a = min(nums, key=lambda n: abs(n - lo), default=np.nan)
    b = min(nums, key=lambda n: abs(n - hi), default=np.nan)
    return a, b


def texto_seco(c, modo: str, s: pd.Series | None, cent: pd.DataFrame | None) -> str:
    """Respuesta simulada para `--sin-llm`: ejercita el resto del flujo sin proveedor."""
    if modo == "libre":
        return f"[sin LLM] intervalo entre {c.lo:.1f} y {c.hi:.1f} ciclos"
    comp = agente.nombre_componente(agente.clasificar_centroide(s, cent))
    return (f"[sin LLM] Nc baja respecto del estado sano [datos]. La firma corresponde a la {comp} [1].\n"
            f"Componente probable: {comp}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--predicciones", type=Path, default=None)
    ap.add_argument("--salida", type=Path, default=None)
    ap.add_argument("--sin-llm", action="store_true")
    ap.add_argument("--n-casos", type=int, default=N_CASOS, help="ciclos de menor límite superior a diagnosticar")
    ap.add_argument("--modo", choices=["hibrido", "libre"], default="hibrido")
    ap.add_argument("--recuperacion", choices=["hibrida", "lexica"], default=None,
                    help="por defecto: híbrida en el modo híbrido, léxica en el libre")
    ap.add_argument("--sintomas", type=Path, default=RECONS / "17_firmas_por_ciclo.csv")
    ap.add_argument("--rpm", type=float, default=None, help="solicitudes por minuto (por defecto, conf/config.yaml)")
    args = ap.parse_args()
    cfg = load_config()["diagnostico"]
    umbral, betas, reps = float(cfg["umbral_alerta_ciclos"]), cfg["betas_fidelidad"], int(cfg["repeticiones"])
    k = int(cfg.get("recuperacion_k", 4))
    recup = args.recuperacion or ("hibrida" if args.modo == "hibrido" else "lexica")
    salida = args.salida or reports_dir()
    salida.mkdir(parents=True, exist_ok=True)

    pred = estadisticos_flota(pd.read_csv(args.predicciones or (reports_dir() / "02_predicciones_test.csv")))
    sel, disparados, umbral_ef = casos(pred, umbral, args.n_casos)
    corpus = cargar_corpus(REPO_ROOT / "conocimiento")
    regla = next(f for f in corpus if f.titulo == TITULO_REGLA)
    idx = agente.indice(corpus, recup)
    pausa = 60.0 / float(args.rpm or cfg["rpm_maximo"])

    sint = cent = dominante = None
    if args.modo == "hibrido":
        sint = agente.cargar_sintomas(args.sintomas)
        resumen17 = json.loads((args.sintomas.parent / "17_firmas_resumen.json").read_text(encoding="utf-8"))
        dominante = resumen17["componente_dominante"]
        cent = agente.centroides(pd.read_csv(args.sintomas.parent / "17_firmas_por_unidad.csv"), dominante)

    filas, latencias = [], []
    for c in sel.itertuples():
        s = agente.sintomas_de(sint, c.unit, c.cycle) if sint is not None else None
        if args.modo == "hibrido":
            frags = agente.con_reglas(idx.buscar(agente.consulta_hibrida(c, s), k=k), corpus,
                                     agente.decision_aviso(c.hi, umbral))
            sistema, usuario = agente.INSTRUCCION_HIBRIDA, agente.mensaje_hibrido(c, frags, s, umbral)
        else:
            frags = idx.buscar(agente.consulta_libre(c), k=k)
            sistema, usuario = agente.INSTRUCCION_LIBRE, agente.mensaje_libre(c, frags)
        respuestas = []
        for _ in range(reps):
            if args.sin_llm:
                respuestas.append(texto_seco(c, args.modo, s, cent))
                continue
            t, lat = agente.generar(cfg["modelo"], sistema, usuario)
            respuestas.append(t)
            latencias.append(lat)
            time.sleep(pausa)
        if args.modo == "hibrido":
            pl = agente.plantilla(c, umbral)
            explicaciones = [agente.explicacion_sin_componente(t) for t in respuestas]
            textos = [pl + "\n\n" + e + ("\n\n" + agente.fuentes(e, frags) if agente.fuentes(e, frags) else "")
                      for e in explicaciones]
            calificado_g = explicaciones[0]
            ver_citas = fidelidad.citas(explicaciones[0], [f.titulo + " " + f.texto for f in frags],
                                        agente.datos_hibrido(c, s), ENTIDADES, SIMBOLOS)
        else:
            textos, calificado_g = respuestas, respuestas[0]
        texto = textos[0]
        cc, motivos = fidelidad.componente_c(texto, c.lo, c.hi, umbral)
        recuperado = " ".join(f.titulo + " " + f.texto for f in frags)
        g, n_ent, no_anc = fidelidad.componente_g(calificado_g, ENTIDADES, recuperado, SIMBOLOS)
        r = fidelidad.componente_r([intervalo_declarado(t, c.lo, c.hi) for t in textos])
        fila = {"unit": c.unit, "cycle": c.cycle, "Fc": c.Fc, "lo": c.lo, "hi": c.hi, "y_real": c.y,
                "aviso": agente.decision_aviso(c.hi, umbral), "aviso_correcto": bool(agente.decision_aviso(c.hi, umbral) == (c.y < umbral)),
                "c": cc, "g": g, "r": r, "entidades_citadas": n_ent, "no_ancladas": ";".join(no_anc) or None,
                "motivos_c": ";".join(motivos) or None, "docs_recuperados": ";".join(f.documento for f in frags),
                "fragmentos": ";".join(f.titulo for f in frags), "regla_en_contexto": regla in frags,
                "texto": texto, "F_caso": fidelidad.F(cc, g, r, betas),
                "texto_rep2": textos[1] if reps > 1 else None, "texto_rep3": textos[2] if reps > 2 else None}
        if args.modo == "hibrido":
            fila.update(ver_citas)
            fila["fuentes_citadas"] = ";".join(sorted({frags[int(k) - 1].documento for k in
                                                       fidelidad.CITA.findall(calificado_g)
                                                       if k != "datos" and 1 <= int(k) <= len(frags)})) or None
            comps = [agente.extraer_componente(t) for t in respuestas]
            real = agente.nombre_componente(dominante[str(int(c.unit))])
            base = agente.nombre_componente(agente.clasificar_centroide(s, cent))
            fila.update({"componente": comps[0], "componentes_repeticiones": ";".join(comps),
                         "componente_estable": len(set(comps)) == 1, "componente_real": real,
                         "acierto_componente": comps[0] == real, "componente_linea_base": base,
                         "acierto_linea_base": base == real,
                         **{f"sintoma_{v}": float(s[v]) for v in s.index}})
        filas.append(fila)
        extra = f" comp={fila['componente']}" if args.modo == "hibrido" else ""
        print(f"u{int(c.unit)} c{int(c.cycle)}  c={cc} g={g} r={r}{extra}", flush=True)

    df = pd.DataFrame(filas)
    df.to_csv(salida / "04_diagnosticos.csv", index=False)
    lat = np.array(latencias) if latencias else np.array([np.nan])
    res = {"generador": "sin_llm" if args.sin_llm else "api", "proveedor": "gemini", "base_url": agente.BASE_URL,
           "modelo": cfg["modelo"], "temperatura": 0, "rpm_maximo": args.rpm or cfg["rpm_maximo"], "n_casos": len(df),
           "repeticiones": reps, "betas": betas, "modo": args.modo, "recuperacion": recup,
           "embeddings_modelo": cfg.get("embeddings_modelo") if recup == "hibrida" else None,
           "componente_c_preserva_incertidumbre": df.c.mean(), "componente_g_anclaje": df.g.mean(),
           "componente_r_estabilidad": df.r.mean(),
           "F_fidelidad": round(fidelidad.F(df.c.mean(), df.g.mean(), df.r.mean(), betas), 4),
           "latencia_diagnostico_media_s": round(float(np.nanmean(lat)), 3) if latencias else None,
           "latencia_diagnostico_p95_s": round(float(np.nanpercentile(lat, 95)), 3) if latencias else None,
           "fraccion_dentro_de_5_min": float(np.mean(lat <= 300)) if latencias else None,
           "base_sin_regla": False, "regla_forzada": args.modo == "hibrido",
           "fraccion_regla_en_contexto": float(df.regla_en_contexto.mean()), "fragmentos_en_base": len(corpus),
           "avisos": int(df.aviso.sum()), "avisos_correctos": int((df.aviso & (df.y_real < umbral)).sum()),
           "eventos_disparados_criterio_declarado": disparados, "umbral_declarado": umbral,
           "umbral_efectivo": umbral_ef, "casos_evaluados": len(df), "ciclos_evaluados": len(pred)}
    if args.modo == "hibrido":
        por_unidad = {str(int(u)): {"real": g.componente_real.iloc[0],
                                    "mayoria_llm": g.componente.mode().iloc[0],
                                    "aciertos_llm": int(g.acierto_componente.sum()), "casos": len(g),
                                    "linea_base": g.componente_linea_base.mode().iloc[0]}
                      for u, g in df.groupby("unit")}
        res.update({"citas_validas": float(df.citas_validas.mean()), "cobertura_citas": float(df.cobertura_citas.mean()),
                    "soporte_citas": float(df.soporte_citas.mean()),
                    "casos_con_todas_las_citas_soportadas": float((df.soporte_citas == 1).mean()),
                    "componente_acierto": float(df.acierto_componente.mean()),
                    "componente_acierto_linea_base": float(df.acierto_linea_base.mean()),
                    "componente_estabilidad": float(df.componente_estable.mean()),
                    "componente_no_concluyente": float((df.componente == "no concluyente").mean()),
                    "componente_sin_respuesta": float((df.componente == "sin respuesta").mean()),
                    "componente_por_unidad": por_unidad,
                    "componente_verdad": "componente dominante: mayor pérdida de eficiencia entre HPT y LPT (matriz T)"})
    (salida / "04_resumen_fidelidad.json").write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8")
    claves = ["F_fidelidad", "componente_c_preserva_incertidumbre", "componente_g_anclaje", "umbral_efectivo"]
    if args.modo == "hibrido":
        claves += ["citas_validas", "cobertura_citas", "soporte_citas",
                   "componente_acierto", "componente_acierto_linea_base", "componente_estabilidad"]
    print(json.dumps({k_: res[k_] for k_ in claves}, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
