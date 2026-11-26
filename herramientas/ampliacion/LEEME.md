# Ampliación de datos con el resto de N-CMAPSS (experimento, 2026-11-20)

Pregunta: ¿entrenar con motores de otros subconjuntos mejora el pronóstico y el intervalo
sobre los tres motores de prueba de DS02?

1. `01_descargar_y_agregar.py` descarga en flujo el paquete completo de la NASA (15,8 GB) y
   reduce cada `.h5` a vectores por ciclo (carpeta de la variable `AMPLIACION_DIR`, fuera del repo).
   DS08d no pudo leerse: el archivo del paquete está truncado.
2. `02_experimento.py` compara CV+ con distintos conjuntos de entrenamiento.
   Resultado: `reports/reconstruccion/14_ampliacion_datos.csv`.
3. `03_transferencia.py`: un modelo entrenado en DS03 (mismo modo de falla que DS02) da
   RMSE 22,8 sobre la prueba de DS02, y uno entrenado en DS02 da 22,4 sobre DS03, frente a
   ~11 dentro de cada subconjunto: los subconjuntos no son intercambiables.

Las carpetas de trabajo se fijan con las variables `AMPLIACION_DIR` (vectores agregados) y
`AMPLIACION_TMP` (archivos intermedios). Son registro del experimento, no parte del flujo
reproducible del documento.
