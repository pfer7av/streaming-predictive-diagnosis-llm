#!/usr/bin/env python3
"""Compara familias de modelos con el protocolo de la tesis: validación cruzada por unidad sobre las
seis unidades de desarrollo de DS02 y evaluación sobre las tres de prueba; mide además el tiempo de
inferencia de un vector. Escribe reports/reconstruccion/13_comparacion_modelos.csv.

Con --normalizado repite la comparación con la variante adoptada (D-33): en cada pliegue las
señales se expresan como residuo respecto del estado sano, con un normalizador ajustado solo
con las unidades de entrenamiento del pliegue, y el pronóstico de prueba es la media de los
seis modelos de pliegue, como en el modelo adoptado. Escribe 13_comparacion_modelos_normalizado.csv.

    python3 scripts/13_comparacion_modelos.py [--normalizado]
"""
import sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import numpy as np, pandas as pd
from sklearn.ensemble import GradientBoostingRegressor, RandomForestRegressor, HistGradientBoostingRegressor
from sklearn.linear_model import QuantileRegressor, Ridge
from sklearn.neural_network import MLPRegressor
from sklearn.neighbors import KNeighborsRegressor
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from turbofan import modelo
from turbofan.datos import caracteristicas_por_ciclo, columnas_caracteristicas, etiqueta, leer_particion
from turbofan.paths import REPO_ROOT, subset_path
from turbofan.datos import NormalizadorSano
NORMALIZADO = "--normalizado" in sys.argv
ruta = subset_path("accuracy")
if NORMALIZADO:
    obs_dev, obs_test = leer_particion(ruta, "dev"), leer_particion(ruta, "test")
    PLIEGUES = {}
    for u in sorted(obs_dev.unit.unique()):
        nz = NormalizadorSano().ajustar(obs_dev[obs_dev.unit != u])
        PLIEGUES[u] = (caracteristicas_por_ciclo(nz.aplicar_obs(obs_dev)), caracteristicas_por_ciclo(nz.aplicar_obs(obs_test)))
    del obs_dev, obs_test
    dev, test = PLIEGUES[sorted(PLIEGUES)[0]]
else:
    dev = caracteristicas_por_ciclo(leer_particion(ruta, "dev")); test = caracteristicas_por_ciclo(leer_particion(ruta, "test"))
cols = columnas_caracteristicas(); R = 72.
C={
 "Potenciación del gradiente, pérdida cuantílica (adoptado)": lambda: GradientBoostingRegressor(loss="quantile",alpha=.5,**modelo.HIPERPARAMETROS),
 "Potenciación del gradiente por histogramas": lambda: HistGradientBoostingRegressor(loss="quantile",quantile=.5,random_state=0),
 "Bosque aleatorio": lambda: RandomForestRegressor(n_estimators=300,min_samples_leaf=3,random_state=0,n_jobs=2),
 "Regresión lineal regularizada (ridge)": lambda: make_pipeline(StandardScaler(),Ridge(alpha=10.0)),
 "Regresión cuantílica lineal": lambda: make_pipeline(StandardScaler(),QuantileRegressor(quantile=.5,alpha=0.01,solver="highs")),
 "Perceptrón multicapa": lambda: make_pipeline(StandardScaler(),MLPRegressor(hidden_layer_sizes=(64,32),alpha=1e-3,max_iter=3000,random_state=0)),
 "k vecinos más cercanos": lambda: make_pipeline(StandardScaler(),KNeighborsRegressor(n_neighbors=10)),
}
filas=[]
for nombre,f in C.items():
    cv=[]; pts=[]
    for u in sorted(dev.unit.unique()):
        d_u, t_u = PLIEGUES[u] if NORMALIZADO else (dev, test)
        tr=d_u[d_u.unit!=u]; ev=d_u[d_u.unit==u]
        m=f().fit(tr[cols].to_numpy(),etiqueta(tr.RUL,R)); p=m.predict(ev[cols].to_numpy())
        cv.append(np.mean((p-etiqueta(ev.RUL,R))**2))
        if NORMALIZADO: pts.append(m.predict(t_u[cols].to_numpy()))
    if NORMALIZADO:
        X=test[cols].to_numpy(); pt=np.mean(pts,axis=0)     # media de los seis modelos de pliegue
    else:
        m=f().fit(dev[cols].to_numpy(),etiqueta(dev.RUL,R)); X=test[cols].to_numpy(); pt=m.predict(X)
    t=time.perf_counter()
    for _ in range(200): m.predict(X[:1])
    lat=(time.perf_counter()-t)/200*1000
    rt=float(np.sqrt(np.mean((pt-etiqueta(test.RUL,R))**2)))
    filas.append({"modelo":nombre,"RMSE_cv_unidad":float(np.sqrt(np.mean(cv))),"RMSE_prueba":rt,"ms_por_vector":lat,"cuantil_nativo": nombre.startswith(("Potenciación","Regresión cuantílica"))})
    print(f'{nombre[:45]:45s} CV {filas[-1]["RMSE_cv_unidad"]:5.2f}  prueba {rt:5.2f}  {lat:6.2f} ms', flush=True)
pd.DataFrame(filas).to_csv(REPO_ROOT / 'reports' / 'reconstruccion' / ('13_comparacion_modelos_normalizado.csv' if NORMALIZADO else '13_comparacion_modelos.csv'), index=False)
