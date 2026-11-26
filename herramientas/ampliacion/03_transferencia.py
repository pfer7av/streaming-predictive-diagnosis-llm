import sys; sys.path.insert(0,str(__import__('pathlib').Path(__file__).resolve().parents[2] / 'src'))
import numpy as np, pandas as pd
from sklearn.ensemble import GradientBoostingRegressor
from turbofan import modelo
from turbofan.datos import etiqueta, columnas_caracteristicas
S=__import__('os').environ.get('AMPLIACION_TMP', '/tmp/ampliacion') + '/'; A=__import__('os').environ.get('AMPLIACION_DIR', 'ampliacion_datos') + '/'
cols=columnas_caracteristicas(); R=72.
dev=pd.read_pickle(S+'dev.pkl'); test=pd.read_pickle(S+'test.pkl')
d3=pd.concat([pd.read_csv(A+'N-CMAPSS_DS03-012_dev.csv'),pd.read_csv(A+'N-CMAPSS_DS03-012_test.csv')])
def fit(d): return GradientBoostingRegressor(loss="quantile",alpha=.5,**modelo.HIPERPARAMETROS).fit(d[cols].to_numpy(),etiqueta(d.RUL,R))
def rmse(m,d): return float(np.sqrt(np.mean((m.predict(d[cols].to_numpy())-etiqueta(d.RUL,R))**2)))
m3=fit(d3); m2=fit(dev)
print('DS03 -> DS02 prueba', round(rmse(m3,test),2), '| DS02 dev -> DS02 prueba', round(rmse(m2,test),2), '| DS02 dev -> DS03', round(rmse(m2,d3),2))
cv=[]
for u in d3.unit.unique():
    cv.append(np.mean((fit(d3[d3.unit!=u]).predict(d3[d3.unit==u][cols].to_numpy())-etiqueta(d3[d3.unit==u].RUL,R))**2))
print('DS03 validación por unidad dentro de DS03', round(float(np.sqrt(np.mean(cv))),2))
# ¿difiere la relación sensor-etiqueta? T48 medio en el último ciclo vs RUL
for n,d in (('DS02',pd.concat([dev,test])),('DS03',d3)):
    g=d[d.RUL<=5]; print(n,'T48_mean en últimos 5 ciclos', round(g.T48_mean.mean(),1), ' en RUL>70', round(d[d.RUL>70].T48_mean.mean(),1))
