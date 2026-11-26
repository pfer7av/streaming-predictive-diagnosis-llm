"""C6 — Demostración en vivo: estado del sistema y consulta al agente de diagnóstico."""

from __future__ import annotations

import os
import sys

sys.path.insert(0, os.environ.get("TURBOFAN_SRC", "/app/src"))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import streamlit as st  # noqa: E402

from turbofan import lago  # noqa: E402

st.set_page_config(page_title="turbofan-stream", layout="wide")
st.title("Diagnóstico predictivo de motores turbofan")
st.caption("N-CMAPSS DS02 · intervalo calibrado al 90 % · Kafka → Spark → Delta → MLflow")

gold = lago.leer("gold_pronosticos")
corridas = lago.leer("obs_corridas")

if gold.empty:
    st.info("Aún no hay pronósticos en gold/pronosticos. Ejecuta una corrida del experimento.")
    st.stop()

corrida = st.selectbox("Corrida", sorted(gold.corrida.unique()))
g = gold[gold.corrida == corrida].sort_values("ts_publicacion")
ult = g.groupby("unit").tail(1).sort_values("unit")

c1, c2, c3 = st.columns(3)
c1.metric("Unidades monitorizadas", len(ult))
c2.metric("Pronósticos publicados", f"{len(g):,}".replace(",", " "))
c3.metric("Versión del modelo", ult.modelo_version.iloc[-1] if "modelo_version" in ult else "—")

st.subheader("Estado actual por unidad")
umbral = 30.0
ult = ult.assign(aviso=np.where(ult.hi < umbral, "AVISO", "—"))
st.dataframe(ult[["unit", "cycle", "pred", "lo", "hi", "aviso"]].round(1), hide_index=True, use_container_width=True)

# diagnósticos que el consumidor disparó solo al cruzar el umbral (D-36)
alertas = lago.leer("gold_alertas", filtro=[("corrida", "=", corrida)])
if not alertas.empty:
    st.subheader("Avisos con diagnóstico automático")
    for r in alertas.sort_values("ts_aviso").itertuples():
        with st.expander(f"Unidad {int(r.unit)} · ciclo {int(r.cycle)} · componente: {r.componente or '—'} · "
                         f"publicado en {r.latencia_diagnostico_s:.1f} s", expanded=True):
            st.write(r.texto)
            if not str(r.estado).startswith("ok"):
                st.caption(f"estado: {r.estado}")

st.subheader("Evolución del intervalo")
u = st.selectbox("Unidad", ult.unit.tolist())
h = g[g.unit == u].groupby("cycle").tail(1).set_index("cycle")[["lo", "pred", "hi"]]
st.line_chart(h)

if not corridas.empty:
    st.subheader("Latencia por corrida (registro por evento)")
    st.dataframe(corridas.sort_values("ts_fin")[["corrida", "n_eventos", "throughput_ev_s", "lat_media_ms",
                                                 "lat_p95_ms", "lat_p99_ms"]].round(1), hide_index=True)

st.subheader("Consulta al agente")
fila = ult[ult.unit == u].iloc[0]
if st.button(f"Generar diagnóstico de la unidad {int(u)}"):
    if not (os.environ.get("GEMINI_API_KEY") or os.environ.get("LLM_API_KEY")):
        st.warning("Falta GEMINI_API_KEY en el archivo .env.")
    else:
        # diseño híbrido (D-35): la plantilla escribe el intervalo y la decisión; el modelo de
        # lenguaje explica el componente a partir de los síntomas y la base de conocimiento
        from turbofan import agente
        from turbofan.paths import REPO_ROOT, load_config
        from turbofan.rag import cargar_corpus
        cfg = load_config()["diagnostico"]
        umbral = float(cfg["umbral_alerta_ciclos"])
        corpus = cargar_corpus(REPO_ROOT / "conocimiento")
        try:
            idx, modo_rec = agente.indice(corpus, "hibrida"), "híbrida (BM25 + Qdrant)"
        except BaseException:   # sin Qdrant o sin colección: recuperación léxica
            idx, modo_rec = agente.indice(corpus, "lexica"), "léxica (BM25)"
        caso = pd.Series({"unit": u, "cycle": fila.cycle, "Fc": 0, "lo": fila.lo, "hi": fila.hi, "pred": fila.pred,
                          "posicion": float((ult.pred < fila.pred).mean()), "velocidad": 0.0, "dispersion": 0.0})
        st.info(agente.plantilla(caso, umbral))
        try:
            # síntomas precalculados por scripts/17_firmas_falla.py para las unidades de prueba
            s = agente.sintomas_de(agente.cargar_sintomas(REPO_ROOT / "reports" / "reconstruccion" / "17_firmas_por_ciclo.csv"),
                                   u, fila.cycle)
        except (KeyError, FileNotFoundError):
            s = None
        if s is None:
            st.caption("Sin síntomas para esta unidad y ciclo: no se genera la explicación del componente.")
        else:
            frags = agente.con_reglas(idx.buscar(agente.consulta_hibrida(caso, s), k=int(cfg.get("recuperacion_k", 4))),
                                      corpus, agente.decision_aviso(caso.hi, umbral))
            texto, lat = agente.generar(cfg["modelo"], agente.INSTRUCCION_HIBRIDA, agente.mensaje_hibrido(caso, frags, s, umbral))
            st.write(texto)
            fts = agente.fuentes(texto, frags)   # la lista la arma el sistema con los números citados
            if fts:
                st.markdown("**Fuentes**\n\n" + "\n\n".join(fts.splitlines()[1:]))
            st.caption(f"{lat:.1f} s · recuperación {modo_rec} · fragmentos en el contexto: " + ", ".join(f.titulo for f in frags))
