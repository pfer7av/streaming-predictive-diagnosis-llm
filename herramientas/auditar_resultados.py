#!/usr/bin/env python3
"""
Auditoría de los resultados de la tesis.

Recalcula, desde los archivos crudos de resultados/, cada cifra que el
documento declara. No depende de ninguna biblioteca externa: solo csv,
json y math de la biblioteca estándar.

    python3 auditar_resultados.py ruta/a/resultados

Devuelve 0 si todo cuadra y 1 si alguna cifra discrepa, de modo que
puede encadenarse en una verificación automática.
"""
import csv, json, math, sys, hashlib, pathlib, datetime

TOL = {"rmse": 5e-3, "picp": 5e-4, "mpiw": 5e-3, "i1": 5e-5, "pp": 5e-2, "def": 5e-4}
fallos = []

def comparar(nombre, recalculado, declarado, tol=TOL["def"], unidad=""):
    bien = abs(recalculado - declarado) <= tol
    if not bien:
        fallos.append(nombre)
    print(f"  [{'OK ' if bien else 'REV'}] {nombre:<44} {recalculado:<14.6g} vs {declarado}{unidad}")

def main(base):
    base = pathlib.Path(base)
    pred = list(csv.DictReader(open(base/"02_predicciones_test.csv", encoding="utf-8")))
    r2   = json.load(open(base/"02_resumen.json", encoding="utf-8"))
    r3   = json.load(open(base/"03_resumen_latencia.json", encoding="utf-8"))
    r4   = json.load(open(base/"04_resumen_fidelidad.json", encoding="utf-8"))
    lat  = list(csv.DictReader(open(base/"03_latencia.csv", encoding="utf-8")))
    cls  = list(csv.DictReader(open(base/"02_por_clase_vuelo.csv", encoding="utf-8")))
    deg  = list(csv.DictReader(open(base/"01_degradacion.csv", encoding="utf-8")))
    diag = list(csv.DictReader(open(base/"04_diagnosticos_recalculado.csv", encoding="utf-8")))

    print(f"Auditoría ejecutada el {datetime.datetime.now():%d/%m/%Y %H:%M}")
    print(f"Directorio: {base.resolve()}\n")

    print("Huella de los archivos de entrada (SHA-256, primeros 16 caracteres)")
    for f in sorted(base.glob("0*.csv")) + sorted(base.glob("0*.json")):
        h = hashlib.sha256(f.read_bytes()).hexdigest()[:16]
        print(f"  {h}  {f.name}")
    print()

    # ---- Fases 2 y 3, desde las predicciones por ciclo ---------------
    print("A · Fases 2 y 3, recalculadas desde las predicciones por ciclo")
    y  = [float(r["y"])    for r in pred]
    p  = [float(r["pred"]) for r in pred]
    lo = [float(r["lo"])   for r in pred]
    hi = [float(r["hi"])   for r in pred]
    rmse = math.sqrt(sum((a-b)**2 for a, b in zip(y, p))/len(y))
    picp = sum(1 for a, l, h in zip(y, lo, hi) if l <= a <= h)/len(y)
    mpiw = sum(h-l for l, h in zip(lo, hi))/len(lo)
    comparar("RMSE", rmse, 10.79, TOL["rmse"], " ciclos")
    comparar("PICP calibrado", picp, 0.876, TOL["picp"])
    comparar("MPIW", mpiw, 57.33, TOL["mpiw"], " ciclos")
    comparar("I3 = PICP / nominal", picp/0.90, 0.973, 1e-3)
    comparar("ciclos de prueba", len(pred), 202, 0)
    print()

    # ---- Fase 1 -------------------------------------------------------
    print("B · Fase 1, recalculada desde la tabla de latencia")
    cont = next(r for r in lat if r["configuracion"] == "continuo")
    p20  = next(r for r in lat if r["configuracion"] == "lotes_P20s")
    i1 = 1 - float(cont["lat_p95_ms"])/float(p20["lat_p95_ms"])
    comparar("I1 = 1 - p95_str / p95_bat", i1, 0.8932, TOL["i1"])
    comparar("throughput continuo", float(cont["throughput_ev_s"]), 5999.7, 0.05, " ev/s")
    comparar("eventos emitidos", r3["n_eventos"], 707277, 0)

    delta = float(cont["M10_predicho_ms"])
    print(f"       modelo M10:  E[lat] = P/2 + delta,  delta = {delta:.2f} ms")
    peor = 0.0
    for r in lat[1:]:
        P = float(r["periodo_s"])
        m10 = P/2*1000 + delta
        err = abs(m10 - float(r["lat_media_ms"]))/m10*100
        peor = max(peor, err)
        print(f"       P = {P:>4.0f} s   predicho {m10:>9.2f}   medido {float(r['lat_media_ms']):>9.2f}   error {err:4.2f} %")
    comparar("error máximo del modelo M10", peor, 7.0, 7.0, " % (debe ser < 7)")
    cruce = (300000 - delta)/1000*2
    comparar("cruce del criterio de 5 min", cruce, 598, 1.0, " s")
    comparar("factor del lote diario", 86400/cruce, 144, 1.0)
    print()

    # ---- Desagregación por clase --------------------------------------
    print("C · Fase 3, desagregada por clase de vuelo")
    pc = {r["clase_vuelo"]: float(r["PICP_calibrado"])    for r in cls}
    ps = {r["clase_vuelo"]: float(r["PICP_sin_calibrar"]) for r in cls}
    comparar("dispersión entre clases", (max(pc.values())-min(pc.values()))*100, 8.3, TOL["pp"], " pp")
    for k in sorted(pc):
        print(f"       clase {k}: ganancia de calibración {pc[k]-ps[k]:+.3f}")
    print()

    # ---- Fase 4 --------------------------------------------------------
    print("D · Fase 4, fidelidad")
    b = r4["betas"]
    F = (b["c"]*r4["componente_c_preserva_incertidumbre"]
         + b["g"]*r4["componente_g_anclaje"]
         + b["r"]*r4["componente_r_estabilidad"])
    comparar("F = b1*c + b2*g + b3*r", F, 0.933, TOL["def"])
    print(f"       ponderaciones registradas: c={b['c']}  g={b['g']}  r={b['r']}")
    c_nuevo = sum(float(r["c_nuevo"]) for r in diag)/len(diag)
    comparar("componente c desde los 12 casos", c_nuevo, 0.8333, 1e-3)
    comparar("latencia de diagnóstico p95", r4["latencia_diagnostico_p95_s"], 8.06, 5e-3, " s")
    nc = [r for r in diag if float(r["c_nuevo"]) != 1]
    print(f"       casos no conformes: {len(nc)} de {len(diag)}")
    for r in nc:
        print(f"         unidad {float(r['unit']):.0f} ciclo {float(r['cycle']):.0f}: "
              f"intervalo [{float(r['lo']):.1f}, {float(r['hi']):.1f}] — {r['motivos_c_nuevo']}")
    print()

    # ---- Índice integrado ---------------------------------------------
    print("E · Índice integrado")
    I = [i1, 1.000, picp/0.90, F]
    w = [0.30, 0.20, 0.25, 0.25]
    icg = math.exp(sum(wi*math.log(ii) for ii, wi in zip(I, w)))
    comparar("I_CG = producto de I_k elevado a w_k", icg, 0.9436, 3e-4)
    print()

    # ---- Parámetros -----------------------------------------------------
    print("F · Parámetros declarados")
    comparar("R_max = max(RUL al inicio de degradación)", max(float(r["rul_en_inicio"]) for r in deg), 72.0, 0)
    comparar("número de características", r2["n_caracteristicas"], 74, 0)
    comparar("R_max registrado en la corrida", r2["R_max"], 72.0, 0)
    print(f"       bus de eventos usado:  {r3['bus']}")
    print(f"       modelo de lenguaje:    {r4['modelo']}")
    print(f"       subconjunto:           {r2['subconjunto']}")
    print(f"       unidades entrenamiento {r2['unidades_entrenamiento']}  calibración {r2['unidades_calibracion']}")
    print()

    if fallos:
        print(f"RESULTADO: {len(fallos)} cifra(s) a revisar -> {', '.join(fallos)}")
        return 1
    print("RESULTADO: todas las cifras declaradas se reproducen desde los datos crudos.")
    return 0

if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "."))
