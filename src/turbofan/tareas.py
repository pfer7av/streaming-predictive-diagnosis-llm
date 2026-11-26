"""Tareas de los DAGs de Airflow. Viven aquí para que Airflow las ejecute en el
intérprete del proyecto (ExternalPythonOperator) sin mezclar dependencias."""

from __future__ import annotations


def carga_inicial():
    import pandas as pd
    from turbofan import lago
    from turbofan.datos import leer_particion
    from turbofan.paths import subset_path
    for part in ("dev", "test"):
        obs = leer_particion(subset_path("accuracy"), part).assign(particion=part)
        for u, g in obs.groupby("unit"):
            lago.anexar("bronze_historico", g.reset_index(drop=True), particion=["particion", "unit"])
            print(f"bronze/historico ← {part} unidad {int(u)}: {len(g)} filas")
    _ = pd


def muestras():
    """Vectores por ciclo de dev y test, leídos de bronze/historico una unidad a la vez.

    Leer la tabla entera (≈ 6,5 millones de filas a 1 Hz) pasa de 4 GB de memoria y, con
    Airflow, Kafka y MLflow en el mismo Docker Desktop, el sistema mata la tarea. Las
    características se agregan por (unidad, ciclo), así que calcularlas por unidad y unir
    da exactamente el mismo resultado.
    """
    from pathlib import Path
    import pandas as pd
    from deltalake import DeltaTable
    from turbofan import lago
    from turbofan.datos import caracteristicas_por_ciclo
    p = lago.ruta("bronze_historico")
    if not (Path(p) / "_delta_log").exists():
        raise RuntimeError("bronze/historico vacío: ejecuta primero carga_inicial")
    dt = DeltaTable(p)
    salida = {}
    for part in ("dev", "test"):
        unidades = sorted({float(q["unit"]) for q in dt.partitions() if q["particion"] == part})
        bloques = []
        for u in unidades:
            h = dt.to_pandas(partitions=[("particion", "=", part), ("unit", "=", f"{u:g}")])
            bloques.append(caracteristicas_por_ciclo(h.sort_values("cycle", kind="stable")))
        salida[part] = pd.concat(bloques, ignore_index=True)
    return salida["dev"], salida["test"]


def observaciones():
    """Observaciones crudas de dev y test desde bronze/historico, leídas por unidad."""
    from pathlib import Path
    import pandas as pd
    from deltalake import DeltaTable
    from turbofan import lago
    p = lago.ruta("bronze_historico")
    if not (Path(p) / "_delta_log").exists():
        raise RuntimeError("bronze/historico vacío: ejecuta primero carga_inicial")
    dt = DeltaTable(p)
    salida = {}
    for part in ("dev", "test"):
        unidades = sorted({float(q["unit"]) for q in dt.partitions() if q["particion"] == part})
        salida[part] = pd.concat([dt.to_pandas(partitions=[("particion", "=", part), ("unit", "=", f"{u:g}")])
                                  .sort_values("cycle", kind="stable") for u in unidades], ignore_index=True)
    return salida["dev"], salida["test"]


def reentrenamiento():
    import mlflow
    from turbofan import modelo, registro
    from turbofan.paths import load_config
    cfg = load_config()["design"]
    obs_dev, obs_test = observaciones()
    paquete = modelo.ajustar_cvplus_normalizado(obs_dev, float(cfg["r_max"]), float(cfg["alpha"]))
    _, m = modelo.evaluar_normalizado(paquete, obs_test, float(cfg["r_max"]))
    v = registro.registrar(paquete, m, {**paquete["hiperparametros"], "r_max": paquete["r_max"]}, alias="candidata")
    cliente = mlflow.MlflowClient()
    try:
        activo = cliente.get_model_version_by_alias(registro.NOMBRE, "activo")
        rmse_activo = cliente.get_run(activo.run_id).data.metrics["RMSE"]
    except Exception:
        rmse_activo = float("inf")
    if m["RMSE"] <= rmse_activo:
        cliente.set_registered_model_alias(registro.NOMBRE, "activo", v)
        print(f"versión {v} promovida a activo (RMSE {m['RMSE']:.3f} ≤ {rmse_activo:.3f})")
    else:
        print(f"versión {v} queda como candidata (RMSE {m['RMSE']:.3f} > {rmse_activo:.3f})")


def recalibracion():
    from turbofan import modelo, registro
    from turbofan.paths import load_config
    cfg = load_config()["design"]
    paquete = registro.cargar("activo")
    dev, test = muestras()
    if isinstance(paquete["Q"], dict) and paquete["Q"].get("metodo") == "cvplus":
        if paquete.get("normalizadores"):
            obs_dev, obs_test = observaciones()
            paquete = modelo.recalibrar_cvplus(paquete, obs_dev)
            _, m = modelo.evaluar_normalizado(paquete, obs_test, float(cfg["r_max"]))
            paquete.pop("version", None)
            v = registro.registrar(paquete, m, {"recalibracion": True}, alias="activo")
            print(f"versión {v}: recalibrada, PICP = {m['PICP']:.4f}")
            return
        paquete = modelo.recalibrar_cvplus(paquete, dev)
    else:
        cal = dev[dev.unit.isin(modelo.UNIDADES_CALIBRACION)]
        paquete["Q"] = modelo.calibrar(paquete["modelos"], cal, float(cfg["r_max"]), float(cfg["alpha"]))
    _, m = modelo.evaluar(paquete["modelos"], paquete["Q"], test, float(cfg["r_max"]))
    paquete.pop("version", None)
    v = registro.registrar(paquete, m, {"recalibracion": True}, alias="activo")
    from turbofan import conforme
    print(f"versión {v}: {conforme.describir(paquete['Q'])}, PICP = {m['PICP']:.4f}")


def indexar_conocimiento():
    """Embebe los fragmentos de conocimiento/ y los escribe en Qdrant (D-35). Idempotente:
    un documento nuevo o editado se indexa al volver a ejecutar; uno borrado se retira."""
    import json
    from turbofan import vectorial
    from turbofan.paths import REPO_ROOT
    r = vectorial.indexar(REPO_ROOT / "conocimiento", vectorial.cliente())
    print(json.dumps(r, ensure_ascii=False))
    return r


def lote_periodico(ini: float, fin: float):
    import time
    import pandas as pd
    from turbofan import lago, registro
    from turbofan.flujo import Procesador
    from turbofan.datos import ENTRADAS
    ini, fin = float(ini), float(fin)
    ev = lago.leer("bronze_telemetria")
    if ev.empty:
        print("sin eventos"); return
    ev = ev[(ev.ts_emision >= ini) & (ev.ts_emision < fin)].sort_values("i")
    if ev.empty:
        print("sin eventos en el intervalo"); return
    p = registro.cargar("activo")
    proc = Procesador(p["modelos"], p["Q"], p.get("normalizadores"))
    proc.procesar(ev.unit.to_numpy(), ev.cycle.to_numpy(), ev.fc.to_numpy(), ev[ENTRADAS].to_numpy())
    t = time.time()
    gold = pd.DataFrame([{"unit": k, "cycle": v[0], "pred": v[1], "lo": v[2], "hi": v[3]} for k, v in proc.ultimo.items()])
    lago.anexar("gold_pronosticos", gold.assign(ts_publicacion=t, corrida="airflow_horario", lote=-1,
                                                modelo_version=str(p["version"])), particion=["corrida"])
    lat = (t - ev.ts_emision.to_numpy()) * 1000
    print(f"{len(ev)} eventos; latencia media {lat.mean()/60000:.1f} min, p95 {pd.Series(lat).quantile(.95)/60000:.1f} min")

