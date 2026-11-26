# Base de conocimiento del agente de diagnóstico (C5)

Siete documentos, quince fragmentos (el séptimo, `07_firmas_falla.md`, se añadió el
2026-11-22 con el diagnóstico del componente, D-35). Cada fragmento empieza con `## ` y declara su
procedencia en la línea `Procedencia:`. El índice léxico (`turbofan.rag`) segmenta por
esos encabezados.

**Reconstrucción.** El corpus original se perdió con el servidor el 2026-11-16 (D-18).
Estos documentos se rehicieron el 2026-11-17 a partir de lo que el documento de tesis
declara (diez fragmentos, seis documentos, tres de literatura, siete propios, tres
marcados como no validados por un fabricante) y de los nombres de archivo que registra
`reports/04_diagnosticos.csv`. No son el texto original.

Desde D-35 los fragmentos se indexan también en una base vectorial (Qdrant) con el DAG
`indexar_conocimiento`; la recuperación combina BM25 y vectores.

Este archivo no se indexa.
