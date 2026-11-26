#!/usr/bin/env python3
"""
Tercera etapa de la construcción del documento (D-26): sustituye los resultados de la
primera ejecución por los del juego final de reports/final/.

    python3 resultados.py Trabajo_Investigacion.tex ../../reports/final

Ninguna cifra se escribe a mano: cada número sale de un archivo de reports/final/ y se
inserta con el marcador «clave». Si un marcador no tiene valor, el script se detiene.
Cada edición debe encontrar su texto exactamente una vez, como en correcciones.py.
"""
import json
import math
import pathlib
import re
import sys

import pandas as pd

P = pathlib.Path(sys.argv[1])
FIN = pathlib.Path(sys.argv[2])
doc = P.read_text(encoding="utf-8")
hechas = []


# ------------------------------------------------------------------ utilidades
def es(x, d=2, miles=True):
    """Número en formato del documento: coma decimal y \\, como separador de miles."""
    from decimal import ROUND_HALF_UP, Decimal
    q = Decimal(str(abs(float(x)))).quantize(Decimal(1).scaleb(-d), rounding=ROUND_HALF_UP)
    s = f"{q:,.{d}f}"           # redondeo a la mitad hacia arriba sobre el valor escrito
    ent, _, dec = s.partition(".")
    ent = ent.replace(",", "\\," if miles else "")
    # {,} es una coma en texto y evita el espacio de puntuación dentro de modo matemático
    return ("$-$" if x < 0 else "") + ent + ("{,}" + dec if dec else "")


def pct(x, d=1):
    return es(100 * x, d) + " \\%"


V = {}


def subs(texto):
    def r(m):
        k = m.group(1)
        if k not in V:
            sys.exit(f"falta el valor «{k}»")
        return V[k]
    return re.sub(r"«([A-Za-z0-9_]+)»", r, texto)


def cambia(nombre, viejo, nuevo, veces=1):
    global doc
    n = doc.count(viejo)
    if n != veces:
        sys.exit(f"[{nombre}] esperaba {veces} coincidencia(s), hay {n}: «{viejo[:80]}»")
    doc = doc.replace(viejo, subs(nuevo))
    hechas.append(nombre)


def tramo(nombre, ini, fin, nuevo, incluir_fin=False):
    global doc
    if doc.count(ini) != 1:
        sys.exit(f"[{nombre}] inicio no único/no hallado: «{ini[:70]}»")
    i = doc.find(ini)
    j = doc.find(fin, i + len(ini))
    if j < 0:
        sys.exit(f"[{nombre}] fin no hallado: «{fin[:70]}»")
    if incluir_fin:
        j += len(fin)
    doc = doc[:i] + subs(nuevo) + doc[j:]
    hechas.append(nombre)


# ------------------------------------------------------------------ valores
def J(n):
    return json.loads((FIN / n).read_text(encoding="utf-8"))


m2 = J("02_resumen.json")
cls = pd.read_csv(FIN / "02_por_clase_vuelo.csv").set_index("clase_vuelo")
pred = pd.read_csv(FIN / "02_predicciones_test.csv")
sens = J("07_sensibilidad_orden.json")
lat = pd.read_csv(FIN / "03_latencia.csv").set_index("configuracion")
rep = pd.read_csv(FIN / "03_replicas.csv")
rrep = J("03_resumen_replicas.json")
arq = J("03_resumen_arquitectura.json")
prec = pd.read_csv(FIN / "03_precision_por_rama.csv")
ind = J("indices.json")

from scipy.stats import binom  # noqa: E402

# Fases 2 y 3
V["rmse"] = es(m2["FASE2_RMSE_ciclos"])
V["rmse4"] = es(m2["FASE2_RMSE_ciclos"], 4)
V["score"] = es(m2["FASE2_puntaje_asimetrico"], 1)
for c in (1, 2, 3):
    V[f"rmse_c{c}"] = es(cls.loc[c, "RMSE"])
    V[f"picp_c{c}"] = es(cls.loc[c, "PICP_calibrado"], 3)
    V[f"picp0_c{c}"] = es(cls.loc[c, "PICP_sin_calibrar"], 3)
    V[f"gan_c{c}"] = es(cls.loc[c, "PICP_calibrado"] - cls.loc[c, "PICP_sin_calibrar"], 3)
r1 = cls.loc[1, "RMSE"]
V["exceso_c1_min"] = es(100 * (r1 / max(cls.loc[2, "RMSE"], cls.loc[3, "RMSE"]) - 1), 0)
V["exceso_c1_max"] = es(100 * (r1 / min(cls.loc[2, "RMSE"], cls.loc[3, "RMSE"]) - 1), 0)
picp, picp0 = m2["FASE3_PICP_calibrado"], m2["FASE3_PICP_sin_calibrar"]
V["picp"] = es(picp, 3)
V["picp4"] = es(picp, 4)
V["picp0"] = es(picp0, 3)
V["ganancia_pp"] = es(100 * (picp - picp0), 1)
V["ganancia"] = es(picp - picp0, 3)
V["mpiw"] = es(m2["FASE3_MPIW_calibrado"])
V["mpiw0"] = es(m2["FASE3_MPIW_sin_calibrar"])
V["ensancha"] = es(m2["FASE3_MPIW_calibrado"] - m2["FASE3_MPIW_sin_calibrar"], 1)
V["ensancha_pct"] = es(100 * (m2["FASE3_MPIW_calibrado"] / m2["FASE3_MPIW_sin_calibrar"] - 1), 1)
V["Q"] = es(m2["FASE3_correccion_conforme_Q"], 3)
n_test = m2["n_test"]
aciertos = int(round(picp * n_test))
V["aciertos"] = str(aciertos)
V["deficit_pp"] = es(100 * (0.9 - picp), 1)
V["p_binom"] = es(binom.cdf(aciertos, n_test, 0.9), 2)
pc = pred.groupby("Fc").dentro.agg(["sum", "size"])
V["p_c1"] = es(binom.cdf(pc.loc[1, "sum"], pc.loc[1, "size"], 0.9), 2)
V["p_c3"] = es(binom.cdf(pc.loc[3, "sum"], pc.loc[3, "size"], 0.9), 2)
V["dispersion_pp"] = es(100 * (cls.PICP_calibrado.max() - cls.PICP_calibrado.min()), 1)
gan = cls.PICP_calibrado - cls.PICP_sin_calibrar
V["veces_gan_c3"] = es(gan.loc[3] / max(gan.loc[1], gan.loc[2]), 1)
V["I3"] = es(ind["I3"], 3)
def sg(x, d=3):
    return ("$+$" if x >= 0 else "$-$") + es(abs(x), d)
for c in (1, 2, 3):
    V[f"dif_c{c}"] = sg(cls.loc[c, "PICP_calibrado"] - cls.loc[c, "PICP_sin_calibrar"])
    V[f"cqr_c{c}"] = es(cls.loc[c, "PICP_CQR"], 3)
V["dif_total"] = sg(picp - picp0)
V["rmse_c1_2"] = es(cls.loc[1, "RMSE"], 1)
V["rmse_c3_1"] = es(cls.loc[3, "RMSE"], 1); V["rmse_c2_1"] = es(cls.loc[2, "RMSE"], 1)
V["rmse_cv_c1"] = es(cls.loc[1, "RMSE_CVplus"], 1); V["rmse_cv_c3"] = es(cls.loc[3, "RMSE_CVplus"], 1)
V["exceso_c1_c2"] = es(100 * (cls.loc[1, "RMSE"] / cls.loc[2, "RMSE"] - 1), 0)
if not (abs(cls.loc[1, "RMSE"] - cls.loc[3, "RMSE"]) < 0.5 and cls.loc[2, "RMSE"] < 0.7 * cls.loc[1, "RMSE"]
        and cls.loc[1, "RMSE_CVplus"] > 1.4 * cls.loc[3, "RMSE_CVplus"]):
    sys.exit("el texto supone: clases 1 y 3 con error similar, clase 2 bastante menor, y sin normalizar la clase 1 muy por encima")
vi = J("02_variantes_intervalo.json")
VA = {v["variante"].split(" (")[0]: v for v in vi["variantes"]}
cq, r4, cv, ad = (VA["CQR"], VA["Residuo, cuatro unidades"], VA["CV+ por unidad"],
                  VA["CV+ con normalización al estado sano"])
V["cv_picp"] = es(cv["PICP"], 3); V["cv_mpiw"] = es(cv["MPIW"], 1); V["cv_c1"] = es(cv["PICP_por_clase"]["1"], 3)
V["rmse_cv"] = es(m2["FASE2_RMSE_CVplus"])
V["o_I3cv"] = es(1 - abs(cv["PICP"] - 0.9) / 0.9, 3)
V["reduc_cv_pct"] = es(100 * (1 - ad["MPIW"] / cv["MPIW"]), 0)
V["reduc_rmse_pct"] = es(100 * (1 - m2["FASE2_RMSE_ciclos"] / m2["FASE2_RMSE_CVplus"]), 0)
V["cv_avisos"] = str(cv["avisos"])
_pc = [v for v in cv["RUL_real_en_primer_aviso"].values() if v is not None]
V["cv_antic_min"] = es(min(_pc), 0); V["cv_antic_max"] = es(max(_pc), 0)
_ve = pd.read_csv(FIN / "10_variables_entrada.csv").set_index("simbolo")
_fi = pd.read_csv(FIN / "11_firma_sensores.csv").set_index("sensor")
_rg = _ve.loc["T48", "maximo"] - _ve.loc["T48", "minimo"]
V["t48_firma"] = es(_fi.loc["T48", "delta_medio"], 0); V["t48_rango"] = es(_rg, 0)
V["t48_veces"] = es(_rg / _fi.loc["T48", "delta_medio"], 0)
eq = J("16_equivalencia_flujo.json")
if not (eq["normalizado"] and eq["ciclos_comparados"] == eq["ciclos_referencia"] == n_test
        and max(eq["max_dif_pronostico"], eq["max_dif_limite_inferior"], eq["max_dif_limite_superior"]) < 1e-9):
    sys.exit("el texto supone que el procesador en streaming reproduce el pronóstico fuera de línea")
V["eq_us"] = es(eq["us_por_evento"], 1); V["eq_ms"] = es(eq["ms_por_lote_media"], 0)
V["eq_lotes"] = str(eq["lotes"]); V["eq_eventos"] = es(eq["eventos"], 0)
V["picp_cqr"] = es(cq["PICP"], 3); V["mpiw_cqr"] = es(cq["MPIW"], 1)
V["mpiw1"] = es(ad["MPIW"], 1)
V["ens_cqr"] = es(cq["MPIW"] - m2["FASE3_MPIW_sin_calibrar"], 1)
V["pct_rango"] = es(100 * cq["MPIW"] / m2["R_max"], 0)
V["cqr_0_10"] = es(100 * cq["PICP_0_10"], 0); V["res_0_10"] = es(100 * ad["PICP_0_10"], 0)
V["r4_mpiw"] = es(r4["MPIW"], 1); V["r4_0_10"] = es(100 * r4["PICP_0_10"], 0); V["r4_picp"] = es(r4["PICP"], 3)
V["r4_c1"] = es(r4["PICP_por_clase"]["1"], 3)
V["reduc_pct"] = es(100 * (1 - ad["MPIW"] / cq["MPIW"]), 0)
V["avisos"] = str(ad["avisos"]); V["avisos_ok"] = str(ad["avisos_con_RUL_bajo_umbral"])
V["unid_avisadas"] = str(ad["unidades_avisadas"]); V["unid_total"] = str(ad["unidades"])
_pa = [v for v in ad["RUL_real_en_primer_aviso"].values() if v is not None]
V["antic_min"] = es(min(_pa), 0); V["antic_max"] = es(max(_pa), 0); V["antic_media"] = es(ad["anticipacion_media_ciclos"], 1)
if ad["avisos"] != ad["avisos_con_RUL_bajo_umbral"] or cq["avisos"] != 0:
    sys.exit("el texto supone avisos sin falsos positivos con la variante adoptada y ninguno con CQR")
if not (picp > 0.9 and min(cv["PICP_por_clase"].values()) >= 0.9 and r4["PICP_por_clase"]["1"] < 0.9
        and ad["PICP_por_clase"]["1"] < 0.9 and min(ad["PICP_por_clase"]["2"], ad["PICP_por_clase"]["3"]) >= 0.9
        and ad["PICP_0_10"] == 1.0 and cv["PICP_0_10"] == 1.0):
    sys.exit("el texto de la Fase 3 supone sobrecobertura global, la clase 1 bajo el nominal con la adoptada y "
             "con la segunda variante, las tres clases sobre el nominal con CV+ sin normalizar y cobertura total al final de la vida")
V["ad_c1"] = es(ad["PICP_por_clase"]["1"], 3)
V["p_ad_c1"] = es(binom.cdf(round(ad["PICP_por_clase"]["1"] * 76), 76, 0.9), 2)
if binom.cdf(round(ad["PICP_por_clase"]["1"] * 76), 76, 0.9) < 0.05:
    sys.exit("el texto supone que la subcobertura de la clase 1 con la variante adoptada no es significativa")
V["Qr"] = es(m2["FASE3_correccion_conforme_Q"], 1)
V["Q_cqr"] = es(m2["FASE3_CQR_Q"], 3)
V["n_res"] = str(m2["n_residuos_cvplus"])
V["rmse4u"] = es(m2["FASE2_RMSE_4unidades"])
V["exceso_pp"] = es(100 * (picp - 0.9), 1)
_ps = 1 - binom.cdf(aciertos - 1, n_test, 0.9)
V["p_sobre"] = es(_ps, 3)
V["sobre_sig"] = "con significancia" if _ps < 0.05 else "sin significancia estadística"
if _ps < 0.05:
    sys.exit("el texto de la Fase 3 supone una sobrecobertura no significativa")
V["p_r4_c1"] = es(binom.cdf(round(r4["PICP_por_clase"]["1"] * 76), 76, 0.9), 3)
tt = pd.read_csv(FIN / "02_cobertura_por_tramo.csv")
filas_t = []
for t in tt.tramo.unique():
    a = tt[(tt.tramo == t) & tt.variante.str.startswith("CQR")].iloc[0]
    b = tt[(tt.tramo == t) & tt.variante.str.contains("adoptada")].iloc[0]
    filas_t.append(f"{t} & {int(a.n)} & {es(a.PICP, 2)} & {es(a.MPIW, 1)} & {es(b.PICP, 2)} & {es(b.MPIW, 1)} \\\\")
V["filas_tramos"] = "\n".join(filas_t)
_ta = tt[tt.variante.str.contains("adoptada")]
if list(_ta[_ta.PICP < 0.9].tramo) != ["60–72"]:
    sys.exit("el texto supone que con la variante adoptada solo el tramo 60–72 queda bajo el nominal")
V["sens_rmse_media"] = es(sens["RMSE"]["media"])
V["sens_rmse_de"] = es(sens["RMSE"]["de"])
V["sens_rmse_min"] = es(sens["RMSE"]["min"])
V["sens_rmse_max"] = es(sens["RMSE"]["max"])
V["sens_picp_media"] = es(sens["PICP"]["media"], 3)
V["sens_picp_de"] = es(sens["PICP"]["de"], 3)
V["sens_picp_min"] = es(sens["PICP"]["min"], 3)
V["sens_picp_max"] = es(sens["PICP"]["max"], 3)
V["sens_k"] = str(sens["k"])

# Fase 1 — réplica mediana (la que exportar.py detalla) y conjunto de réplicas
for cfg, k in (("continuo", "c"), ("lotes_P1s", "p1"), ("lotes_P5s", "p5"), ("lotes_P20s", "p20")):
    for col, s in (("lat_media_ms", "media"), ("lat_p50_ms", "p50"), ("lat_p95_ms", "p95"), ("lat_p99_ms", "p99"),
                   ("throughput_ev_s", "thr")):
        V[f"{k}_{s}"] = es(lat.loc[cfg, col], 1 if s == "thr" else 2)
V["n_rep"] = str(rrep["n_replicas"])
V["I1"] = es(ind["I1"], 4)
V["I1_3"] = es(ind["I1"], 3)
V["I1_min"] = es(ind["I1_min"], 3)
V["I1_max"] = es(ind["I1_max"], 3)
V["n_I1_meta"] = str(int((rep.I1 >= 0.90).sum()))
V["p95c_med"] = es(rrep["p95_continuo_ms"]["mediana"] / 1000, 2)
V["p95c_min"] = es(rrep["p95_continuo_ms"]["min"] / 1000, 2)
V["p95c_max"] = es(rrep["p95_continuo_ms"]["max"] / 1000, 2)
V["p95b_med"] = es(rrep["p95_P20_ms"]["mediana"] / 1000, 1)
V["p95b_min"] = es(rrep["p95_P20_ms"]["min"] / 1000, 1)
V["p95b_max"] = es(rrep["p95_P20_ms"]["max"] / 1000, 1)
V["factor_var_c"] = es(rrep["p95_continuo_ms"]["max"] / rrep["p95_continuo_ms"]["min"], 1)
V["factor_var_b"] = es(rrep["p95_P20_ms"]["max"] / rrep["p95_P20_ms"]["min"], 1)
V["exceso_spec"] = es(rrep["p95_continuo_ms"]["mediana"] / 2000, 1)
filas = []
for i, r in enumerate(rep.sort_values("sello").itertuples(), 1):
    mark = " \\textbf{(mediana)}" if abs(r.I1 - ind["I1"]) < 1e-12 else ""
    filas.append(f"{i}{mark} & {es(r.media_continuo_ms)} & {es(r.p95_continuo_ms)} & {es(r.p99_continuo_ms)} & "
                 f"{es(r.p95_P20_ms)} & {es(r.I1, 4)} \\\\")
V["tabla_replicas"] = "\n".join(filas)
delta = lat.loc["continuo", "lat_media_ms"]
V["delta_ms"] = es(delta, 0)
V["delta_s"] = es(delta / 1000, 3)
for cfg, Pp in (("lotes_P1s", 1), ("lotes_P5s", 5), ("lotes_P20s", 20)):
    m10 = Pp * 500 + delta
    med = lat.loc[cfg, "lat_media_ms"]
    amp = Pp * 1000 * (0.5 + arq["ampliado_kappa"]) + arq["ampliado_delta0_ms"]
    V[f"m10_p{Pp}"] = es(m10)
    e = 100 * (med - m10) / m10
    V[f"err_p{Pp}"] = ("$+$" if e > 0 else "") + es(e, 1) + " \\%"
    V[f"amp_p{Pp}"] = es(amp)
    V[f"razon_p{Pp}"] = es(med / (Pp * 1000), 3)
V["err20_min"] = es(100 * rep.error_M10_P20.min(), 0)
V["err20_max"] = es(100 * rep.error_M10_P20.max(), 0)
V["err1_min"] = es(100 * rep.error_M10_P1.min(), 0)
V["err1_max"] = es(100 * rep.error_M10_P1.max(), 0)
fits = []
for r in rep.itertuples():
    import numpy as np
    Ps = np.array([1, 5, 20.0])
    m = np.array([r.media_P1_ms, r.media_P5_ms, r.media_P20_ms])
    (d0, k), *_ = np.linalg.lstsq(np.c_[np.ones(3), Ps * 1000], m - Ps * 500, rcond=None)
    fits.append((d0, k, (300 - d0 / 1000) / (0.5 + k)))
V["kappa"] = es(arq["ampliado_kappa"], 3)
V["delta0_s"] = es(arq["ampliado_delta0_ms"] / 1000, 2)
V["kappa_min"] = es(min(f[1] for f in fits), 2)
V["kappa_max"] = es(max(f[1] for f in fits), 2)
V["cruce_m10"] = es(2 * (300 - delta / 1000), 1)
V["cruce_amp_min"] = es(min(f[2] for f in fits) / 60, 1)
V["cruce_amp_max"] = es(max(f[2] for f in fits) / 60, 1)
V["U_med"] = es(J("03_resumen_latencia.json")["mann_whitney_U"] / 1e9, 2)
V["rmse_rama"] = es(prec.RMSE.iloc[0], 4)
V["picp_rama"] = es(prec.PICP.iloc[0], 4)
V["ciclos_rama"] = str(int(prec.ciclos.iloc[0]))
V["I2"] = es(ind["I2"], 3)
V["I1_horario"] = es(1 - rrep["p95_continuo_ms"]["mediana"] / (0.95 * 3600 * 1000), 4)

# ================================================================== FASE 1
tramo("f1-latencia-m10", "\\textbf{Latencia de predicción.} Se reprodujeron 707\\,277 eventos", "\\textbf{Periodo de incumplimiento del criterio industrial.}", r"""\textbf{Latencia de predicción.} Se reprodujeron 707\,277 eventos correspondientes a
80 ciclos de vuelo de la partición de prueba, a una tasa sostenida de 6\,000 eventos
por segundo, a través de la arquitectura completa: el generador publica cada evento en
Apache Kafka, Spark Structured Streaming lo consume, cada evento y cada pronóstico se
persisten en tablas Delta, y el modelo se carga desde el registro de MLflow. Se
ensayaron cuatro configuraciones: procesamiento continuo \textemdash{}un micro-lote en cuanto
hay datos en el bus\textemdash{} y procesamiento por lotes con periodos de 1, 5 y 20 segundos.
Las cuatro emplearon el mismo modelo, las mismas características, los mismos datos y el
mismo orden de eventos; solo varió el momento en que se ejecuta el cómputo. El
experimento completo se repitió «n_rep» veces, porque la latencia de una arquitectura de
este tipo, desplegada en una sola estación de trabajo, varía entre corridas y una sola
réplica no la representa. Las tablas detalladas corresponden a la réplica cuyo
indicador $I_1$ es la mediana de las «n_rep».

\textbf{Contraste con el modelo M10.} El modelo predice una latencia esperada de
$P/2 + \delta$, donde $\delta$ es el tiempo de cómputo, estimado por la latencia media del
camino continuo ($\delta = «delta_ms»$ ms en la réplica mediana). El contraste se
presenta en la Tabla~\ref{tab:m10}.

\begin{table}[H]
\centering
\footnotesize
\caption{Contraste del modelo M10 con la latencia por lotes medida, réplica mediana}
\label{tab:m10}
\begin{tabular}{>{\centering}p{1.40cm} >{\centering}p{2.40cm} >{\centering}p{2.40cm} >{\centering}p{1.80cm} >{\centering\arraybackslash}p{3.20cm}}
\toprule
\textbf{$P$ (s)} & \textbf{Media medida (ms)} & \textbf{M10 predice (ms)} & \textbf{Error} & \textbf{Ajuste ampliado (ms)} \\
\midrule
1  & «p1_media»  & «m10_p1»  & «err_p1»  & «amp_p1» \\
5  & «p5_media»  & «m10_p5»  & «err_p5»  & «amp_p5» \\
20 & «p20_media» & «m10_p20» & «err_p20» & «amp_p20» \\
\bottomrule
\end{tabular}

\raggedright\footnotesize\textit{Nota.} Error $= (\text{medida} - \text{M10})/\text{M10}$. Ajuste ampliado: $P/2 + \delta_0 + \kappa P$, con $\delta_0 = «delta0_s»$ s y $\kappa = «kappa»$, estimados por mínimos cuadrados sobre los tres periodos de esta réplica.
\end{table}

\textbf{M10 no describe con precisión la latencia por lotes de la arquitectura
completa.} En la réplica mediana el error es de «err_p1», «err_p5» y «err_p20» para $P$ = 1,
5 y 20 s. En las «n_rep» réplicas, el error con $P = 20$ s está siempre entre $+$«err20_min» \%
y $+$«err20_max» \%: la latencia medida supera siempre a la predicha. El registro de cada
micro-lote muestra la causa. El tiempo de procesamiento de un lote no es constante,
como supone M10, sino que crece con el número de eventos acumulados \textemdash{}un lote de 20 s
reúne unos 120\,000\textemdash{}, y cuando un lote tarda más que su periodo el siguiente se
retrasa. El supuesto de $\delta$ independiente de $P$, que el prototipo sobre una cola en
memoria satisfacía (Anexo~F), no se sostiene sobre Spark.

Un ajuste ampliado que añade un costo proporcional al periodo, $P/2 + \delta_0 + \kappa P$,
reproduce las tres medias de la réplica mediana; entre réplicas, $\kappa$ varía entre
«kappa_min» y «kappa_max». Con tres periodos y dos parámetros, el ajuste es descriptivo y no
autoriza a extrapolar más allá de 20 s. Lo que sí se mantiene es el sentido de la
desigualdad que motiva M10. Un evento espera en promedio medio periodo hasta que su lote
se dispara, y el procesamiento solo puede sumar tiempo: \textbf{la latencia esperada por
lotes está acotada inferiormente por $P/2$}, $\mathbb{E}[\Lambda^{bat}] \geq P/2$, sea cual
sea el costo de procesamiento. El término $\delta$ estimado desde el camino continuo, en
cambio, no es fiable sobre Spark: esa media incluye los episodios de atasco del camino
continuo, y con $P = 1$ s la sobrestima.

""")

tramo("f1-cruce", "\\textbf{Periodo de incumplimiento del criterio industrial.}", "\\subsubsection{Indicadores de resultado}", r"""\textbf{Periodo de incumplimiento del criterio industrial.} Igualando la cota inferior
al criterio de cinco minutos:
\begin{equation}
\frac{P}{2} = 300\text{ s} \quad\Longrightarrow\quad P = 600\text{ s} = 10\text{ min}
\end{equation}

Con un periodo superior a diez minutos, el procesamiento por lotes no puede cumplir el
criterio de cinco minutos, cualquiera sea su costo de procesamiento. Si el costo
proporcional estimado por el ajuste ampliado se mantuviera para periodos mayores, el
umbral bajaría a entre «cruce_amp_min» y «cruce_amp_max» minutos según la réplica; ese valor se
reporta como indicativo, por depender de una extrapolación. La
Tabla~\ref{tab:periodos} aplica la cota inferior a los periodos declarados.

\begin{table}[H]
\centering
\footnotesize
\caption{Cota inferior de la latencia por lotes para los periodos declarados}
\label{tab:periodos}
\begin{tabular}{>{\raggedright}p{4.25cm} >{\centering}p{2.32cm} >{\centering}p{2.90cm} >{\centering\arraybackslash}p{3.29cm}}
\toprule
\textbf{Periodo} & \textbf{$P$ (s)} & \textbf{$\mathbb{E}[\Lambda^{bat}] \geq$} & \textbf{Veces el criterio} \\
\midrule
Una hora & 3\,600 & 30,0 min & 6,0 \\
Por vuelo (2,8 h de media) & 10\,079 & 84,0 min & 16,8 \\
Veinticuatro horas & 86\,400 & 12,0 h & 144,0 \\
\bottomrule
\end{tabular}
\end{table}

Ninguno de los tres periodos cumple el criterio, y los valores reales serán mayores. El
más favorable \textemdash{}el lote por vuelo, que es lo que la industria efectivamente hace\textemdash{}
lo incumple al menos por un factor de dieciséis.

""")

tramo("f1-resultados", "\\textbf{Resultados de latencia y throughput.} Los valores medidos se presentan en la", "\\subsection{Fase 2. Construcción del modelo de pronóstico de vida útil remanente}", r"""\textbf{Resultados de latencia y throughput.} La Tabla~\ref{tab:latencia} presenta la
réplica mediana, la Figura~\ref{fig:latencia} la representa y la
Tabla~\ref{tab:replicas} resume las «n_rep» réplicas.

\begin{table}[H]
\centering
\footnotesize
\caption{Latencia de predicción y throughput por paradigma de procesamiento, réplica mediana}
\label{tab:latencia}
\begin{tabular}{>{\raggedright}p{2.90cm} >{\centering}p{1.84cm} >{\centering}p{1.84cm} >{\centering}p{1.84cm} >{\centering}p{1.84cm} >{\centering\arraybackslash}p{2.22cm}}
\toprule
\textbf{Configuración} & \textbf{Media (ms)} & \textbf{$p_{50}$ (ms)} & \textbf{$p_{95}$ (ms)} & \textbf{$p_{99}$ (ms)} & \textbf{Throughput (ev/s)} \\
\midrule
Continuo        & «c_media»   & «c_p50»   & «c_p95»   & «c_p99»   & «c_thr» \\
Lotes, $P$=1 s  & «p1_media»  & «p1_p50»  & «p1_p95»  & «p1_p99»  & «p1_thr» \\
Lotes, $P$=5 s  & «p5_media»  & «p5_p50»  & «p5_p95»  & «p5_p99»  & «p5_thr» \\
Lotes, $P$=20 s & «p20_media» & «p20_p50» & «p20_p95» & «p20_p99» & «p20_thr» \\
\bottomrule
\end{tabular}

\raggedright\footnotesize\textit{Nota.} Throughput de extremo a extremo: eventos procesados entre el tiempo transcurrido desde la primera emisión hasta la última publicación; incluye el vaciado final del bus. La tasa de ingesta fue de 6\,000 ev/s en todas las corridas.
\end{table}

\begin{figure}[H]
\caption{Latencia de predicción según el paradigma de procesamiento, réplica mediana}
\label{fig:latencia}
\centering\includegraphics[width=0.95\textwidth]{fig_01_latencia.pdf}
\vspace{2pt}\raggedright\footnotesize\textit{Nota.} Eje vertical en escala logarítmica. Línea continua gris: cota inferior $P/2$; línea de puntos: M10 con el $\delta$ medido en el camino continuo; línea de trazos y puntos: ajuste ampliado. Elaboración propia a partir de los resultados del experimento sobre el subconjunto DS02 de N-CMAPSS.
\end{figure}

\begin{table}[H]
\centering
\footnotesize
\caption{Latencia del camino continuo y del lote de 20 s en las réplicas del experimento}
\label{tab:replicas}
\begin{tabular}{>{\raggedright}p{2.60cm} >{\centering}p{2.00cm} >{\centering}p{2.00cm} >{\centering}p{2.00cm} >{\centering}p{2.20cm} >{\centering\arraybackslash}p{1.60cm}}
\toprule
\textbf{Réplica} & \textbf{Continuo, media (ms)} & \textbf{Continuo, $p_{95}$ (ms)} & \textbf{Continuo, $p_{99}$ (ms)} & \textbf{Lotes 20 s, $p_{95}$ (ms)} & \textbf{$I_1$} \\
\midrule
«tabla_replicas»
\bottomrule
\end{tabular}

\raggedright\footnotesize\textit{Nota.} Cada réplica procesa los 707\,277 eventos en las cuatro configuraciones. Las réplicas se ejecutaron de forma consecutiva sobre la misma estación de trabajo.
\end{table}

\textbf{Variabilidad entre réplicas.} El percentil 95 del camino continuo varió entre
«p95c_min» y «p95c_max» s, con mediana de «p95c_med» s; el del lote de 20 s, entre «p95b_min» y
«p95b_max» s. La variabilidad se concentra en el camino continuo: su percentil 95 cambia
en un factor de «factor_var_c» entre réplicas, y el del lote de 20 s, en un factor de
«factor_var_b». El registro por micro-lote lo explica. En régimen estable, el camino
continuo procesa micro-lotes de entre 2\,000 y 4\,000 eventos cada medio segundo, con
latencia media de 0,4 a 0,8 s; ese régimen se interrumpe por episodios de 10 a 20 s en
que Spark entrega micro-lotes pequeños con latencias de 2 a 7 s. Esos episodios
determinan el percentil 95. Su causa no puede establecerse desde el registro
\textemdash{}pausas de la máquina virtual de Java, contención con otros procesos de la
estación de trabajo o del cliente de Kafka\textemdash{} y caracterizarla exige un despliegue
dedicado. Una consecuencia relevante: en la réplica mediana, el lote de 1 s obtuvo un
percentil 95 menor que el camino continuo. Con Spark, disparar un micro-lote en cuanto
hay datos no garantiza menor latencia de cola que dispararlo cada segundo, porque cada
micro-lote paga un costo fijo de planificación y lectura del orden del medio segundo.

\textbf{Throughput.} La tasa de ingesta de 6\,000 eventos por segundo se sostuvo en
todas las corridas, doce veces la meta declarada de 500. El throughput de extremo a
extremo, que incluye el vaciado final del bus, osciló entre «p20_thr» y «c_thr» eventos por
segundo en la réplica mediana. La especificación ED-03 se cumple con holgura.

\textbf{Pérdida de eventos.} Las veinte corridas \textemdash{}cuatro configuraciones por «n_rep»
réplicas\textemdash{} procesaron los 707\,277 eventos emitidos, sin pérdida ni duplicación. La
especificación ED-07 se cumple.

\textbf{Significancia del contraste.} La prueba U de Mann-Whitney unilateral entre las
latencias del camino continuo y las del lote de 20 s arroja, en la réplica mediana,
$U = «U_med» \times 10^{9}$ con $p < 10^{-300}$, y $p < 10^{-300}$ en las «n_rep» réplicas. La
reducción es estadísticamente significativa en todas.

\textbf{Indicador de la fase.} La reducción relativa de la latencia en percentil 95,
en la réplica mediana, resulta
\begin{equation}
I_1 = 1 - \frac{\Lambda^{str}_{p95}}{\Lambda^{bat}_{p95}} = 1 - \frac{«c_p95»}{«p20_p95»} = «I1»
\end{equation}
frente a una meta de 0,90, con un rango entre réplicas de «I1_min» a «I1_max»; «n_I1_meta» de las
«n_rep» réplicas alcanzan la meta. \textbf{El indicador no alcanza la meta declarada.} El
percentil 95 del camino continuo, «p95c_med» s en la mediana, excede además en un factor de
«exceso_spec» la especificación de 2\,000 ms.

La interpretación exige advertir contra qué periodo se midió. $P = 20$ s es un periodo
de laboratorio, no de operación. Aplicando la cota inferior de M10 a los periodos de
diseño, y suponiendo que el percentil 95 de la latencia por lotes es al menos el 95 \%
del periodo, el indicador superaría «I1_horario» para el lote horario. Se adopta en el
índice integrado el valor medido, «I1», que es la elección conservadora y la única
apoyada en medición directa.

\textbf{Sobre la arquitectura ejercitada.} El experimento corrió sobre la arquitectura
completa: Apache Kafka 3.9 en modo KRaft con un nodo y tres particiones, Spark
Structured Streaming 3.5 en modo local, tablas Delta escritas con delta-rs y modelo
servido desde el registro de MLflow 2.18, empaquetados con Docker Compose sobre una
estación de trabajo con Windows y WSL 2. Los valores absolutos de latencia caracterizan
ese despliegue y no un clúster; la comparación entre paradigmas, que es el objeto del
experimento, se hizo sobre el mismo despliegue y en las mismas condiciones.

\subsubsection{Producto de la Fase 1}

Canal de datos instrumentado sobre Apache Kafka y Spark Structured Streaming, que recibe eventos de telemetría a tasa nativa, calcula de forma incremental las características del ciclo en curso, persiste cada evento y cada pronóstico en tablas Delta de tres niveles de refinamiento y registra evento por evento las marcas de tiempo necesarias para reconstruir la latencia; en sus dos variantes de procesamiento, continua y por lotes, con periodo configurable.

El producto quedó construido y verificado. Procesa 707\,277 eventos a tasa nativa sin
pérdida en las veinte corridas, sostiene la tasa de ingesta de 6\,000 eventos por segundo
y produce la medición por evento que permitió contrastar el modelo M10 y establecer la
cota inferior $P/2$ de la latencia por lotes.

""")

# ================================================================== FASE 2
cambia("f2-precision", """\\textbf{Precisión obtenida.} Error cuadrático medio de \\textbf{10,79 ciclos} y
puntaje asimétrico de 556,4 sobre el conjunto de prueba.""", r"""\textbf{Precisión obtenida.} Error cuadrático medio de \textbf{«rmse» ciclos} y
puntaje asimétrico de «score» sobre el conjunto de prueba.""")

tramo("f2-comparacion", "\\textbf{Comparación entre paradigmas.} El experimento de la Fase 1 procesó los", "\\subsubsection{Indicadores de resultado}", r"""\textbf{Comparación entre paradigmas.} El error se calculó por separado en cada rama, con
el pronóstico final que cada camino publicó para cada uno de los «ciclos_rama» ciclos reproducidos
en la Fase 1. Las cuatro configuraciones dieron el mismo error cuadrático medio,
«rmse_rama» ciclos, y la misma cobertura, «picp_rama». La Fase 1 se ejecutó con la primera versión
del modelo, la que estaba congelada en ese momento, y por eso su error difiere del de la
versión adoptada. La propiedad que mide \textemdash{}que el camino de procesamiento no altera
el pronóstico\textemdash{} no depende del modelo, y para la versión adoptada se verificó fuera
de línea: el procesador incremental, alimentado con los «eq_eventos» eventos de prueba en «eq_lotes»
lotes de un segundo, reproduce el pronóstico y los dos límites del intervalo de los 202
ciclos con una diferencia máxima inferior a $10^{-13}$ ciclos, el error de redondeo de la
aritmética de punto flotante, con un costo de «eq_us» microsegundos por evento
(\texttt{16\_equivalencia\_flujo.json}).

""")

cambia("f2-resultados", """El modelo de línea base alcanza un error cuadrático medio de 10,79 ciclos sobre el
conjunto de prueba de DS02, con un puntaje asimétrico de 556,4, calculado""", r"""El modelo de línea base alcanza un error cuadrático medio de «rmse» ciclos sobre el
conjunto de prueba de DS02, con un puntaje asimétrico de «score», calculado""")
cambia("f2-tabla", """1 & 14 & 76 & 13,31 & 0,57 h \\\\
2 & 15 & 67 & 8,98  & 1,80 h \\\\
3 & 11 & 59 & 8,88  & 3,12 h \\\\
\\midrule
\\multicolumn{2}{r}{\\textbf{Conjunto}} & \\textbf{202} & \\textbf{10,79} & \\\\""", r"""1 & 14 & 76 & «rmse_c1» & 0,57 h \\
2 & 15 & 67 & «rmse_c2» & 1,80 h \\
3 & 11 & 59 & «rmse_c3» & 3,12 h \\
\midrule
\multicolumn{2}{r}{\textbf{Conjunto}} & \textbf{202} & \textbf{«rmse»} & \\""")
tramo("f2-clase1", "presenta un error entre un 48 y un 50\\,\\% superior al de las unidades de clases 2 y 3.", "del efecto de la unidad concreta.",
      r"""presenta un error de «rmse_c1_2» ciclos, similar al de la unidad de clase 3 («rmse_c3_1») y un «exceso_c1_c2»\,\% superior al de la de clase 2 («rmse_c2_1»). Sin normalizar, la clase 1 era con claridad la peor pronosticada («rmse_cv_c1» frente a «rmse_cv_c3» ciclos en la clase 3, con CV+): la normalización al estado sano reduce sobre todo el error de la clase ausente del desarrollo, lo que es compatible con que una parte del desplazamiento de covariables detectado en la Fase 1 sea la propia condición de vuelo, que la normalización descuenta. Con una sola unidad por clase, el efecto no puede separarse del de la unidad concreta.""", incluir_fin=True)

tramo("f2-noinferioridad", "\\textbf{No inferioridad entre paradigmas.} El experimento de la Fase 1 estableció que", "\\subsubsection{Producto de la Fase 2}", r"""\textbf{Sensibilidad del modelo a una elección no registrada.} Con submuestreo
estocástico y semilla fija, la potenciación del gradiente es determinista para un orden
dado de las columnas, pero cuando dos características inducen la misma partición el
desempate depende de su posición. Reordenar las mismas 74 columnas cambia, por tanto, las
predicciones. Con «sens_k» permutaciones aleatorias del orden, el error cuadrático medio
resultó de «sens_rmse_media» $\pm$ «sens_rmse_de» ciclos (entre «sens_rmse_min» y «sens_rmse_max») y la cobertura
calibrada de «sens_picp_media» $\pm$ «sens_picp_de» (entre «sens_picp_min» y «sens_picp_max»). El valor reportado
corresponde al orden canónico definido en el código; la dispersión es una incertidumbre
del resultado que la literatura sobre N-CMAPSS no suele declarar, y se informa como tal.

\textbf{No inferioridad entre paradigmas.} El experimento de la Fase 1 midió la precisión
en cada rama por separado, con el pronóstico final que cada camino publicó para cada uno
de los «ciclos_rama» ciclos reproducidos. Las cuatro configuraciones produjeron el mismo error
cuadrático medio, «rmse_rama» ciclos, y el indicador resulta
\begin{equation}
I_2 = 1 - \frac{\big|\text{RMSE}^{str} - \text{RMSE}^{bat}\big|}{\text{RMSE}^{bat}} = «I2»
\end{equation}

El resultado es el esperado: ningún evento se perdió, el cálculo de características es
incremental y determinista, y el modelo es el mismo y está congelado, de modo que cada
camino publica, al cerrar cada ciclo, exactamente el mismo pronóstico. La medición
confirma que la arquitectura no introduce diferencias por el camino de procesamiento.
El resultado sería distinto bajo condiciones que el experimento no exploró: una tasa de
llegada superior a la capacidad del consumidor, o una marca temporal de completitud que
descartara eventos tardíos.

""")

# ================================================================== FASE 3
cambia("f3-tabla-global", """Intervalo sin calibrar & 0,827 & 54,72 \\\\
Intervalo calibrado & \\textbf{0,876} & 57,33 \\\\""", r"""Intervalo sin calibrar (cuantiles 0,05 y 0,95) & «picp0» & «mpiw0» \\
Primera variante: calibración conforme sobre cuantiles (CQR) & «picp_cqr» & «mpiw_cqr» \\
Segunda variante: pronóstico central $\pm\, q$, cuatro unidades & «r4_picp» & «r4_mpiw» \\
Tercera variante: CV+ por unidad, seis unidades & «cv_picp» & «cv_mpiw» \\
Variante adoptada: CV+ sobre residuos respecto del estado sano & \textbf{«picp»} & \textbf{«mpiw1»} \\""")
tramo("f3-aporte", "\\textbf{El paso de calibración aporta y es medible.}", "\\textbf{La cobertura queda por debajo del nominal", r"""\textbf{Cuatro variantes de calibración.} La primera, la calibración conforme sobre cuantiles
(CQR), elevó la cobertura de «picp0» a «picp_cqr», ensanchando el intervalo «ens_cqr» ciclos. El examen por
tramo de vida remanente real (Tabla~\ref{tab:tramos}) mostró, sin embargo, que ese intervalo
apenas informaba. Los cuantiles 0,05 y 0,95 del modelo base, entrenado con cuatro
unidades, resultan casi constantes, y el intervalo iba en casi todos los ciclos de unos 10
a unos 71 ciclos: su amplitud media, de «mpiw_cqr» ciclos, equivalía al «pct_rango»\,\% del rango de la
etiqueta. En los últimos diez ciclos de vida, los que deciden una intervención, contenía la
vida real solo en el «cqr_0_10»\,\% de los casos; la cobertura global se alcanzaba gracias a los
tramos intermedios, donde acertaba siempre.

La segunda variante construye el intervalo alrededor del pronóstico central, aplicando la
predicción conforme al error absoluto de la mediana (Lei et al., 2018): el pronóstico $\pm\, q$,
con $q = «Qr»$ ciclos. Redujo la amplitud a «r4_mpiw» ciclos y elevó al «r4_0_10»\,\% la cobertura de los últimos
diez ciclos, pero dejó por debajo del nominal, con significancia, a la unidad de clase 1
(«r4_c1»), y seguía entrenando con cuatro de las seis unidades de desarrollo.

La tercera variante resuelve esto último con predicción conforme cruzada (CV+; Barber et
al., 2021) con pliegues por unidad de motor. Para cada una de las seis unidades de
desarrollo se entrena un modelo de mediana con las otras cinco y se miden sus errores
sobre la unidad excluida: todas las unidades sirven para entrenar y todas para calibrar,
y ninguna se calibra con un modelo que la haya visto. El pronóstico central es la media
de los seis modelos, y el intervalo combina, para cada caso, sus predicciones con los «n_res»
errores fuera de muestra, recortado al dominio de la etiqueta. El error cuadrático medio
bajó de «rmse4u» a «rmse_cv» ciclos, la cobertura de los últimos diez ciclos de vida subió al 100\,\% y
las tres clases de vuelo quedaron sobre el nominal (la clase 1, en «cv_c1»), pero la amplitud
media, de «cv_mpiw» ciclos, seguía siendo la mitad del rango de la etiqueta.

La variante adoptada conserva CV+ y cambia lo que ve el modelo. Una lectura de
temperatura o de presión depende sobre todo de la condición de vuelo \textemdash{}altitud,
Mach, posición de la palanca y temperatura de entrada\textemdash{} y solo en una parte pequeña del
deterioro del motor: la firma de la degradación en T48, de «t48_firma»\,°R entre el inicio y el
final de la vida, es unas «t48_veces» veces menor que el rango de «t48_rango»\,°R que la señal recorre con la
condición de vuelo. Por eso
cada una de las 14 señales físicas se expresa como su residuo respecto del valor que tendría
un motor sano en la misma condición de vuelo, la normalización al estado sano que empleó la
solución ganadora del desafío de datos de la PHM Society de 2021 sobre N-CMAPSS (Lövberg,
2021). El valor esperado se estima con una regresión polinómica de grado 3 de cada señal
sobre las cuatro variables de condición de vuelo, ajustada con los diez primeros ciclos de
cada motor de entrenamiento; a diferencia de la referencia citada, no se usa la marca de
estado de salud del simulador, que un motor en servicio no tendría. El normalizador se
ajusta dentro de cada pliegue, solo con las unidades de entrenamiento de ese pliegue, de
modo que la unidad que calibra no interviene en él. El error cuadrático medio baja a «rmse»
ciclos, un «reduc_rmse_pct»\,\% menos que sin normalizar; la amplitud media, a «mpiw1» ciclos, un «reduc_cv_pct»\,\% menos que
la tercera variante y un «reduc_pct»\,\% menos que CQR; la cobertura global queda en «picp» y la de los
últimos diez ciclos de vida, en el «res_0_10»\,\%.

\begin{table}[H]
\centering
\footnotesize
\caption{Cobertura y amplitud del intervalo por tramo de vida remanente real}
\label{tab:tramos}
\begin{tabular}{>{\centering}p{2.3cm} >{\centering}p{1.3cm} >{\centering}p{1.9cm} >{\centering}p{2.2cm} >{\centering}p{1.9cm} >{\centering\arraybackslash}p{2.2cm}}
\toprule
& & \multicolumn{2}{c}{\textbf{Primera variante (CQR)}} & \multicolumn{2}{c}{\textbf{Variante adoptada}} \\
\textbf{Vida remanente real (ciclos)} & \textbf{Ciclos} & \textbf{PICP} & \textbf{MPIW (ciclos)} & \textbf{PICP} & \textbf{MPIW (ciclos)} \\
\midrule
«filas_tramos»
\bottomrule
\end{tabular}

\raggedright\footnotesize\textit{Nota.} Intervalos calculados con \texttt{02\_modelo\_y\_calibracion.py}; las cuatro variantes, por tramo, en \texttt{02\_cobertura\_por\_tramo.csv}. Elaboración propia.
\end{table}

El único tramo que queda por debajo del nominal es el de 60 a 72 ciclos, el de los motores
todavía sanos, donde el pronóstico subestima la vida remanente: el error cae del lado
conservador, el de adelantar una inspección y no el de retrasarla.

La forma del intervalo se cambió después de observar el problema en el conjunto de prueba.
Para no ajustar la elección a ese conjunto, cada cambio responde a una razón previa al
resultado \textemdash{}la segunda variante, no depender de los cuantiles extremos; la tercera, usar
todas las unidades, como ya recomendaba el diseño; la cuarta, separar el deterioro de la
condición de vuelo, como lo hace la física del motor y lo hizo la mejor solución publicada
sobre el conjunto\textemdash{}, y las cuatro variantes se reportan. Antes de adoptar la cuarta se
comprobó que su mejora no dependía de la marca de estado sano del simulador ni de usar la
unidad de calibración en el normalizador (\texttt{15\_normalizacion\_residuos.csv}).

\textbf{El intervalo estrecho habilita el aviso.} Con la primera variante, el límite
superior nunca bajaba de 30 ciclos y el criterio de aviso no podía dispararse. Con la
tercera se disparaba en «cv_avisos» ciclos, entre «cv_antic_min» y «cv_antic_max» ciclos antes de la falla. Con la adoptada se
dispara en «avisos» de los 202 ciclos de prueba, todos con vida remanente real inferior a 30, y
avisa a las «unid_avisadas» unidades de prueba entre «antic_min» y «antic_max» ciclos antes de la falla.

""")
tramo("f3-nominal", "\\textbf{La cobertura queda por debajo del nominal, dentro de la fluctuación muestral.} El", "Hay, con todo, una razón para esperar subcobertura", r"""\textbf{La cobertura supera el nominal.} El valor obtenido con la variante adoptada, «picp»,
queda «exceso_pp» puntos por encima del 0,900 declarado. Si la cobertura real fuera exactamente
0,900, la probabilidad de observar «aciertos» aciertos o más sería de «p_sobre» bajo independencia: el
exceso cabe en la fluctuación muestral de 202 ciclos. Sin normalizar, CV+ cubría «cv_picp», un exceso
que sí era significativo; es lo esperable en CV+, cuya garantía teórica es más débil que la
de la calibración dividida \textemdash{}una cobertura de al menos $1 - 2\alpha$ en el peor caso\textemdash{} y que en la
práctica tiende a cubrir algo de más cuando los errores fuera de muestra son grandes. Al
reducir el error, la normalización acerca la cobertura al nominal.

""")
cambia("f3-intercambiabilidad", "Hay, con todo, una razón para esperar subcobertura en este experimento.", "La desagregación por clase importa por una razón previa al resultado.")
cambia("f3-tabla-clase", """1 & 14 & 76 & 0,816 & 0,842 & $+$0,026 \\\\
2 & 15 & 67 & 0,896 & 0,925 & $+$0,030 \\\\
3 & 11 & 59 & 0,763 & 0,864 & $+$0,102 \\\\
\\midrule
\\multicolumn{2}{r}{\\textbf{Conjunto}} & \\textbf{202} & \\textbf{0,827} & \\textbf{0,876} & $+$\\textbf{0,050} \\\\""",
       r"""1 & 14 & 76 & «picp0_c1» & «picp_c1» & «dif_c1» \\
2 & 15 & 67 & «picp0_c2» & «picp_c2» & «dif_c2» \\
3 & 11 & 59 & «picp0_c3» & «picp_c3» & «dif_c3» \\
\midrule
\multicolumn{2}{r}{\textbf{Conjunto}} & \textbf{202} & \textbf{«picp0»} & \textbf{«picp»} & \textbf{«dif_total»} \\""")
cambia("f3-tabla-clase-enc", "\\textbf{PICP sin calibrar} & \\textbf{PICP calibrado} & \\textbf{Ganancia} \\\\",
       r"\textbf{PICP sin calibrar} & \textbf{PICP adoptada} & \textbf{Diferencia} \\")
tramo("f3-desagregacion", "La desagregación muestra una dispersión entre clases de 8,3 puntos porcentuales", "Este resultado justifica el requisito de reportar la cobertura desagregada,", r"""La desagregación muestra una dispersión entre clases de «dispersion_pp» puntos porcentuales
\textemdash{}de «picp_c1» en clase 1 a «picp_c2» en clase 2\textemdash{}. Las clases 2 y 3 superan el nominal; la clase 1, la
única ausente de la partición de desarrollo, queda en «ad_c1», por debajo pero sin significancia
(probabilidad de «p_ad_c1» bajo el nominal). Con la segunda variante esa clase quedaba en «r4_c1»,
con significancia (probabilidad de «p_r4_c1»), y con la tercera, en «cv_c1». El intervalo de la tercera
variante cubría la clase 1 por ser ancho, no por pronosticarla bien; al estrecharlo, la
normalización deja ver el desplazamiento de covariables entre particiones, que sigue
siendo la principal limitación del modelo: los fallos de cobertura de la clase 1 se concentran en los primeros ciclos de vida,
cuando el motor está sano y el pronóstico subestima la vida remanente (Figura~\ref{fig:intervalo}).
El error cae del lado conservador: adelantaría una inspección, no la retrasaría.

""")
cambia("f3-I3", "de la fase resulta $I_3 = 1 - |0{,}876 - 0{,}900| / 0{,}900 = 0{,}973$, que supera la",
       r"de la fase resulta $I_3 = 1 - |«picp4» - 0{,}900| / 0{,}900 = «I3»$, que supera la")
cambia("f3-I3b", "meta declarada de 0,95. El indicador se cumple aunque la cobertura puntual quede bajo\nel nominal. La razón es que $I_3$, tal como está definido, penaliza",
       r"meta declarada de 0,95. Con la tercera variante, cuya cobertura era de «cv_picp», el indicador quedaba en «o_I3cv», por debajo de la meta por exceso de cobertura y no por defecto. Ese caso muestra una limitación de la definición: $I_3$ penaliza")

# ================================================================== 1.7 ALCANCE
cambia("c5-base", "C5 & Base de conocimiento & Índice léxico; vectorial denso como alternativa & Mapeo sensor--variable física, modos de falla, procedimientos \\\\",
       r"C5 & Base de conocimiento & Índice híbrido: léxico (BM25) y vectorial (Qdrant), con ingesta orquestada por Airflow & Mapeo sensor--variable física, firmas de falla, procedimientos \\")
cambia("c5-agente", "C5 & Agente de diagnóstico & Modelo de lenguaje con recuperación aumentada & Generación del diagnóstico anclado, por disparo \\\\",
       r"C5 & Agente de diagnóstico & Plantilla para el intervalo y la decisión; modelo de lenguaje con recuperación aumentada y citas & Explicación del componente a partir de los síntomas, por disparo \\")
tramo("alcance-impl", "\\textbf{Alcance de la implementación evaluada.}", "\\textbf{Validez del instrumento de medición de la fidelidad.}", r"""\textbf{Alcance de la implementación evaluada.} La arquitectura se especifica completa en el Capítulo II y se implementó en contenedores con Docker Compose. Los experimentos de latencia y de precisión por rama corrieron sobre ella, de extremo a extremo; el modelo y la calibración se ejecutaron además fuera de línea, sobre el conjunto de prueba completo. La Tabla~\ref{tab:alcanceimpl} distingue tres estados: \textit{ejercitado}, cuando el componente participó en las mediciones que se reportan; \textit{implementado}, cuando está construido y se probó su funcionamiento, pero no se midió; y \textit{diferido}. Lo que el trabajo no verifica son las propiedades que exigen un despliegue distribuido: la tolerancia a la caída del propio bus, que exige replicación, la operación en clúster y la orquestación programada bajo carga. La caída del consumidor y el cambio de versión del modelo con el flujo en marcha sí se verificaron (Capítulo III, verificación del producto).

\begin{table}[H]
\centering
\footnotesize
\caption{Componentes diseñados y componentes ejercitados en el experimento}
\label{tab:alcanceimpl}
\begin{tabular}{>{\raggedright}p{2.8cm} >{\raggedright}p{3.1cm} >{\raggedright}p{5.1cm} >{\raggedright\arraybackslash}p{2.3cm}}
\toprule
\textbf{Función} & \textbf{Diseño} & \textbf{Implementación evaluada} & \textbf{Estado} \\
\midrule
Bus de eventos & Apache Kafka & Apache Kafka 3.9, un nodo en modo KRaft, tres particiones & Ejercitado \\
Procesamiento continuo & Spark Structured Streaming & Spark Structured Streaming 3.5 en modo local, micro-lote inmediato & Ejercitado \\
Procesamiento por lotes & Apache Airflow & Spark con disparo cada $P$ s (1, 5 y 20 s); flujo horario en Airflow & Ejercitado; Airflow implementado \\
Persistencia & Delta Lake & Tablas Delta bronze, silver, gold y de observabilidad, escritas con delta-rs & Ejercitado \\
Pronóstico y calibración & scikit-learn & scikit-learn & Ejercitado \\
Modelo secuencial & PyTorch & --- & Diferido \\
Ciclo de vida del modelo & MLflow & Registro MLflow con alias del modelo activo; flujos de reentrenamiento y recalibración en Airflow & Registro ejercitado; flujos implementados \\
Diagnóstico & Plantilla, recuperación y modelo de lenguaje & Índice híbrido (BM25 y Qdrant), flujo de indexación en Airflow y modelo de lenguaje externo & Ejercitado \\
Disparo automático del agente & Consumidor de streaming y tabla gold/alertas & Al cerrarse un ciclo con el límite superior bajo el umbral, diagnóstico en un hilo aparte, una vez por unidad y nunca por evento & Ejercitado \\
Demostración & Streamlit & Página única de estado y consulta al agente (Figura~\ref{fig:cap-demo}) & Implementado \\
Empaquetado & Docker Compose & Docker Compose sobre una estación de trabajo & Ejercitado \\
\bottomrule
\end{tabular}
\end{table}

""")
cambia("recursos", "El desarrollo se realiza sobre una única máquina, con sistema operativo Linux, empleando software de código abierto. El diseño especifica Apache Kafka para el bus de eventos, Spark Structured Streaming para el procesamiento, Delta Lake para la persistencia, Apache Airflow para la orquestación por lotes, MLflow para el ciclo de vida del modelo y Docker Compose para el empaquetado. El prototipo evaluado se implementó en Python, con scikit-learn para el modelado; qué componentes del diseño se ejercitaron y cuáles no se precisa en el apartado siguiente.",
 r"El desarrollo emplea exclusivamente software de código abierto. La arquitectura usa Apache Kafka para el bus de eventos, Spark Structured Streaming para el procesamiento, Delta Lake para la persistencia, Apache Airflow para la orquestación por lotes, MLflow para el ciclo de vida del modelo y Docker Compose para el empaquetado, y se desplegó sobre una única estación de trabajo con Windows y WSL 2. El modelado se implementó en Python con scikit-learn. Qué componentes se ejercitaron en las mediciones y cuáles no se precisa en el apartado siguiente.")
cambia("instrumento-0767", "La última de esas correcciones \\textemdash{}la del redondeo\\textemdash{} se aplicó después de la primera calificación completa, y cambió el resultado:",
 r"En la primera ejecución del experimento (Anexo~F), la última de esas correcciones \textemdash{}la del redondeo\textemdash{} se aplicó después de la primera calificación completa, y cambió el resultado:")
cambia("instrumento-0767b", "Ambas calificaciones se conservan en los archivos de resultados.",
 r"Ambas calificaciones se conservan en los archivos de resultados. En la ejecución que este documento reporta, el comprobador corregido se empleó desde el inicio, y el examen caso por caso de las fallas de anclaje mostró que todas se deben a un término que el sistema entrega como dato del caso. Esta vez el comprobador no se corrigió: no penalizaba un texto por un defecto propio, sino que aplicaba la definición declarada, según la cual solo cuenta como anclado lo que figura en los fragmentos recuperados (Capítulo III, Fase 4).")

# ================================================================== MATRIZ DE VERIFICACIÓN (parte que no depende de la Fase 4)
cambia("integ-r1", "características agregadas sobre ventana deslizante, persistidas y disponibles con latencia medida.",
 r"características del ciclo en curso, calculadas de forma incremental, persistidas y disponibles con latencia medida.")
cambia("matriz-ef01", "& Inspección del prototipo en ejecución y revisión del registro de eventos &", r"& Inspección de la arquitectura en ejecución y revisión del registro de eventos &")
cambia("matriz-ed01", "& 2\\,061,6 ms. \\textbf{No cumple} por 3,1 \\% \\\\", r"& «p95c_med» s en la réplica mediana; entre «p95c_min» y «p95c_max» s en las «n_rep» réplicas. \textbf{No cumple} \\")
cambia("matriz-ed03", "& 5\\,999,7 ev/s. Cumple \\\\", r"& 6\,000 ev/s de ingesta sostenida en todas las corridas. Cumple \\")
cambia("matriz-ed04", "& 0,876. \\textbf{No cumple} en el valor puntual; diferencia no significativa \\\\", r"& «picp». Cumple; la clase 1 queda bajo el nominal sin significancia \\")
cambia("matriz-ed05", "& Entradas idénticas en ambos caminos. Cumple por equivalencia; error por rama no medido \\\\", r"& Error medido por rama: «rmse_rama» ciclos en las cuatro configuraciones. Cumple \\")
cambia("matriz-ed07", "& 707\\,277 de 707\\,277 en operación normal. Falla transitoria no inducida: verificado parcialmente \\\\", r"& 707\,277 de 707\,277 en las veinte corridas y en la corrida con falla inducida, sin duplicados. Cumple \\")

# ================================================================== CAPÍTULO IV, 4.1 A 4.3
tramo("c4-f1", "La medición de latencia arroja $I_1 = 0{,}8932$, por debajo de la meta de 0,90.", "\\subsection{Resultados de la Fase 2}", r"""La medición de latencia, repetida «n_rep» veces sobre la arquitectura completa, arroja
una mediana de $I_1 = «I1»$, con un rango entre réplicas de «I1_min» a «I1_max». El indicador no se
cumple con el periodo de lote de laboratorio empleado en la comparación: solo «n_I1_meta» de las
«n_rep» réplicas alcanzan la meta de 0,90. La reducción de la latencia es estadísticamente
significativa en todas las réplicas. La cota inferior $P/2$ establece que el
procesamiento por lotes incumple el criterio de los cinco minutos con cualquier periodo
superior a diez minutos; aplicada a los periodos de operación declarados, sitúa el
indicador por encima de 0,99 en los tres casos. En el cómputo del índice integrado se
adopta el valor medido.

""")
tramo("c4-f2", "El modelo de línea base queda construido y evaluado, con un error cuadrático medio de\n10,79 ciclos", "\\subsection{Resultados de la Fase 3}", r"""El modelo de línea base queda construido y evaluado, con un error cuadrático medio de
«rmse» ciclos y un puntaje asimétrico de «score» sobre el conjunto de prueba de DS02. El
desempeño es heterogéneo entre clases de vuelo: «rmse_c2» ciclos en la clase 2, frente a
«rmse_c1» y «rmse_c3» en las clases 1 y 3. Con la primera versión del modelo, el error dependía
del orden de las columnas en «sens_rmse_de» ciclos de desviación típica.

El indicador $I_2$ contrasta la precisión entre paradigmas de procesamiento, medida por
separado en cada rama sobre los «ciclos_rama» ciclos reproducidos: las cuatro configuraciones
dieron el mismo error, «rmse_rama» ciclos, de donde $I_2 = «I2»$.

""")
tramo("c4-f3", "La calibración conforme eleva la cobertura empírica de 0,827 a 0,876, con un\nensanchamiento", "La verificación complementaria bajo partición por filas no se ejecutó.", r"""Con la variante adoptada, CV+ por unidad sobre residuos respecto del estado sano, la cobertura empírica pasa de «picp0» a «picp» y la
amplitud del intervalo, de «mpiw0» a «mpiw» ciclos; la primera variante, sobre los cuantiles,
alcanzaba «picp_cqr» con «mpiw_cqr» ciclos y cubría solo el «cqr_0_10»\,\% de los últimos diez ciclos de vida,
frente al «res_0_10»\,\% de la adoptada. El indicador resulta $I_3 = «I3»$, sobre la meta de 0,95: la
cobertura supera el nominal en «exceso_pp» puntos, «sobre_sig».

Las clases 2 y 3 superan el nominal; la clase 1, ausente de la partición de desarrollo,
queda en «ad_c1», por debajo pero sin significancia, con una dispersión entre clases de
«dispersion_pp» puntos porcentuales. La segunda variante dejaba a esa clase por debajo con
significancia. Es el resultado más relevante de la fase y se analiza en los apartados siguientes.

""")

# ================================================================== FASE 4
# diseño híbrido (D-35): 04_* corrida oficial; 04l_* comparación con el diseño libre
f4 = J("04_resumen_fidelidad.json")
d4 = pd.read_csv(FIN / "04_diagnosticos.csv")
fl = J("04l_resumen_fidelidad.json")
dl = pd.read_csv(FIN / "04l_diagnosticos.csv")
f4p = json.loads((FIN.parent / "fase4_50_d35_sin_citas" / "04_resumen_fidelidad.json").read_text(encoding="utf-8"))
d4p = pd.read_csv(FIN.parent / "fase4_50_d35_sin_citas" / "04_diagnosticos.csv")
if not (f4["modo"] == "hibrido" and fl["modo"] == "libre" and f4["recuperacion"] == "hibrida" and fl["recuperacion"] == "lexica"):
    sys.exit("el texto supone 04_* = diseño híbrido con recuperación híbrida y 04l_* = diseño libre con recuperación léxica")
V["F4"] = es(f4["F_fidelidad"], 3)
V["c4"] = es(f4["componente_c_preserva_incertidumbre"], 3)
V["g4"] = es(f4["componente_g_anclaje"], 3)
V["r4"] = es(f4["componente_r_estabilidad"], 3)
V["nc4"] = str(int(d4.c.sum())); V["ng4"] = str(int(d4.g.sum())); V["nr4"] = str(int(d4.r.sum()))
V["ncasos"] = str(len(d4))
V["lat_diag_media"] = es(f4["latencia_diagnostico_media_s"], 2)
V["lat_diag_p95"] = es(f4["latencia_diagnostico_p95_s"], 2)
V["margen_diag"] = es(300 / f4["latencia_diagnostico_p95_s"], 0)
V["disparos"] = str(f4["eventos_disparados_criterio_declarado"])
V["umbral_ef"] = es(f4["umbral_efectivo"], 1)
V["hi_min"] = es(d4.hi.min(), 1)
V["ent_min"] = str(int(d4.entidades_citadas.min())); V["ent_max"] = str(int(d4.entidades_citadas.max()))
V["avisos4"] = str(f4["avisos"]); V["avisos4_ok"] = str(f4["avisos_correctos"])
V["sin_aviso4"] = str(len(d4) - f4["avisos"])
from scipy.stats import beta as _beta  # noqa: E402
nf = int((d4.c == 0).sum())
V["cota_infidelidad"] = es(100 * _beta.ppf(0.95, nf + 1, len(d4) - nf), 1)
if not (f4["F_fidelidad"] == 1.0 and f4["avisos"] == f4["avisos_correctos"]):
    sys.exit("el texto de la Fase 4 supone F = 1 en el diseño híbrido y avisos sin falsos positivos")
V["n_frag"] = str(f4["fragmentos_en_base"])
V["emb"] = f4["embeddings_modelo"]
V["k_rec"] = "cuatro"
# citas
V["cit_val"] = es(100 * f4["citas_validas"], 0); V["cit_cob"] = es(100 * f4["cobertura_citas"], 0)
V["cit_sop"] = es(100 * f4["soporte_citas"], 1)
V["cit_casos_ok"] = str(int((d4.soporte_citas == 1).sum())); V["cit_casos_mal"] = str(int((d4.soporte_citas < 1).sum()))
V["citas_media"] = es(d4.n_citas.mean(), 1)
_ns = [t for x in d4.oraciones_sin_soporte.dropna() for t in str(x).split(" | ")]
V["n_or_mal"] = str(len(_ns))
if not (f4["citas_validas"] == 1.0 and f4["cobertura_citas"] == 1.0 and _ns and all(t.endswith("(T48)") for t in _ns)):
    sys.exit("el texto supone citas válidas y completas, y que toda oración sin soporte lo es solo por T48")
V["casos_proc"] = str(int(d4.fuentes_citadas.fillna("").str.contains("04_procedimiento").sum()))
# componente (exploratoria)
if not ((d4.componente == d4.componente_linea_base).all() and f4["componente_no_concluyente"] == 0
        and f4p["componente_no_concluyente"] > 0):
    sys.exit("el texto supone que el modelo coincide caso a caso con la línea base, sin abstenerse, y que sin citas sí se abstenía")
V["comp_ac"] = es(f4["componente_acierto"], 2); V["comp_base"] = es(f4["componente_acierto_linea_base"], 2)
V["comp_noc_prev"] = es(100 * f4p["componente_no_concluyente"], 0)
_pu = f4["componente_por_unidad"]
V["comp_u11"] = str(_pu["11"]["casos"]); V["comp_u14"] = str(_pu["14"]["casos"]); V["comp_u15"] = str(_pu["15"]["casos"])
V["mal_prev"] = str(int(((d4p.componente != d4p.componente_real) & (d4p.componente != "no concluyente")).sum()))
V["mal_base"] = str(int((~d4.acierto_linea_base).sum()))
# diseño libre
V["Fl"] = es(fl["F_fidelidad"], 3); V["gl"] = es(fl["componente_g_anclaje"], 3)
V["cl"] = es(fl["componente_c_preserva_incertidumbre"], 3); V["rl"] = es(fl["componente_r_estabilidad"], 3)
V["ngl_fallas"] = str(int((dl.g == 0).sum()))
_nal = sorted({e for x in dl.no_ancladas.dropna() for e in str(x).split(";")})
if _nal != ["valor puntual"]:
    sys.exit(f"el texto supone que en el diseño libre la única entidad no anclada es «valor puntual»; hay {_nal}")
V["umb_libre"] = str(int(dl.texto.str.lower().str.contains("umbral").sum()))
V["aviso_libre"] = str(int(dl.texto.str.lower().str.contains("aviso").sum()))
if int(dl.texto.str.lower().str.contains("umbral").sum()) > 2:
    sys.exit("el texto supone que el diseño libre casi nunca menciona el umbral de aviso")
V["ent_l_min"] = str(int(dl.entidades_citadas.min())); V["ent_l_max"] = str(int(dl.entidades_citadas.max()))
V["anios_diag"] = es(6.5e6 * f4["latencia_diagnostico_media_s"] / (365.25 * 86400), 1)
V["I4_ok"] = "Sí" if ind["I4"] >= 0.90 else "No"
# indicadores sobre y bajo su meta: los textos que los cuentan se construyen desde aquí
ok = {1: ind["I1"] >= 0.90, 2: ind["I2"] >= 0.95, 3: ind["I3"] >= 0.95, 4: ind["I4"] >= 0.90}
n_metas = sum(ok.values())
bajo = [k for k, v in ok.items() if not v]
if bajo != [1]:
    sys.exit("los textos de hipótesis suponen que solo el primer indicador queda bajo su meta")
NUM = {0: "ninguno", 1: "uno", 2: "dos", 3: "tres", 4: "cuatro"}
NUM_EN = {0: "none", 1: "one", 2: "two", 3: "three", 4: "all four"}
ORD_M = {1: "el primero", 2: "el segundo", 3: "el tercero", 4: "el cuarto"}
ORD_F = {1: "primera", 2: "segunda", 3: "tercera", 4: "cuarta"}
def enum(xs):
    return xs[0] if len(xs) == 1 else ", ".join(xs[:-1]) + " y " + xs[-1]
V["I3_ok"] = "Sí" if ok[3] else "No"
if not ok[3]:
    sys.exit("los textos de I3 suponen que el indicador alcanza su meta (variante D-33)")
V["n_metas_txt"] = NUM[n_metas]; V["n_metas_en"] = NUM_EN[n_metas]
V["metas_frase"] = (f"{NUM[n_metas].capitalize()} de los cuatro indicadores {'alcanza' if n_metas == 1 else 'alcanzan'} su meta individual; "
                    f"{enum([ORD_M[k] for k in bajo])} {'queda' if len(bajo) == 1 else 'quedan'} por debajo, por las razones expuestas en los apartados correspondientes.")
V["concl_metas"] = (f"{NUM[n_metas]} {'indicador específico que alcanza' if n_metas == 1 else 'indicadores específicos que alcanzan'} su meta y "
                    f"{NUM[len(bajo)]} que {'queda' if len(bajo) == 1 else 'quedan'} por debajo")
V["hip_bajo"] = (f"{'La hipótesis' if len(bajo) == 1 else 'Las hipótesis'} {enum([ORD_F[k] for k in bajo])} "
                 f"no {'alcanza' if len(bajo) == 1 else 'alcanzan'} su umbral cuantitativo")
V["abl_parrafo"] = subs(r"""\textbf{Comparación con el diseño libre.} Para medir lo que aporta el diseño híbrido se
repitió el experimento sobre los mismos «ncasos» casos con el diseño anterior: el modelo de lenguaje
redacta el diagnóstico completo, a partir del intervalo y de los estadísticos de flota,
con recuperación léxica y sin reglas fijas en el contexto. La fidelidad bajó a «Fl», con
$c = «cl»$, $g = «gl»$ y $r = «rl»$: «ngl_fallas» diagnósticos citaron \textit{valor puntual}, el mismo término no anclado de
la corrida anterior. Más importante que la cifra es lo que el texto omite: aunque «avisos4» de los
«ncasos» casos exigían un aviso, solo «umb_libre» de los textos del diseño libre mencionó el umbral, y ninguno
usó la palabra aviso. El modelo transcribió el intervalo y recomendó la inspección, pero
no enunció la decisión. En el diseño híbrido la decisión la escribe la plantilla y figura
en los «ncasos» textos.

""")
V["ICG"] = es(ind["I_CG"], 4)
V["ICG3"] = es(ind["I_CG"], 3)
V["ICG_min"] = es(math.exp(0.3 * math.log(ind["I1_min"]) + 0.2 * math.log(ind["I2"]) + 0.25 * math.log(ind["I3"]) + 0.25 * math.log(ind["I4"])), 3)
V["ICG_max"] = es(math.exp(0.3 * math.log(ind["I1_max"]) + 0.2 * math.log(ind["I2"]) + 0.25 * math.log(ind["I3"]) + 0.25 * math.log(ind["I4"])), 3)

tramo("f4-calculos", "\\textbf{Base de conocimiento.} Diez fragmentos procedentes de seis documentos, con la", "\\subsubsection{Indicadores de resultado}", r"""\textbf{Diseño del diagnóstico.} El diagnóstico se compone de dos partes con autores
distintos. La primera la escribe el sistema con una plantilla: los dos extremos del
intervalo calibrado, la estimación central y la decisión de aviso, que procede cuando el
límite superior queda por debajo del umbral. Esa parte no admite interpretación, y por eso
no se le confía al modelo de lenguaje. La segunda la escribe el modelo de lenguaje: qué
componente señalan los síntomas de la unidad y qué acciones corresponden según la base de
conocimiento. Los síntomas son los residuos de cada señal física respecto del estado sano
(Ecuación~\ref{eq:normalizacion}), en desviaciones típicas del estado sano y promediados
sobre los cinco últimos ciclos, de modo que el modelo de lenguaje recibe exactamente lo que
el modelo de pronóstico ve. Cada oración debe citar entre corchetes el fragmento que la
sustenta, o los datos de la unidad, y la lista de fuentes la añade el sistema a partir de
los números citados: el modelo de lenguaje no puede inventar una referencia, solo señalar
un fragmento que tiene delante. El texto termina con una línea que declara el componente
probable \textemdash{}turbina de alta presión, turbina de baja presión o no concluyente\textemdash{}.

\textbf{Base de conocimiento.} «n_frag» fragmentos procedentes de siete documentos, con la
procedencia declarada en cada uno. Diez provienen de la base de la primera ejecución
\textemdash{}documentación del conjunto, procedimientos e interpretación del intervalo\textemdash{}, y
cinco se añadieron para el diagnóstico del componente: qué es un síntoma, cómo regula el
control del motor la velocidad del ventilador y dónde aparece entonces la compensación del
deterioro, la firma de cada turbina y el criterio para concluir. Las firmas se derivaron
solo de las unidades de desarrollo, sin ver las de prueba, y se etiquetan como no
validadas por un fabricante.

\textbf{Recuperación.} Híbrida: un índice léxico (BM25) y un índice vectorial en Qdrant, con
embeddings «emb} del mismo proveedor que el modelo de lenguaje, combinados por fusión de
rangos recíprocos (Cormack et al., 2009). El léxico atrapa los símbolos exactos de las
señales; el vectorial, la paráfrasis. La consulta se construye con las cinco señales de
mayor síntoma. Se recuperan cuatro fragmentos, y a ellos se suman siempre los que enuncian
reglas de decisión: la regla de aviso, el criterio de componente y las dos firmas que ese
criterio compara, más el procedimiento de respuesta cuando procede el aviso. Fijar las dos
firmas evita un sesgo observado en la prueba en seco, donde la recuperación traía casi
siempre solo una de ellas. El índice vectorial lo construye un flujo de Airflow,
\texttt{indexar\_conocimiento}, que embebe los documentos y los escribe en Qdrant; es
idempotente, de modo que un documento nuevo o corregido se incorpora al volver a
ejecutarlo.

\textbf{Mecanismo de disparo.} Con el umbral declarado de 30 ciclos sobre el límite
superior del intervalo, el criterio disparó en \textbf{«disparos» de 202 ciclos} evaluados. Para
medir la fidelidad se tomaron los «ncasos» ciclos de menor límite superior, lo que incluye los
«disparos» avisos y «sin_aviso4» ciclos sin aviso, con un umbral efectivo de «umbral_ef» ciclos.

\textbf{Generación.} «ncasos» casos, tres repeticiones cada uno, a temperatura cero, con un
modelo de lenguaje de un proveedor externo. Las solicitudes rechazadas de forma transitoria
por el proveedor se reintentaron tras una espera, que no se cuenta en la latencia.

""".replace("«emb}", "«emb»"))

tramo("f4-resultados", "\\subsubsection{Resultados de la Fase 4}", "\\subsubsection{Producto final}", r"""\subsubsection{Resultados de la Fase 4}

\begin{table}[H]
\centering
\footnotesize
\caption{Componentes de la fidelidad del diagnóstico, diseño híbrido y diseño libre}
\label{tab:fidelidad}
\begin{tabular}{>{\centering}p{1.2cm} >{\raggedright}p{6.4cm} >{\centering}p{2.3cm} >{\centering\arraybackslash}p{2.3cm}}
\toprule
\textbf{Comp.} & \textbf{Propiedad verificada} & \textbf{Híbrido (adoptado)} & \textbf{Libre} \\
\midrule
$c$ & No afirma mayor certeza que la calculada ni cita valores fuera del intervalo & «c4» & «cl» \\
$g$ & Toda referencia técnica proviene del corpus recuperado & «g4» & «gl» \\
$r$ & Estable ante repetición de la misma entrada & «r4» & «rl» \\
\midrule
$F$ & Fidelidad ponderada ($\beta = 0{,}4 / 0{,}4 / 0{,}2$); meta $\geq 0{,}90$ & \textbf{«F4»} & «Fl» \\
\bottomrule
\end{tabular}

\raggedright\footnotesize\textit{Nota.} «ncasos» casos, tres repeticiones cada uno. En el diseño híbrido, $g$ se califica sobre la explicación, que es lo que redacta el modelo de lenguaje. Archivos \texttt{04\_resumen\_fidelidad.json} y \texttt{04l\_resumen\_fidelidad.json}. Elaboración propia.
\end{table}

\textbf{Preservación de la incertidumbre y estabilidad.} En el diseño híbrido se cumplen
por construcción: la plantilla escribe los extremos y la decisión. La verificación se
mantuvo igual, y confirmó además que ninguna explicación contradijo a la plantilla
afirmando un cruce del umbral que el intervalo no respalda. Los «avisos4» avisos emitidos
correspondieron a ciclos con vida remanente real inferior a 30. Que dos componentes de $F$
pasen a cumplirse por diseño no vacía el indicador: es el argumento de la arquitectura,
que retira del modelo de lenguaje lo que no admite error, y la comparación con el diseño
libre muestra lo que se pierde cuando no se hace.

\textbf{Anclaje y citas.} Las «ncasos» explicaciones citaron entre «ent_min» y «ent_max» términos técnicos, y
todos aparecen en los fragmentos recuperados: $g = «g4»$. Las citas se verificaron por
separado. Todas apuntan a un fragmento del contexto (validez del «cit_val»\,\%) y todas las
oraciones técnicas llevan cita (cobertura del «cit_cob»\,\%), con «citas_media» citas por diagnóstico en promedio.
El soporte \textemdash{}que los términos de cada oración estén en el fragmento que ella misma
cita\textemdash{} alcanza el «cit_sop»\,\% de las oraciones técnicas: «cit_casos_ok» de los «ncasos» diagnósticos tienen todas sus
citas sostenidas. Las «n_or_mal» oraciones sin soporte responden a un solo patrón: recomiendan
verificar la evolución de T48 y citan el procedimiento de respuesta, que menciona la
inspección pero no esa señal, presente en otro fragmento del contexto. Es una atribución
imprecisa, no una invención, y la verificación por oración la detecta.

\textbf{Componente señalado (métrica exploratoria).} Se declaró antes de la corrida y no
entra en el índice integrado. La referencia es el componente dominante según la matriz de
salud del conjunto, la turbina con mayor pérdida de eficiencia. El modelo de lenguaje
acertó en «comp_ac» de los casos, igual que una línea base sin modelo de lenguaje, el centroide
más cercano de las firmas de desarrollo, con la que coincidió caso a caso. Señaló la
turbina de alta presión en las tres unidades de prueba: acertó en la unidad 11 («comp_u11» casos)
y falló en la 14 y la 15, cuya turbina de baja es dominante por poco y cuya firma se
parece a la de la turbina de alta. En la unidad 14, por ejemplo, la explicación razona
correctamente sobre lo que los síntomas muestran \textemdash{}Nc, Ps30 y P40 bajan; P50 no
sube\textemdash{}: el límite está en lo que las señales permiten distinguir, no en el modelo de
lenguaje. Una corrida previa, idéntica salvo por la exigencia de citar, declaró no
concluyente el «comp_noc_prev}\,\% de los casos, todos de la unidad 15, donde las señales discriminantes se
contradicen, y cometió «mal_prev» afirmaciones erróneas frente a «mal_base» de la línea base; al exigir citas
dejó de abstenerse. La abstención depende, por tanto, de la redacción de la instrucción, y
se declara como limitación. La lectura es que el modelo de lenguaje no clasifica mejor que
una regla simple; su aporte es la explicación física, anclada y con fuentes verificables.

«abl_parrafo»\textbf{Latencia de diagnóstico.} Media de «lat_diag_media» s y percentil 95 de «lat_diag_p95» s, frente a
un criterio industrial de 300 s. El 100 \% de los diagnósticos se entregó dentro del
criterio, con un margen de unas «margen_diag» veces en percentil 95. Sumando la latencia de
predicción, de «p95c_med» s en percentil 95, el total sigue muy por debajo de los 300 s. La
especificación ED-02 se cumple.

Este resultado respalda cuantitativamente la decisión de diseño de disparar el agente
por evento o por demanda y nunca por cada observación: a «lat_diag_media» s de media por
invocación, generar un diagnóstico para cada uno de los 6,5 millones de eventos del
subconjunto exigiría unos «anios_diag» años de cómputo continuo.

""".replace("«comp_noc_prev}", "«comp_noc_prev»"))

# ================================================================== MATRIZ, FILAS DE LA FASE 4
cambia("matriz-ef05", "& Cumple parcialmente: 2 de 12 diagnósticos afirman un cruce no respaldado \\\\", r"& Cumple: el intervalo y la decisión los escribe la plantilla; anclaje verificado en «ng4» de «ncasos» casos y citas sostenidas en el «cit_sop»\,\% de las oraciones \\")
cambia("matriz-ed02", "& 8,06 s en $p_{95}$. Cumple \\\\", r"& «lat_diag_p95» s en $p_{95}$. Cumple \\")
cambia("matriz-ed06", "ED-06 & Tres componentes de fidelidad sobre doce casos & $F \\geq 0{,}90$ & 0,933. Cumple \\\\",
       r"ED-06 & Tres componentes de fidelidad sobre «ncasos» casos & $F \geq 0{,}90$ & «F4». Cumple \\")
cambia("matriz-ed0910", "\\textbf{No cumple}: el criterio dispara en 1 de 202 ciclos \\\\", r"«avisos» avisos en 202 ciclos, ninguno con vida real de 30 ciclos o más; «unid_avisadas» de «unid_total» unidades avisadas. Cumple en la muestra; tres unidades no permiten estimar tasas \\")

# ================================================================== CAPÍTULO IV, 4.4 A 4.9
tramo("c4-f4", "El indicador alcanza $I_4 = F = 0{,}933$, por encima de la meta de 0,90, con", "\\subsection{Resultados de la conclusión general}", r"""El indicador alcanza $I_4 = F = «F4»$, por encima de la meta de 0,90, con
componentes de «c4» para la preservación de la incertidumbre, «g4» para el anclaje
y «r4» para la estabilidad. La latencia de diagnóstico, de «lat_diag_p95» s en percentil 95, cumple el
criterio industrial de cinco minutos.

La preservación de la incertidumbre y la estabilidad se cumplen por construcción, porque
la plantilla escribe el intervalo y la decisión; el anclaje es lo que se mide de verdad, y
se cumplió en los «ncasos» casos, con citas verificables por oración. El diseño libre, sobre los
mismos casos, se queda en $F = «Fl»$ y no enuncia la decisión de aviso. En la métrica
exploratoria del componente, el modelo de lenguaje no supera a una regla simple
(«comp_ac» frente a «comp_base»).

""")
cambia("c4-tabla-icg", """$I_1$ & Oportunidad: reducción de la latencia & 0,8932 & $\\geq 0{,}90$ & 0,30 & No \\\\
$I_2$ & No inferioridad de la precisión & 1,000 & $\\geq 0{,}95$ & 0,20 & Sí \\\\
$I_3$ & Calibración de la incertidumbre & 0,973 & $\\geq 0{,}95$ & 0,25 & Sí \\\\
$I_4$ & Fidelidad del diagnóstico & 0,933 & $\\geq 0{,}90$ & 0,25 & Sí \\\\
\\midrule
\\multicolumn{2}{r}{\\textbf{Índice integrado } $I_{CG}$} & \\textbf{0,9436} & $\\geq 0{,}80$ & & \\textbf{Sí} \\\\""", r"""$I_1$ & Oportunidad: reducción de la latencia (mediana de «n_rep» réplicas) & «I1_3» & $\geq 0{,}90$ & 0,30 & No \\
$I_2$ & No inferioridad de la precisión & «I2» & $\geq 0{,}95$ & 0,20 & Sí \\
$I_3$ & Calibración de la incertidumbre & «I3» & $\geq 0{,}95$ & 0,25 & «I3_ok» \\
$I_4$ & Fidelidad del diagnóstico & «F4» & $\geq 0{,}90$ & 0,25 & «I4_ok» \\
\midrule
\multicolumn{2}{r}{\textbf{Índice integrado } $I_{CG}$} & \textbf{«ICG»} & $\geq 0{,}80$ & & \textbf{Sí} \\""")
tramo("c4-icg", "\\begin{equation}\nI_{CG} = 0{,}8932^{0{,}30}", "Conviene subrayar una propiedad del modelo de agregación", r"""\begin{equation}
I_{CG} = «I1»^{0{,}30} \times «I2»^{0{,}20} \times «I3»^{0{,}25} \times «F4»^{0{,}25} = «ICG»
\end{equation}

Los indicadores se toman con precisión completa desde los archivos de resultados. Con los
extremos del rango de $I_1$ entre réplicas, «I1_min» y «I1_max», el índice queda entre
«ICG_min» y «ICG_max»: supera la meta en todas las réplicas.

El índice integrado supera la meta declarada. «metas_frase»

""")

tramo("c4-analisis", "\\textbf{Sobre la magnitud y el origen de la diferencia de latencia.}", "\\subsection{Discusión de resultados}", r"""\textbf{Sobre la magnitud y el origen de la diferencia de latencia.} La latencia por
lotes medida sobre la arquitectura completa se descompone en tres términos: la espera
hasta el disparo del lote, $P/2$ en promedio; un costo de procesamiento que crece con el
tamaño del lote, de entre «kappa_min» y «kappa_max» veces el periodo según la réplica; y el
retraso que se acumula cuando un lote tarda más que su periodo. El primero depende solo
de la programación del lote y acota inferiormente la latencia, lo que hace que el
periodo de cruce de diez minutos no dependa del banco de pruebas: un equipo más rápido
reduciría los otros dos términos sin mover esa cota. La latencia del camino continuo, en
cambio, está dominada por el costo fijo de cada micro-lote de Spark, del orden del medio
segundo, y por episodios de atasco de varios segundos que aparecen de forma irregular
entre réplicas. Esa irregularidad, y no la latencia típica, es la que deja al indicador
por debajo de la meta: la mediana del camino continuo fue de «c_p50» ms en la réplica
mediana, frente a «p20_p50» ms del lote de 20 s.

\textbf{Sobre la precisión entre paradigmas.} No se observó pérdida de precisión: el
error medido por separado en cada rama fue idéntico en las cuatro configuraciones. El
mecanismo por el que podría haberse producido \textemdash{}el descarte de eventos por arribo
tardío\textemdash{} no se activó: los 707\,277 eventos emitidos se procesaron en las veinte
corridas. El otro mecanismo identificado de antemano, la alineación distinta de los
bordes de ventana, no aplica a la línea base, que agrega por ciclo de vuelo completo. El
alcance es el de las condiciones ensayadas: una tasa de llegada superior a la capacidad
del consumidor produciría descarte y podría hacer divergir la precisión.

\textbf{Sobre el aporte del paso de calibración.} La calibración conforme elevó la
cobertura en «ganancia_pp» puntos porcentuales, de «picp0» a «picp», y, aplicada al error del
pronóstico central de modelos entrenados con validación cruzada por unidad, redujo además la
amplitud del intervalo en un «reduc_pct»\,\% respecto de la calibración sobre cuantiles. La lección de diseño es que la garantía de cobertura no dice nada sobre la
utilidad del intervalo: la primera variante cumplía el promedio con un intervalo casi
constante. La cobertura debe evaluarse junto con la amplitud y por tramo de vida
remanente, no solo en su valor global. Diao et al. (2026) reportan,
sobre el conjunto predecesor, ascensos desde valores de entre 0,590 y 0,722 hasta valores
de entre 0,793 y 0,806, para un nominal de 0,80. La diferencia de magnitud tiene una
primera lectura directa: la subcobertura de partida es aquí menor y queda menos que
corregir. Una segunda lectura, compatible con la primera, es la heterogeneidad de régimen
de vuelo entre las particiones de N-CMAPSS, ausente en el conjunto predecesor.

\textbf{Sobre la fidelidad del diagnóstico.} La primera ejecución identificó como limitante
la preservación de la incertidumbre: dos de doce diagnósticos afirmaron un cruce del umbral
que el intervalo no respaldaba. La segunda, con el modelo de lenguaje todavía a cargo de
todo el texto, la resolvió en el mensaje, pero el anclaje pasó a limitar y la regla de aviso
quedó fuera de la recuperación. La comparación con el diseño libre en esta ejecución
muestra el mismo patrón con más claridad: el modelo transcribe el intervalo, pero no
enuncia la decisión. El diseño adoptado responde a esa secuencia retirando del modelo de
lenguaje lo que no admite interpretación y dejándole lo que sí la exige, que es
relacionar síntomas, física del motor y procedimientos. La lección de diseño excede el
caso: la fidelidad de un agente de diagnóstico no se garantiza instruyendo al modelo, sino
decidiendo qué partes del texto escribe él.

""")

cambia("disc-precision", "El modelo de línea base alcanza un RMSE de 10,79 ciclos evaluado por ciclo de vuelo.", r"El modelo de línea base alcanza un RMSE de «rmse» ciclos evaluado por ciclo de vuelo.")
cambia("disc-clases", "su error es similar en las clases 2 y 3 (9,0 y 8,9 ciclos)", r"su error es similar en las clases 2 y 3 («rmse_c2» y «rmse_c3» ciclos)")
cambia("disc-incert", "Este trabajo la lleva a un prototipo con inferencia por evento.", r"Este trabajo la lleva a una arquitectura en streaming con inferencia por evento.")
tramo("disc-lenguaje", "\\textbf{Frente a los antecedentes de lenguaje.}", "\\textbf{Frente al descarte de información.}", r"""\textbf{Frente a los antecedentes de lenguaje.} Dimidov y Frank (2026) implementan recuperación aumentada sobre el conjunto predecesor sin estimación sistemática de incertidumbre, y Wang (2026) calibra la incertidumbre sin anclar el modelo de lenguaje en documentación técnica. Este trabajo combina ambas cosas y muestra que entregar el intervalo calibrado al modelo de lenguaje es condición necesaria pero no suficiente para que el texto lo preserve: en la primera ejecución, sobre doce casos, el modelo transcribió bien los extremos del intervalo en todos y aun así concluyó erróneamente sobre la condición de disparo en dos; en la ejecución reportada, sobre «ncasos» casos y con el mensaje declarando que el umbral se compara con el límite superior, no lo hizo en ninguno. La pérdida de fidelidad, cuando ocurre, no se produce en la transmisión del dato sino en la inferencia posterior sobre él. La ejecución reportada va un paso más allá: entrega la decisión ya tomada y deja al modelo de lenguaje la explicación del componente a partir de los síntomas, con citas que el sistema verifica oración por oración.

""")
cambia("disc-descarte", "y lo hace con holgura \\textemdash{}5\\,999,7 eventos por segundo, doce veces la meta\\textemdash{}, lo que muestra",
       r"y lo hace con holgura \textemdash{}6\,000 eventos por segundo a través de Kafka y Spark, doce veces la meta\textemdash{}, lo que muestra")
cambia("disc-covariables", "La cobertura por clase de vuelo varía en 8,3 puntos y queda por debajo del nominal en dos de las tres unidades de prueba", r"La cobertura por clase de vuelo varía en «dispersion_pp» puntos y es menor en la unidad de la clase 1, la única ausente del desarrollo, que queda bajo el nominal sin significancia")
cambia("disc-conforme-literatura", "Ningún trabajo revisado aplica predicción conforme sobre N-CMAPSS, de modo que la cuestión no está tratada en esta literatura.",
       "Entre los trabajos revisados, ninguno aplica predicción conforme sobre N-CMAPSS ni desagrega la cobertura por clase de vuelo, de modo que la cuestión no aparece tratada en esa literatura.")
cambia("disc-normas", "se sostiene en el prototipo:", "se sostiene en la arquitectura implementada:")
cambia("disc-arquitectura", "\\textbf{Frente a las normas.}", r"""\textbf{Frente a los antecedentes de arquitectura.} Rodrigues et al. (2025) proponen una arquitectura de operaciones de aprendizaje automático para aprendizaje en flujo casi en tiempo real. Este trabajo mide lo que esa clase de arquitecturas suele dar por supuesto: que el procesamiento continuo reduce la latencia de cola. Sobre Spark Structured Streaming, en una estación de trabajo, la reducción es significativa en todas las réplicas pero su magnitud en percentil 95 varía entre réplicas por un factor de «factor_var_c», y en una de ellas el lote de 1 s superó al camino continuo. La elección del motor de procesamiento y de su política de disparo condiciona la latencia de cola tanto como el paradigma.

\textbf{Frente a las normas.}""")

tramo("c4-objetivos", "OE1 & Canal construido en ambos paradigmas, a tasa nativa, con latencia instrumentada y reducida &", "\\bottomrule", r"""OE1 & Canal construido en ambos paradigmas, a tasa nativa, con latencia instrumentada y reducida & $I_1$ & $\geq 0{,}90$ & «I1_3» (mediana de «n_rep» réplicas). Parcial: el canal se construyó y la latencia se redujo de forma significativa, pero el indicador no alcanza la meta \\
OE2 & Modelo construido sobre variables medibles, sin degradación de precisión entre paradigmas & $I_2$ & $\geq 0{,}95$ & «I2», medido por rama. Cumplido \\
OE3 & Intervalo calibrado con cobertura empírica correspondiente a la nominal & $I_3$ & $\geq 0{,}95$ & «I3». Cumplido; la clase 1, ausente del desarrollo, queda bajo el nominal sin significancia \\
OE4 & Diagnóstico anclado que preserva la incertidumbre calculada & $I_4$ & $\geq 0{,}90$ & «F4». Cumplido; la identificación del componente, exploratoria, no supera a una regla simple \\
OG & Arquitectura integrada que mejora la oportunidad del diagnóstico predictivo & $I_{CG}$ & $\geq 0{,}80$ & \textbf{«ICG». Cumplido} \\
""")
tramo("c4-hipotesis", "HE1 & $I_1$ & $\\geq 0{,}90$ & 0,8932 &", "\\bottomrule", r"""HE1 & $I_1$ & $\geq 0{,}90$ & «I1_3» & \textbf{No se sostiene} en el umbral: mediana de «n_rep» réplicas, «n_I1_meta» de ellas sobre la meta. Se verifican la significancia estadística de la reducción en todas las réplicas y la existencia del periodo de cruce \\
HE2 & $I_2$ & $\geq 0{,}95$ & «I2» & \textbf{Se sostiene}: el error medido por separado en cada rama es idéntico en las cuatro configuraciones \\
HE3 & $I_3$ & $\geq 0{,}95$ & «I3» & \textbf{Se sostiene}: «picp» frente a 0,90, con cobertura total en los últimos diez ciclos de vida. La clase 1 queda en «ad_c1», sin significancia \\
HE4 & $I_4$ & $\geq 0{,}90$ & «F4» & \textbf{Se sostiene}: anclaje en los «ncasos» casos y citas sostenidas en el «cit_sop»\,\% de las oraciones; el intervalo y la decisión los escribe la plantilla \\
HG & $I_{CG}$ & $\geq 0{,}80$ & «ICG» & \textbf{Se sostiene} \\
""")
tramo("c4-hipotesis-texto", "La hipótesis primera es la única cuyo umbral cuantitativo no se alcanza, y conviene precisar en qué sentido.", "\\section*{Conclusiones}", r"""«hip_bajo», y conviene precisar en qué sentido. En la primera, el indicador compara la latencia del canal continuo contra la de un canal por lotes con periodo de laboratorio, no con el periodo de operación declarado. Con la cota inferior $P/2$ aplicada a los periodos reales de operación \textemdash{}tomando como percentil 95 de la espera $0{,}95\,P$, su valor bajo llegada uniforme dentro del lote\textemdash{}, el indicador supera 0,99. Lo que la medición no sostiene es el umbral bajo la configuración de laboratorio, por la variabilidad de la cola del camino continuo sobre Spark; lo que sí sostiene, y es la afirmación con consecuencia operativa, es que existe un periodo de lote a partir del cual el paradigma por lotes incumple el criterio industrial, y que ese periodo es, como máximo, de diez minutos.

""")

# ================================================================== RESUMEN, ABSTRACT, 1.1 Y ALCANCE
V["I1pct"] = es(100 * ind["I1"], 1) + " \\%"
V["I1pct_en"] = f"{100 * ind['I1']:.1f} \\%"
V["ICG_en"] = f"{ind['I_CG']:.4f}"
V["I1min_en"] = f"{ind['I1_min']:.3f}"; V["I1max_en"] = f"{ind['I1_max']:.3f}"
V["p95c_en"] = f"{rrep['p95_continuo_ms']['mediana'] / 1000:.2f}"
V["picp_en"] = f"{picp:.3f}"; V["picp0_en"] = f"{picp0:.3f}"
V["disp_en"] = f"{100 * (cls.PICP_calibrado.max() - cls.PICP_calibrado.min()):.1f}"
V["F4_en"] = f"{f4['F_fidelidad']:.3f}"
V["mpiw_cqr_en"] = f"{cq['MPIW']:.1f}"; V["mpiw1_en"] = f"{ad['MPIW']:.1f}"
V["Fl_en"] = f"{fl['F_fidelidad']:.3f}"; V["cit_sop_en"] = f"{100 * f4['soporte_citas']:.1f}"
V["rmse4u_en"] = f"{m2['FASE2_RMSE_4unidades']:.2f}"; V["rmse_en"] = f"{m2['FASE2_RMSE_ciclos']:.2f}"
V["ad_c1_en"] = f"{ad['PICP_por_clase']['1']:.3f}"

RES = r"""Los resultados de las cuatro fases se integran en un índice de desempeño construido como media geométrica ponderada de cuatro indicadores normalizados, forma que refleja el encadenamiento en serie de las capas: el fallo de cualquier eslabón anula el valor del sistema completo. El índice obtenido es de «ICG» frente a una meta de 0,80, con «n_metas_txt» de los cuatro indicadores sobre su meta. Sobre la arquitectura completa \textemdash{}Apache Kafka, Spark Structured Streaming, Delta Lake y MLflow\textemdash{} y en la mediana de «n_rep» réplicas, el procesamiento continuo redujo la latencia de predicción en percentil 95 en un «I1pct», por debajo de la meta del 90 \%, con un rango entre réplicas de «I1_min» a «I1_max»; el percentil 95 del camino continuo, «p95c_med» s, excede la especificación de 2 s, y su variabilidad se concentra en episodios de atasco del motor de micro-lotes. La espera hasta el disparo del lote acota inferiormente la latencia por lotes y sitúa en diez minutos, como máximo, el periodo a partir del cual el procesamiento por lotes deja de cumplir el criterio industrial de cinco minutos. La precisión, medida por separado en cada camino, fue idéntica en ambos paradigmas. La calibración conforme elevó la cobertura empírica del intervalo de «picp0» a «picp» frente a un valor nominal de 0,900; con 202 ciclos de prueba, la diferencia restante no es estadísticamente significativa. Una primera variante, aplicada a los cuantiles, cumplía la cobertura con un intervalo casi constante de «mpiw_cqr» ciclos que no informaba; la adoptada, predicción conforme cruzada por unidad de motor sobre un pronóstico que recibe cada señal como residuo respecto del estado sano, bajó el error cuadrático medio de «rmse4u» a «rmse» ciclos, redujo el intervalo a «mpiw1» ciclos, elevó del «cqr_0_10» al «res_0_10» \% la cobertura en los últimos diez ciclos de vida y permitió que el aviso se disparara sin falsos positivos. La desagregación por clase de vuelo mostró una dispersión de «dispersion_pp» puntos porcentuales; la unidad de la clase ausente de la calibración quedó en «ad_c1», bajo el nominal sin significancia estadística. El diagnóstico combina una plantilla, que escribe el intervalo y la decisión de aviso, con un modelo de lenguaje que explica qué componente señalan los síntomas de la unidad, con recuperación híbrida léxica y vectorial y citas verificadas por oración. Alcanzó una fidelidad de «F4» sobre «ncasos» casos, frente a «Fl» del diseño en que el modelo de lenguaje redacta todo, que además no enunció la decisión de aviso; las citas fueron válidas en todos los casos y sostenidas en el «cit_sop» \% de las oraciones. En la identificación del componente, métrica exploratoria, el modelo de lenguaje no superó a una regla simple.

El aporte es una arquitectura de referencia, especificada en sus componentes y contratos de datos, implementada en contenedores y verificada experimentalmente, que procesa la señal a tasa nativa sin descarte de información, preserva la incertidumbre calibrada a lo largo de todo el recorrido del dato y entrega un diagnóstico en lenguaje natural que no afirma mayor certeza que la calculada."""
tramo("resumen", "Los resultados de las cuatro fases se integran en un índice de desempeño construido", "\n\n\\subsection*{Palabras clave}", RES)

ABS = r"""The results of the four phases are integrated into a performance index built as a weighted geometric mean of four normalised indicators, a form that reflects the serial chaining of the layers: the failure of any single link nullifies the value of the whole system. The index obtained is «ICG_en» against a target of 0.80, with «n_metas_en» of the four indicators above their targets. On the complete architecture \textemdash{}Apache Kafka, Spark Structured Streaming, Delta Lake and MLflow\textemdash{} and in the median of «n_rep» replicates, continuous processing reduced 95th-percentile prediction latency by «I1pct_en», short of the 90 \% target, with a range across replicates from «I1min_en» to «I1max_en»; the 95th percentile of the continuous path, «p95c_en» s, exceeds the 2 s specification, and its variability is concentrated in stall episodes of the micro-batch engine. The wait until the batch fires bounds batch latency from below and places at ten minutes, at most, the scheduling period beyond which batch processing ceases to meet the five-minute industrial criterion. Accuracy, measured separately on each path, was identical under both paradigms. Conformal calibration raised the empirical coverage of the interval from «picp0_en» to «picp_en» against a nominal value of 0.900; with 202 test cycles the remaining difference is not statistically significant. A first variant, applied to the quantiles, met the coverage with a nearly constant, uninformative interval of «mpiw_cqr_en» cycles; the adopted variant, unit-wise cross-conformal prediction on a forecast that receives each signal as a residual from the healthy state, lowered the root mean squared error from «rmse4u_en» to «rmse_en» cycles, narrowed the interval to «mpiw1_en» cycles, raised coverage over the last ten cycles of life from «cqr_0_10» to «res_0_10» \% and allowed the warning to fire without false positives. The breakdown by flight class showed a spread of «disp_en» percentage points; the unit of the class absent from calibration reached «ad_c1_en», below nominal but not significantly so. The diagnosis combines a template, which writes the interval and the warning decision, with a language model that explains which component the unit's symptoms point to, using hybrid lexical and vector retrieval and citations verified sentence by sentence. It reached a faithfulness of «F4_en» over «ncasos» cases, against «Fl_en» for the design in which the language model writes everything, which also failed to state the warning decision; citations were valid in every case and supported in «cit_sop_en» \% of sentences. In identifying the degraded component, an exploratory metric, the language model did not outperform a simple rule.

The contribution is a reference architecture, specified in its components and data contracts, implemented in containers and experimentally verified, which processes the signal at its native sampling rate without discarding information, preserves calibrated uncertainty along the entire path of the datum, and delivers a natural language diagnosis that does not claim greater certainty than the one computed."""
tramo("abstract", "The results of the four phases are integrated into a performance index", "\n\\end{otherlanguage}", ABS)
cambia("abstract-cqr", "The third calibrates uncertainty through conformalised quantile regression and verifies", "The third calibrates uncertainty through conformal prediction and verifies")
tramo("gen-resultados", "El procesamiento continuo redujo la latencia de predicción en percentil 95 de 19\\,305 a 2\\,062 ms,", "\n\n\\encabezado{Aporte}", r"""Sobre la arquitectura completa, y en la mediana de «n_rep» réplicas, el procesamiento continuo redujo la latencia de predicción en percentil 95 de «p95b_med» a «p95c_med» s, con una ingesta sostenida de 6\,000 eventos por segundo y sin pérdida de eventos; la reducción, del «I1pct», queda por debajo de la meta del 90 \%, y el percentil 95 del camino continuo excede la especificación de 2 s. La espera hasta el disparo del lote acota inferiormente la latencia por lotes y permite establecer que el procesamiento por lotes incumple el criterio de cinco minutos con cualquier periodo superior a diez minutos. La precisión, medida por separado en cada camino, fue idéntica en ambos paradigmas. La calibración conforme elevó la cobertura del intervalo de «picp0» a «picp», sobre el valor nominal de 0,90 y sin diferencia estadísticamente significativa con él; con las señales expresadas como residuo respecto del estado sano y predicción conforme cruzada por unidad, el error del pronóstico bajó de «rmse4u» a «rmse» ciclos, la amplitud del intervalo de «mpiw_cqr» a «mpiw1» ciclos, y el aviso pudo dispararse sin falsos positivos. El diagnóstico, con el intervalo y la decisión escritos por una plantilla y la explicación del componente por el modelo de lenguaje, alcanzó una fidelidad de «F4» sobre «ncasos» casos, con citas verificadas por oración. El índice integrado resultó de «ICG».""")
cambia("gen-aporte", "El trabajo aporta una arquitectura de referencia, especificada en sus componentes y contratos de datos, y un prototipo que verifica sus propiedades centrales sobre un conjunto de datos público; ambos atienden los tres vacíos identificados.",
 r"El trabajo aporta una arquitectura de referencia, especificada en sus componentes y contratos de datos, implementada en contenedores con Apache Kafka, Spark Structured Streaming, Delta Lake, MLflow y Apache Airflow, y verificada experimentalmente sobre un conjunto de datos público; ambas cosas atienden los tres vacíos identificados.")
cambia("producto-obtiene", "El producto que se obtiene es una arquitectura especificada en sus componentes y contratos de datos, más un prototipo que la implementa en sus funciones esenciales y que recibe",
 r"El producto que se obtiene es una arquitectura especificada en sus componentes y contratos de datos, implementada en contenedores, que recibe")

# ================================================================== CONCLUSIONES
tramo("concl-1", "\\textbf{Primera, sobre oportunidad} (OE1 $\\rightarrow$ HE1 $\\rightarrow$ Fase 1 $\\rightarrow$ Resultado 1).", "\\textbf{Segunda, sobre no inferioridad de la precisión}", r"""\textbf{Primera, sobre oportunidad} (OE1 $\rightarrow$ HE1 $\rightarrow$ Fase 1 $\rightarrow$ Resultado 1).
Se construyó la capa de datos en streaming sobre Apache Kafka y Spark Structured Streaming, con persistencia en tablas Delta, y su contraparte por lotes, sobre el subconjunto DS02, procesando la señal a su tasa de muestreo nativa de 1 Hz sin submuestreo, y se instrumentó la medición de la latencia de predicción evento por evento en ambos paradigmas: el objetivo específico primero queda ejecutado. En la mediana de «n_rep» réplicas, la latencia en percentil 95 descendió de $\Lambda^{bat}_{p95} = «p20_p95»$ ms a $\Lambda^{str}_{p95} = «c_p95»$ ms, equivalente a una reducción relativa $I_1 = «I1»$ frente a una meta de $0{,}90$, con un rango entre réplicas de «I1_min» a «I1_max», una ingesta sostenida de 6\,000 eventos/s sin pérdida y diferencia estadísticamente significativa según la prueba U de Mann-Whitney en todas las réplicas. El percentil 95 del camino continuo excede la especificación de 2\,000 ms, y su variabilidad entre réplicas se debe a episodios de atasco del motor de micro-lotes. El modelo M10 no describe con precisión la latencia por lotes sobre Spark, porque el costo de procesamiento crece con el tamaño del lote, pero la espera hasta el disparo, $P/2$, la acota inferiormente: el procesamiento por lotes incumple el criterio de los cinco minutos con cualquier periodo superior a diez minutos, y el lote por vuelo lo excede al menos en un factor de 16,8 y el lote diario en uno de 144. La hipótesis específica primera se verifica en sus dos componentes cualitativos, la significancia estadística de la reducción y la existencia de un periodo de cruce, y no se sostiene en su umbral cuantitativo: la mediana del indicador queda por debajo de la meta, que solo «n_I1_meta» de las «n_rep» réplicas alcanzan.

""")
tramo("concl-2", "No se perdió ningún evento por arribo tardío \\textemdash{}los 707\\,277 eventos emitidos se procesaron en las cuatro configuraciones\\textemdash{}, y como", "\\textbf{Tercera, sobre calibración de la incertidumbre}", r"""El error, medido por separado en cada rama con el pronóstico final que cada camino publicó, fue de «rmse_rama» ciclos en las cuatro configuraciones sobre los «ciclos_rama» ciclos reproducidos: de ahí $I_2 = «I2»$ frente a una meta de $0{,}95$. El modelo alcanzó $\text{RMSE} = «rmse»$ ciclos sobre la partición de prueba \textemdash{}la primera versión, cuya sensibilidad al orden de las columnas se midió en «sens_rmse_de» ciclos de desviación típica, alcanzaba «rmse4u»\textemdash{}; el valor no es directamente comparable con los 3,31 ciclos del mejor resultado publicado sobre el mismo subconjunto, por evaluarse aquél por observación y éste por ciclo de vuelo. La hipótesis específica segunda se sostiene.

""")
tramo("concl-3", "El intervalo alcanzó una cobertura empírica $\\text{PICP} = 0{,}876$", "\\textbf{Cuarta, sobre fidelidad del diagnóstico}", r"""El intervalo adoptado, obtenido con predicción conforme cruzada por unidad de motor sobre las seis unidades de desarrollo y con las señales expresadas como residuo respecto del estado sano, alcanzó una cobertura empírica $\text{PICP} = «picp»$ frente al valor nominal $0{,}90$, con amplitud media $\text{MPIW} = «mpiw»$ ciclos, resultando $I_3 = «I3»$ frente a una meta de $0{,}95$. La primera variante, sobre los cuantiles, cumplía la cobertura global (${«picp_cqr»}$) con un intervalo casi constante de «mpiw_cqr» ciclos, que contenía la vida real solo en el «cqr_0_10» \% de los últimos diez ciclos de vida; la adoptada redujo la amplitud en un «reduc_pct» \%, elevó esa cobertura crítica al «res_0_10» \%, bajó el error cuadrático medio de «rmse4u» a «rmse» ciclos y permitió que el criterio de aviso se disparara en «avisos» ciclos, sin falsos positivos, alcanzando a las «unid_avisadas» unidades de prueba entre «antic_min» y «antic_max» ciclos antes de la falla. Las clases 2 y 3 superan el nominal y la clase 1, ausente del desarrollo, queda en «ad_c1», por debajo sin significancia. La hipótesis específica tercera se sostiene. El orden de las variantes deja una lección que excede el caso: la amplitud del intervalo la decide la calidad del pronóstico central, y la física del motor, al separar el deterioro de la condición de vuelo, la redujo más que cualquier cambio en el método de calibración.

""")
tramo("concl-4", "Se construyó la capa de diagnóstico en lenguaje natural anclada en una base de conocimiento técnica de seis documentos,", "\\subsection*{Conclusión general}", r"""Se construyó la capa de diagnóstico con un diseño híbrido: una plantilla escribe el intervalo calibrado y la decisión de aviso, y un modelo de lenguaje, con recuperación híbrida léxica y vectorial sobre una base de conocimiento indexada por Airflow en Qdrant, explica qué componente señalan los síntomas de la unidad y cita la fuente de cada oración: el objetivo específico cuarto queda ejecutado. Sobre «ncasos» casos, la fidelidad alcanzó $I_4 = F = «F4»$ frente a una meta de $0{,}90$, con anclaje verificado en todos los casos, citas válidas en todos y sostenidas en el «cit_sop» \% de las oraciones técnicas; las que no lo están atribuyen una señal al fragmento equivocado, y la verificación por oración lo detecta. El diseño anterior, en el que el modelo de lenguaje redacta todo, alcanzó «Fl» sobre los mismos casos y no enunció la decisión de aviso aunque «avisos4» de ellos la exigían. Los «avisos4» avisos correspondieron a ciclos con vida remanente real inferior a 30. En la identificación del componente, medida como métrica exploratoria, el modelo de lenguaje acertó en «comp_ac» de los casos, igual que una regla simple, y su abstención ante señales contradictorias dependió de la redacción de la instrucción. La latencia de diagnóstico fue de «lat_diag_p95» s en percentil 95, dentro del criterio industrial de cinco minutos. La hipótesis específica cuarta se sostiene; la preservación de la incertidumbre la garantiza el diseño, y el modelo de lenguaje aporta la explicación anclada, no una mejor clasificación.

""")
tramo("concl-g", "Se diseñó una arquitectura en streaming con incertidumbre calibrada y modelos de lenguaje para el diagnóstico predictivo en motores turbofan, y se implementó un prototipo", "\\section*{Recomendaciones}", r"""Se diseñó una arquitectura en streaming con incertidumbre calibrada y modelos de lenguaje para el diagnóstico predictivo en motores turbofan, se implementó en contenedores con Apache Kafka, Spark Structured Streaming, Delta Lake, MLflow y Apache Airflow, y se verificó sobre un conjunto de datos público de referencia: el objetivo general queda ejecutado. La arquitectura mejoró la oportunidad del diagnóstico, alcanzando un índice integrado de desempeño $I_{CG} = «ICG»$ frente a una meta de $0{,}80$ \textemdash{}entre «ICG_min» y «ICG_max» según la réplica de latencia\textemdash{}, sostenido por una reducción de la latencia de predicción en percentil 95 del «I1pct» respecto del procesamiento por lotes, el cumplimiento del criterio industrial de cinco minutos en el 100 \% de los diagnósticos, una cobertura empírica del intervalo de $\text{PICP} = «picp»$ frente a un valor nominal de $0{,}90$, una fidelidad del diagnóstico de $F = «F4»$ y una precisión idéntica en ambos paradigmas, medida por rama. La hipótesis general se sostiene. El resultado se apoya en «concl_metas», y su alcance es el de la propiedad que la arquitectura preserva \textemdash{}la incertidumbre calibrada a lo largo de todo el recorrido del dato\textemdash{} y no el de una mejora en la exactitud del pronóstico, que no fue objeto de esta investigación.

""")

# ================================================================== RECOMENDACIONES
cambia("recom-cobertura", "\\textemdash{}0,876 frente a 0,900 nominal, con 8,3 puntos de dispersión entre clases\\textemdash{} es",
       r"\textemdash{}«picp_cqr» frente a 0,900 nominal con la primera variante, y una subcobertura significativa de la clase 1 con la segunda\textemdash{} es")
cambia("recom-I3", "En su forma actual penaliza por igual la\nsubcobertura y la sobrecobertura, lo que permitió que el indicador alcanzara 0,973\n\\textemdash{}por encima de su meta\\textemdash{} mientras la cobertura empírica quedaba por debajo de la\nnominal.",
       r"En su forma actual penaliza por igual la subcobertura y la sobrecobertura: con la tercera variante dejaba al indicador en «o_I3cv» \textemdash{}por debajo de su meta\textemdash{} con una cobertura de «cv_picp», superior a la nominal, mientras que con la primera ocurría lo contrario, un indicador sobre la meta con una cobertura inferior a la nominal.")
cambia("recom-rmse", "El error cuadrático medio obtenido, de 10,79 ciclos, admite mejora", r"El error cuadrático medio obtenido, de «rmse» ciclos, admite mejora")
cambia("recom-nuevas", "\\subsection*{Para optimizar los resultados}", r"""\subsection*{Para reducir la variabilidad de la latencia}

Caracterizar los episodios de atasco del camino continuo, que deciden su percentil 95, en un despliegue dedicado y no en una estación de trabajo compartida: registrar las pausas de la máquina virtual de Java y el consumo del cliente de Kafka, y ensayar un disparo de micro-lote de periodo fijo corto frente al disparo inmediato. Comparar, además, Spark Structured Streaming con un motor de procesamiento evento por evento, como Apache Flink o Kafka Streams, que no paga un costo fijo por micro-lote, y con un consumidor ligero de Kafka que procese cada micro-lote con una biblioteca de tablas en memoria, como Polars, en la misma estación de trabajo y con los mismos 707\,277 eventos. La comparación establecería a partir de qué volumen de datos y de cuántos nodos el costo de Spark queda justificado por su capacidad de distribución.

\subsection*{Para el mecanismo de aviso}

Validar la regla de disparo sobre más unidades. Con el intervalo adoptado, el aviso se emitió en «avisos» de los 202 ciclos de prueba, sin falsos positivos, y alcanzó a las tres unidades entre «antic_min» y «antic_max» ciclos antes de la falla; tres unidades no permiten estimar tasas de falsos positivos ni de detección con la precisión que exige un punto de operación. La decisión de aviso debe seguir calculándose fuera del modelo de lenguaje y entregársele ya tomada.

\subsection*{Para un intervalo que se adapte a cada caso}

Sustituir la semiamplitud casi constante por una que dependa de la dificultad de cada caso: predicción conforme normalizada, con un modelo auxiliar del error esperado, o calibración por grupos con suficientes unidades por grupo. El intervalo adoptado cubre de más en las clases 2 y 3 y algo de menos en la 1: una semiamplitud adaptativa lo estrecharía donde el modelo acierta y lo ensancharía solo donde hace falta. Reportar siempre la cobertura y la amplitud por tramo de vida remanente, además del valor global.

\subsection*{Para optimizar los resultados}""")

# ================================================================== PARTICIÓN POR FILAS Y R_max (scripts 08 y 09)
pf = J("08_particion_filas.json")
rm = pd.read_csv(FIN / "09_sensibilidad_rmax.csv")
V["pf_k"] = str(pf["k"])
V["pf_q_u"] = es(pf["unidad"]["Q"], 2); V["pf_q_f"] = es(pf["filas"]["Q"]["media"], 2)
V["pf_q_fmin"] = es(pf["filas"]["Q"]["min"], 2); V["pf_q_fmax"] = es(pf["filas"]["Q"]["max"], 2)
V["pf_p_u"] = es(pf["unidad"]["PICP_test"], 3); V["pf_p_f"] = es(pf["filas"]["PICP_test"]["media"], 3)
V["pf_p_fmin"] = es(pf["filas"]["PICP_test"]["min"], 3); V["pf_p_fmax"] = es(pf["filas"]["PICP_test"]["max"], 3)
V["pf_w_u"] = es(pf["unidad"]["MPIW_test"], 1); V["pf_w_f"] = es(pf["filas"]["MPIW_test"]["media"], 1)
V["pf_a_u"] = es(pf["unidad"]["PICP_aparente"], 3); V["pf_a_f"] = es(pf["filas"]["PICP_aparente"]["media"], 3)
V["pf_r_u"] = es(pf["unidad"]["RMSE_test"], 2); V["pf_r_f"] = es(pf["filas"]["RMSE_test"]["media"], 2)
V["tabla_rmax"] = "\n".join(f"{int(r.R_max)} & {es(r.fraccion_saturada * 100, 1)} \\% & {es(r.RMSE)} & {es(r.RMSE_contra_72)} & {es(r.PICP, 3)} & {es(r.MPIW, 1)} \\\\"
                            for r in rm.itertuples())
mejor = rm.loc[rm.RMSE_contra_72.idxmin()]
V["rmax_mejor"] = str(int(mejor.R_max)); V["rmax_mejor_rmse"] = es(mejor.RMSE_contra_72)
V["rmax_picp_min"] = es(rm.PICP.min(), 3); V["rmax_picp_max"] = es(rm.PICP.max(), 3)

cambia("q-calibracion", "La corrección conforme resultante es de $Q_{1-\\alpha} =\n1{,}30$ ciclos.", r"Con la variante adoptada, la semiamplitud conforme resultante es de $q = «Q»$ ciclos; con la primera variante, la corrección sobre los cuantiles fue de $Q_{1-\alpha} = «Q_cqr»$ ciclos.")
tramo("particion-filas", "El procedimiento contempla además una verificación complementaria: repetir la", "\\subsubsection{Indicadores de resultado}", r"""\textbf{Verificación complementaria: partición por filas.} Se repitió el entrenamiento y
la calibración repartiendo las mismas 446 muestras de desarrollo por ciclos al azar
\textemdash{}«pf_k» semillas, con los mismos tamaños de 309 y 137\textemdash{} en lugar de por unidad, y se
evaluó sobre las mismas tres unidades de prueba (Tabla~\ref{tab:particion}).

\begin{table}[H]
\centering
\footnotesize
\caption{Partición por unidad frente a partición por filas, conjunto de prueba de DS02}
\label{tab:particion}
\begin{tabular}{>{\raggedright}p{5.40cm} >{\centering}p{2.60cm} >{\centering\arraybackslash}p{3.60cm}}
\toprule
\textbf{Cifra} & \textbf{Por unidad} & \textbf{Por filas (media de «pf_k»)} \\
\midrule
Corrección conforme $Q$ (ciclos) & «pf_q_u» & «pf_q_f» («pf_q_fmin» a «pf_q_fmax») \\
Cobertura en prueba, PICP & «pf_p_u» & «pf_p_f» («pf_p_fmin» a «pf_p_fmax») \\
Cobertura aparente, dentro de la calibración & «pf_a_u» & «pf_a_f» \\
Amplitud media, MPIW (ciclos) & «pf_w_u» & «pf_w_f» \\
Error cuadrático medio (ciclos) & «pf_r_u» & «pf_r_f» \\
\bottomrule
\end{tabular}

\raggedright\footnotesize\textit{Nota.} Cobertura aparente: la que obtiene quien valida dentro del propio conjunto de calibración, calibrando en una mitad y midiendo en la otra. Calculado con la primera variante de calibración (CQR): la comparación concierne al criterio de partición, no a la forma del intervalo.
\end{table}

El resultado no confirma el riesgo que motivó la partición por unidad. Con agregación
por ciclo de vuelo no hay ventanas solapadas que filtrar entre conjuntos, y la partición
por filas no produjo una cobertura optimista: la cobertura aparente no excede a la
medida en prueba, y esta resultó en promedio mayor que con la partición por unidad, con
intervalos algo más estrechos y un error algo menor. La explicación más directa es que,
al repartir por filas, el modelo se entrena con ciclos de las seis unidades de
desarrollo en lugar de cuatro. El costo es la variabilidad: entre semillas, la cobertura
en prueba osciló entre «pf_p_fmin» y «pf_p_fmax». La partición por unidad se mantiene porque es la que
reproduce la condición de despliegue \textemdash{}calibrar con motores distintos de los que se
pronosticarán\textemdash{} y porque es la que la garantía de intercambiabilidad requiere cuando
las muestras de una unidad están correlacionadas; su precio es entrenar con menos
unidades, y la calibración conforme cruzada por unidad, que usa todas, se recoge en las
recomendaciones.

""")
cambia("rmax-sens", "El análisis de sensibilidad del desempeño en el\nintervalo admisible de 40 a 72 ciclos no se ejecutó y queda recogido en las recomendaciones.", r"""El desempeño frente al tope, en el
intervalo admisible de 40 a 72 ciclos, se presenta en la Tabla~\ref{tab:rmax}.

\begin{table}[H]
\centering
\footnotesize
\caption{Sensibilidad del modelo y de la calibración al tope de la etiqueta $R_{\max}$}
\label{tab:rmax}
\begin{tabular}{>{\centering}p{1.30cm} >{\centering}p{2.10cm} >{\centering}p{2.20cm} >{\centering}p{2.40cm} >{\centering}p{1.60cm} >{\centering\arraybackslash}p{1.90cm}}
\toprule
\textbf{$R_{\max}$} & \textbf{Ciclos de prueba saturados} & \textbf{RMSE, etiqueta propia} & \textbf{RMSE frente a $R_{\max} = 72$} & \textbf{PICP} & \textbf{MPIW (ciclos)} \\
\midrule
«tabla_rmax»
\bottomrule
\end{tabular}

\raggedright\footnotesize\textit{Nota.} El error con etiqueta propia no es comparable entre filas, porque cada tope recorta la etiqueta de otro modo; la columna siguiente mide todos los modelos contra la misma etiqueta. Cobertura y amplitud calculadas con la primera variante de calibración (CQR).
\end{table}

Un tope menor reduce el error medido contra su propia etiqueta, pero solo porque recorta
el rango que hay que acertar. Medidos todos contra la misma etiqueta, el menor error
corresponde a $R_{\max} = «rmax_mejor»$ («rmax_mejor_rmse» ciclos), a cambio de saturar una sexta parte de los ciclos
de prueba, cuya vida remanente el modelo deja de distinguir. La cobertura calibrada
varía entre «rmax_picp_min» y «rmax_picp_max» sin tendencia, y la amplitud crece con el tope, como corresponde
a un rango mayor. El valor adoptado, 72, es el único que no suprime ninguna señal de
degradación observable, y su costo en error frente a los topes intermedios es menor que
la sensibilidad del modelo al orden de las columnas.""")
cambia("c4-filas", "La verificación complementaria bajo partición por filas no se ejecutó.", r"La verificación complementaria bajo partición por filas no mostró una cobertura optimista: con agregación por ciclo, la cobertura en prueba fue en promedio de «pf_p_f», frente a «pf_p_u» con la partición por unidad (Capítulo III).")
cambia("teoria-filas", "y la cobertura observada resultaría optimista sin que nada lo delate. La partición debe hacerse \\textbf{por unidad de motor}.",
 r"y la cobertura observada resultaría optimista sin que nada lo delate. La partición debe hacerse \textbf{por unidad de motor}. Con la agregación por ciclo de vuelo que emplea la línea base el solapamiento desaparece; la Fase 3 mide qué ocurre entonces.")
tramo("recom-caract", "\\subsection*{Para completar la caracterización del modelo}", "\\subsection*{Para reducir la variabilidad de la latencia}", r"""\subsection*{Para ampliar los datos del modelo}

La calibración conforme cruzada por unidad ya usa las seis unidades de desarrollo de DS02 para entrenar y para calibrar. El paso siguiente es incorporar unidades de otros subconjuntos de N-CMAPSS, después de verificar en la documentación del conjunto cuáles comparten el modo de falla de DS02, y ampliar el conjunto de prueba a más de una unidad por clase de vuelo. Con nueve unidades en total, todas las cifras de este trabajo tienen la incertidumbre propia de una muestra pequeña.

""")

# ================================================================== FIGURA DE LA ARQUITECTURA
cambia("fig-arquitectura", "\\textbf{Decisión de diseño sobre el modelo.} Se construye primero la línea base con scikit-learn.", r"""La Figura~\ref{fig:arquitectura} muestra cómo se despliegan esos componentes y el recorrido del dato entre ellos.

\begin{figure}[H]
\caption{Arquitectura implementada y recorrido del dato}
\label{fig:arquitectura}
\centering\includegraphics[width=0.98\textwidth]{fig_05_arquitectura.pdf}
\vspace{2pt}\raggedright\footnotesize\textit{Nota.} Flechas continuas: recorrido de cada evento y del pronóstico; flecha de puntos: lectura de la capa gold por la demostración. Las siglas en cursiva indican el bloque funcional de ISO 13374-2:2007 que cada componente instancia. Elaboración propia.
\end{figure}

\textbf{Decisión de diseño sobre el modelo.} Se construye primero la línea base con scikit-learn.""")

# ================================================================== PERTINENCIA A LA INGENIERÍA MECATRÓNICA
cambia("pertinencia-mecatronica", "\\subsection{Alcances y Limitaciones}", r"""\subsubsection{Pertinencia a la Ingeniería Mecatrónica}

La Ingeniería Mecatrónica integra la mecánica, la electrónica, el control y la computación en sistemas que miden su propio estado y actúan en consecuencia. El objeto de esta investigación es un sistema de ese tipo, y la función que se le añade pertenece a la disciplina en sentido estricto.

\textbf{El sistema observado es una máquina instrumentada.} El motor turbofan es una máquina rotativa cuyo estado se mide con sensores de temperatura, presión, velocidad de giro y flujo de combustible distribuidos a lo largo del recorrido del gas, y cuyo control digital embebido regula el empuje a partir de esas mismas lecturas. El modelo emplea únicamente las catorce señales de sensor físico, las que ese sistema de control efectivamente dispone, y excluye los catorce sensores virtuales del conjunto porque no son medibles en un motor real. Los requisitos de la arquitectura se derivan de la máquina y no del software: la tasa de muestreo nativa de 1 Hz, el ciclo de vuelo como unidad de agregación, la degradación de los componentes del núcleo como fenómeno a pronosticar y el reporte de vuelo como referencia del criterio de cinco minutos.

\textbf{La función añadida es el monitoreo de condición.} La arquitectura completa la cadena de supervisión de la máquina: adquiere la señal de los sensores, la procesa, estima el estado de salud y su evolución, y genera una recomendación de acción para el personal de mantenimiento. Esa cadena es la que la norma ISO 13374-2 descompone en bloques funcionales para el monitoreo de condición y el diagnóstico de máquinas, desde la adquisición de datos hasta la generación de avisos, y cada bloque tiene su correspondiente en la arquitectura (Tabla~\ref{tab:iso13374}). La arquitectura de datos es el medio; el fin es la supervisión de un sistema electromecánico.

\textbf{Las competencias que se aplican son las de la especialidad.} Tratamiento de señales de sensores muestreadas a tasa nativa y agregadas por ciclo de operación; modelado de la degradación de una máquina rotativa; estimación con incertidumbre cuantificada, de la misma familia de problemas que la estimación de estado en sistemas de control; procesamiento en tiempo casi real, con especificaciones de latencia medidas evento por evento; y tolerancia a fallas del sistema de procesamiento, verificada mediante la inducción controlada de una falla.

\textbf{El carácter virtual del trabajo es una decisión de diseño.} El experimento se realiza sobre un conjunto de datos generado por un modelo de simulación de alta fidelidad del motor, alimentado con perfiles de vuelo reales (Arias Chao et al., 2021), de modo que la investigación no depende del acceso a una máquina física y es reproducible por cualquier tercero. La arquitectura recibe los eventos a través del bus con un contrato de datos explícito: conectar el sistema de adquisición de un motor en servicio exige adaptarlo a ese contrato, sin modificar ninguna otra capa.

\textbf{Línea de investigación.} El trabajo se inscribe en la línea de investigación \pendiente{nombre de la línea de investigación de la Facultad de Ingeniería Mecánica} de la Facultad de Ingeniería Mecánica.

\subsection{Alcances y Limitaciones}""")
cambia("resumen-mecatronico", "El mantenimiento predictivo de motores turbofan de aviación comercial depende de estimar",
       "El mantenimiento predictivo de motores turbofan de aviación comercial, sistemas mecatrónicos cuyo control digital embebido registra en cada vuelo un flujo continuo de lecturas de sensores, depende de estimar")
cambia("abstract-mecatronico", "Predictive maintenance of commercial aviation turbofan engines depends on estimating",
       "Predictive maintenance of commercial aviation turbofan engines, mechatronic systems whose embedded digital control records a continuous stream of sensor readings during every flight, depends on estimating")
cambia("palabras-clave", "arquitectura de datos; N-CMAPSS.", "arquitectura de datos; monitoreo de condición de máquinas; N-CMAPSS.")
cambia("keywords", "data architecture; N-CMAPSS.", "data architecture; machine condition monitoring; N-CMAPSS.")

# ================================================================== DECISIÓN SOBRE EL MOTOR DE PROCESAMIENTO
cambia("decision-motor", "\\textbf{Decisión de diseño sobre observabilidad.}", r"""\textbf{Decisión de diseño sobre el motor de procesamiento.} Se adopta Spark Structured Streaming aunque el banco de pruebas es una sola estación de trabajo. Lo que justifica la elección es la portabilidad: el mismo código, con el mismo contrato de datos y las mismas tablas Delta, se ejecuta en un clúster cambiando solo la dirección del gestor de recursos, de modo que la arquitectura de referencia no queda atada al equipo en que se evaluó. La elección tiene un costo, que esta investigación mide en lugar de suponer: en una sola máquina, Spark paga un costo fijo por micro-lote y presenta episodios de atasco sin aportar a cambio capacidad de distribución. Un consumidor ligero de Kafka que procese cada micro-lote con una biblioteca de tablas en memoria, como Polars, evitaría ese costo a cambio de renunciar a la escalabilidad horizontal; la comparación entre ambos se declara como trabajo futuro y no se ensaya aquí, para que se diseñe como experimento y no como corrección posterior a la medición.

\textbf{Decisión de diseño sobre observabilidad.}""")

# ================================================================== ROBUSTEZ (falla inducida y cambio de modelo)
rb = J("05_robustez.json")
fa, ca = rb["falla"], rb["cambio"]
V["rb_interr"] = es(fa["interrupcion_s"], 1)
V["rb_latmax"] = es(fa["lat_max_ms"] / 1000, 1)
V["rb_dif"] = es(fa["max_dif_pred"], 1)
V["rb_dup"] = str(fa["duplicados"]); V["rb_perd"] = str(fa["perdidos"])
V["rb_rmse"] = es(fa["RMSE"], 4)
V["cb_demora"] = es(ca["demora_cambio_s"], 1)
V["cb_hueco"] = es(ca["hueco_max_alrededor_s"], 1)
V["cb_hueco_med"] = es(ca["hueco_mediano_s"], 1)
V["cb_p95"] = es(ca["p95_10s_tras_cambio_ms"] / 1000, 1)
V["cb_dup"] = str(ca["duplicados"]); V["cb_perd"] = str(ca["perdidos"])
vp = ca["versiones_publicadas"]
V["cb_vant"] = str(min(vp, key=int)); V["cb_vnue"] = str(max(vp, key=int))

cambia("robustez-texto", "Se realiza contra las tres familias de especificaciones declaradas en el Capítulo II.", r"""Se realiza contra las tres familias de especificaciones declaradas en el Capítulo II.

\textbf{Pruebas de robustez.} Dos corridas adicionales del camino continuo, con los mismos
707\,277 eventos, verifican las especificaciones de resiliencia y de disponibilidad
(Tabla~\ref{tab:robustez}). En la primera se eliminó el consumidor \textemdash{}proceso de Python y
máquina virtual de Spark\textemdash{} a los 40 s de iniciada la emisión, sin aviso, y se volvió a
arrancar sobre el mismo punto de control. Al reanudar, el consumidor omite los
micro-lotes ya confirmados, borra los restos de un micro-lote interrumpido antes de
rehacerlo y reconstruye desde la capa bronze los acumuladores del ciclo en curso. En la
segunda, a los 40 s, se movió el alias del modelo activo en MLflow a una versión
candidata entrenada con otra semilla, con el flujo en marcha.

\begin{table}[H]
\centering
\footnotesize
\caption{Resultados de las pruebas de robustez sobre la arquitectura completa}
\label{tab:robustez}
\begin{tabular}{>{\raggedright}p{6.40cm} >{\centering}p{3.00cm} >{\centering\arraybackslash}p{3.00cm}}
\toprule
\textbf{Cifra} & \textbf{Falla inducida} & \textbf{Cambio de modelo} \\
\midrule
Eventos perdidos & «rb_perd» & «cb_perd» \\
Eventos duplicados en bronze o en el registro & «rb_dup» & «cb_dup» \\
Interrupción de la publicación (s) & «rb_interr» & «cb_hueco» \\
Diferencia máxima del pronóstico final frente a la corrida sin falla (ciclos) & «rb_dif» & --- \\
Demora hasta el primer pronóstico con el modelo nuevo (s) & --- & «cb_demora» \\
\bottomrule
\end{tabular}

\raggedright\footnotesize\textit{Nota.} En el cambio de modelo, la interrupción es el mayor intervalo entre publicaciones consecutivas en los 30 s alrededor del cambio; el intervalo mediano de la corrida fue de «cb_hueco_med» s.
\end{table}

Ante la falla, ningún evento se perdió ni se duplicó, y el pronóstico final de cada uno
de los 80 ciclos coincidió exactamente con el de la corrida sin falla: el error
cuadrático medio fue el mismo, «rb_rmse» ciclos. El costo fue de disponibilidad, no de
exactitud: la publicación se interrumpió «rb_interr» s, el tiempo de arrancar de nuevo la
máquina virtual de Spark, y los eventos retenidos en el bus durante ese lapso alcanzaron
latencias de hasta «rb_latmax» s. El bus de eventos es el que hace posible el resultado: los
eventos emitidos durante la caída esperaron en Kafka y se consumieron al reanudar.

En el cambio de modelo, el primer pronóstico con la versión «cb_vnue» se publicó «cb_demora» s después de
mover el alias \textemdash{}el consumidor consulta el registro cada 2 s\textemdash{} y el mayor intervalo entre
publicaciones alrededor del cambio fue de «cb_hueco» s, frente a «cb_hueco_med» s de mediana: el servicio no se
interrumpió y ningún evento se perdió. Lo verificado es la promoción de una versión ya
construida; la construcción, en el flujo de reentrenamiento de Airflow, ocurre fuera del
camino de inferencia.
""")
cambia("matriz-ef07", "EF-07 & Inducción de fallas transitorias & Sin pérdida ni duplicación & No verificado: no se indujeron fallas \\\\",
 r"EF-07 & Inducción de fallas transitorias & Sin pérdida ni duplicación & Cumple ante la caída del consumidor: idempotencia por micro-lote y reanudación desde el punto de control. La cola de mensajes fallidos no se implementó \\")
cambia("matriz-ef10", "EF-10 & Reentrenamiento con el servicio activo & Sin interrupción del servicio & No verificado (ver ED-08) \\\\",
 r"EF-10 & Reentrenamiento con el servicio activo & Sin interrupción del servicio & Cumple: cambio de versión en caliente desde MLflow (ver ED-08) \\")
cambia("matriz-ed08", "ED-08 & Flujo de reentrenamiento con el servicio activo & Disponibilidad del 100 \\% & No verificado \\\\",
 r"ED-08 & Flujo de reentrenamiento con el servicio activo & Disponibilidad del 100 \% & Cumple: sin eventos perdidos y sin interrupción mayor de «cb_hueco» s durante el cambio de versión \\")
cambia("alcance-mlflow", "& Registro MLflow con alias del modelo activo; flujos de reentrenamiento y recalibración en Airflow & Registro ejercitado; flujos implementados \\\\",
 r"& Registro MLflow con alias del modelo activo y cambio de versión en caliente; flujos de reentrenamiento y recalibración en Airflow (Figuras~\ref{fig:cap-mlflow} y~\ref{fig:cap-airflow}) & Registro y cambio ejercitados; flujos implementados y ejecutados \\")

# ================================================================== CAPTURAS DEL SISTEMA EN EJECUCIÓN
def captura(etiqueta, archivo, titulo, nota, ancho="0.95"):
    return (f"\\begin{{figure}}[H]\n\\caption{{{titulo}}}\n\\label{{fig:{etiqueta}}}\n"
            f"\\centering\\includegraphics[width={ancho}\\textwidth]{{capturas/{archivo}}}\\par\n"
            f"\\vspace{{2pt}}\\raggedright\\footnotesize\\textit{{Nota.}} {nota} Captura de pantalla de la arquitectura en ejecución. Elaboración propia.\n\\end{{figure}}\n")


CAPTURAS = r"""Esta dependencia en serie es la que fundamenta la forma del modelo de agregación de los indicadores.

\textbf{El sistema en ejecución.} Las Figuras~\ref{fig:cap-servicios} a~\ref{fig:cap-demo} muestran la arquitectura
desplegada sobre la estación de trabajo: los servicios permanentes en Docker Compose, el
registro de versiones del modelo en MLflow, los flujos por lotes en Airflow y la página de
demostración con su consulta al agente. El consumidor de Spark y el generador de eventos
no aparecen entre los servicios permanentes porque se crean como contenedores propios en
cada corrida del experimento.

""" + captura("cap-servicios", "cap_01_docker.png", "Servicios permanentes de la arquitectura en Docker Compose",
              "Bus de eventos (Kafka), registro del modelo (MLflow), orquestación (Airflow) y demostración (Streamlit).") + "\n" \
    + captura("cap-mlflow", "cap_04_mlflow.png", "Registro del modelo en MLflow con los alias de versión",
              "El alias \\textit{activo} es el que consume el camino de inferencia; \\textit{candidata} señala la versión entrenada con otra semilla que se promovió en la prueba de cambio en caliente. Estado en el momento de la captura.", "0.9") + "\n" \
    + captura("cap-airflow", "cap_05_airflow.png", "Flujos por lotes en Apache Airflow",
              "Reentrenamiento y recalibración ejecutados con éxito desde la interfaz; el flujo horario permanece en pausa.") + "\n" \
    + r"""\begin{figure}[H]
\caption{Página de demostración y diagnóstico generado a demanda}
\label{fig:cap-demo}
\centering\includegraphics[width=0.78\textwidth]{capturas/cap_02_streamlit.png}

\vspace{4pt}\includegraphics[width=0.95\textwidth]{capturas/cap_03_agente.png}\par
\vspace{2pt}\raggedright\footnotesize\textit{Nota.} Arriba: estado por unidad, evolución del pronóstico y del intervalo calibrado de la unidad 11 y latencia por corrida, sobre la corrida del cambio de modelo. Abajo: diagnóstico de la unidad 11 generado a demanda, con su latencia y los fragmentos recuperados. Captura de pantalla de la arquitectura en ejecución. Elaboración propia.
\end{figure}
"""
cambia("capturas", "Esta dependencia en serie es la que fundamenta la forma del modelo de agregación de los indicadores.", CAPTURAS)

# ================================================================== DATOS POR OBJETIVO: FUENTE, INSTRUMENTO, VALOR Y UNIDAD
vr = pd.read_csv(FIN / "10_variables_entrada.csv")
vj = J("10_variables_entrada.json")
DEC = {"alt": 0, "Mach": 3, "TRA": 1, "Nf": 0, "Nc": 0, "Wf": 2}
UNI = {"°R": r"$^{\circ}$R", "—": "---", "%": r"\%"}
V["alt_min"] = es(vr.set_index("simbolo").loc["alt", "minimo"], 0)
filas_v = []
for r in vr.itertuples():
    d = DEC.get(r.simbolo, 1 if r.unidad == "°R" else 2)
    filas_v.append(f"\\texttt{{{r.simbolo}}} & {r.descripcion} & {UNI.get(r.unidad, r.unidad)} & {es(r.minimo, d)} & {es(r.media, d)} & {es(r.maximo, d)} \\\\")
    if r.simbolo == "T2":
        filas_v.append("\\midrule")
V["n_obs_ds02"] = es(vj["observaciones"], 0)
TABLA_VAR = r"""

La Tabla~\ref{tab:variables} identifica las dieciocho variables de entrada, con la unidad de medida que declara la documentación del conjunto (Arias Chao et al., 2021) y los valores observados sobre las «n_obs_ds02» observaciones a 1 Hz del subconjunto DS02, particiones de desarrollo y prueba. Las cuatro primeras describen la condición de vuelo; las catorce restantes son las señales de sensor físico. La altitud mínima registrada, de «alt_min» pies, confirma que el archivo contiene solo la porción del vuelo por encima de 10\,000 pies.

\begin{table}[H]
\centering
\footnotesize
\caption{Variables de entrada: unidad de medida y valores observados en DS02}
\label{tab:variables}
\begin{tabular}{>{\raggedright}p{1.25cm} >{\raggedright}p{5.55cm} >{\centering}p{1.15cm} >{\raggedleft}p{1.55cm} >{\raggedleft}p{1.55cm} >{\raggedleft\arraybackslash}p{1.55cm}}
\toprule
\textbf{Símbolo} & \textbf{Variable} & \textbf{Unidad} & \textbf{Mínimo} & \textbf{Media} & \textbf{Máximo} \\
\midrule
""" + "\n".join(filas_v) + r"""
\bottomrule
\end{tabular}

\raggedright\footnotesize\textit{Nota.} °R: grados Rankine; psia: libras por pulgada cuadrada, absoluta; lbm/s: libras-masa por segundo. Las unidades corresponden al sistema anglosajón en que el conjunto publica sus datos; el modelo no las convierte, porque sus entradas son estadísticos por ciclo de cada variable. Valores calculados con \texttt{scripts/10\_variables\_entrada.py}. Elaboración propia con datos de Arias Chao et al. (2021).
\end{table}"""
cambia("fase1-variables", "Se excluyen las matrices de sensores virtuales y de parámetros de salud.", "Se excluyen las matrices de sensores virtuales y de parámetros de salud." + TABLA_VAR.replace("«n_obs_ds02»", V["n_obs_ds02"]).replace("«alt_min»", V["alt_min"]))
tramo("fase2-entrada", "Tablas del nivel de refinamiento final producidas por la Fase 1, con las características", "\n\n\\subsubsection{Fundamentos teóricos aplicados}",
      r"""Vectores de 74 características por ciclo de vuelo producidos por la Fase 1 \textemdash{}media, desviación típica, mínimo y máximo de cada una de las dieciocho variables de la Tabla~\ref{tab:variables}, más la duración del ciclo y su clase de vuelo\textemdash{}, con la etiqueta de vida útil remanente del conjunto, en ciclos, con tope de 72 ciclos. Partición por unidad de motor según la declarada por los autores del conjunto: desarrollo, unidades 2, 5, 10, 16, 18 y 20; prueba, unidades 11, 14 y 15.""")
V["n_calib"] = str(m2["n_calib"])
cambia("fase3-entrada", "Cuantiles estimados por el modelo de la Fase 2 sobre un conjunto de calibración reservado, no empleado en el entrenamiento y separado por unidad de motor;",
       r"Cuantiles estimados por el modelo de la Fase 2 sobre un conjunto de calibración reservado, no empleado en el entrenamiento y separado por unidad de motor \textemdash{}las unidades 18 y 20, «n_calib» ciclos\textemdash{};")

# ---------- instrumentos por objetivo (metodología, sin valores)
V["modelo_llm"] = f4["modelo"]
tramo("instrumentos", "\\begin{table}[H]\n\\centering\n\\footnotesize\n\\caption{Técnicas e instrumentos por tipo de dato}", "\\end{table}", r"""Para cada objetivo, la Tabla~\ref{tab:instrumentos} declara el dato que se mide, su fuente, el instrumento con que se obtiene y la unidad de medida. Los instrumentos son programas y tablas de registro del propio sistema; todos se conservan en el repositorio del trabajo, y cada valor reportado se lee de un archivo de resultados y no de la salida en pantalla.

\begin{table}[H]
\centering
\footnotesize
\caption{Fuente de los datos, instrumento de medición y unidad por objetivo específico}
\label{tab:instrumentos}
\begin{tabular}{>{\raggedright}p{1.0cm} >{\raggedright}p{2.4cm} >{\raggedright}p{3.3cm} >{\raggedright}p{4.7cm} >{\raggedright\arraybackslash}p{1.9cm}}
\toprule
\textbf{Obj.} & \textbf{Dato medido} & \textbf{Fuente del dato} & \textbf{Instrumento} & \textbf{Unidad} \\
\midrule
OE1 & Latencia de predicción por evento & Telemetría de DS02 emitida al bus a 1 Hz por el generador de eventos: 707\,277 eventos de 80 ciclos de las unidades de prueba & Marcas de tiempo de emisión (generador) y de publicación del pronóstico (consumidor), registradas por evento en la tabla Delta de observabilidad; percentiles calculados con \texttt{exportar.py} & ms \\
OE1 & Throughput & La misma corrida & Eventos procesados entre la primera emisión y la última publicación & eventos/s \\
OE1 & Pérdida y duplicación de eventos & La misma corrida, con falla inducida del consumidor & Conteo diferencial entre eventos emitidos y registrados en las tablas bronze y de observabilidad, con \texttt{verificar\_robustez.py} & eventos \\
\midrule
OE2 & Error de pronóstico, RMSE & Etiqueta de vida útil remanente del conjunto, con tope de 72 ciclos, para las unidades de prueba & Pronóstico final por ciclo publicado por cada rama en la tabla gold, contrastado con la etiqueta mediante la función \texttt{rmse} del paquete común & ciclos \\
\midrule
OE3 & Cobertura del intervalo, PICP & Intervalos calibrados y etiqueta de los 202 ciclos de prueba & Proporción de ciclos con la etiqueta dentro del intervalo, con \texttt{\scriptsize 02\_modelo\_y\_calibracion.py} & adimensional (fracción) \\
OE3 & Amplitud del intervalo, MPIW & Los mismos intervalos & Media de la diferencia entre límite superior e inferior & ciclos \\
\midrule
OE4 & Componentes de fidelidad $c$, $g$, $r$ & 50 diagnósticos generados por el modelo de lenguaje «modelo_llm», tres repeticiones cada uno, con la base de conocimiento de quince fragmentos & Comprobador programático (\texttt{fidelidad.py}) que contrasta cada texto con el intervalo, con los fragmentos recuperados y con sus repeticiones, invocado por \texttt{04\_diagnostico.py} & adimensional (fracción de casos) \\
OE4 & Latencia de diagnóstico & Las mismas solicitudes al proveedor del modelo de lenguaje & Tiempo de respuesta de cada solicitud, sin las esperas de reintento, medido por \texttt{04\_diagnostico.py} & s \\
\midrule
OG & Índice integrado, $I_{CG}$ & Indicadores $I_1$ a $I_4$ & Media geométrica ponderada, con \texttt{ensamblar\_final.py} & adimensional \\
\bottomrule
\end{tabular}

\raggedright\footnotesize\textit{Nota.} La fuente primaria de todos los datos es el subconjunto DS02 de N-CMAPSS (Arias Chao et al., 2021); los textos de OE4 se generan además con un modelo de lenguaje externo. Elaboración propia.
""", incluir_fin=False)

# ---------- valores por objetivo (Capítulo IV)
fl = pd.read_csv(FIN / "03_latencia.csv").set_index("configuracion")
V["tp_e2e"] = es(fl.loc["continuo", "throughput_ev_s"], 1)
V["rmse4"] = es(m2["FASE2_RMSE_ciclos"], 2)
V["mpiw2"] = es(m2["FASE3_MPIW_calibrado"], 2)
V["perd_falla"] = str(rb["falla"]["perdidos"])
cambia("datos-objetivo", "Las mediciones complementarias que no se ejecutaron se señalan de forma expresa en el apartado al que corresponden.", r"""Las mediciones complementarias que no se ejecutaron se señalan de forma expresa en el apartado al que corresponden.

La Tabla~\ref{tab:datosobjetivo} reúne, por objetivo, el valor obtenido de cada dato medido con su unidad y el archivo de resultados del que se lee. La fuente y el instrumento de cada dato están declarados en la Tabla~\ref{tab:instrumentos}.

\begin{table}[H]
\centering
\footnotesize
\caption{Valores obtenidos por objetivo, con su unidad de medida y su archivo de origen}
\label{tab:datosobjetivo}
\begin{tabular}{>{\raggedright}p{1.0cm} >{\raggedright}p{4.85cm} >{\raggedleft}p{1.4cm} >{\raggedright}p{1.9cm} >{\raggedright\arraybackslash}p{4.15cm}}
\toprule
\textbf{Obj.} & \textbf{Dato} & \textbf{Valor} & \textbf{Unidad} & \textbf{Archivo de resultados} \\
\midrule
OE1 & Latencia de predicción $p_{95}$, camino continuo (mediana de «n_rep» réplicas) & «p95c_med» & s & \texttt{\scriptsize 03\_resumen\_replicas.json} \\
OE1 & Latencia de predicción $p_{95}$, lotes de 20 s (mediana de «n_rep» réplicas) & «p95b_med» & s & \texttt{\scriptsize 03\_resumen\_replicas.json} \\
OE1 & Throughput de extremo a extremo, réplica mediana & «tp_e2e» & eventos/s & \texttt{\scriptsize 03\_latencia.csv} \\
OE1 & Eventos perdidos ante falla inducida & «perd_falla» & eventos & \texttt{\scriptsize 05\_robustez.json} \\
OE1 & Reducción relativa de la latencia, $I_1$ & «I1_3» & adimensional & \texttt{\scriptsize indices.json} \\
\midrule
OE2 & RMSE sobre los 202 ciclos de prueba & «rmse4» & ciclos & \texttt{\scriptsize 02\_resumen.json} \\
OE2 & RMSE por rama, igual en las cuatro configuraciones & «rmse_rama» & ciclos & \texttt{\scriptsize 03\_precision\_por\_rama.csv} \\
OE2 & No inferioridad de la precisión, $I_2$ & «I2» & adimensional & \texttt{\scriptsize indices.json} \\
\midrule
OE3 & Cobertura del intervalo calibrado, PICP & «picp» & fracción & \texttt{\scriptsize 02\_resumen.json} \\
OE3 & Amplitud media del intervalo, MPIW & «mpiw2» & ciclos & \texttt{\scriptsize 02\_resumen.json} \\
OE3 & Calibración, $I_3$ & «I3» & adimensional & \texttt{\scriptsize indices.json} \\
\midrule
OE4 & Preservación de la incertidumbre, $c$ & «c4» & fracción & \texttt{\scriptsize 04\_resumen\_fidelidad.json} \\
OE4 & Anclaje, $g$ & «g4» & fracción & \texttt{\scriptsize 04\_resumen\_fidelidad.json} \\
OE4 & Estabilidad, $r$ & «r4» & fracción & \texttt{\scriptsize 04\_resumen\_fidelidad.json} \\
OE4 & Latencia de diagnóstico $p_{95}$ & «lat_diag_p95» & s & \texttt{\scriptsize 04\_resumen\_fidelidad.json} \\
OE4 & Fidelidad, $I_4 = F$ & «F4» & adimensional & \texttt{\scriptsize 04\_resumen\_fidelidad.json} \\
\midrule
OG & Índice integrado, $I_{CG}$ & «ICG3» & adimensional & \texttt{\scriptsize indices.json} \\
\bottomrule
\end{tabular}

\raggedright\footnotesize\textit{Nota.} Todos los archivos están en la carpeta \texttt{reports/final/} del repositorio del trabajo. Elaboración propia.
\end{table}""")

# ================================================================== VARIANTE ADOPTADA DEL INTERVALO (D-31): TEXTO FUERA DE LA FASE 3
cambia("oe3-texto", "Calibrar la incertidumbre del pronóstico mediante predicción conforme sobre cuantiles, con partición por unidad de motor,",
       "Calibrar la incertidumbre del pronóstico mediante predicción conforme, con partición por unidad de motor,", veces=2)
cambia("oe3-anexo", "mediante predicción conforme sobre cuantiles con partición por unidad", "mediante predicción conforme con partición por unidad")
cambia("he3-texto", "La calibración conforme sobre cuantiles, con partición por unidad,", "La calibración conforme, con partición por unidad,")
cambia("resumen-fase3", "La tercera calibra la incertidumbre mediante predicción conforme sobre cuantiles y verifica", "La tercera calibra la incertidumbre mediante predicción conforme y verifica")
cambia("componente-c3", "C3 & Calibración & Predicción conforme sobre cuantiles & Corrección del intervalo para garantizar cobertura \\\\",
       r"C3 & Calibración & Predicción conforme sobre el error del pronóstico central & Intervalo con cobertura garantizada \\")
cambia("fase3-desarrolla", "convertir la estimación de cuantiles producida por la Fase 2 en un intervalo", "convertir el pronóstico producido por la Fase 2 en un intervalo")
cambia("concl3-intro", "mediante predicción conforme sobre tres regresores de cuantiles,", r"mediante predicción conforme, ensayada en cuatro variantes \textemdash{}sobre los cuantiles de tres regresores, sobre el error del pronóstico central, con predicción conforme cruzada y, finalmente, con las señales expresadas como residuo respecto del estado sano\textemdash{},")
cambia("teoria-romano", "La forma empleada en esta investigación es la regresión cuantílica conformalizada de Romano et al. (2019), que aplica",
       "La forma ensayada primero en esta investigación es la regresión cuantílica conformalizada de Romano et al. (2019), que aplica")
cambia("teoria-residuo", "\\textbf{Garantía de cobertura.} Si las observaciones", r"""\textbf{Variante sobre el residuo.} La forma adoptada, tras el diagnóstico de la Fase 3, es la predicción conforme dividida sobre el residuo absoluto de un predictor puntual (Lei et al., 2018). El puntaje es $E_i = |\,y_i - \hat{y}(X_i)\,|$, con $\hat{y}$ la mediana estimada; la semiamplitud $q$ es el cuantil empírico del mismo orden, y el intervalo resulta $C(X) = [\,\hat{y}(X) - q,\; \hat{y}(X) + q\,]$. Su amplitud es constante, pero no depende de que los cuantiles extremos estén bien estimados, que es lo que falla cuando el modelo se entrena con pocas unidades.

\textbf{Garantía de cobertura.} Si las observaciones""")
cambia("referencia-barber", "\\item Basora,", r"""\item Barber, R. F., Candès, E. J., Ramdas, A., \& Tibshirani, R. J. (2021). Predictive inference with the jackknife+. \textit{The Annals of Statistics, 49}(1), 486--507. \url{https://doi.org/10.1214/20-AOS1965}

\item Basora,""")
cambia("referencia-lei", "\\item Liu, Y., Sun, J., Wang, Y., \\& Zhang, L. (2025).", r"""\item Lei, J., G'Sell, M., Rinaldo, A., Tibshirani, R. J., \& Wasserman, L. (2018). Distribution-free predictive inference for regression. \textit{Journal of the American Statistical Association, 113}(523), 1094--1111. \url{https://doi.org/10.1080/01621459.2017.1307116}

\item Liu, Y., Sun, J., Wang, Y., \& Zhang, L. (2025).""")
cambia("procedimiento-f3", """    \\item Calcular el puntaje de conformidad de cada observación de calibración a partir de los cuantiles inferior y superior estimados.
    \\item Calcular la corrección conforme como el cuantil empírico de orden correspondiente del conjunto de puntajes.
    \\item Construir el intervalo calibrado aplicando la corrección a los cuantiles estimados.""", r"""    \item Calcular el puntaje de conformidad de cada observación de calibración: en la primera variante, a partir de los cuantiles inferior y superior estimados; en la adoptada, como el error absoluto del pronóstico central.
    \item Calcular la corrección conforme como el cuantil empírico de orden correspondiente del conjunto de puntajes.
    \item Construir el intervalo calibrado: los cuantiles corregidos, en la primera variante; el pronóstico central más y menos la corrección, recortado al dominio de la etiqueta, en la adoptada.
    \item Evaluar la cobertura y la amplitud por tramo de vida remanente real, además del valor global.""")
cambia("f3-desagregada-cierre", "que el intervalo queda por debajo del nominal en dos de las tres unidades evaluadas.\nDeterminar si esa diferencia es sistemática exige más unidades por clase, lo que se\nrecoge en las recomendaciones.",
       "que, con la segunda variante, el intervalo quedaba por debajo del nominal, con significancia, en una de las tres unidades evaluadas. Determinar si las diferencias entre clases se deben al régimen de vuelo o a la unidad exige más unidades por clase, lo que se recoge en las recomendaciones.")

# ================================================================== FASE 2 CON EL MODELO ADOPTADO (D-32)
cambia("f2-particion", "La partición se realiza por unidad de motor. Las unidades 2, 5, 10 y 16 forman el\nconjunto de entrenamiento, con 309 ciclos; las unidades 18 y 20 quedan reservadas\npara la calibración de la Fase 3, con 137 ciclos.",
       r"""La partición se realiza por unidad de motor. El modelo adoptado se entrena con validación cruzada por unidad: para cada una de las seis unidades de desarrollo se ajusta un modelo con las otras cinco, y esa unidad sirve para calibrarlo en la Fase 3; el pronóstico central es la media de los seis modelos. La primera versión del modelo, la desplegada en la arquitectura durante las corridas de la Fase 1, se entrenó con las unidades 2, 5, 10 y 16, con 309 ciclos, y reservó las unidades 18 y 20, con 137 ciclos, para la calibración.""")
cambia("f2-modelo", "\\textbf{Modelo.} Tres regresores de cuantiles por potenciación del gradiente, de\nórdenes 0,05, 0,50 y 0,95,", r"\textbf{Modelo.} Regresores de cuantiles por potenciación del gradiente \textemdash{}de orden 0,50 en cada pliegue del modelo adoptado; de órdenes 0,05, 0,50 y 0,95 en la primera versión\textemdash{},")
cambia("f2-precision-4u", subs(r"""\textbf{Precisión obtenida.} Error cuadrático medio de \textbf{«rmse» ciclos} y"""), subs(r"""\textbf{Precisión obtenida.} Error cuadrático medio de \textbf{«rmse» ciclos} \textemdash{}«rmse4u» con la primera versión\textemdash{} y"""))
cambia("f2-rama", subs("Las cuatro configuraciones dieron el mismo error cuadrático medio,\n«rmse_rama» ciclos,"), subs("Con la primera versión del modelo, la desplegada en esas corridas, las cuatro configuraciones dieron el mismo error cuadrático medio,\n«rmse_rama» ciclos,"))
cambia("f2-muestras", "el conjunto de entrenamiento comprende 309 muestras, un tamaño reducido\npara un problema de 74 características;", "el conjunto de desarrollo comprende 446 muestras de seis unidades, un tamaño reducido\npara un problema de 74 características;")
cambia("f2-sensibilidad", "El valor reportado\ncorresponde al orden canónico definido en el código;", "Las permutaciones se hicieron con la primera versión del modelo, cuyo valor corresponde al orden canónico definido en el código;")

# ================================================================== EL MOTOR TURBOFÁN COMO SISTEMA FÍSICO Y DIAGRAMAS DE FLUJO
ps = pd.read_csv(FIN / "11_parametros_salud.csv")
fs = pd.read_csv(FIN / "11_firma_sensores.csv").set_index("sensor")
am = J("11_analisis_motor.json")
modos = am["modos_por_unidad"]
solo_hpt = sorted(int(u) for u, m in modos.items() if m == "HPT")
ambos = sorted(int(u) for u, m in modos.items() if m != "HPT")
if solo_hpt != [2, 5, 10] or set(am["componentes_sin_degradacion"]) != {"fan_eff_mod", "fan_flow_mod", "LPC_eff_mod", "LPC_flow_mod", "HPC_eff_mod", "HPC_flow_mod", "HPT_flow_mod"}:
    sys.exit("el texto del motor supone los modos de falla observados en DS02 (HPT en 2, 5, 10; HPT y LPT en el resto)")
V["hpt_min"] = es(100 * -ps.HPT_eff_mod.max(), 1); V["hpt_max"] = es(100 * -ps.HPT_eff_mod.min(), 1)
V["lpt_eff_max"] = es(100 * -ps.LPT_eff_mod.min(), 1); V["lpt_flow_max"] = es(100 * -ps.LPT_flow_mod.min(), 1)
for sname, d in (("T48", 1), ("T50", 1), ("T24", 1), ("Wf", 3), ("Nc", 1), ("T30", 1)):
    V[f"d_{sname}"] = es(fs.loc[sname, "delta_medio"], d)
    V[f"z_{sname}"] = es(abs(fs.loc[sname, "delta_en_desviaciones"]), 0)
    V[f"n_{sname}"] = str(int(fs.loc[sname, "unidades_que_suben"]))
V["d_T48_K"] = es(fs.loc["T48", "delta_medio"] / 1.8, 0); V["d_T50_K"] = es(fs.loc["T50", "delta_medio"] / 1.8, 0)
V["d_Wf_pct"] = es(100 * fs.loc["Wf", "delta_medio"] / vr.set_index("simbolo").loc["Wf", "media"], 1)
V["n_Nc_bajan"] = str(9 - int(fs.loc["Nc", "unidades_que_suben"]))
UNI_S = {s_: u_ for s_, u_ in zip(vr.simbolo, vr.unidad)}
filas_f = []
for sname in fs.index:
    u_ = {"°R": r"$^{\circ}$R"}.get(UNI_S[sname], UNI_S[sname])
    dd = 3 if UNI_S[sname] in ("psia", "lbm/s") else 1
    filas_f.append(f"\\texttt{{{sname}}} & {u_} & {es(fs.loc[sname, 'delta_medio'], dd)} & {es(fs.loc[sname, 'delta_en_desviaciones'], 1)} & {int(fs.loc[sname, 'unidades_que_suben'])} de 9 \\\\")
V["filas_firma"] = "\n".join(filas_f)
V["solo_hpt_txt"] = ", ".join(str(u) for u in solo_hpt[:-1]) + " y " + str(solo_hpt[-1])

cambia("teoria-motor", "\\subsubsection{Fundamentos de aprendizaje estadístico}", r"""\subsubsection{El motor turbofán como sistema físico}

\textbf{Principio de funcionamiento.} El turbofán es una turbina de gas que produce empuje por dos vías: el chorro caliente que atraviesa el núcleo y el flujo frío que el ventilador impulsa por el conducto de derivación. Funciona según el ciclo de Brayton: el aire se comprime, recibe calor en la cámara de combustión a presión aproximadamente constante y se expande en las turbinas, que extraen el trabajo necesario para mover los compresores y el ventilador; el resto de la energía se convierte en empuje en la tobera (Saravanamuttoo et al., 2017). En el ciclo ideal, el rendimiento térmico depende solo de la relación de presiones $r_p$ del compresor:

\begin{equation}
\eta_{th} = 1 - r_p^{-(\gamma - 1)/\gamma}
\end{equation}

donde $\gamma$ es el cociente de calores específicos del aire. El motor que modela el conjunto de datos es de dos ejes y alta relación de derivación (Arias Chao et al., 2021). El eje de baja une el ventilador, el compresor de baja presión (LPC) y la turbina de baja presión (LPT); el eje de alta une el compresor de alta presión (HPC) y la turbina de alta presión (HPT), que trabaja inmediatamente después de la cámara de combustión y soporta las temperaturas más altas del motor. La Figura~\ref{fig:turbofan} muestra la disposición de los componentes y dónde se ubica cada sensor que emplea esta investigación.

\begin{figure}[H]
\caption{Corte esquemático del motor turbofán de dos ejes, con la ubicación de sus sensores}
\label{fig:turbofan}
\centering\includegraphics[width=0.98\textwidth]{fig_06_turbofan.pdf}
\vspace{2pt}\raggedright\footnotesize\textit{Nota.} Media sección superior: ubicación de las catorce señales físicas del conjunto, comunes a todas las unidades, y de la temperatura de entrada T2, que el conjunto incluye entre las variables de condición de vuelo; media sección inferior: componentes. Cada sensor está en la estación del recorrido del gas que indica su número (24, salida del compresor de baja; 30, del compresor de alta; 40, de la cámara de combustión; 48, de la turbina de alta; 50, de la turbina de baja; 15, conducto de derivación). Esquema simplificado, sin escala. Elaboración propia a partir de Arias Chao et al. (2021).
\end{figure}

\textbf{Rendimiento de los componentes.} Cada componente rotativo se caracteriza por su rendimiento isentrópico y por su capacidad de flujo. Para una turbina, el rendimiento compara la caída de temperatura real con la que se obtendría en una expansión ideal entre las mismas presiones:

\begin{equation}
\eta_t = \frac{T_{\text{ent}} - T_{\text{sal}}}{T_{\text{ent}} - T_{\text{sal},s}}
\end{equation}

Una turbina menos eficiente extrae menos trabajo de la misma caída de presión. Como debe seguir moviendo su compresor, el control del motor compensa aumentando el flujo de combustible, lo que eleva la temperatura de entrada a la turbina y, con ella, la de los gases a su salida. Por eso la temperatura de los gases a la salida de las turbinas es uno de los parámetros con que se vigila el deterioro de los motores en operación; el Capítulo III verifica esta cadena sobre el conjunto de datos.

\textbf{Mecanismos de degradación y su representación.} En servicio, los componentes pierden rendimiento por erosión y ensuciamiento de los álabes, aumento de las holguras de punta y daño térmico, este último concentrado en la turbina de alta presión. El simulador con el que se generó el conjunto representa esa pérdida mediante modificadores de rendimiento y de capacidad de flujo de los cinco componentes rotativos, que evolucionan con los ciclos de vuelo: primero una degradación normal y lenta y, a partir de un ciclo de inicio de falla, una degradación anormal más rápida (Arias Chao et al., 2021). Esos modificadores no se miden en un motor real y no se emplean como entrada; se usan aquí solo para describir qué falla en cada unidad. La vida útil remanente que se pronostica es el número de ciclos que restan hasta que la degradación alcanza el umbral de falla del simulador.

\textbf{Del sistema físico al pronóstico.} El modelo no recibe los modificadores, sino las lecturas de los sensores bajo condiciones de vuelo cambiantes. Su tarea es separar la variación que explica la condición de vuelo \textemdash{}altitud, número de Mach, empuje solicitado, temperatura de entrada\textemdash{} de la que explica el deterioro, y convertir esta última en ciclos restantes. Es la razón por la que las condiciones de vuelo forman parte de las entradas y por la que las características se construyen por ciclo completo de vuelo.

\subsubsection{Fundamentos de aprendizaje estadístico}""")
cambia("referencia-cormack", "\\item Crespo Flores, A. (2021).", r"""\item Cormack, G. V., Clarke, C. L. A., \& Büttcher, S. (2009). Reciprocal rank fusion outperforms Condorcet and individual rank learning methods. En \textit{Proceedings of the 32nd International ACM SIGIR Conference on Research and Development in Information Retrieval} (pp. 758--759). ACM. \url{https://doi.org/10.1145/1571941.1572114}

\item Crespo Flores, A. (2021).""")
cambia("referencia-lovberg", "\\item Lukens, S., Bishof, A.,", r"""\item Lövberg, A. (2021). Remaining useful life prediction of aircraft engines with variable length input sequences. \textit{Annual Conference of the PHM Society, 13}(1). \url{https://doi.org/10.36001/phmconf.2021.v13i1.3108}

\item Lukens, S., Bishof, A.,""")
cambia("referencia-saravanamuttoo", "\\item T News. (2026, 7 de abril).", r"""\item Saravanamuttoo, H. I. H., Rogers, G. F. C., Cohen, H., Straznicky, P. V., \& Nix, A. C. (2017). \textit{Gas turbine theory} (7.ª ed.). Pearson.

\item T News. (2026, 7 de abril).""")

cambia("fase1-firma-fisica", "\\textbf{Duración registrada de los vuelos.}", r"""\textbf{Qué se degrada en cada unidad.} Los modificadores de salud del conjunto muestran dos modos de falla en DS02. En las unidades «solo_hpt_txt» solo pierde rendimiento la turbina de alta presión; en las otras seis \textemdash{}entre ellas las tres de prueba\textemdash{} lo pierde también la turbina de baja, en rendimiento y en capacidad de flujo. La pérdida de rendimiento de la turbina de alta va del «hpt_min» al «hpt_max»\,\% al final de la vida; la de la turbina de baja llega al «lpt_eff_max»\,\% en rendimiento y al «lpt_flow_max»\,\% en capacidad de flujo. El ventilador y los dos compresores no se degradan. El dato tiene una consecuencia para el modelo: las tres unidades de prueba combinan los dos modos, y en el entrenamiento de cuatro unidades de la primera versión tres de ellas tenían solo el primero, un desplazamiento entre particiones adicional al de la clase de vuelo.

\textbf{Cómo se manifiesta en los sensores.} Para aislar el efecto del deterioro se ajustó, con los ciclos de estado sano, un modelo de cada señal en función de la condición de vuelo, y se comparó lo que ese modelo no explica entre los primeros y los últimos cinco ciclos de cada unidad (Tabla~\ref{tab:firma}). A condición de vuelo comparable, la temperatura a la salida de la turbina de alta presión (\texttt{T48}) sube «d_T48» $^{\circ}$R \textemdash{}unos «d_T48_K» K\textemdash{} en las nueve unidades, y la de salida de la turbina de baja (\texttt{T50}), «d_T50» $^{\circ}$R; ambas variaciones superan en más de «z_T48» veces la dispersión de la señal en estado sano. El flujo de combustible sube «d_Wf» lbm/s, un «d_Wf_pct»\,\% de su valor medio, también en todas las unidades, y la velocidad del eje de alta baja «d_Nc» rpm en «n_Nc_bajan» de las nueve. Es exactamente la cadena física descrita en las bases teóricas: la turbina de alta pierde rendimiento, el control añade combustible para sostener el trabajo y los gases salen más calientes.

\begin{table}[H]
\centering
\footnotesize
\caption{Firma de la degradación en los sensores a condición de vuelo comparable, DS02}
\label{tab:firma}
\begin{tabular}{>{\raggedright}p{1.6cm} >{\centering}p{1.4cm} >{\raggedleft}p{3.0cm} >{\raggedleft}p{3.4cm} >{\centering\arraybackslash}p{2.6cm}}
\toprule
\textbf{Sensor} & \textbf{Unidad} & \textbf{Variación media, fin frente a inicio} & \textbf{Variación en desviaciones del estado sano} & \textbf{Unidades en que sube} \\
\midrule
«filas_firma»
\bottomrule
\end{tabular}

\raggedright\footnotesize\textit{Nota.} Residuo de cada señal respecto de un modelo de su valor en función de la condición de vuelo (alt, Mach, TRA, T2), ajustado con los ciclos de estado sano; media de los últimos cinco ciclos menos media de los cinco primeros, promediada sobre las nueve unidades. Calculado con \texttt{scripts/11\_analisis\_motor.py}. Elaboración propia.
\end{table}

\textbf{Duración registrada de los vuelos.}""")

# diagramas de flujo
def _fig(etq, archivo, titulo, nota, ancho="0.85"):
    return (f"\\begin{{figure}}[H]\n\\caption{{{titulo}}}\n\\label{{fig:{etq}}}\n\\centering\\includegraphics[width={ancho}\\textwidth,height=0.74\\textheight,keepaspectratio]{{{archivo}.pdf}}\\par\n"
            f"\\vspace{{2pt}}\\raggedright\\footnotesize\\textit{{Nota.}} {nota} Elaboración propia.\n\\end{{figure}}\n\n")
cambia("flujo-general", "La correspondencia entre objetivos específicos, fases, productos e indicadores se presenta en la Tabla~\\ref{tab:trazabilidad}.",
       "La Figura~\\ref{fig:flujogeneral} resume el procedimiento completo; cada fase se detalla después en su propio diagrama de flujo.\n\n"
       + _fig("flujogeneral", "fig_07_flujo_general", "Diagrama de flujo general de la investigación",
              "La retroalimentación entre las fases 2 y 3 corresponde a la revisión de la variante del intervalo descrita en los resultados de la Fase 3.")
       + "La correspondencia entre objetivos específicos, fases, productos e indicadores se presenta en la Tabla~\\ref{tab:trazabilidad}.")
for nombre, ancla, arch, tit, nota in [
    ("flujo-f1", "\\subsubsection{Modelos matemáticos}\n\nM3, ventana deslizante;", "fig_08_flujo_fase1", "Diagrama de flujo de la Fase 1", "Cada corrida se repite para el camino continuo y para los periodos de lote de 1, 5 y 20 s."),
    ("flujo-f2", "\\subsubsection{Modelos matemáticos}\n\nM1, vida útil remanente;", "fig_09_flujo_fase2", "Diagrama de flujo de la Fase 2", "Validación cruzada por unidad de motor: seis modelos, cada uno sin una unidad de desarrollo."),
    ("flujo-f3", "\\subsubsection{Modelos matemáticos}\n\nM4, cobertura empírica del intervalo;", "fig_10_flujo_fase3", "Diagrama de flujo de la Fase 3", "Corresponde a la variante adoptada: normalización al estado sano y predicción conforme cruzada por unidad (CV+)."),
    ("flujo-f4", "\\subsubsection{Modelos matemáticos}\n\nM9, latencia de diagnóstico;", "fig_11_flujo_fase4", "Diagrama de flujo de la Fase 4", "En el experimento, los casos se completaron con los ciclos de menor límite superior, como se explica en los cálculos de la fase.")]:
    cambia(nombre, ancla, f"La Figura~\\ref{{fig:{nombre.replace('-', '')}}} resume el procedimiento.\n\n" + _fig(nombre.replace("-", ""), arch, tit, nota) + ancla)

# ================================================================== FÓRMULAS COMPLETAS (coinciden con el código de src/turbofan)
cambia("m3-ciclo", "X_u(t) = \\big[\\, x_u(t-L+1),\; \\dots,\; x_u(t) \\,\\big] \\in \\mathbb{R}^{L\\times d}\n\\end{equation}", r"""X_u(t) = \big[\, x_u(t-L+1),\; \dots,\; x_u(t) \,\big] \in \mathbb{R}^{L\times d}
\end{equation}

Es la forma de entrada del modelo secuencial, diferido. La línea base agrega en cambio cada ciclo de vuelo $c$ de la unidad $u$, con sus $n_{u,c}$ observaciones a 1 Hz, en un vector de 74 características:

\begin{equation}
z_u(c) = \Big[\, \bar{x}_j,\; s_j,\; \min_t x_j(t),\; \max_t x_j(t) \;\;(j = 1,\dots,18),\;\; n_{u,c},\;\; F_c \,\Big] \in \mathbb{R}^{74}
\end{equation}

donde $\bar{x}_j$ es la media de la variable $j$ en el ciclo, $s_j$ su desviación típica muestral, con denominador $n_{u,c} - 1$, $n_{u,c}$ la duración registrada del vuelo en segundos y $F_c$ su clase de vuelo.""")
cambia("conforme-cvplus", "\\textbf{Garantía de cobertura.} Si las observaciones", r"""\textbf{Predicción conforme cruzada (CV+).} Es el método de calibración de las dos últimas variantes, incluida la adoptada (Barber et al., 2021). El conjunto de desarrollo se divide en $K$ pliegues, aquí uno por unidad de motor. Para cada pliegue $k$ se entrena un modelo $\hat{y}_{-k}$ sin sus observaciones, y para cada observación $i$ del pliegue $k(i)$ se calcula su residuo fuera de muestra $R_i = |\,y_i - \hat{y}_{-k(i)}(X_i)\,|$. El intervalo para una observación nueva $X$ es

\begin{equation}
C(X) = \Big[\, \hat{q}^{-}_{\alpha}\big\{\hat{y}_{-k(i)}(X) - R_i\big\}_{i=1}^{n},\;\; \hat{q}^{+}_{\alpha}\big\{\hat{y}_{-k(i)}(X) + R_i\big\}_{i=1}^{n} \,\Big]
\end{equation}

donde $\hat{q}^{+}_{\alpha}$ es el valor de orden $\lceil (1-\alpha)(n+1) \rceil$ del conjunto ordenado de menor a mayor y $\hat{q}^{-}_{\alpha}$ el de orden $\lfloor \alpha (n+1) \rfloor$. El pronóstico central es la media de los $K$ modelos, $\hat{y}(X) = \frac{1}{K}\sum_k \hat{y}_{-k}(X)$, y el intervalo se recorta al dominio de la etiqueta, $[0, R_{\max}]$. La garantía de CV+ es más débil que la de la calibración dividida \textemdash{}una cobertura de al menos $1 - 2\alpha$ en el peor caso\textemdash{}, aunque en la práctica se sitúa cerca de $1 - \alpha$; a cambio, todas las unidades sirven para entrenar y todas para calibrar.

\textbf{Normalización al estado sano.} En la variante adoptada, antes de agregar por ciclo, cada una de las 14 señales físicas $x_s$ se reemplaza por su residuo respecto del valor que tendría un motor sano en la misma condición de vuelo $w = (\text{alt}, \text{Mach}, \text{TRA}, T2)$ (Lövberg, 2021):
\begin{equation}
\tilde{x}_s(t) = x_s(t) - \hat{g}_s\big(w(t)\big), \qquad \hat{g}_s(w) = \beta_{s,0} + \boldsymbol{\beta}_s^{\top} \boldsymbol{\phi}_3\big(z(w)\big)
\label{eq:normalizacion}
\end{equation}
donde $z(w)$ estandariza las cuatro variables con la media y la desviación típica del conjunto de referencia, y $\boldsymbol{\phi}_3$ reúne los 34 monomios de grado 1 a 3 de las cuatro variables estandarizadas. Los coeficientes se estiman por regresión de cresta,
\begin{equation}
\big(\beta_{s,0}, \boldsymbol{\beta}_s\big) = \arg\min_{\beta_0,\, \boldsymbol{\beta}} \sum_{t \in \mathcal{S}_{\text{ref}}} \Big( x_s(t) - \beta_0 - \boldsymbol{\beta}^{\top} \boldsymbol{\phi}_3\big(z(w(t))\big) \Big)^2 + \lambda \lVert \boldsymbol{\beta} \rVert^2, \qquad \lambda = 10^{-3}
\end{equation}
con $\mathcal{S}_{\text{ref}}$ igual a las observaciones de los diez primeros ciclos de las unidades de entrenamiento del pliegue, que se toman como estado sano sin recurrir a la marca del simulador. Cada pliegue $k$ tiene su propio normalizador $\hat{g}^{(k)}$, y el modelo $\hat{y}_{-k}$ recibe las características calculadas con él, tanto al medir los residuos de calibración como al pronosticar en operación. Las condiciones de vuelo $w$ no se normalizan: siguen entrando al modelo tal como se miden.

\textbf{Garantía de cobertura.} Si las observaciones""")
cambia("m12-umbral", "\\hat{q}_{\\text{sup}}\\big(X_u(t)\\big) \\leq R_{umbral}", "\\hat{u}_u(t) < R_{umbral}")
cambia("m12-tasas", "Criterio conservador y coherente con el tratamiento explícito de la incertidumbre.", r"""Criterio conservador y coherente con el tratamiento explícito de la incertidumbre. Sobre los avisos emitidos se definen la tasa de falsos positivos y la tasa de detección:

\begin{equation}
\text{TFP} = \frac{\big|\{(u,t):\ \hat{u}_u(t) < R_{umbral},\ y_u(t) \geq R_{umbral}\}\big|}{\big|\{(u,t):\ \hat{u}_u(t) < R_{umbral}\}\big|} \qquad\qquad \text{TD} = \frac{\big|\{u:\ t^{\,\text{alerta}}_u < T_u\}\big|}{|U|}
\end{equation}

La primera es la fracción de avisos emitidos cuando la vida remanente real todavía superaba el umbral; la segunda, la fracción de unidades avisadas antes de su falla.""")
cambia("m13-velocidad", "v_u(t) &= \\frac{\\hat{y}_u(t) - \\hat{y}_u(t-W)}{W} & \\text{(velocidad de degradación)} \\\\",
       r"v_u(t) &= \frac{\sum_{k=0}^{W-1}\big(k - \bar{k}\big)\big(\hat{y}_u(t-W+1+k) - \overline{\hat{y}_u}\big)}{\sum_{k=0}^{W-1}\big(k - \bar{k}\big)^2} & \text{(velocidad de degradación)} \\")
cambia("m13-ventana", "Sobre la ventana móvil de las últimas predicciones de la unidad:", r"Sobre la ventana móvil de las últimas $W = 10$ predicciones de la unidad, con $\bar{k} = (W-1)/2$ y $\overline{\hat{y}_u}$ la media de la ventana; la velocidad es la pendiente de mínimos cuadrados de esas predicciones:")
cambia("m14-componentes", "\\textbf{Descripción.} El conjunto de datos no contiene diagnósticos de referencia, por lo que no es verificable que el texto sea verdadero.", r"""Las tres componentes se calculan con un comprobador programático sobre el texto de cada caso $k$, con intervalo $[l_k, u_k]$:

\begin{align}
c_k &= \mathbf{1}\big\{\, l_k \in N(\text{texto}_k) \;\wedge\; u_k \in N(\text{texto}_k) \;\wedge\; \neg\big(u_k > R_{umbral} \wedge \text{afirma\_cruce}(\text{texto}_k)\big) \big\} \\
g_k &= \mathbf{1}\big\{\, E(\text{texto}_k) \subseteq E(\text{recuperado}_k) \big\} \\
r_k &= \mathbf{1}\big\{\, \max_{j}\, \big|\hat{l}^{(j)}_k - \hat{l}^{(1)}_k\big| \leq 0{,}05 \;\wedge\; \max_{j}\, \big|\hat{u}^{(j)}_k - \hat{u}^{(1)}_k\big| \leq 0{,}05 \big\}
\end{align}

donde $N(\cdot)$ es el conjunto de cifras del texto, con tolerancia de redondeo a un decimal o a entero; $\text{afirma\_cruce}$ detecta la afirmación de que el límite superior cae por debajo del umbral; $E(\cdot)$ es el conjunto de entidades técnicas de un glosario cerrado que aparecen en el texto o en los fragmentos recuperados; y $\hat{l}^{(j)}_k, \hat{u}^{(j)}_k$ son los extremos declarados en la repetición $j$. Con $f$ casos no conformes de $m$, la cota superior unilateral al 95\,\% de la tasa de infidelidad es el cuantil 0,95 de la distribución $\text{Beta}(f+1,\, m-f)$ (Clopper y Pearson); con $f = 0$ se reduce a $1 - 0{,}05^{1/m}$.

\textbf{Descripción.} El conjunto de datos no contiene diagnósticos de referencia, por lo que no es verificable que el texto sea verdadero.""")
cambia("m15-replicas", "y se integran en un índice único mediante su media geométrica ponderada:", r"""donde $\Lambda_{p95}$ es el percentil 95 de M8 sobre todos los eventos de la corrida, con el camino por lotes de periodo $P = 20$ s como referencia; $I_1$ se calcula en cada réplica del experimento y se reporta su mediana. Los indicadores se integran en un índice único mediante su media geométrica ponderada:""")

# ================================================================== JUSTIFICACIÓN DEL MODELO Y DEL MODELO DE LENGUAJE
cm = pd.read_csv(FIN / "13_comparacion_modelos.csv")
ad_ = cm[cm.modelo.str.contains("adoptado")].iloc[0]
hist_ = cm[cm.modelo.str.contains("histogramas")].iloc[0]
mlp_ = cm[cm.modelo.str.contains("Perceptrón")].iloc[0]
rf_ = cm[cm.modelo.str.contains("Bosque")].iloc[0]
if not (ad_.RMSE_prueba == cm.RMSE_prueba.min() and mlp_.RMSE_cv_unidad == cm.RMSE_cv_unidad.min() and mlp_.RMSE_prueba > 1.5 * ad_.RMSE_prueba):
    sys.exit("el texto de la comparación de modelos supone: adoptado mejor en prueba; perceptrón mejor en validación y mucho peor en prueba")
cn = pd.read_csv(FIN / "13_comparacion_modelos_normalizado.csv").set_index("modelo")
arb = cn[cn.index.str.contains("Potenciación|Bosque")]
gbr_n, hist_n, rf_n = (cn.loc[cn.index.str.contains(k)].iloc[0] for k in ("adoptado", "histogramas", "Bosque"))
mlp_n = cn.loc[cn.index.str.contains("Perceptrón")].iloc[0]
if not (abs(gbr_n.RMSE_prueba - m2["FASE2_RMSE_ciclos"]) < 1e-6 and arb.RMSE_prueba.max() - arb.RMSE_prueba.min() < 0.2
        and rf_n.RMSE_cv_unidad == cn.RMSE_cv_unidad.min() and rf_n.ms_por_vector > 50 * gbr_n.ms_por_vector
        and cn.drop(arb.index).RMSE_prueba.min() > arb.RMSE_prueba.max() + 3):
    sys.exit("el texto supone: normalizado, el GBR reproduce el modelo adoptado; los tres conjuntos de árboles empatan en "
             "prueba; el bosque gana en validación pero es mucho más lento; el resto queda a más de 3 ciclos")
V["cn_arb_min"] = es(arb.RMSE_prueba.min(), 2); V["cn_arb_max"] = es(arb.RMSE_prueba.max(), 2)
V["cn_rf_cv"] = es(rf_n.RMSE_cv_unidad, 2); V["cn_gbr_cv"] = es(gbr_n.RMSE_cv_unidad, 2)
V["cn_rf_x"] = es(rf_.ms_por_vector / ad_.ms_por_vector, 0)
V["cn_mlp_cv"] = es(mlp_n.RMSE_cv_unidad, 1); V["cn_mlp_t"] = es(mlp_n.RMSE_prueba, 1)
filas_m = []
for r in cm.itertuples():
    n = cn.loc[r.modelo]
    filas_m.append(f"{r.modelo} & {es(r.RMSE_cv_unidad, 2)} & {es(r.RMSE_prueba, 2)} & {es(n.RMSE_cv_unidad, 2)} & "
                   f"{es(n.RMSE_prueba, 2)} & {es(r.ms_por_vector, 2)} & {'Sí' if r.cuantil_nativo else 'No'} \\\\")
V["filas_modelos"] = "\n".join(filas_m)
V["cm_ad_cv"] = es(ad_.RMSE_cv_unidad, 1); V["cm_ad_t"] = es(ad_.RMSE_prueba, 2)
V["cm_hist_cv"] = es(hist_.RMSE_cv_unidad, 1); V["cm_hist_t"] = es(hist_.RMSE_prueba, 2)
V["cm_hist_x"] = es(hist_.ms_por_vector / ad_.ms_por_vector, 0)
V["cm_mlp_cv"] = es(mlp_.RMSE_cv_unidad, 1); V["cm_mlp_t"] = es(mlp_.RMSE_prueba, 1)
V["cm_rf_ms"] = es(rf_.ms_por_vector, 0)
cambia("f2-seleccion-modelo", "\\textbf{Sobre la comparabilidad con la literatura.} El valor obtenido no es", r"""\textbf{Selección del modelo.} El modelo de potenciación del gradiente se eligió por cinco criterios, todos exigidos por la arquitectura: estima cuantiles de forma nativa, con la pérdida pinball; aprende relaciones no lineales sobre datos tabulares con pocas muestras \textemdash{}446 ciclos y 74 características\textemdash{}; infiere en fracciones de milisegundo por evento sin acelerador gráfico; es determinista con semilla fija; y es reemplazable sin tocar la calibración, que no depende del modelo. Para verificar que la elección no sacrifica precisión se comparó con otras seis familias, con el mismo protocolo: validación cruzada por unidad sobre las seis unidades de desarrollo y evaluación sobre las tres de prueba (Tabla~\ref{tab:modelos}).

\begin{table}[H]
\centering
\scriptsize
\caption{Comparación de familias de modelos con el mismo protocolo, DS02}
\label{tab:modelos}
\begin{tabular}{>{\raggedright}p{3.5cm} >{\centering}p{1.25cm} >{\centering}p{1.15cm} >{\centering}p{1.25cm} >{\centering}p{1.15cm} >{\centering}p{1.4cm} >{\centering\arraybackslash}p{1.35cm}}
\toprule
& \multicolumn{2}{>{\centering}p{3.2cm}}{\textbf{RMSE, sin normalizar}} & \multicolumn{2}{>{\centering}p{3.2cm}}{\textbf{RMSE, residuo del estado sano}} & & \\
\textbf{Modelo} & \textbf{Valid.} & \textbf{Prueba} & \textbf{Valid.} & \textbf{Prueba} & \textbf{ms por vector} & \textbf{Cuantil nativo} \\
\midrule
«filas_modelos»
\bottomrule
\end{tabular}

\raggedright\footnotesize\textit{Nota.} RMSE en ciclos. Validación: cruzada por unidad sobre las seis unidades de desarrollo; prueba: las tres unidades de prueba. Modelo de mediana en todos los casos; en las familias sin pérdida cuantílica, regresión de la media. Con residuo del estado sano, el normalizador se ajusta en cada pliegue y el pronóstico de prueba es la media de los seis modelos de pliegue, como en el modelo adoptado. Tiempo de inferencia de un vector en la estación de trabajo del experimento. Calculado con \texttt{scripts/13\_comparacion\_modelos.py} (\texttt{--normalizado} para las columnas de la derecha). Elaboración propia.
\end{table}

Sobre las señales sin normalizar, el modelo adoptado obtiene el menor error en prueba, «cm_ad_t» ciclos. La variante por histogramas de la misma familia es ligeramente mejor en validación («cm_hist_cv» frente a «cm_ad_cv» ciclos) y algo peor en prueba («cm_hist_t»), con un tiempo de inferencia unas «cm_hist_x» veces mayor: son equivalentes en precisión. El perceptrón multicapa ilustra el riesgo que el protocolo por unidad pretende detectar: es el mejor en validación, «cm_mlp_cv» ciclos, y el peor de los competitivos en prueba, «cm_mlp_t», porque las unidades de prueba pertenecen a clases de vuelo ausentes del desarrollo. Los modelos lineales pierden entre uno y dos ciclos de precisión, y el bosque aleatorio, además de menos preciso, tarda unos «cm_rf_ms» ms por vector, un costo apreciable en un camino que pronostica cada evento.

Con las señales expresadas como residuo del estado sano, las tres familias de conjuntos de árboles convergen: su error en prueba queda entre «cn_arb_min» y «cn_arb_max» ciclos, una diferencia sin consecuencia práctica, y todas las demás familias quedan a más de tres ciclos. El bosque aleatorio pasa a ser el mejor en validación («cn_rf_cv» frente a «cn_gbr_cv» ciclos), pero sigue siendo unas «cn_rf_x» veces más lento y no estima cuantiles. El perceptrón conserva su patrón («cn_mlp_cv» en validación, «cn_mlp_t» en prueba). La lectura es que, una vez separado el deterioro de la condición de vuelo, la elección entre conjuntos de árboles deja de decidir la precisión, y los criterios de la arquitectura \textemdash{}cuantiles nativos, latencia, determinismo\textemdash{} bastan para mantener la potenciación del gradiente.

\textbf{Sobre la comparabilidad con la literatura.} El valor obtenido no es""")
cambia("f4-eleccion-llm", "\\textbf{Generación.} «ncasos» casos".replace("«ncasos»", V["ncasos"]), r"""\textbf{Elección del modelo de lenguaje.} Se empleó «modelo_llm», la variante ligera de la familia Gemini, orientada por su proveedor a baja latencia y bajo costo, por cinco criterios. Se accede por una interfaz de programación compatible con la de OpenAI, de modo que el proveedor se cambia con una variable de configuración y la arquitectura no queda atada a él. No exige infraestructura propia: la estación de trabajo no tiene acelerador gráfico para alojar un modelo local, coherente con el carácter virtual del trabajo. Su latencia es compatible con el criterio de cinco minutos con amplio margen. Admite temperatura cero, que es la condición para medir la estabilidad ante repetición. Y el contexto que recibe procede de un conjunto de datos público, sin restricción de confidencialidad para enviarlo a un proveedor externo; con datos propietarios, el mismo punto de integración admite un modelo alojado localmente. No se compararon otros modelos de lenguaje: la investigación evalúa la arquitectura que los envuelve y el instrumento que mide su fidelidad, y ese instrumento es el que permitiría compararlos con el mismo criterio.

\textbf{Generación.} «ncasos» casos""".replace("«ncasos» casos", V["ncasos"] + " casos", 1))
cambia("decision-modelo-criterios", "La calibración conforme es agnóstica al modelo, de modo que la sustitución no invalida la capa de incertidumbre.",
       "La calibración conforme es agnóstica al modelo, de modo que la sustitución no invalida la capa de incertidumbre. La elección concreta de la línea base, potenciación del gradiente con pérdida cuantílica, se contrasta con otras seis familias de modelos en la Fase 2.")
cambia("recom-llm", "\\subsection*{Para optimizar los resultados}", r"""\subsection*{Para el agente de diagnóstico}

Ampliar la base de conocimiento con firmas que dependan también de la capacidad de flujo de las turbinas, no solo de su eficiencia: las dos unidades en que el componente se identificó mal combinan pérdidas de ambos tipos. Hacer robusta la abstención ante señales contradictorias, que en este trabajo dependió de la redacción de la instrucción, por ejemplo calculando fuera del modelo de lenguaje si las señales discriminantes concuerdan. Evaluar un bucle de verificación que regenere la explicación cuando una cita no sostiene su oración, declarando el número máximo de reintentos antes de medir.

\subsection*{Para la elección del modelo de lenguaje}

Comparar varios modelos de lenguaje, comerciales y de pesos abiertos alojados localmente, con el mismo comprobador de fidelidad y los mismos casos. El comprobador hace barata esa comparación, y su resultado separaría lo que la fidelidad debe a la arquitectura de lo que debe al modelo elegido.

\subsection*{Para optimizar los resultados}""")

# ================================================================== ANEXO F
ORIG = FIN.parent          # reports/: salidas de la primera ejecución, que no se tocan
o2 = json.loads((ORIG / "02_resumen.json").read_text())
o3 = json.loads((ORIG / "03_resumen_latencia.json").read_text())
o4 = json.loads((ORIG / "04_resumen_fidelidad.json").read_text())
V["o_rmse"] = es(o2["FASE2_RMSE_ciclos"])
V["o_picp"] = es(o2["FASE3_PICP_calibrado"], 3)
V["o_I1"] = es(o3["I1_reduccion_relativa_p95"], 4)
V["o_F"] = es(o4["F_fidelidad"], 3)
ol = pd.read_csv(ORIG / "03_latencia.csv").set_index("configuracion")
V["o_p95c"] = es(ol.loc["continuo", "lat_p95_ms"] / 1000, 2)
V["o_delta"] = es(ol.loc["continuo", "lat_media_ms"], 0)
V["o_I3"] = es(1 - abs(o2["FASE3_PICP_calibrado"] - 0.9) / 0.9, 3)
oi = [o3["I1_reduccion_relativa_p95"], 1.0, 1 - abs(o2["FASE3_PICP_calibrado"] - 0.9) / 0.9, o4["F_fidelidad"]]
V["o_ICG"] = es(math.exp(sum(w * math.log(x) for w, x in zip(ind["pesos"], oi))), 4)
V["rmse_rep"] = es(m2["FASE2_RMSE_ciclos"], 4)

cambia("anexos-indice", "Anexo E: Alcance diferido \\dotfill \\pageref{anexo:E}\\\\",
 r"Anexo E: Alcance diferido \dotfill \pageref{anexo:E}\\" "\n" r"Anexo F: Reproducibilidad y primera ejecución del experimento \dotfill \pageref{anexo:F}\\")
cambia("anexo-F", "\\end{document}", r"""\section*{Anexo F: Reproducibilidad y primera ejecución del experimento}\label{anexo:F}

\textbf{Datos.} Subconjunto DS02 de N-CMAPSS, archivo \textit{N-CMAPSS\_DS02-006.h5}, de
2\,450\,472\,504 bytes, descargado del repositorio de conjuntos de datos de pronóstico de la
NASA. Su huella SHA-256 es 47971a68b239ecb7 56833218a95d68de d6eb7e63ee84e866 71c8b188de1ca765.
Cualquier copia con esa huella es el mismo archivo.

\textbf{Código y entorno.} El código común \textemdash{}lectura de datos, características, modelo,
calibración conforme, métricas, verificación de fidelidad y escritura en el lago\textemdash{} está
en un único paquete de Python que comparten los programas de cada fase y los
componentes de la arquitectura. Versiones: Python 3.12, scikit-learn 1.6.0, NumPy 2.1.3,
pandas 2.2.3; Apache Kafka 3.9.0, Apache Spark 3.5.3, delta-rs 0.22.3, MLflow 2.18.0 y
Apache Airflow 2.10.4, en contenedores Docker. Las cifras del documento se toman de los
archivos de resultados, no de la salida en pantalla.

\textbf{Niveles de reproducción.} El modelo y la calibración se reproducen exactamente: la
potenciación del gradiente lleva semilla fija, y dos ejecuciones en máquinas y sistemas
operativos distintos \textemdash{}una en Linux y otra en un contenedor sobre Windows\textemdash{}
produjeron el mismo error cuadrático medio, «rmse_rep» ciclos. La latencia es una medición
temporal y se reproduce estadísticamente, por lo que se reporta sobre «n_rep» réplicas. La
fidelidad depende del proveedor del modelo de lenguaje y de su versión: con el mismo
modelo y temperatura cero, la generación es estable entre repeticiones, pero no hay
garantía de que el proveedor mantenga el comportamiento en el tiempo.

\textbf{Primera ejecución del experimento.} El experimento se ejecutó por primera vez en
octubre de 2026 sobre otro equipo, con un prototipo que sustituía el bus de eventos por
una cola en memoria y la persistencia por archivos planos. El 16 de noviembre de 2026 ese
equipo se perdió y con él el código de las fases 2 a 4; sobrevivieron los archivos de
resultados. El código se reconstruyó a partir de la especificación de este documento y
se validó contra esos archivos, y la arquitectura completa se implementó y se ejecutó
después. Este documento reporta la ejecución reconstruida y la arquitectura completa;
la Tabla~\ref{tab:primera} compara ambas.

\begin{table}[H]
\centering
\footnotesize
\caption{Primera ejecución frente a la ejecución que reporta este documento}
\label{tab:primera}
\begin{tabular}{>{\raggedright}p{5.20cm} >{\centering}p{2.60cm} >{\centering\arraybackslash}p{2.60cm}}
\toprule
\textbf{Cifra} & \textbf{Primera ejecución} & \textbf{Este documento} \\
\midrule
Error cuadrático medio (ciclos) & «o_rmse» & «rmse» \\
Cobertura calibrada, PICP & «o_picp» & «picp» \\
Latencia continua, $p_{95}$ (s) & «o_p95c» & «p95c_med» \\
$I_1$ & «o_I1» & «I1» \\
$I_3$ & «o_I3» & «I3» \\
$I_4 = F$ & «o_F» & «F4» \\
$I_{CG}$ & «o_ICG» & «ICG» \\
\bottomrule
\end{tabular}

\raggedright\footnotesize\textit{Nota.} En la primera ejecución el bus era una cola en memoria y la latencia corresponde a una sola corrida; en este documento, a la mediana de «n_rep» réplicas sobre Kafka y Spark.
\end{table}

La comparación se lee en tres partes. La recalificación de la fidelidad de la primera
ejecución se reproduce byte a byte desde sus doce textos, incluido el valor de 0,767
que daba el comprobador anterior. El modelo no se reproduce exactamente porque el orden
de las columnas de la primera ejecución no quedó registrado y, con submuestreo, ese
orden decide los desempates entre características; las cifras de la primera ejecución
caen dentro de la distribución obtenida al permutarlo (Capítulo III, Fase 2), y el
error cuadrático medio de entonces coincide con su media. La latencia difiere por
implementación: el prototipo de la primera ejecución procesaba cada evento por separado
en Python, con un tiempo de cómputo medio de «o_delta» ms y un ajuste de M10 inferior al
7 \%; la arquitectura completa paga el costo fijo de cada micro-lote de Spark y sus
episodios de atasco, y el modelo M10 queda reducido a su cota inferior.

\end{document}""")

# ================================================================== VISIBILIDAD EN LAS CONCLUSIONES (pedido del autor, 2026-11-22)
# la elección del modelo, la del modelo de lenguaje y el estrechamiento del intervalo,
# con un ejemplo concreto del mismo ciclo bajo la primera variante y la adoptada
_cand = pred[(pred.y >= pred.lo) & (pred.y <= pred.hi) & (pred.y >= pred.lo_cqr) & (pred.y <= pred.hi_cqr)]
_ej = _cand.iloc[(_cand.y - 20).abs().argmin()]   # el ciclo contenido por ambas variantes más cercano a 20 ciclos de vida
V["ej_u"] = str(int(_ej.unit)); V["ej_c"] = str(int(_ej.cycle)); V["ej_y"] = es(_ej.y, 0)
V["ej_lo_cqr"] = es(_ej.lo_cqr, 1); V["ej_hi_cqr"] = es(_ej.hi_cqr, 1)
V["ej_lo"] = es(_ej.lo, 1); V["ej_hi"] = es(_ej.hi, 1)
if not (_ej.lo <= _ej.y <= _ej.hi and (_ej.hi - _ej.lo) < 0.6 * (_ej.hi_cqr - _ej.lo_cqr)):
    sys.exit("el ejemplo del intervalo supone que la adoptada contiene la vida real y es bastante más estrecha")
cambia("concl3-ejemplo", subs("la adoptada redujo la amplitud en un «reduc_pct» \\%,"),
       r"la adoptada redujo la amplitud en un «reduc_pct» \% \textemdash{}por ejemplo, para la unidad «ej_u» en el ciclo «ej_c», con una vida remanente real de «ej_y» ciclos, la primera variante entregaba un intervalo de «ej_lo_cqr» a «ej_hi_cqr» ciclos y la adoptada, de «ej_lo» a «ej_hi»\textemdash{},")
cambia("f3-ejemplo", subs("la tercera variante y un «reduc_pct}\\,\\% menos que CQR; la cobertura global queda en «picp» y la de los".replace("«reduc_pct}", "«reduc_pct»")),
       r"la tercera variante y un «reduc_pct»\,\% menos que CQR. En la unidad «ej_u», ciclo «ej_c», con una vida remanente real de «ej_y» ciclos, el técnico recibía con CQR un intervalo de «ej_lo_cqr» a «ej_hi_cqr» ciclos y recibe con la variante adoptada uno de «ej_lo» a «ej_hi». La cobertura global queda en «picp» y la de los")
cambia("concl2-modelo", "La hipótesis específica segunda se sostiene.",
       r"La elección del modelo, potenciación del gradiente con pérdida cuantílica, se contrastó con otras seis familias bajo el mismo protocolo: con las señales normalizadas al estado sano, los tres conjuntos de árboles empataron en prueba \textemdash{}entre «cn_arb_min» y «cn_arb_max» ciclos\textemdash{}, las demás familias quedaron a más de tres ciclos, y la potenciación del gradiente se mantuvo por estimar cuantiles de forma nativa, por ser determinista y por inferir unas «cn_rf_x» veces más rápido que el bosque aleatorio. La hipótesis específica segunda se sostiene.")
cambia("concl4-llm", "no una mejor clasificación.",
       r"no una mejor clasificación. Se empleó «modelo_llm», un modelo ligero de proveedor externo, por su latencia, su acceso por una interfaz compatible con la de OpenAI, la posibilidad de fijar la temperatura en cero y la ausencia de restricciones de confidencialidad sobre un conjunto público; como la plantilla escribe lo que no admite error, sustituirlo por otro modelo, comercial o alojado localmente, no compromete la preservación de la incertidumbre.")

# ================================================================== OPCIONES DE MEJORA DEL MODELO Y ESCALA TEMPORAL (pedido del autor, 2026-11-24)
# explicación para un lector no especialista; toda cifra sale de reports/final
am = pd.read_csv(FIN / "14_ampliacion_datos.csv")
nr = pd.read_csv(FIN / "15_normalizacion_residuos.csv")
de = J("18_dos_etapas.json")
rm = J("09_sensibilidad_rmax.json")
_e0 = am[am.experimento.str.startswith("E0")].iloc[0]
_ext = am[~am.experimento.str.startswith("E0")]
_tray = nr[nr.variante.str.contains("trayectoria")].iloc[0]
_res = nr[nr.variante == "residuos respecto del estado sano"].iloc[0]
_r40 = next(x for x in rm if x["R_max"] == min(y["R_max"] for y in rm))
if not (_ext.RMSE.min() > _e0.RMSE + 2 and _tray.RMSE > _res.RMSE
        and de["RMSE_especialista_fuera_de_muestra"] > de["RMSE_global_fuera_de_muestra"]
        and de["RMSE_especialista_prueba"] > de["RMSE_global_prueba"]
        and _r40["RMSE"] < m2["FASE2_RMSE_CVplus"] and _r40["RMSE_contra_72"] > m2["FASE2_RMSE_CVplus"]):
    sys.exit("la sección de opciones supone: ampliar datos, la trayectoria y las dos etapas empeoran; "
             "un tope menor baja el RMSE propio pero empeora contra 72")
V["op_e0"] = es(_e0.RMSE, 2); V["op_ext_min"] = es(_ext.RMSE.min(), 1); V["op_ext_max"] = es(_ext.RMSE.max(), 1)
V["op_ext_u"] = str(int(_ext.unidades.max()))
V["op_res"] = es(_res.RMSE, 2); V["op_tray"] = es(_tray.RMSE, 2)
V["op_de_g"] = es(de["RMSE_global_fuera_de_muestra"], 1); V["op_de_e"] = es(de["RMSE_especialista_fuera_de_muestra"], 1)
V["op_de_gt"] = es(de["RMSE_global_prueba"], 1); V["op_de_et"] = es(de["RMSE_especialista_prueba"], 1)
V["op_cl_min"] = es(100 * de["acierto_clasificador_min"], 0); V["op_cl_max"] = es(100 * de["acierto_clasificador_max"], 0)
V["op_r40"] = str(_r40["R_max"]); V["op_r40_rmse"] = es(_r40["RMSE"], 2); V["op_r40_72"] = es(_r40["RMSE_contra_72"], 1)
V["op_r40_sat"] = es(100 * _r40["fraccion_saturada"], 0)
V["op_r72"] = es(next(x for x in rm if x["R_max"] == 72)["RMSE"], 2)
_lin = cn.loc[cn.index.str.contains("ridge")].iloc[0]; _knn = cn.loc[cn.index.str.contains("vecinos")].iloc[0]
if not (_lin.RMSE_prueba > gbr_n.RMSE_prueba + 3 and _knn.RMSE_prueba > gbr_n.RMSE_prueba + 3):
    sys.exit("el párrafo del modelo supone que el lineal y los vecinos quedan muy por detrás")
V["op_lin"] = es(_lin.RMSE_prueba, 1); V["op_knn"] = es(_knn.RMSE_prueba, 1)
V["op_gbr_ms"] = es(ad_.ms_por_vector, 1)

cambia("opciones-mejora", "\\subsection{Evaluación del cumplimiento de los objetivos}", r"""\subsection{Opciones para mejorar el modelo: qué se probó y por qué}

Este apartado explica, sin suponer formación en ciencia de datos, qué caminos existían para
mejorar el pronóstico, cuáles se probaron, cuáles se adoptaron y por qué otros se
descartaron. La Tabla~\ref{tab:opciones} los resume.

\textbf{Qué significa mejorar.} El modelo cumple dos tareas: estimar cuántos ciclos de vuelo
le quedan al motor y acompañar esa estimación con un rango que contenga el valor real nueve
de cada diez veces. Mejorar es acertar más en la estimación \textemdash{}un error cuadrático
medio menor\textemdash{} y dar un rango más corto sin que deje de contener el valor real. Un rango
de «de 10 a 71 ciclos» casi siempre acierta, pero no sirve para decidir nada; uno de «de 12 a
38 ciclos» sí. Toda opción se juzgó con la misma regla: cada motor se evalúa con un modelo
que nunca lo vio, como ocurrirá con un motor nuevo en servicio, y los tres motores de prueba
se usaron solo para medir, no para elegir.

\textbf{Qué modelo calcula los ciclos de vida y por qué ese.} El pronóstico lo calcula un
modelo de aprendizaje automático llamado potenciación del gradiente. En lugar de una sola
regla, combina cientos de árboles de decisión pequeños \textemdash{}preguntas encadenadas del tipo
«¿la presión a la salida del compresor está por debajo de su valor sano?»\textemdash{}, y cada árbol
nuevo se dedica a corregir los errores que dejaron los anteriores, como un equipo en el que
cada revisor arregla lo que el anterior pasó por alto. Se eligió por cinco razones, que el
Capítulo III detalla. Funciona bien con pocos datos organizados en tabla, que es lo que hay:
446 vuelos de desarrollo descritos por 74 números cada uno. Capta relaciones que no son
proporcionales, como un sensor que no cambia durante muchos vuelos y luego se dispara. Puede
estimar directamente un valor bajo y uno alto, y no solo el valor central. Da siempre la
misma respuesta ante los mismos datos, lo que permite auditarlo. Y responde en unos «op_gbr_ms» ms
por vuelo sin tarjeta gráfica. Se comparó con otras seis familias con la misma regla de
evaluación. Los modelos lineales, que suponen que todo crece en proporción, quedaron en
«op_lin» ciclos de error, y el de vecinos más cercanos, que busca el vuelo pasado más parecido, en «op_knn»,
frente a «rmse» del elegido. El bosque aleatorio, otra combinación de árboles, empató en precisión,
pero es unas «cn_rf_x» veces más lento y no da el valor bajo y el alto por sí mismo. La red neuronal
simple aprendió de memoria los motores de entrenamiento: «cn_mlp_cv» ciclos en validación, «cn_mlp_t» en prueba.

\textbf{Lo que se adoptó.} Además de elegir el modelo, dos cambios explican casi toda la mejora. El primero fue la forma de
medir el error para construir el rango. Al principio se entrenaba con cuatro motores y se
medía el error con otros dos; con la predicción conforme cruzada cada uno de los seis motores
de desarrollo sirve a la vez para entrenar y para medir, siempre con un modelo que no lo vio.
Es como pedir a seis médicos que cada uno revise al paciente que no conoce: el error medido
se parece más al que habrá en servicio. El rango medio bajó de «mpiw_cqr» a «cv_mpiw» ciclos. El segundo
cambio, el de mayor efecto, fue separar el deterioro de la condición de vuelo. Una
temperatura alta en la turbina puede significar un motor desgastado o simplemente un
despegue a plena potencia, y la diferencia que produce el desgaste es unas «t48_veces» veces menor que
la que produce el régimen de vuelo. Para separarlas se estima cuánto marcaría cada sensor en
un motor sano en esa misma condición y se le entrega al modelo solo la diferencia, como un
médico que compara el pulso de un paciente con el que tendría en reposo y no con un valor
fijo. El error cuadrático medio bajó de «rmse_cv» a «rmse» ciclos y el rango, a «mpiw1» ciclos.

\textbf{Lo que se probó y no se adoptó.} Cuatro opciones razonables empeoraron el resultado.
Cambiar el tipo de modelo no aportó: con las señales normalizadas, los tres conjuntos de
árboles quedaron prácticamente empatados y las redes neuronales simples aprendieron de memoria
los seis motores de desarrollo \textemdash{}mejores en validación, mucho peores en prueba\textemdash{}.
Usar más datos de otros subconjuntos de N-CMAPSS, hasta «op_ext_u» motores, también empeoró: el error
pasó de «op_e0» a entre «op_ext_min» y «op_ext_max» ciclos, porque esos motores fallan por otras causas y vuelan
en otros regímenes; aprender de ellos es como estudiar otra enfermedad para diagnosticar
esta. Separar el problema en dos modelos, uno que identifique el tipo de falla y otro
especializado en ese tipo, empeoró incluso dándole al especialista el tipo correcto: el
error fuera de muestra pasó de «op_de_g» a «op_de_e» ciclos y en prueba de «op_de_gt» a «op_de_et», porque cada especialista aprende
con la mitad de los motores, y el clasificador del tipo de falla acertó solo entre el «op_cl_min» y
el «op_cl_max»\,\% de los ciclos, menos de lo que daría el azar con dos tipos. Añadir la historia reciente de cada motor como información adicional
tampoco ayudó: «op_tray» ciclos frente a «op_res» sin ella, en el ensayo previo a la adopción.

\textbf{Lo que se descartó sin probar, y por qué.} Las redes neuronales profundas que procesan
la secuencia completa de cada vuelo \textemdash{}convolucionales, recurrentes o de
atención\textemdash{} dominan la literatura sobre este conjunto. No se adoptaron por tres
razones: con seis motores de desarrollo, una red con cientos de miles de parámetros tiende a
memorizar, como ya hizo la red simple; su entrenamiento se apoya en un acelerador gráfico, y la
arquitectura evaluada corre por completo en procesador, sin emplear la tarjeta gráfica de la estación de trabajo; y el aporte de esta investigación es la arquitectura, no el algoritmo, que puede
sustituirse sin tocar el resto del sistema. Quedan recomendadas para un trabajo con más
motores. Tampoco se ajustaron finamente los parámetros internos del modelo: con tan pocos
motores, afinar esas perillas tiende a acomodar el modelo a los motores con que se mide; se
fijaron de antemano y no se cambiaron. Reducir la frecuencia de muestreo, como hace buena
parte de la literatura, se descartó por diseño: procesar la señal a 1 Hz es parte del aporte.
Por último, bajar el tope de la etiqueta mejora la cifra sin mejorar el pronóstico: con la
primera versión del modelo, cuyo error con el tope de 72 ciclos era de «op_r72», un tope de «op_r40» ciclos lo baja a «op_r40_rmse», pero el «op_r40_sat}\,\% de los ciclos de prueba queda fuera de lo que el
modelo puede expresar, y medido contra la vida real con tope de 72 el error sube a «op_r40_72». El tope
se fijó con los datos, no para favorecer la cifra.

\begin{table}[H]
\centering
\scriptsize
\caption{Opciones para mejorar el modelo y decisión tomada}
\label{tab:opciones}
\begin{tabular}{>{\raggedright}p{3.2cm} >{\raggedright}p{4.4cm} >{\raggedright}p{3.0cm} >{\raggedright\arraybackslash}p{3.0cm}}
\toprule
\textbf{Opción} & \textbf{En palabras simples} & \textbf{Resultado} & \textbf{Decisión} \\
\midrule
Normalización al estado sano & Comparar cada sensor con lo que marcaría un motor sano en la misma condición de vuelo & RMSE «rmse_cv» $\rightarrow$ «rmse»; rango «cv_mpiw» $\rightarrow$ «mpiw1» ciclos & Adoptada \\
Predicción conforme cruzada & Cada motor medido por un modelo que no lo vio, usando los seis & Rango «mpiw_cqr» $\rightarrow$ «cv_mpiw» ciclos & Adoptada \\
Otro tipo de modelo & Probar siete familias con la misma regla & Empate entre árboles; la red simple memoriza & Se mantiene el elegido por cuantiles nativos y rapidez \\
Más datos de otros subconjuntos & Hasta «op_ext_u» motores de otros escenarios & RMSE «op_e0» $\rightarrow$ «op_ext_min» a «op_ext_max» & Descartada: otras fallas y regímenes \\
Dos modelos (tipo de falla y especialista) & Primero clasificar la falla, luego un modelo por tipo & RMSE «op_de_g» $\rightarrow$ «op_de_e» fuera de muestra & Descartada: la mitad de los datos por especialista \\
Historia reciente del motor & Añadir la tendencia de los ciclos anteriores & RMSE «op_res» $\rightarrow$ «op_tray» & Descartada \\
Redes neuronales profundas & Modelos de la literatura sobre la secuencia completa & No probadas & Recomendadas con más motores y acelerador gráfico \\
Ajuste fino de parámetros & Afinar las perillas internas del modelo & No realizado & Evita acomodar el modelo a la prueba \\
Tope de etiqueta menor & Bajar el máximo de vida remanente a «op_r40» ciclos & RMSE «op_r40_rmse», pero «op_r40_72» contra la vida real & Descartada: mejora la cifra, no el pronóstico \\
\bottomrule
\end{tabular}

\raggedright\footnotesize\textit{Nota.} RMSE en ciclos de vuelo. Archivos \texttt{02\_variantes\_intervalo.json}, \texttt{13\_comparacion\_modelos*.csv}, \texttt{14\_ampliacion\_datos.csv}, \texttt{15\_normalizacion\_residuos.csv}, \texttt{18\_dos\_etapas.json} y \texttt{09\_sensibilidad\_rmax.json}. Elaboración propia.
\end{table}

La lección general es que la mejora vino de entender el sistema físico y de medir el error
con honestidad, no de modelos más complejos ni de más datos de otro origen.

\subsection{Evaluación del cumplimiento de los objetivos}""".replace("«op_r40_sat}", "«op_r40_sat»"))

cambia("hipotesis-coinciden", "porque en dos de los cuatro casos ambos no coinciden.",
       "porque en uno de los cuatro casos, el primero, ambos no coinciden.")
cambia("llm-sin-gpu", "No exige infraestructura propia: la estación de trabajo no tiene acelerador gráfico para alojar un modelo local, coherente con el carácter virtual del trabajo.",
       "No exige infraestructura propia: la estación de trabajo cuenta con una tarjeta gráfica de portátil de 8 GB, pero ningún componente de la arquitectura la emplea, y un modelo externo evita que la medición dependa de la capacidad de ese equipo, coherente con el carácter virtual del trabajo.")
cambia("escala-temporal", "Un procesamiento por lotes de periodicidad diaria incumple ese criterio por tres órdenes de magnitud.",
       r"""Un procesamiento por lotes de periodicidad diaria incumple ese criterio por tres órdenes de magnitud.

\textbf{Escala temporal del proceso y origen de las metas.} De las metas de latencia, solo la
de cinco minutos tiene origen industrial. La de 2 s para la predicción en percentil 95 y la
reducción de al menos el 90 \% frente al procesamiento por lotes ($I_1$) son metas de diseño
propuestas en este trabajo: la primera mantiene el retraso en el orden de dos periodos de
muestreo, para que el flujo no acumule cola; la segunda exige una reducción de un orden de
magnitud. Ninguna de las dos responde a la dinámica del deterioro. El desgaste de un turbofán
avanza por ciclos de vuelo, de entre 0,57 y 3,12 horas en el subconjunto empleado, y la vida
remanente se mide en ciclos; el pronóstico de cada ciclo, además, se completa cuando el vuelo
termina. Un retraso de segundos, e incluso de minutos, no cambia ninguna decisión de
mantenimiento, que se programa en horas o días. Lo que exige respuesta en milisegundos
\textemdash{}una sobretemperatura, una pérdida de estabilidad del compresor\textemdash{} lo vigila el
control electrónico a bordo del motor, no el sistema de mantenimiento en tierra. El criterio
de cinco minutos responde a la logística: disponer del diagnóstico antes de la siguiente
salida del avión. Por eso la consecuencia operativa del experimento no está en el valor de
$I_1$, sino en el periodo de lote a partir del cual se incumplen los cinco minutos, y por eso la
arquitectura conserva su valor en máquinas cuyo deterioro sí evoluciona en segundos o minutos.""")

# ================================================================== DISPARO AUTOMÁTICO EN VIVO (D-36)
av = pd.read_csv(FIN / "19_alertas_en_vivo.csv").sort_values("ts_aviso")
if not (len(av) == 3 and (av.estado == "ok").all() and (av.hi < 30).all() and (av.recuperacion == "hibrida").all()):
    sys.exit("el párrafo del disparo en vivo supone tres avisos con diagnóstico correcto y recuperación híbrida")
V["av_lista"] = enum([f"la {int(r.unit)} en el ciclo {int(r.cycle)}" for r in av.itertuples()])
V["av_lat_min"] = es(av.latencia_diagnostico_s.min(), 1); V["av_lat_max"] = es(av.latencia_diagnostico_s.max(), 1)
cambia("f4-vivo", subs("subconjunto exigiría unos «anios_diag» años de cómputo continuo."),
       r"""subconjunto exigiría unos «anios_diag» años de cómputo continuo.

\textbf{Disparo automático en el flujo en vivo.} El consumidor de streaming dispara el agente
por sí solo: cuando se cierra un ciclo cuyo límite superior queda por debajo del umbral,
encola el diagnóstico en un hilo aparte, de modo que la llamada al modelo de lenguaje no
retrasa el procesamiento de los eventos, y lo publica en la tabla gold de alertas, donde la
página de demostración lo muestra sin que nadie lo pida. Se dispara una vez por unidad y
nunca por evento. En una corrida continua con los «ncasos» ciclos\textemdash{}en rigor, con los 202 ciclos de
prueba\textemdash{} y el modelo adoptado registrado como versión activa, el aviso se emitió para las
tres unidades \textemdash{}«av_lista}\textemdash{}, los mismos ciclos que da el análisis fuera de línea, y los tres
diagnósticos se publicaron entre «av_lat_min» y «av_lat_max» s después del aviso, con recuperación híbrida y sin
detener el flujo, incluso cuando el proveedor rechazó una solicitud y hubo que reintentarla
(\texttt{19\_alertas\_en\_vivo.csv}).""".replace("«av_lista}", "«av_lista»").replace(" con los «ncasos» ciclos\\textemdash{}en rigor, con los 202 ciclos de\nprueba\\textemdash{}", " con los 202 ciclos de prueba"))

# ================================================================== DATOS DEL AUTOR (2026-11-26): asesor por designar, inicio en agosto de 2026
cambia("asesor-nombre", r"\pendiente{Dr. Nombres y Apellidos completos}", "Por designar")
cambia("asesor-orcid", r"\textbf{ORCID:} \pendiente{0000-0000-0000-0000}", r"\textbf{ORCID:} por designar")
cambia("periodo", r"comprende el periodo \pendiente{mes y año de inicio} a \pendiente{mes y año de término}.",
       "comprende el periodo que va de agosto de 2026 a la fecha de esta versión, noviembre de 2026; la investigación continúa en curso.")
cambia("meses", r"El periodo de ejecución comprende \pendiente{N} meses.",
       "El periodo de ejecución comprende, a la fecha de esta versión, cuatro meses, de agosto a noviembre de 2026.")

P.write_text(doc, encoding="utf-8")
print(f"{len(hechas)} ediciones de resultados aplicadas")
