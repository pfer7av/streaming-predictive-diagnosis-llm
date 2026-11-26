#!/usr/bin/env python3
"""
Correcciones de contenido derivadas de la revisión independiente del 2026-11-16.

Se aplica sobre la salida de reestructurar.py. Cada edición debe encontrar su texto
exactamente una vez; si no, el script se detiene sin escribir nada.
"""
import sys, pathlib, re
P = pathlib.Path(sys.argv[1]); doc = P.read_text(encoding="utf-8")
hechas = []

def cambia(nombre, viejo, nuevo, veces=1):
    global doc
    n = doc.count(viejo)
    if n != veces:
        sys.exit(f"[{nombre}] esperaba {veces} coincidencia(s), hay {n}: «{viejo[:80]}»")
    doc = doc.replace(viejo, nuevo); hechas.append(nombre)

def tramo(nombre, ini, fin, nuevo, incluir_fin=False):
    """Sustituye desde `ini` (incluido) hasta `fin` (excluido salvo incluir_fin)."""
    global doc
    i = doc.find(ini)
    if i < 0 or doc.count(ini) != 1: sys.exit(f"[{nombre}] inicio no único/no hallado: «{ini[:70]}»")
    j = doc.find(fin, i + len(ini))
    if j < 0: sys.exit(f"[{nombre}] fin no hallado: «{fin[:70]}»")
    if incluir_fin: j += len(fin)
    doc = doc[:i] + nuevo + doc[j:]; hechas.append(nombre)

# ======================================================================= RESUMEN
cambia("resumen-resultados",
 "El índice obtenido es de 0,9436 frente a una meta de 0,80. El procesamiento continuo redujo la latencia de predicción en percentil 95 en un 89,3 \\%; el modelo teórico",
 "El índice obtenido es de 0,9436 frente a una meta de 0,80, con tres de los cuatro indicadores sobre su meta. El procesamiento continuo redujo la latencia de predicción en percentil 95 en un 89,3 \\%, por debajo de la meta del 90 \\%, y el percentil 95 del camino continuo, 2\\,062 ms, excede en un 3 \\% la especificación de 2\\,000 ms; el modelo teórico")
cambia("resumen-cobertura",
 "La calibración conforme elevó la cobertura empírica del intervalo de 0,827 a 0,876 frente a un valor nominal de 0,900, y su desagregación por clase de vuelo reveló una dispersión de 8,3 puntos porcentuales atribuible al incumplimiento de la condición de intercambiabilidad entre particiones.",
 "La calibración conforme elevó la cobertura empírica del intervalo de 0,827 a 0,876 frente a un valor nominal de 0,900; con 202 ciclos de prueba, la diferencia restante respecto del nominal no es estadísticamente significativa. La desagregación por clase de vuelo mostró una dispersión de 8,3 puntos porcentuales, compatible con el desplazamiento de covariables que el conjunto introduce deliberadamente entre particiones.")
cambia("resumen-aporte", "El aporte esperado es una arquitectura de referencia, reproducible y empaquetada en contenedores, que procesa",
 "El aporte es una arquitectura de referencia, especificada en sus componentes y contratos de datos y verificada mediante un prototipo, que procesa")

# ======================================================================= ABSTRACT
cambia("abstract-calco1", "yet it exhibits three simultaneous discontinuities.", "yet it leaves three gaps that converge in the same system.")
cambia("abstract-calco2", "so that the computed confidence interval dissolves when it is turned into text.",
 "so that the computed confidence interval does not survive its translation into natural language.")
cambia("abstract-resultados",
 "The index obtained is 0.9436 against a target of 0.80. Continuous processing reduced 95th-percentile prediction latency by 89.3 \\%;",
 "The index obtained is 0.9436 against a target of 0.80, with three of the four indicators above their targets. Continuous processing reduced 95th-percentile prediction latency by 89.3 \\%, short of the 90 \\% target, and the 95th percentile of the continuous path, 2\\,062 ms, exceeds the 2\\,000 ms specification by 3 \\%;")
cambia("abstract-cobertura",
 "Conformal calibration raised the empirical coverage of the interval from 0.827 to 0.876 against a nominal value of 0.900, and its breakdown by flight class revealed a spread of 8.3 percentage points attributable to the violation of the exchangeability condition between partitions.",
 "Conformal calibration raised the empirical coverage of the interval from 0.827 to 0.876 against a nominal value of 0.900; with 202 test cycles, the remaining difference from the nominal value is not statistically significant. The breakdown by flight class showed a spread of 8.3 percentage points, consistent with the covariate shift that the dataset deliberately introduces between partitions.")
cambia("abstract-aporte", "The expected contribution is a reference architecture, reproducible and packaged in containers, which processes",
 "The contribution is a reference architecture, specified in its components and data contracts and verified through a prototype, which processes")

# ======================================================================= 1.1 GENERALIDADES
cambia("generalidades-resultados",
 "El procesamiento continuo redujo la latencia de predicción en percentil 95 de 19\\,305 a 2\\,062 ms, con un throughput sostenido de 5\\,999,7 eventos por segundo y sin pérdida de eventos. El modelo teórico de latencia por lotes quedó validado con un error inferior al 7 \\% en los tres periodos ensayados, lo que permitió establecer analíticamente que el procesamiento por lotes incumple el criterio de cinco minutos a partir de un periodo de diez minutos. La precisión no se degradó entre paradigmas. La calibración conforme elevó la cobertura del intervalo en 4,9 puntos porcentuales sin alcanzar el valor nominal, y la desagregación por clase de vuelo identificó la causa.",
 "El procesamiento continuo redujo la latencia de predicción en percentil 95 de 19\\,305 a 2\\,062 ms, con un throughput sostenido de 5\\,999,7 eventos por segundo y sin pérdida de eventos; la reducción, del 89,3 \\%, queda por debajo de la meta del 90 \\%, y el percentil 95 del camino continuo excede en un 3 \\% la especificación de 2\\,000 ms. El modelo teórico de latencia por lotes quedó validado con un error inferior al 7 \\% en los tres periodos ensayados, lo que permitió establecer analíticamente que el procesamiento por lotes incumple el criterio de cinco minutos a partir de un periodo de diez minutos. Ningún evento se perdió en ninguno de los dos paradigmas, de modo que el modelo recibió las mismas entradas en ambos. La calibración conforme elevó la cobertura del intervalo en 5,0 puntos porcentuales sin alcanzar el valor nominal, aunque la diferencia restante no es estadísticamente significativa con la muestra disponible.")
cambia("generalidades-aporte", "El trabajo aporta una arquitectura de referencia reproducible, empaquetada en contenedores, que atiende los tres vacíos identificados.",
 "El trabajo aporta una arquitectura de referencia, especificada en sus componentes y contratos de datos, y un prototipo que verifica sus propiedades centrales sobre un conjunto de datos público; ambos atienden los tres vacíos identificados.")

# ======================================================================= 1.6 y 1.7: alcance de lo implementado
cambia("justificacion-contenedores", "La arquitectura propuesta se construye íntegramente con componentes de código abierto y se empaqueta en contenedores,",
 "La arquitectura propuesta se especifica íntegramente con componentes de código abierto, empaquetables en contenedores,")
cambia("alcance-producto", "El producto que se obtiene es un sistema integrado, empaquetado en contenedores y reproducible, que recibe",
 "El producto que se obtiene es una arquitectura especificada en sus componentes y contratos de datos, más un prototipo que la implementa en sus funciones esenciales y que recibe")
cambia("recursos-tecnicos",
 "empleando software de código abierto: Apache Kafka para el bus de eventos, Spark Structured Streaming para el procesamiento, Delta Lake para la persistencia, Apache Airflow para la orquestación por lotes, scikit-learn y PyTorch para el modelado, MLflow para el ciclo de vida del modelo y Docker Compose para el empaquetado.",
 "empleando software de código abierto. El diseño especifica Apache Kafka para el bus de eventos, Spark Structured Streaming para el procesamiento, Delta Lake para la persistencia, Apache Airflow para la orquestación por lotes, MLflow para el ciclo de vida del modelo y Docker Compose para el empaquetado. El prototipo evaluado se implementó en Python, con scikit-learn para el modelado; qué componentes del diseño se ejercitaron y cuáles no se precisa en el apartado siguiente.")
cambia("alcance-implementacion",
 r"\textbf{Validez del instrumento de medición de la fidelidad.}",
 r"""\textbf{Alcance de la implementación evaluada.} La arquitectura se especifica completa en el Capítulo II, pero el experimento se ejecutó sobre un prototipo que implementa sus funciones esenciales con los medios mínimos. La Tabla~\ref{tab:alcanceimpl} distingue lo diseñado de lo ejercitado. Las propiedades que el trabajo mide \textemdash{}procesamiento evento por evento frente a procesamiento por lotes, calibración del intervalo y fidelidad del diagnóstico\textemdash{} dependen de la lógica de cada capa y de los contratos de datos entre ellas, no del producto concreto que las aloja, y es esa lógica la que el prototipo implementa. Lo que el prototipo no verifica son las propiedades propias de los componentes no ejercitados: tolerancia a fallas del bus distribuido, persistencia transaccional, orquestación programada y gestión de versiones del modelo.

\begin{table}[H]
\centering
\footnotesize
\caption{Componentes diseñados y componentes ejercitados en el experimento}
\label{tab:alcanceimpl}
\begin{tabular}{p{2.8cm} p{3.1cm} p{5.1cm} p{2.3cm}}
\toprule
\textbf{Función} & \textbf{Diseño} & \textbf{Prototipo evaluado} & \textbf{Estado} \\
\midrule
Bus de eventos & Apache Kafka & Cola en memoria con el mismo contrato productor--consumidor & Sustituido \\
Procesamiento continuo & Spark Structured Streaming & Consumidor en Python que procesa cada evento al llegar & Sustituido \\
Procesamiento por lotes & Apache Airflow & Consumidor en Python que acumula y procesa con periodo $P$ & Sustituido \\
Persistencia & Delta Lake & Archivos CSV y JSON & Sustituido \\
Pronóstico y calibración & scikit-learn & scikit-learn & Ejercitado \\
Modelo secuencial & PyTorch & --- & Diferido \\
Ciclo de vida del modelo & MLflow & Modelo entrenado y congelado en la corrida & No ejercitado \\
Diagnóstico & Recuperación y modelo de lenguaje & Índice léxico y modelo de lenguaje externo & Ejercitado \\
Demostración & Streamlit & --- & No ejercitado \\
Empaquetado & Docker Compose & Ejecución directa de los programas & No ejercitado \\
\bottomrule
\end{tabular}
\end{table}

\textbf{Validez del instrumento de medición de la fidelidad.}""")
cambia("comprobador-valor-previo",
 "La consecuencia metodológica es que el instrumento no puede darse por válido sin\nexaminar los motivos de incumplimiento caso por caso, y así se procedió.",
 "La última de esas correcciones \\textemdash{}la del redondeo\\textemdash{} se aplicó después de la primera calificación completa, y cambió el resultado: con el comprobador anterior, la componente de preservación de la incertidumbre resultaba de 0,417 y la fidelidad de 0,767, por debajo de la meta; corregido, y recalificados los mismos doce textos sin volver a generarlos, resultan de 0,833 y 0,933. Los dos casos que siguen siendo no conformes lo son por una regla que ya figuraba en la primera calificación: afirmar un cruce de umbral que el intervalo no respalda. Ambas calificaciones se conservan en los archivos de resultados.\n\nLa consecuencia metodológica es que el instrumento no puede darse por válido sin\nexaminar los motivos de incumplimiento caso por caso, y así se procedió.")
cambia("periodo-ejecucion", r"El periodo de ejecución comprende \pendiente{N} meses.", r"El periodo de ejecución comprende \pendiente{N} meses.")  # dato del autor, se deja marcado

# ======================================================================= CAP. II: 1 Hz con su fuente, M15
cambia("ac2021-1hz",
 "con trayectorias completas de degradación hasta la falla, siete modos de falla y muestreo a 1 Hz. Aporta el banco de pruebas",
 "con trayectorias completas de degradación hasta la falla y siete modos de falla. Su documentación técnica fija el muestreo en 1 Hz y precisa que solo se registra la porción del vuelo por encima de 10\\,000 pies (Arias Chao et al., 2020). Aporta el banco de pruebas")
cambia("limitaciones-1hz", "perfiles de vuelo completos muestreados a 1 Hz (Arias Chao et al., 2021).",
 "perfiles de vuelo muestreados a 1 Hz, de los que se registra la porción por encima de 10\\,000 pies (Arias Chao et al., 2020, 2021).")
cambia("M15",
 r"\subsubsection{Normas y estándares}",
 r"""\encabezado{M15 --- Indicadores normalizados e índice integrado}

Los resultados de las cuatro fases se expresan como indicadores adimensionales en $[0, 1]$:
\begin{equation}
I_1 = 1 - \frac{\Lambda^{str}_{p95}}{\Lambda^{bat}_{p95}} \qquad I_2 = 1 - \frac{\big|\text{RMSE}^{str} - \text{RMSE}^{bat}\big|}{\text{RMSE}^{bat}} \qquad I_3 = 1 - \frac{\big|\text{PICP} - (1-\alpha)\big|}{1-\alpha} \qquad I_4 = F
\end{equation}
y se integran en un índice único mediante su media geométrica ponderada:
\begin{equation}
I_{CG} = \prod_{k=1}^{4} I_k^{\,w_k}, \qquad \sum_{k=1}^{4} w_k = 1, \qquad w_k > 0
\end{equation}

con $w_1 = 0{,}30$ para la oportunidad, $w_2 = 0{,}20$ para la no inferioridad de la precisión, y $w_3 = w_4 = 0{,}25$ para la calibración y la fidelidad. La meta es $I_{CG} \geq 0{,}80$. Las ponderaciones se declararon en la etapa de diseño, en el documento de la Primera Práctica del 5 de octubre de 2026, antes de la ejecución experimental: el mayor peso corresponde a la oportunidad por ser el objeto de la variable dependiente; calibración y fidelidad reciben pesos iguales por ser las dos componentes del aporte metodológico; y la no inferioridad recibe el menor por tratarse de una condición de control.

\textbf{Descripción.} La media geométrica, y no la aritmética, responde a la naturaleza serial de la arquitectura: las capas están encadenadas y el resultado de cada una es insumo de la siguiente. Un diagnóstico de latencia excelente que afirme certezas falsas no es parcialmente útil. La media geométrica cumple que $\exists\, k : I_k \rightarrow 0 \Rightarrow I_{CG} \rightarrow 0$, de modo que ningún indicador puede ser compensado por los demás; la aritmética permitiría que un valor alto en uno compensara un valor nulo en otro.

\subsubsection{Normas y estándares}""")

# ======================================================================= PARÁMETROS DECLARADOS vs EJECUTADOS
cambia("param-ventana",
 r"Longitud de la ventana deslizante & $L$ & 50 ciclos & Valor empleado por el estado del arte en este subconjunto \\",
 r"Unidad de agregación de la línea base & --- & Ciclo de vuelo completo & La línea base agrega cada vuelo en estadísticos; una ventana deslizante de $L = 50$ ciclos se reserva para el modelo secuencial \\")
cambia("param-particion",
 r"Criterio de partición de calibración & --- & Por unidad, nunca por filas & Con ventanas deslizantes de desplazamiento unitario el solapamiento entre ventanas vecinas supera el 95 \%. Particionar por filas filtraría información entre calibración y prueba y rompería la garantía de cobertura en silencio \\",
 r"Criterio de partición de calibración & --- & Por unidad, nunca por filas ni por ciclos & Los ciclos de una misma unidad comparten su trayectoria de degradación. Particionar por filas o por ciclos pondría ciclos contiguos de la misma unidad a ambos lados de la división, filtraría información entre calibración y prueba y haría optimista la cobertura sin que nada lo delate \\")
cambia("param-tasa",
 r"Tasa de reproducción del generador & $r$ & Variable, 10--2000 ev/s & Permite caracterizar la latencia en función de la carga \\",
 r"Tasa de reproducción del generador & $r$ & 6\,000 ev/s & Tasa única del experimento; caracterizar la latencia en función de la carga queda como trabajo futuro \\")
cambia("fase3-param-rho",
 r"proporción del conjunto de calibración $\rho_{cal} = 0{,}20$; criterio de partición por unidad de motor y nunca por filas;",
 r"conjunto de calibración formado por dos de las seis unidades de desarrollo (137 de 446 ciclos); criterio de partición por unidad de motor y nunca por filas;")
cambia("fase3-param-justif",
 "El criterio de partición es una especificación y no una preferencia. Con ventanas deslizantes de desplazamiento unitario, el solapamiento entre ventanas vecinas supera el 95\\,\\%; particionar por filas colocaría ventanas casi idénticas a ambos lados de la división y la cobertura observada resultaría optimista sin que nada lo delate.",
 "El criterio de partición es una especificación y no una preferencia. Los ciclos consecutivos de una misma unidad tienen estados de salud y etiquetas casi iguales; particionar por filas o por ciclos los colocaría a ambos lados de la división y la cobertura observada resultaría optimista sin que nada lo delate. Con ventanas deslizantes de desplazamiento unitario, como las del modelo secuencial, el efecto se agrava, porque ventanas vecinas comparten más del 95\\,\\% de sus muestras.")
cambia("fase3-calc-justif",
 "El criterio de\npartición por unidad se sostiene, por tanto, sobre el argumento del solapamiento entre\nventanas vecinas \\textemdash{}superior al 95 \\% con desplazamiento unitario\\textemdash{} y no sobre una\nmedición del sesgo contrario.",
 "El criterio de\npartición por unidad se sostiene, por tanto, sobre el argumento de la correlación entre\nciclos de una misma unidad, y no sobre una medición del sesgo contrario.")
cambia("dataset-ds08",
 "Se emplean dos subconjuntos con propósitos distintos: DS02, de nueve unidades, para la comparación de precisión contra la literatura; y DS08, de 54 unidades, para el experimento de oportunidad y el perfil de flota.",
 "Se emplea el subconjunto DS02, de nueve unidades, tanto para la comparación de precisión contra la literatura como para el experimento de oportunidad. El diseño reservaba DS08 para el perfil de flota; su caracterización queda como trabajo futuro.")
cambia("anexoA-muestra", r"\textbf{Muestra:} subconjuntos DS02 (9 unidades) y DS08 (54 unidades).",
 r"\textbf{Muestra:} subconjunto DS02 (9 unidades).")
cambia("rmax-sensibilidad",
 "Se reportará la sensibilidad del desempeño en el\nintervalo admisible de 40 a 72 ciclos durante la Fase 2.",
 "El análisis de sensibilidad del desempeño en el\nintervalo admisible de 40 a 72 ciclos no se ejecutó y queda recogido en las recomendaciones.")

# ======================================================================= TABLA 4 y TABLA 9
cambia("tabla4-indice", r"C5 & Base de conocimiento & Índice vectorial &", r"C5 & Base de conocimiento & Índice léxico; vectorial denso como alternativa &")
cambia("tabla9-continuo", r"Nivel aplicado & Procesamiento continuo, con Spark Structured Streaming sobre Kafka &",
 r"Nivel aplicado & Procesamiento continuo: cada evento se procesa al llegar &")
cambia("tabla9-lotes", r" & Procesamiento por lotes, con ejecuciones programadas de Airflow &",
 r" & Procesamiento por lotes: los eventos se acumulan y se procesan cada periodo $P$ &")

# ======================================================================= FASE 1: observación resuelta, extrapolación
tramo("fase1-observacion",
 r"\textbf{Observación pendiente de verificación.}",
 "\n\n",
 r"""\textbf{Duración registrada de los vuelos.} Las duraciones medias medidas \textemdash{}0,57 horas para la unidad de clase 1, 1,80 para la de clase 2 y entre 3,1 y 3,5 para las de clase 3\textemdash{} son menores que los rangos con que se definen las clases (1 a 3, 3 a 5 y más de 5 horas). La documentación técnica del conjunto lo explica: las clases se definen por la duración total del vuelo, pero solo se registra el ascenso, el crucero y el descenso por encima de 10\,000 pies, y el muestreo es de 1 Hz (Arias Chao et al., 2020). El dato es verificable sobre el propio archivo: la documentación atribuye a la unidad de prueba 14 unas 160 mil segundos de vuelo, y el archivo contiene 156\,778 observaciones de esa unidad. La premisa de procesamiento a tasa nativa queda, por tanto, confirmada, y el periodo de lote por vuelo empleado más adelante, basado en la duración registrada, es una cota inferior conservadora del periodo real.""", incluir_fin=False)

# ======================================================================= FASE 2 (Cap. III)
cambia("fase2-clase1",
 "presenta un error un 50\\,\\% superior al de las unidades de clases 2 y 3.\nEs la primera manifestación medida del desplazamiento de covariables detectado en la\nFase 1: el conjunto de entrenamiento no contiene ninguna unidad de clase 1.",
 "presenta un error entre un 48 y un 50\\,\\% superior al de las unidades de clases 2 y 3.\nEl resultado es compatible con el desplazamiento de covariables detectado en la\nFase 1 \\textemdash{}el conjunto de entrenamiento no contiene ninguna unidad de clase 1\\textemdash{}, aunque\ncon una sola unidad por clase no puede separarse del efecto de la unidad concreta.")
cambia("fase2-noinferioridad",
 "La verificación directa, comparando el error\ncalculado por separado en cada rama, queda declarada como pendiente.",
 "La verificación directa, comparando el error\ncalculado por separado en cada rama, no se ejecutó. Además, el experimento de latencia\nreprodujo 80 de los 202 ciclos de prueba: la identidad de las entradas está\nobservada sobre esos 80 y, para los restantes, se apoya en que el cálculo de\ncaracterísticas es el mismo y determinista en ambos caminos.")

# ======================================================================= FASE 3 (Cap. III)
cambia("fase3-ganancia", "de 0,827 a 0,876, una ganancia de 4,9 puntos porcentuales, a cambio de un",
 "de 0,827 a 0,876, una ganancia de 5,0 puntos porcentuales, a cambio de un")
tramo("fase3-nominal",
 r"\textbf{Pero la cobertura nominal no se alcanza.}",
 r"\begin{table}[H]",
 r"""\textbf{La cobertura queda por debajo del nominal, dentro de la fluctuación muestral.} El
valor obtenido, 0,876, queda 2,4 puntos por debajo del 0,900 declarado. La garantía de
la predicción conforme es marginal: acota la probabilidad de cobertura promediada sobre
las posibles muestras de calibración y de prueba, no la proporción observada en una
muestra concreta. Con 202 ciclos, si la cobertura real fuera exactamente 0,900, la
probabilidad de observar 177 aciertos o menos sería de 0,16 bajo independencia; como
los ciclos de una misma unidad están correlacionados, el número efectivo de
observaciones independientes es menor y la evidencia contra el nominal, más débil
todavía. El resultado no permite afirmar que la garantía se haya incumplido, ni
tampoco que se haya cumplido.

Hay, con todo, una razón para esperar subcobertura en este experimento. La garantía
exige intercambiabilidad entre el conjunto de calibración y las observaciones futuras.
La Fase 1 estableció que las unidades de desarrollo \textemdash{}y por tanto las de
calibración\textemdash{} pertenecen todas a la clase de vuelo 3, mientras que el conjunto de
prueba contiene una unidad de cada clase. Ese desplazamiento es deliberado en el diseño
del conjunto (Biggio et al., 2021), y bajo él la intercambiabilidad no está asegurada.

""")
cambia("tabla-clase-ganancias",
 "1 & 14 & 76 & 0,816 & 0,842 & $+$0,026 \\\\\n2 & 15 & 67 & 0,896 & 0,925 & $+$0,029 \\\\\n3 & 11 & 59 & 0,763 & 0,864 & $+$0,101 \\\\\n\\midrule\n\\multicolumn{2}{r}{\\textbf{Conjunto}} & \\textbf{202} & \\textbf{0,827} & \\textbf{0,876} & $+$\\textbf{0,049} \\\\\n\\bottomrule\n\\end{tabular}",
 "1 & 14 & 76 & 0,816 & 0,842 & $+$0,026 \\\\\n2 & 15 & 67 & 0,896 & 0,925 & $+$0,030 \\\\\n3 & 11 & 59 & 0,763 & 0,864 & $+$0,102 \\\\\n\\midrule\n\\multicolumn{2}{r}{\\textbf{Conjunto}} & \\textbf{202} & \\textbf{0,827} & \\textbf{0,876} & $+$\\textbf{0,050} \\\\\n\\bottomrule\n\\end{tabular}\n\n\\raggedright\\footnotesize\\textit{Nota.} Las ganancias se calculan con los valores sin redondear.")
tramo("fase3-desagregacion",
 "La desagregación confirma el diagnóstico desde dos ángulos.",
 r"\textbf{Sobre el indicador $I_3$.}",
 r"""La desagregación muestra una dispersión entre clases de 8,3 puntos porcentuales
\textemdash{}de 0,842 en clase 1 a 0,925 en clase 2\textemdash{}, que la cifra agregada de 0,876 oculta.
El patrón es compatible con el desplazamiento de covariables, pero no lo demuestra. A
favor: la ganancia de la calibración es más de tres veces mayor en la clase 3, la de
las unidades con las que se calibró, que en las clases 1 y 2, lo que indica que la
corrección conforme aprende la escala del error allí donde tiene datos. En contra: la
clase 3 también queda por debajo del nominal (0,864), y la clase 2, ausente de la
calibración, lo supera. Con una sola unidad por clase en el conjunto de prueba,
ninguna de las coberturas por clase se distingue del nominal con significancia
\textemdash{}para la clase 1, la más baja, la probabilidad correspondiente es de 0,07\textemdash{}, y la
diferencia entre clases puede deberse tanto al régimen de vuelo como a las
particularidades de cada unidad.

Este resultado justifica el requisito de reportar la cobertura desagregada,
incorporado al procedimiento tras el hallazgo de la Fase 1: el valor agregado oculta
que el intervalo queda por debajo del nominal en dos de las tres unidades evaluadas.
Determinar si esa diferencia es sistemática exige más unidades por clase, lo que se
recoge en las recomendaciones.

""")
cambia("fase3-I3",
 "meta declarada de 0,95. El indicador se cumple mientras la garantía no. La causa es\nque $I_3$,",
 "meta declarada de 0,95. El indicador se cumple aunque la cobertura puntual quede bajo\nel nominal. La razón es que $I_3$,")
cambia("fase3-I3-promesa",
 "un intervalo que cubre el 87,6\\,\\%\nmientras declara cubrir el 90\\,\\% está emitiendo una promesa falsa, mientras que uno\nque cubre de más es solo conservador.",
 "un intervalo que cubre menos de lo\nque declara induce una confianza injustificada, mientras que uno que cubre de más es\nsolo conservador.")
cambia("fase3-producto", "un intervalo de predicción con cobertura verificada, junto con el contrato de datos",
 "un intervalo de predicción con cobertura medida y desagregada por clase de vuelo, junto con el contrato de datos")

# ======================================================================= PRODUCTOS DE FASE
cambia("fase1-producto", "Canal de datos instrumentado, desplegable mediante un archivo de composición de contenedores, que recibe eventos de telemetría a tasa nativa, calcula características sobre ventana deslizante,",
 "Canal de datos instrumentado, implementado como prototipo con una cola de eventos en memoria, que recibe eventos de telemetría a tasa nativa, calcula características por ciclo de vuelo,")
cambia("fase2-producto", "Modelo de pronóstico de vida útil remanente, entrenado sobre variables medibles exclusivamente, versionado en el registro de ciclo de vida y desplegado como operación de inferencia por evento en ambos caminos de procesamiento,",
 "Modelo de pronóstico de vida útil remanente, entrenado sobre variables medibles exclusivamente, congelado tras el entrenamiento y aplicado como operación de inferencia en ambos caminos de procesamiento,")

# ======================================================================= FASE 4: valor original de F
cambia("fase4-F-original",
 r"\textbf{Anclaje y estabilidad.} Ambas componentes alcanzan el valor máximo.",
 r"""Los valores corresponden a la calificación con el comprobador corregido. La primera calificación completa daba $c = 0{,}417$ y $F = 0{,}767$, porque el comprobador exigía los extremos del intervalo redondeados a entero y marcaba como incumplimiento los textos que los expresaban con un decimal, como en «entre 20.7 y 28.4 ciclos». Corregido el defecto, se recalificaron los mismos doce textos sin generarlos de nuevo. El procedimiento y su efecto se declaran entre las limitaciones.

\textbf{Anclaje y estabilidad.} Ambas componentes alcanzan el valor máximo.""")
cambia("fase4-ED02",
 "El 100 \\% de los diagnósticos se entregó dentro del\ncriterio, con un margen de treinta y siete veces. La especificación ED-02 se cumple.",
 "El 100 \\% de los diagnósticos se entregó dentro del\ncriterio, con un margen de treinta y siete veces. La cifra corresponde a la generación;\nsumando la latencia de predicción, de 2,06 s en percentil 95, el total sigue muy por\ndebajo de los 300 s. La especificación ED-02 se cumple.")
cambia("fase4-calco", "el\nintervalo cuidadosamente calibrado puede disolverse al convertirse en texto,",
 "el\nintervalo cuidadosamente calibrado puede no sobrevivir a su traducción a texto,")

# ======================================================================= MATRIZ DE VERIFICACIÓN
cambia("verif-EF",
 r"EF-01 a EF-11 & Inspección del sistema en ejecución y revisión del registro de eventos & Cumplimiento de cada especificación funcional & Cumple \\",
 r"""EF-01, EF-03, EF-04, EF-06, EF-08, EF-09, EF-11 & Inspección del prototipo en ejecución y revisión del registro de eventos & Cumplimiento de cada especificación funcional & Cumple \\
EF-02 & Inspección del cálculo de características & Agregación sobre ventana deslizante & Cumple con variación: la agregación es por ciclo de vuelo completo \\
EF-05 & Fidelidad del diagnóstico (ED-06) & No afirma mayor certeza que la calculada & Cumple parcialmente: 2 de 12 diagnósticos afirman un cruce no respaldado \\
EF-07 & Inducción de fallas transitorias & Sin pérdida ni duplicación & No verificado: no se indujeron fallas \\
EF-10 & Reentrenamiento con el servicio activo & Sin interrupción del servicio & No verificado (ver ED-08) \\""")
cambia("verif-ED07",
 r"ED-07 & Conteo diferencial emitidos frente a procesados & Pérdida nula & 707\,277 de 707\,277. Cumple \\",
 r"ED-07 & Conteo diferencial emitidos frente a procesados & Pérdida nula ante falla transitoria & 707\,277 de 707\,277 en operación normal. Falla transitoria no inducida: verificado parcialmente \\")
cambia("verif-ED04", r"ED-04 & Observaciones contenidas en el intervalo & $\text{PICP} \geq 0{,}90$ & 0,876. \textbf{No cumple} \\",
 r"ED-04 & Observaciones contenidas en el intervalo & $\text{PICP} \geq 0{,}90$ & 0,876. \textbf{No cumple} en el valor puntual; diferencia no significativa \\")
cambia("verif-ED05", r"ED-05 & Contraste de no inferioridad entre paradigmas & Diferencia $\leq \varepsilon$ & Diferencia nula. Cumple \\",
 r"ED-05 & Contraste de no inferioridad entre paradigmas & Diferencia $\leq \varepsilon$ & Entradas idénticas en ambos caminos. Cumple por equivalencia; error por rama no medido \\")

# ======================================================================= CAP. IV
cambia("cap4-indicadores", "definida en el apartado de indicadores normalizados.", "definida en el modelo M15.")
cambia("cap4-modelo", "Los resultados de las cuatro fases se integran mediante el modelo de agregación declarado en el Capítulo II.",
 "Los resultados de las cuatro fases se integran mediante el modelo de agregación M15, declarado en el Capítulo II.")
cambia("cap4-fase3",
 "Sin embargo, la cobertura nominal de 0,900 no se alcanza, y la desagregación por\nclase de vuelo revela una dispersión de 8,3 puntos porcentuales entre clases. Este es\nel resultado más relevante de la fase y se analiza en detalle en los apartados\nsiguientes: la garantía de cobertura falla porque su condición de intercambiabilidad\nno se satisface, y no porque el método esté mal aplicado.",
 "La cobertura puntual queda 2,4 puntos por debajo del nominal de 0,900, diferencia que\nno es estadísticamente significativa con 202 ciclos. La desagregación por clase de\nvuelo revela una dispersión de 8,3 puntos porcentuales, compatible con el\ndesplazamiento de covariables entre calibración y prueba pero no suficiente para\natribuírsela: la clase 3, la de las unidades de calibración, también queda por debajo\ndel nominal. Este es el resultado más relevante de la fase y se analiza en los\napartados siguientes.")
tramo("cap4-analisis",
 r"\subsection{Análisis de resultados}",
 r"\subsection{Evaluación del cumplimiento de los objetivos}",
 r"""\subsection{Análisis de resultados}

El análisis se organiza en torno a cuatro cuestiones.

\textbf{Sobre la magnitud y el origen de la diferencia de latencia.} El modelo teórico M10 predice que la latencia esperada bajo el paradigma por lotes es la mitad del periodo de programación más el tiempo de cómputo. Con el tiempo de cómputo medido en el camino continuo, $\delta = 961$ ms, la predicción se ajusta a la latencia media medida con errores de 4,5 \%, 6,3 \% y 3,4 \% para periodos de 1, 5 y 20 s, calculados respecto del valor predicho. Al ajustarse, la latencia por lotes se descompone en dos términos de naturaleza distinta: $P/2$, que depende solo de la programación del lote, y $\delta$, que depende del equipo. Para periodos de operación \textemdash{}un vuelo, una hora, un día\textemdash{} el primero domina por varios órdenes de magnitud, de modo que el periodo de cruce de diez minutos no depende del banco de pruebas: un equipo diez veces más rápido reduciría $\delta$ sin mover apreciablemente el cruce.

\textbf{Sobre la precisión entre paradigmas.} No se observó pérdida de precisión, y el mecanismo por el que podría haberse producido \textemdash{}el descarte de eventos por arribo tardío\textemdash{} no se activó: los 707\,277 eventos emitidos se procesaron en las cuatro configuraciones. El otro mecanismo identificado de antemano, la alineación distinta de los bordes de ventana, no aplica a la línea base, que agrega por ciclo de vuelo completo. La no inferioridad queda así sostenida por la identidad de las entradas y no por una comparación de errores medidos por separado, y su alcance es el de las condiciones ensayadas: una tasa de llegada superior a la capacidad del consumidor produciría descarte y podría hacer divergir la precisión.

\textbf{Sobre el aporte del paso de calibración.} La calibración conforme elevó la cobertura en 5,0 puntos porcentuales, de 0,827 a 0,876. Diao et al. (2026) reportan, sobre el conjunto predecesor, ascensos desde valores de entre 0,590 y 0,722 hasta valores de entre 0,793 y 0,806, para un nominal de 0,80. La diferencia de magnitud tiene una primera lectura directa: la subcobertura de partida es aquí menor \textemdash{}7,3 puntos bajo el nominal, frente a entre 8 y 21 en aquel trabajo\textemdash{} y queda menos que corregir. Una segunda lectura, compatible con la primera, es la heterogeneidad de régimen de vuelo entre las particiones de N-CMAPSS, ausente en el conjunto predecesor.

\textbf{Sobre qué componente de la fidelidad resulta limitante.} La componente limitante es la preservación de la incertidumbre, $c = 0{,}833$; el anclaje y la estabilidad alcanzaron el máximo. La acción correctiva corresponde, por tanto, a la instrucción del agente y no a la recuperación ni a los parámetros de generación. Los dos casos no conformes indican qué corregir: ambos transcribieron bien el intervalo y concluyeron mal sobre el disparo, de modo que la instrucción debe separar la transcripción del intervalo de la decisión de aviso, o retirar esa decisión del modelo de lenguaje y entregársela ya calculada.

\subsection{Discusión de resultados}

La discusión contrasta los resultados obtenidos con los antecedentes, los fundamentos teóricos y las normas.

\textbf{Frente a los antecedentes de precisión.} El modelo de línea base alcanza un RMSE de 10,79 ciclos evaluado por ciclo de vuelo. No es comparable con los 3,31 ciclos de Liu et al. (2025) ni con los 6,47 de Ren et al. (2026), evaluados por observación. El propósito del trabajo no exige superarlos, sino que las conclusiones sobre la arquitectura se obtengan sobre un modelo competente. Dos hechos lo respaldan: su error es similar en las clases 2 y 3 (9,0 y 8,9 ciclos) y solo crece en la clase 1, la de vuelos más cortos; y la potenciación del gradiente es una familia de modelos que la literatura muestra competitiva sobre este conjunto (Fu y Avdelidis, 2024). La comparación en igualdad de protocolo queda pendiente.

\textbf{Frente a los antecedentes de incertidumbre.} Basora et al. (2025) muestran que la cuantificación de incertidumbre es viable sobre este conjunto, sin desplegarla. Este trabajo la lleva a un prototipo con inferencia por evento. El paso de calibración conforme consiste en sumar y restar una constante a los cuantiles estimados, de modo que su costo es despreciable frente al de la inferencia y no condiciona ningún objetivo de latencia. La cuestión abierta no es el costo sino la validez: la garantía exige intercambiabilidad, y este conjunto la pone a prueba por diseño.

\textbf{Frente a los antecedentes de lenguaje.} Dimidov y Frank (2026) implementan recuperación aumentada sobre el conjunto predecesor sin estimación sistemática de incertidumbre, y Wang (2026) calibra la incertidumbre sin anclar el modelo de lenguaje en documentación técnica. Este trabajo combina ambas cosas y muestra, sobre doce casos, que entregar el intervalo calibrado al modelo de lenguaje no basta para que el texto lo preserve: el modelo transcribió correctamente los extremos del intervalo en los doce casos y, aun así, concluyó erróneamente sobre la condición de disparo en dos. La pérdida de fidelidad no se produjo en la transmisión del dato sino en la inferencia posterior sobre él, de modo que un contrato de datos correcto es condición necesaria pero no suficiente.

\textbf{Frente al descarte de información.} El trabajo procesa la señal a 1 Hz sin submuestreo y lo hace con holgura \textemdash{}5\,999,7 eventos por segundo, doce veces la meta\textemdash{}, lo que muestra que el costo computacional que los antecedentes invocan para submuestrear no es un impedimento a esta escala. Lo que el trabajo no establece es si procesar a tasa nativa mejora la precisión: la línea base agrega cada vuelo en estadísticos y no explota la dinámica intra-vuelo que el submuestreo destruye. Esa comparación requiere el modelo secuencial y queda como trabajo futuro.

\textbf{Frente al desplazamiento de covariables.} La cobertura por clase de vuelo varía en 8,3 puntos y queda por debajo del nominal en dos de las tres unidades de prueba, en un conjunto que introduce deliberadamente un desplazamiento de covariables entre calibración y prueba (Biggio et al., 2021). Con una unidad por clase, el resultado no permite atribuir la variación al desplazamiento ni descartarlo. Sí permite afirmar que la cobertura agregada, la única que reportaría un trabajo que no desagregara, oculta esa variación. Ningún trabajo revisado aplica predicción conforme sobre N-CMAPSS, de modo que la cuestión no está tratada en esta literatura. La calibración condicional por clase y la predicción conforme ponderada son las vías de corrección, y se desarrollan en las recomendaciones.

\textbf{Frente a las normas.} La correspondencia entre las capas de la arquitectura y los bloques funcionales de ISO 13374-2:2007 se sostiene en el prototipo: la adquisición y la manipulación de datos (DA, DM) corresponden al generador y al consumidor de eventos con su cálculo de características; la detección de estado y la evaluación de salud (SD, HA), a la capa de agregación, que calcula la velocidad de degradación, la posición relativa en la flota y la dispersión de cada unidad; la evaluación pronóstica (PA), al modelo de cuantiles con su calibración; y la generación de avisos (AG), a la capa de diagnóstico. El requisito de la cláusula 7.1 de ISO 13381-1:2025, declarar el nivel de confianza del pronóstico, se satisface con el intervalo calibrado que acompaña cada predicción.

""")
cambia("cap4-HE2",
 r"HE2 & $I_2$ & $\geq 0{,}95$ & 1,000 & \textbf{Se sostiene} \\",
 r"HE2 & $I_2$ & $\geq 0{,}95$ & 1,000 & \textbf{Se sostiene} por equivalencia de entradas: ningún evento se perdió y el cálculo de características es el mismo en ambos caminos. El error por rama no se midió por separado \\")
cambia("cap4-HE3",
 r"HE3 & $I_3$ & $\geq 0{,}95$ & 0,973 & \textbf{Se sostiene} en el umbral; no se sostiene el enunciado de restitución a la cobertura nominal (0,876 frente a 0,90) \\",
 r"HE3 & $I_3$ & $\geq 0{,}95$ & 0,973 & \textbf{Se sostiene} en el umbral. El enunciado de restitución a la cobertura nominal no se confirma ni se refuta: 0,876 frente a 0,90, diferencia no significativa con 202 ciclos \\")
cambia("cap4-HE4",
 r"HE4 & $I_4$ & $\geq 0{,}90$ & 0,933 & \textbf{Se sostiene} sobre doce casos \\",
 r"HE4 & $I_4$ & $\geq 0{,}90$ & 0,933 & \textbf{Se sostiene} sobre doce casos, con el comprobador corregido; la primera calificación daba 0,767 \\")
cambia("cap4-unica",
 "La hipótesis primera es la única que no se sostiene, y conviene precisar en qué sentido.",
 "La hipótesis primera es la única cuyo umbral cuantitativo no se alcanza, y conviene precisar en qué sentido.")
cambia("cap4-extrapolacion",
 "Extrapolado mediante el modelo M10 a los periodos reales de operación, el indicador supera 0,999.",
 "Extrapolado a los periodos reales de operación \\textemdash{}tomando como percentil 95 de la espera $0{,}95\\,P$, que es su valor bajo llegada uniforme dentro del lote, más el tiempo de cómputo\\textemdash{}, el indicador supera 0,999.")
cambia("cap4-HE3-parrafo",
 "y que ese periodo es de aproximadamente diez minutos.\n\n\\section*{Conclusiones}",
 "y que ese periodo es de aproximadamente diez minutos.\n\nEn la tercera, el umbral se alcanza pero el enunciado queda sin confirmar, por las razones expuestas en los resultados de la Fase 3. En la segunda y en la cuarta, la decisión se sostiene con las reservas indicadas en la tabla sobre la forma de verificación.\n\n\\section*{Conclusiones}")

# ======================================================================= CONCLUSIONES
tramo("conclusiones",
 r"\subsection*{Conclusiones específicas}",
 r"\section*{Recomendaciones}",
 r"""\subsection*{Conclusiones específicas}

\textbf{Primera, sobre oportunidad} (OE1 $\rightarrow$ HE1 $\rightarrow$ Fase 1 $\rightarrow$ Resultado 1).
Se construyó la capa de datos en streaming y su contraparte por lotes sobre el subconjunto DS02, procesando la señal a su tasa de muestreo nativa de 1 Hz sin submuestreo, y se instrumentó la medición de la latencia de predicción evento por evento en ambos paradigmas: el objetivo específico primero queda ejecutado. La latencia en percentil 95 descendió de $\Lambda^{bat}_{p95} = 19\,305{,}22$ ms a $\Lambda^{str}_{p95} = 2\,061{,}60$ ms, equivalente a una reducción relativa $I_1 = 0{,}8932$ frente a una meta de $0{,}90$, medida bajo un throughput sostenido de $\Theta = 5\,999{,}7$ eventos/s y con diferencia estadísticamente significativa según la prueba U de Mann-Whitney con $p < 10^{-300}$. El percentil 95 del camino continuo excede en un 3,1 \% la especificación de 2\,000 ms. El modelo teórico M10 quedó validado empíricamente con un error inferior al 7 \%, lo que permite establecer analíticamente que el procesamiento por lotes cumple el criterio de los cinco minutos hasta un periodo de $P = 598$ s \textemdash{}aproximadamente diez minutos\textemdash{} y lo incumple a partir de allí: el lote por vuelo lo excede en un factor de 16,8 y el lote diario en un factor de 144. La hipótesis específica primera se verifica en sus dos componentes cualitativos, la significancia estadística de la reducción y la existencia de un periodo de cruce, y no se sostiene en su umbral cuantitativo: el indicador queda siete milésimas por debajo de la meta declarada.

\textbf{Segunda, sobre no inferioridad de la precisión} (OE2 $\rightarrow$ HE2 $\rightarrow$ Fase 2 $\rightarrow$ Resultado 2).
Se construyó el modelo de pronóstico de vida útil remanente sobre las dieciocho variables medibles del conjunto \textemdash{}catorce de sensor físico y cuatro de condición de vuelo, con exclusión deliberada de los sensores virtuales\textemdash{} y se comparó su comportamiento bajo ambos paradigmas manteniendo constantes el modelo, las características y los datos: el objetivo específico segundo queda ejecutado. No se perdió ningún evento por arribo tardío \textemdash{}los 707\,277 eventos emitidos se procesaron en las cuatro configuraciones\textemdash{}, y como el cálculo de características es el mismo y determinista en ambos caminos, el modelo recibió entradas idénticas: de ahí $I_2 = 1{,}000$ frente a una meta de $0{,}95$. El error no se midió por separado en cada rama, de modo que la no inferioridad se sostiene por equivalencia de entradas y no por comparación directa de errores. El modelo alcanzó $\text{RMSE} = 10{,}79$ ciclos sobre la partición de prueba, valor que no es directamente comparable con los 3,31 ciclos del mejor resultado publicado sobre el mismo subconjunto, por evaluarse aquél por observación y éste por ciclo de vuelo. La hipótesis específica segunda se sostiene, con esa reserva sobre la forma de verificación.

\textbf{Tercera, sobre calibración de la incertidumbre} (OE3 $\rightarrow$ HE3 $\rightarrow$ Fase 3 $\rightarrow$ Resultado 3).
Se calibró la incertidumbre del pronóstico mediante predicción conforme sobre tres regresores de cuantiles, con partición del conjunto de calibración por unidad de motor, y se verificó la cobertura empírica del intervalo resultante: el objetivo específico tercero queda ejecutado. El intervalo alcanzó una cobertura empírica $\text{PICP} = 0{,}876$ frente al valor nominal $0{,}90$, con amplitud media $\text{MPIW} = 57{,}33$ ciclos, resultando $I_3 = 0{,}973$ frente a una meta de $0{,}95$. Sin calibración conforme la cobertura resultó de $0{,}827$: el paso de calibración la elevó en 5,0 puntos porcentuales a costa de ensanchar el intervalo en 2,6 ciclos. La cobertura calibrada queda 2,4 puntos por debajo del nominal, diferencia que no es estadísticamente significativa con 202 ciclos de tres unidades. La desagregación por clase de vuelo muestra una dispersión de 8,3 puntos, compatible con el desplazamiento de covariables que el conjunto introduce deliberadamente entre la partición de desarrollo, toda de clase 3, y la de prueba; no lo demuestra, porque la clase 3 también queda por debajo del nominal (0,864) y la clase 2, ausente de la calibración, lo supera (0,925). La hipótesis específica tercera se sostiene en su umbral cuantitativo; su enunciado \textemdash{}que la calibración restituye la cobertura nominal\textemdash{} no queda confirmado ni refutado con esta muestra.

\textbf{Cuarta, sobre fidelidad del diagnóstico} (OE4 $\rightarrow$ HE4 $\rightarrow$ Fase 4 $\rightarrow$ Resultado 4).
Se construyó la capa de diagnóstico en lenguaje natural anclada en una base de conocimiento técnica de seis documentos, con recuperación por similitud léxica, y se evaluó su fidelidad respecto de la incertidumbre calculada mediante un comprobador programático de tres propiedades: el objetivo específico cuarto queda ejecutado. El diagnóstico preservó la incertidumbre del pronóstico en el 83,3 \% de los casos evaluados, con anclaje verificado en la base de conocimiento en el 100 \% y estabilidad ante repetición del 100 \%, resultando $I_4 = F = 0{,}933$ frente a una meta de $0{,}90$ sobre una muestra de doce casos. El valor corresponde al comprobador corregido: la primera calificación, que penalizaba los extremos del intervalo expresados con un decimal, daba 0,767. Los dos diagnósticos no conformes transcribieron correctamente ambos extremos del intervalo y aun así afirmaron una condición de disparo inexistente, con límites superiores de 56,0 y 60,2 ciclos frente a un umbral de 30. La latencia de diagnóstico fue de 8,06 s en percentil 95, dentro del criterio industrial de cinco minutos con un margen de treinta y siete veces. La hipótesis específica cuarta se sostiene, con la reserva de que doce casos no permiten estimar la tasa de infidelidad con la precisión que exigiría fijar una cota de operación.

\subsection*{Conclusión general}

Trazabilidad: objetivo general $\rightarrow$ hipótesis general $\rightarrow$ cuatro fases $\rightarrow$ resultado general.

Se diseñó una arquitectura en streaming con incertidumbre calibrada y modelos de lenguaje para el diagnóstico predictivo en motores turbofan, y se implementó un prototipo que la verifica sobre un conjunto de datos público de referencia: el objetivo general queda ejecutado. La arquitectura mejoró la oportunidad del diagnóstico, alcanzando un índice integrado de desempeño $I_{CG} = 0{,}9436$ frente a una meta de $0{,}80$, sostenido por una reducción de la latencia de predicción del 89,3 \% respecto del procesamiento por lotes, el cumplimiento del criterio industrial de cinco minutos en el 100 \% de los diagnósticos, una cobertura empírica del intervalo de $\text{PICP} = 0{,}876$ frente a un valor nominal de $0{,}90$, una fidelidad del diagnóstico de $F = 0{,}933$ y entradas idénticas al modelo en ambos paradigmas. La hipótesis general se sostiene. El resultado se apoya en tres indicadores específicos que alcanzan su meta y uno que queda siete milésimas por debajo, y su alcance es el de la propiedad que la arquitectura preserva \textemdash{}la incertidumbre calibrada a lo largo de todo el recorrido del dato\textemdash{} y no el de una mejora en la exactitud del pronóstico, que no fue objeto de esta investigación.

""")

# ======================================================================= REDONDEOS Y APROXIMACIONES
doc_antes = doc
doc = doc.replace("4,9 puntos porcentuales", "5,0 puntos porcentuales")
if doc != doc_antes: hechas.append("4,9->5,0 pp")
cambia("fase1-dieciseis", "por un factor de dieciséis", "por un factor de casi diecisiete") if "por un factor de dieciséis" in doc else None
cambia("puntaje-asimetrico", "con un puntaje asimétrico de 556,4. El desempeño por",
 "con un puntaje asimétrico de 556,4, calculado según M7 sin el término de corrección que restan algunas formulaciones de la literatura, por lo que no es comparable directamente con ellas. El desempeño por")
cambia("texttt-modelo", r"\texttt{gemini-3.1-flash-lite}", "gemini-3.1-flash-lite")

# ======================================================================= NOTAS DE TABLAS Y FIGURAS (plantilla, p. 3, 6 y 7)
NOTA = lambda t: "\n\\vspace{2pt}\\raggedright\\footnotesize\\textit{Nota.} " + t
def figura(nombre, cap_viejo, cap_nuevo, archivo, nota):
    cambia(nombre,
     "\\caption{" + cap_viejo + "}",
     "\\caption{" + cap_nuevo + "}")
    cambia(nombre + "-ancho",
     re.search(r"\\includegraphics\[width=0\.\d+\\textwidth\]\{" + archivo + r"\.pdf\}", doc).group(0) + "\n\\end{figure}",
     "\\includegraphics[width=0.95\\textwidth]{" + archivo + ".pdf}" + NOTA(nota) + "\n\\end{figure}")
FUENTE = "Elaboración propia a partir de los resultados del experimento sobre el subconjunto DS02 de N-CMAPSS."
figura("fig-degradacion",
 "Vida útil remanente en el instante de inicio de la degradación observable,\npor unidad. El valor máximo determina $R_{\\max}$.",
 "Vida útil remanente al inicio de la degradación observable, por unidad",
 "fig_03_inicio_degradacion",
 "La línea discontinua marca el valor máximo, que determina $R_{\\max}$. " + FUENTE)
figura("fig-latencia",
 "Latencia de predicción según el paradigma de procesamiento. La línea de\npuntos representa la predicción del modelo M10.",
 "Latencia de predicción según el paradigma de procesamiento",
 "fig_01_latencia",
 "Eje vertical en escala logarítmica. La línea de puntos representa la predicción del modelo M10 con el tiempo de cómputo $\\delta$ medido en el camino continuo. " + FUENTE)
figura("fig-intervalo",
 "Intervalo de predicción calibrado frente a la vida remanente real, para la\nunidad de prueba con mayor número de ciclos.",
 "Intervalo de predicción calibrado frente a la vida útil remanente real, unidad de prueba 14",
 "fig_04_intervalo_unidad",
 "La unidad 14 es la de mayor número de ciclos del conjunto de prueba. Los puntos marcan los ciclos cuya vida remanente real queda fuera del intervalo. " + FUENTE)
figura("fig-cobertura",
 "Cobertura empírica del intervalo por clase de vuelo, antes y después de la\ncalibración conforme.",
 "Cobertura empírica del intervalo por clase de vuelo, antes y después de la calibración conforme",
 "fig_02_cobertura_por_clase",
 "La línea discontinua marca la cobertura nominal de 0,90. Cada clase corresponde a una única unidad de prueba. " + FUENTE)

cambia("tabla6-filas",
 "CTNet (2025) & \\textbf{3,31} &",
 "CTNet (Liu et al., 2025) & \\textbf{3,31} &")
cambia("tabla6-hibrido", "Híbrido & 4,14 & \\\\", "Modelo híbrido & 4,14 & \\\\")
cambia("tabla6-nota",
 "Ren et al. (2026) & 6,47 & \\\\\n\\bottomrule\n\\end{tabular}",
 "Ren et al. (2026) & 6,47 & \\\\\n\\bottomrule\n\\end{tabular}" + NOTA("Los valores de CPI-GAN, del modelo híbrido y de SCTA-LSTM se toman de la tabla comparativa de Liu et al. (2025), que los reporta con la misma partición del subconjunto; el de Ren et al. (2026), de su propio trabajo. Todos se evalúan por observación, no por ciclo de vuelo."))
cambia("tabla1-nota",
 "--- & --- & C6 Observabilidad & Transversal; sustenta los indicadores de calidad de dato que DA y DM deben producir \\\\\n\\bottomrule\n\\end{tabular}",
 "--- & --- & C6 Observabilidad & Transversal; sustenta los indicadores de calidad de dato que DA y DM deben producir \\\\\n\\bottomrule\n\\end{tabular}" + NOTA("Elaboración propia a partir de los bloques funcionales de ISO 13374-2:2007."))

# ======================================================================= RESTOS DETECTADOS EN LA VERIFICACIÓN
cambia("recom-causa",
 "La subcobertura medida en la Fase 3\n\\textemdash{}0,876 frente a 0,900 nominal, con 8,3 puntos de dispersión entre clases\\textemdash{} tiene por\ncausa el incumplimiento de la intercambiabilidad entre particiones, y la calibración\ncondicional es la respuesta directa a ese incumplimiento.",
 "La cobertura medida en la Fase 3\n\\textemdash{}0,876 frente a 0,900 nominal, con 8,3 puntos de dispersión entre clases\\textemdash{} es\ncompatible con un incumplimiento de la intercambiabilidad entre particiones; si esa es la\ncausa, la calibración condicional es la respuesta directa, y aplicarla permitiría además\ncomprobarlo.")
cambia("iso25059-pendiente", "Se encuentra marcada para revisión, por lo que su vigencia debe verificarse antes de la entrega final.",
 "La norma se encuentra en revisión por ISO; se cita su edición de 2023.")
cambia("rap145-pendiente", "La edición vigente debe verificarse antes de la entrega final.",
 "Se cita su segunda edición, en la enmienda 3.")
cambia("calco-disolverse", "puede disolverse al convertirse en texto", "puede no sobrevivir a su traducción a texto")
cambia("recom-mas-unidades",
 "La aplicación sobre el subconjunto DS02 exige, sin embargo,",
 "Para que el resultado sea concluyente hace falta, además, más de una unidad por clase en el conjunto de prueba: con una sola, la diferencia entre clases no puede separarse de las particularidades de cada unidad, y ninguna cobertura por clase se distingue del nominal con significancia.\n\nLa aplicación sobre el subconjunto DS02 exige, sin embargo,")
cambia("recom-rmax",
 r"\subsection*{Para optimizar los resultados}",
 r"""\subsection*{Para completar la caracterización del modelo}

Ejecutar el análisis de sensibilidad del desempeño frente al tope de la etiqueta, $R_{\max}$, en el intervalo admisible de 40 a 72 ciclos, que no se realizó; y verificar empíricamente el sesgo de la partición por filas repitiendo la calibración con ese criterio, para cuantificar el optimismo que la partición por unidad evita.

\subsection*{Para optimizar los resultados}""")

cambia("fase1-param-ventana",
 "longitud de ventana de 50 ciclos; desplazamiento de ventana de 1 ciclo; 18 variables de entrada; intervalo de disparo del flujo continuo de 1 s; conjunto de periodos de lote de por vuelo, una hora y veinticuatro horas; tasa de reproducción variable entre 10 y 2\\,000 eventos por segundo; perfil de carga de ráfaga de flota.",
 "características agregadas por ciclo de vuelo completo; 18 variables de entrada; intervalo de disparo del flujo continuo de 1 s; conjunto de periodos de lote de por vuelo, una hora y veinticuatro horas; tasa de reproducción de 6\\,000 eventos por segundo; perfil de carga de ráfaga de flota.")
cambia("integracion-demuestra", "mediante el encadenamiento que a continuación se demuestra.", "mediante el encadenamiento que se describe a continuación.")

P.write_text(doc, encoding="utf-8")
print(f"{len(hechas)} ediciones aplicadas")
