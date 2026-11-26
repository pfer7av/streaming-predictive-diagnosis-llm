"""Réplica de la idea clave de Lövberg (2021): normalizar cada sensor restando su valor esperado en estado
sano dada la condición de vuelo. Protocolo de la tesis: CV+ por unidad sobre DS02, prueba en 11/14/15.
La normalización se ajusta en cada pliegue solo con las unidades de entrenamiento (sin fuga)."""
import sys, math, time, json; sys.path.insert(0,str(__import__('pathlib').Path(__file__).resolve().parents[2] / 'src'))
import numpy as np, pandas as pd
from sklearn.ensemble import GradientBoostingRegressor, HistGradientBoostingRegressor
from turbofan import modelo
from turbofan.datos import leer_particion, W_VARS, XS_VARS, etiqueta
from turbofan.paths import subset_path
t0=time.time(); R=72.; ALPHA=.1
ruta=subset_path("accuracy")
obs=pd.concat([leer_particion(ruta,"dev").assign(p="dev"), leer_particion(ruta,"test").assign(p="test")], ignore_index=True)
print("leído", len(obs), round(time.time()-t0), flush=True)
def normalizador(o):
    s=o[o.hs==1]; idx=np.random.default_rng(0).choice(len(s), size=min(300_000,len(s)), replace=False)
    return {v: HistGradientBoostingRegressor(max_iter=200, random_state=0).fit(s[W_VARS].to_numpy()[idx], s[v].to_numpy()[idx]) for v in XS_VARS}
def features(o, norm, tray=False):
    r=o[["unit","cycle","Fc","RUL"]+W_VARS].copy()
    for v in XS_VARS: r[v]=o[v].to_numpy()-norm[v].predict(o[W_VARS].to_numpy())
    g=r.groupby(["unit","cycle"],sort=True)
    a=g[W_VARS+XS_VARS].agg(["mean","std","min","max"]); a.columns=[f"{v}_{s}" for v,s in a.columns]
    a["duracion"]=g.size().astype(float); a["Fc"]=g.Fc.first(); a["RUL"]=g.RUL.first(); a=a.reset_index()
    if tray:   # trayectoria causal: media exponencial de los residuos medios de ciclos anteriores
        for v in XS_VARS:
            a[f"{v}_ewm"]=a.groupby("unit")[f"{v}_mean"].transform(lambda x: x.ewm(alpha=0.3).mean())
    return a
def gbr(): return GradientBoostingRegressor(loss="quantile",alpha=.5,**modelo.HIPERPARAMETROS)
NORM=normalizador(obs[obs.p=="dev"])   # una vez, con el estado sano de desarrollo; no usa la etiqueta
print("normalizador", round(time.time()-t0), flush=True)
FEAT={t: features(obs, NORM, t) for t in (False, True)}
print("caracteristicas", round(time.time()-t0), flush=True)
def experimento(tray):
    dev_units=sorted(obs[obs.p=="dev"].unit.unique()); P=[]; Rs=[]
    for u in dev_units:
        F=FEAT[tray]; cols=[c for c in F.columns if c not in ("unit","cycle","RUL")]
        trF=F[F.unit.isin([x for x in dev_units if x!=u])]; caF=F[F.unit==u]; teF=F[F.unit.isin([11,14,15])]
        m=gbr().fit(trF[cols].to_numpy(), etiqueta(trF.RUL,R))
        Rs.append(np.abs(etiqueta(caF.RUL,R)-m.predict(caF[cols].to_numpy()))); P.append(m.predict(teF[cols].to_numpy()))
        print(" pliegue", int(u), round(time.time()-t0), flush=True)
    y=etiqueta(teF.RUL,R).to_numpy() if hasattr(etiqueta(teF.RUL,R),'to_numpy') else etiqueta(teF.RUL,R)
    L=np.vstack([P[k][None,:]-Rs[k][:,None] for k in range(len(P))]); H=np.vstack([P[k][None,:]+Rs[k][:,None] for k in range(len(P))])
    n=L.shape[0]; k=min(math.ceil((1-ALPHA)*(n+1)),n)
    lo=np.clip(np.partition(L,n-k,axis=0)[n-k],0,R); hi=np.clip(np.partition(H,k-1,axis=0)[k-1],0,R); pm=np.mean(P,axis=0)
    d=(y>=lo)&(y<=hi); fc=teF.Fc.to_numpy()
    r={"variante":"residuos + trayectoria" if tray else "residuos respecto del estado sano","RMSE":float(np.sqrt(np.mean((pm-y)**2))),
       "PICP":float(d.mean()),"MPIW":float((hi-lo).mean()),"PICP_0_10":float(d[y<=10].mean()),
       **{f"PICP_c{c}":float(d[fc==c].mean()) for c in (1,2,3)},"avisos":int((hi<30).sum()),"avisos_ok":int(((hi<30)&(y<30)).sum())}
    print(r, flush=True); return r
res=[experimento(False), experimento(True)]
pd.DataFrame(res).to_csv(str(__import__('pathlib').Path(__file__).resolve().parents[2] / 'reports/reconstruccion/15_normalizacion_residuos.csv'), index=False)
print("FIN", round(time.time()-t0), flush=True)
