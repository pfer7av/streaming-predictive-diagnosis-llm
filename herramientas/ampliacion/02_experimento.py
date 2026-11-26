import sys, math, glob; sys.path.insert(0,str(__import__('pathlib').Path(__file__).resolve().parents[2] / 'src'))
import numpy as np, pandas as pd
from sklearn.ensemble import GradientBoostingRegressor, GradientBoostingClassifier
from turbofan import modelo
from turbofan.datos import columnas_caracteristicas, etiqueta
S=__import__('os').environ.get('AMPLIACION_TMP', '/tmp/ampliacion') + '/'; A=__import__('os').environ.get('AMPLIACION_DIR', 'ampliacion_datos') + '/'
cols=columnas_caracteristicas(); R=72.; ALPHA=.1
modos=pd.read_csv(A+'modos.csv')
def carga(sub, part, base):
    d=pd.read_pickle(base) if base.endswith('.pkl') and 'agregados' not in base else pd.read_csv(base.replace('.pkl','.csv')); d['sub']=sub; d['uid']=sub+'_'+d.unit.astype(int).astype(str)
    m=modos[(modos['sub']==sub)].set_index('unit').modo if sub!='DS02-006' else None
    d['modo']=d.unit.astype(int).map({2:'HPT',5:'HPT',10:'HPT',16:'HPT+LPT',18:'HPT+LPT',20:'HPT+LPT',11:'HPT+LPT',14:'HPT+LPT',15:'HPT+LPT'}) if m is None else d.unit.astype(int).map(m)
    return d
dev2=carga('DS02-006','dev',S+'dev.pkl'); test=carga('DS02-006','test',S+'test.pkl')
otros={}
for f in sorted(glob.glob(A+'N-CMAPSS_*_dev.pkl')):
    sub=f.split('N-CMAPSS_')[1].replace('_dev.pkl','')
    otros[sub]=pd.concat([carga(sub,'dev',f), carga(sub,'test',f.replace('_dev','_test'))],ignore_index=True)
assert all(c in dev2.columns for c in cols) and all(all(c in o.columns for c in cols) for o in otros.values())
def gbr(): return GradientBoostingRegressor(loss="quantile",alpha=.5,**modelo.HIPERPARAMETROS)
def cvplus(train, K):
    uids=np.array(sorted(train.uid.unique())); rng=np.random.default_rng(0); rng.shuffle(uids)
    grupos=np.array_split(uids, K); P=[]; Rs=[]
    Xt=test[cols].to_numpy()
    for g in grupos:
        tr=train[~train.uid.isin(g)]; ca=train[train.uid.isin(g)]
        m=gbr().fit(tr[cols].to_numpy(), etiqueta(tr.RUL,R))
        Rs.append(np.abs(etiqueta(ca.RUL,R)-m.predict(ca[cols].to_numpy()))); P.append(m.predict(Xt))
    L=np.vstack([P[k][None,:]-Rs[k][:,None] for k in range(K)]); H=np.vstack([P[k][None,:]+Rs[k][:,None] for k in range(K)])
    n=L.shape[0]; k=min(math.ceil((1-ALPHA)*(n+1)),n)
    lo=np.clip(np.partition(L,n-k,axis=0)[n-k],0,R); hi=np.clip(np.partition(H,k-1,axis=0)[k-1],0,R)
    return np.mean(P,axis=0), lo, hi
y=etiqueta(test.RUL,R); tramo=y<=10
def informe(nombre, train, K):
    pm,lo,hi=cvplus(train,K); d=(y>=lo)&(y<=hi)
    r={'experimento':nombre,'unidades':train.uid.nunique(),'ciclos':len(train),'RMSE':float(np.sqrt(np.mean((pm-y)**2))),
       'PICP':float(d.mean()),'MPIW':float((hi-lo).mean()),'PICP_0_10':float(d[tramo].mean()),
       'PICP_c1':float(d[test.Fc.values==1].mean()),'PICP_c2':float(d[test.Fc.values==2].mean()),'PICP_c3':float(d[test.Fc.values==3].mean()),
       'avisos':int((hi<30).sum()),'avisos_ok':int(((hi<30)&(y<30)).sum())}
    print({k:(round(v,3) if isinstance(v,float) else v) for k,v in r.items()}, flush=True); return r
res=[]
res.append(informe('E0 · DS02 (6 unidades)', dev2, 6))
import json
mismo=pd.concat([dev2,otros['DS01-005'],otros['DS03-012']],ignore_index=True)
res.append(informe('E1 · DS02 + DS01 + DS03 (modos de turbina iguales)', mismo, 10))
turb=pd.concat([mismo,otros['DS07']],ignore_index=True)
res.append(informe('E2 · E1 + DS07 (toda falla de turbinas)', turb, 10))
todo=pd.concat([dev2]+list(otros.values()),ignore_index=True)
res.append(informe('E3 · todos los subconjuntos', todo, 10))
esp=todo[todo.modo=='HPT+LPT']
res.append(informe('E4 · especialista HPT+LPT con modo conocido', esp, 10))
pd.DataFrame(res).to_csv(str(__import__('pathlib').Path(__file__).resolve().parents[2] / 'reports/reconstruccion/14_ampliacion_datos.csv'),index=False)
# clasificador de modo con todos los datos, probado en DS02 prueba
clf=GradientBoostingClassifier(random_state=0).fit(todo[cols], todo.modo)
pr=clf.predict(test[cols]); print('clasificador de modo en prueba DS02: acierto', round((pr==test.modo.values).mean(),3), pd.Series(pr).value_counts().to_dict())
