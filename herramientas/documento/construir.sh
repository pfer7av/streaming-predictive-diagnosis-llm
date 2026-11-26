#!/usr/bin/env bash
# Regenera el Trabajo de Investigación desde Borrador_Tesis.tex (que nunca se modifica).
# Uso, desde turbofan-stream/:  bash herramientas/documento/construir.sh
# Requiere python3 con pandas y scipy; pdflatex solo si se quiere compilar localmente (normalmente se compila en Overleaf).
set -e
H="$(cd "$(dirname "$0")" && pwd)"
L="$H/../../../latex"
cd "$H"
python3 -I reestructurar.py "$L/Borrador_Tesis.tex" "$L/Trabajo_Investigacion_FernandezAvila.tex"
python3 -I correcciones.py "$L/Trabajo_Investigacion_FernandezAvila.tex"
# resultados finales (D-26): cada cifra sale de reports/final/, que arma herramientas/ensamblar_final.py
python3 -I resultados.py "$L/Trabajo_Investigacion_FernandezAvila.tex" "$H/../../reports/final"
echo "Listo: latex/Trabajo_Investigacion_FernandezAvila.tex"
