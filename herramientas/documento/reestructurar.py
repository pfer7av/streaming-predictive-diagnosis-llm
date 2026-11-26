#!/usr/bin/env python3
"""
Reestructura Borrador_Tesis.tex según la plantilla RD 208-2025 (cerebro/55_FORMATO.md).

No edita el original: lee original.tex y escribe Trabajo_Investigacion.tex.
Cada trozo se toma por rango de líneas y se comprueba contra su texto de anclaje,
de modo que si el original cambia, el script se detiene en vez de cortar mal.
"""
import re, sys, pathlib

SRC = pathlib.Path(sys.argv[1])
DST = pathlib.Path(sys.argv[2])
L = SRC.read_text(encoding="utf-8").split("\n")

def rango(a, b, ancla_a=None):
    """Líneas a..b inclusive (numeración 1). Verifica que la línea a contenga ancla_a."""
    if ancla_a is not None and ancla_a not in L[a-1]:
        sys.exit(f"ANCLA ROTA en línea {a}: esperaba «{ancla_a}», hay «{L[a-1][:80]}»")
    return "\n".join(L[a-1:b])

def bloque(inicio, fin, incluir_inicio=False):
    """Texto entre la línea exacta `inicio` y la primera línea exacta `fin` posterior.
    Quita al final las líneas vacías, los \\newpage y los comentarios de separación."""
    try:
        i = next(k for k, l in enumerate(L) if l.strip() == inicio)
    except StopIteration:
        sys.exit(f"ANCLA DE INICIO NO ENCONTRADA: {inicio}")
    try:
        j = next(k for k in range(i+1, len(L)) if L[k].strip() == fin)
    except StopIteration:
        sys.exit(f"ANCLA DE FIN NO ENCONTRADA tras {inicio}: {fin}")
    trozo = L[i if incluir_inicio else i+1 : j]
    while trozo and (not trozo[-1].strip() or trozo[-1].strip() == r"\newpage"
                     or trozo[-1].lstrip().startswith("%")):
        trozo.pop()
    while trozo and not trozo[0].strip():
        trozo.pop(0)
    return "\n".join(trozo)

# ---------------------------------------------------------------- utilidades
NIVEL = ["section", "subsection", "subsubsection", "paragraph"]
CAB = re.compile(r"^\\(section|subsection|subsubsection|paragraph)(\*?)\{(.*)\}\s*(.*)$")

def a_encabezado(titulo, resto):
    titulo = titulo.rstrip(".")
    if resto.strip():                       # paragraph en línea con texto: queda en línea
        return f"\\textbf{{{titulo}.}} {resto}"
    return f"\\encabezado{{{titulo}}}"

def bajar(texto, n=1, tope="paragraph"):
    """Baja n niveles cada encabezado. Lo que pasa de \\paragraph queda sin numerar."""
    out = []
    for ln in texto.split("\n"):
        m = CAB.match(ln)
        if not m:
            out.append(ln); continue
        cmd, star, tit, resto = m.groups()
        i = NIVEL.index(cmd) + n
        if i >= len(NIVEL) or NIVEL[i] == "paragraph" and tope == "sin_numero":
            out.append(a_encabezado(tit, resto))
        else:
            ln2 = f"\\{NIVEL[i]}{star}{{{tit}}}"
            out.append(ln2 + (" " + resto if resto.strip() else ""))
    return "\n".join(out)

def sin_numerar(texto):
    """Todo encabezado del trozo pasa a encabezado sin número (para el cuerpo de 1.2)."""
    out = []
    for ln in texto.split("\n"):
        m = CAB.match(ln)
        out.append(a_encabezado(m.group(3), m.group(4)) if m else ln)
    return "\n".join(out)

def quitar_linea(texto, patron):
    return "\n".join(l for l in texto.split("\n") if not re.match(patron, l))

# ---------------------------------------------------------------- preámbulo
PREAMBULO = r"""\documentclass[11pt,a4paper]{article}
\usepackage[utf8]{inputenc}
\usepackage[T1]{fontenc}
\usepackage[english,spanish]{babel}
% Arial: Helvetica es su gemela métrica y viene con toda distribución de LaTeX.
\usepackage{helvet}
\renewcommand{\familydefault}{\sfdefault}
% Márgenes medidos sobre la plantilla: 3,0 cm izquierdo, 2,54 cm derecho, 2,5 cm arriba y abajo
\usepackage[left=3cm,right=2.54cm,top=2.5cm,bottom=2.5cm,footskip=0.9cm]{geometry}
\usepackage{graphicx}
\usepackage{float}
\usepackage{amsmath}
\usepackage{amssymb}
\usepackage{longtable}
\usepackage{booktabs}
\usepackage{array}
\usepackage{pdflscape}
\usepackage{etoolbox}
\usepackage{enumitem}
\usepackage{setspace}
\usepackage{xcolor}
\usepackage{titlesec}
\usepackage{titletoc}
\usepackage{caption}
\usepackage{fancyhdr}
\usepackage[hidelinks]{hyperref}

% ---- Párrafo: interlineado doble, sin espacio entre párrafos, sangría 1,27 cm
% «Doble» de Word con Arial 11 son 25,3 pt entre líneas base; el \doublespacing de
% LaTeX da 21,9 pt. Se fija el factor que reproduce el de Word: 25,3 / 13,6 = 1,86.
\setstretch{1.86}
\setlength{\parindent}{1.27cm}
\setlength{\parskip}{0pt}

% ---- Numeración de página abajo a la derecha
\pagestyle{fancy}
\fancyhf{}
\fancyfoot[R]{\thepage}
\renewcommand{\headrulewidth}{0pt}
\fancypagestyle{plain}{\fancyhf{}\fancyfoot[R]{\thepage}\renewcommand{\headrulewidth}{0pt}}

% ---- Encabezados
\setcounter{secnumdepth}{4}
\setcounter{tocdepth}{4}
\newcommand{\RomanoDe}[1]{\uppercase\expandafter{\romannumeral #1\relax}}
% Nivel 1: negrita, centrado, 14 pt, 0 pt antes, 12 pt después, en página nueva
\titleformat{\section}[block]{\centering\bfseries\fontsize{14}{17}\selectfont}{Capítulo~\Roman{section}.}{0.4em}{}
\titleformat{name=\section,numberless}[block]{\centering\bfseries\fontsize{14}{17}\selectfont}{}{0pt}{}
\titlespacing*{\section}{0pt}{0pt}{12pt}
\newcommand{\sectionbreak}{\clearpage}
% Niveles 2 a 4: negrita, alineados a la izquierda
\titleformat{\subsection}{\bfseries\normalsize}{\thesubsection}{0.5em}{}
\titleformat{\subsubsection}{\bfseries\normalsize}{\thesubsubsection}{0.5em}{}
\titleformat{\paragraph}[block]{\bfseries\normalsize}{\theparagraph}{0.5em}{}
\titlespacing*{\subsection}{0pt}{0pt}{0pt}
\titlespacing*{\subsubsection}{0pt}{0pt}{0pt}
\titlespacing*{\paragraph}{0pt}{0pt}{0pt}
% Encabezado sin número, para divisiones internas que no deben alterar la numeración exigida
% En negrita cursiva para que no se confunda con los encabezados numerados
\newcommand{\encabezado}[1]{\par\noindent\textbf{\textit{#1}}\par\nopagebreak}

\makeatletter\renewcommand{\@pnumwidth}{2.4em}\makeatother
% ---- Índice como el de la plantilla: lista plana, sin puntos guía, capítulos en negrita
\titlecontents{section}[0pt]{\addvspace{2pt}\bfseries}
  {Capítulo~\RomanoDe{\thecontentslabel}.\enspace}{}{\hfill\contentspage}
\titlecontents{subsection}[1.6cm]{}{\contentslabel{1.6cm}}{}{\hfill\contentspage}
\titlecontents{subsubsection}[1.6cm]{}{\contentslabel{1.6cm}}{}{\hfill\contentspage}
\titlecontents{paragraph}[1.6cm]{}{\contentslabel{1.6cm}}{}{\hfill\contentspage}

% ---- Tablas y figuras al estilo APA: número en negrita, título en cursiva, arriba
\captionsetup{labelfont=bf, textfont=it, labelsep=newline, justification=raggedright,
  singlelinecheck=false, font=singlespacing, skip=4pt}
\captionsetup[table]{position=top}
\captionsetup[figure]{position=top}
% Dentro de las tablas: 9 pt e interlineado 1,5
% «1,5 líneas» de Word con 9 pt son 15,5 pt; a 9 pt LaTeX usa 11 pt de base: 1,41
\AtBeginEnvironment{tabular}{\footnotesize\setstretch{1.41}}
\AtBeginEnvironment{longtable}{\footnotesize\setstretch{1.41}}

% ---- URL y texto monoespaciado en fuentes vectoriales (evita fuentes Type 3)
\renewcommand{\ttdefault}{pcr}
\urlstyle{same}

% ---- Listas sin espacio extra entre elementos (la plantilla pide 0 pt)
\setlist{itemsep=0pt, topsep=0pt, parsep=0pt, partopsep=0pt}

% ---- Sin partición de palabras, como en la plantilla
\hyphenpenalty=10000
\exhyphenpenalty=10000
\tolerance=2000
\emergencystretch=4em

% ---- Citas en bloque: todo el párrafo con sangría de 1,27 cm
\renewenvironment{quote}{\list{}{\leftmargin=1.27cm\rightmargin=0pt}\item\relax}{\endlist}

% ---- Nombres de los índices
\addto\captionsspanish{%
  \renewcommand{\contentsname}{ÍNDICE}%
  \renewcommand{\listtablename}{Índice de tablas}%
  \renewcommand{\listfigurename}{Índice de figuras}%
  \renewcommand{\tablename}{Tabla}%
  \renewcommand{\figurename}{Figura}%
}

% Dato que falta y debe aportar el autor. En rojo para que no pase inadvertido.
\newcommand{\pendiente}[1]{\textcolor{red}{#1}}
"""

PORTADA = r"""\begin{titlepage}
\singlespacing
\centering
{\fontsize{18}{22}\selectfont\bfseries Universidad Nacional de Ingeniería\par}
\vspace{0.25cm}
{\fontsize{16}{19}\selectfont\bfseries Facultad de Ingeniería Mecánica\par}
\vspace{0.9cm}
\includegraphics[width=0.30\textwidth]{LogoUNI.png}\par
\vspace{0.9cm}
{\fontsize{12}{14}\selectfont Trabajo de Investigación\par}
\vspace{0.4cm}
{\fontsize{14}{18}\selectfont\bfseries Diseño e implementación de una arquitectura en streaming con incertidumbre calibrada y LLMs para el diagnóstico predictivo oportuno en motores turbofan\par}
\vspace{1.0cm}
{\fontsize{12}{15}\selectfont\bfseries Para obtener el Grado Académico de Bachiller en ciencias con mención en\\ Ingeniería Mecatrónica\par}
\vspace{0.25cm}
{\fontsize{12}{14}\selectfont Elaborado por\par}
\vspace{0.5cm}
{\fontsize{11}{13}\selectfont\bfseries Pedro Santiago Fernández Ávila\par}
\vspace{0.3cm}
{\fontsize{11}{13}\selectfont\textbf{ORCID:} 0009-0001-0661-6733\par}
\vspace{0.8cm}
{\fontsize{11}{13}\selectfont Asesor\par}
\vspace{0.3cm}
{\fontsize{11}{13}\selectfont\bfseries \pendiente{Dr. Nombres y Apellidos completos}\par}
\vspace{0.3cm}
{\fontsize{11}{13}\selectfont\textbf{ORCID:} \pendiente{0000-0000-0000-0000}\par}
\vspace{2.2cm}
{\fontsize{11}{13}\selectfont\bfseries LIMA -- PERÚ\par}
\vspace{0.3cm}
{\fontsize{11}{13}\selectfont\bfseries 2026\par}
\end{titlepage}"""

# ---------------------------------------------------------------- antecedentes fusionados
ANTECEDENTES = (pathlib.Path(__file__).parent/"antecedentes_1_4.tex").read_text(encoding="utf-8")

# ---------------------------------------------------------------- preliminares
resumen  = bloque(r"\section*{RESUMEN}", r"\section*{ABSTRACT}", True)
abstract = bloque(r"\section*{ABSTRACT}", r"\tableofcontents", True)
simbolos = bloque(r"\section*{Lista de símbolos, abreviaturas y siglas}", r"\section*{INTRODUCCIÓN}", True)
for viejo, nuevo in [(r"\section*{RESUMEN}", r"\section*{Resumen}"),
                     (r"\addcontentsline{toc}{section}{RESUMEN}", r"\addcontentsline{toc}{section}{Resumen}"),
                     (r"\section*{ABSTRACT}", r"\section*{Abstract}"),
                     (r"\addcontentsline{toc}{section}{ABSTRACT}", r"\addcontentsline{toc}{section}{Abstract}")]:
    resumen = resumen.replace(viejo, nuevo); abstract = abstract.replace(viejo, nuevo)
# los preliminares no van en el índice: la plantilla lo empieza en el Capítulo I
resumen  = quitar_linea(resumen,  r"\\addcontentsline")
abstract = quitar_linea(abstract, r"\\addcontentsline")
simbolos = quitar_linea(simbolos, r"\\addcontentsline")

# ---------------------------------------------------------------- 1.1 Generalidades
intro = bloque(r"\subsection*{Contexto}", r"\subsection*{Estructura de la tesis}", True)
intro = re.sub(r"\\subsection\*\{(.*?)\}", r"\\encabezado{\1}", intro)
ESTRUCTURA = r"""\encabezado{Estructura del trabajo}

El Capítulo I presenta las generalidades de la investigación, la descripción y formulación del problema, los objetivos, los antecedentes investigativos en los ámbitos internacional, nacional e institucional, las hipótesis, la justificación, y los alcances y limitaciones.

El Capítulo II desarrolla el marco teórico: las bases teóricas, tecnológicas y normativas, los modelos matemáticos, el marco conceptual, los criterios y especificaciones de la solución y las variables de investigación.

El Capítulo III expone la metodología de la investigación y el desarrollo en cuatro fases, en correspondencia uno a uno con los cuatro objetivos específicos. Cada fase comprende su objetivo, información de entrada, fundamentos aplicados, parámetros, procedimiento, cálculos, indicadores y resultados.

El Capítulo IV presenta y analiza los resultados de cada fase, su integración en el índice de desempeño, la discusión frente a los antecedentes, la evaluación del cumplimiento de los objetivos y la contrastación de las hipótesis.

Finalmente se presentan las conclusiones, una por cada objetivo específico y una general; las recomendaciones; las referencias bibliográficas y los anexos."""

# ---------------------------------------------------------------- 1.2 Descripción del problema
CONTEXTO_NACIONAL = r"""\encabezado{Contexto nacional}

El transporte aéreo peruano movilizó 44,7 millones de pasajeros en 2025, un incremento de 5,5\,\% respecto de 2024 y un 11,7\,\% por encima del nivel prepandemia de 2019, con 476 mil operaciones registradas (El Peruano, 2026). El crecimiento sostenido del tráfico implica un crecimiento proporcional de la carga de mantenimiento sobre la flota que lo atiende.

El principal operador del país ejecuta mantenimiento de línea diario en el Perú, pero traslada la aeronave a Brasil o a Chile cuando corresponde mantenimiento mayor; el centro de São Carlos, en Brasil, concentra el 69\,\% del mantenimiento de las 345 aeronaves del grupo, y el hangar de Lima admite cuatro aeronaves en simultáneo (Gamboa, 2025). La inversión de USD 23 millones en un Centro de Mantenimiento en Línea en el nuevo aeropuerto de Lima, con capacidad simultánea para 18 aeronaves A320 o seis B767/787, está destinada a chequeos e inspecciones preventivas, sin capacidad declarada de mantenimiento mayor ni de motores (Flores Córdova, 2026). El mantenimiento de motores, que es el que el pronóstico de vida útil remanente informa, no se realiza en el país."""

descripcion = sin_numerar(bloque(r"\subsubsection{Observación que dio origen a la investigación}", r"\subsection{Formulación del problema}", True))
formulacion = bloque(r"\subsubsection{Problema general}", r"\subsection{Objetivos de la investigación}", True)
formulacion = formulacion.replace(r"\subsubsection{Problema general}", r"\paragraph{Problema General}")
formulacion = formulacion.replace(r"\subsubsection{Problemas específicos}", r"\paragraph{Problema Específico}")

objetivos = bloque(r"\subsubsection{Objetivo general}", r"\subsection{Hipótesis de la investigación}", True)
objetivos = objetivos.replace(r"\subsubsection{Objetivo general}", r"\subsubsection{Objetivo General}")
objetivos = objetivos.replace(r"\subsubsection{Objetivos específicos}", r"\subsubsection{Objetivo Específico}")

hipotesis     = bloque(r"\subsubsection{Hipótesis general}", r"\subsection{Justificación de la investigación}", True)
justificacion = bloque(r"\subsubsection{Justificación técnica}", r"\subsection{Alcances de la investigación}", True)
alcances      = bajar(bloque(r"\subsubsection{Alcance temático}", r"\subsection{Limitaciones de la investigación}", True))
limitaciones  = bajar(bloque(r"\subsubsection{Información y datos disponibles}", r"\subsection{Estructura de la tesis}", True))

# ---------------------------------------------------------------- Capítulo II
_bt          = bloque(r"\subsection{Bases teóricas}", r"\subsection{Bases tecnológicas}")
_k = _bt.index(r"\subsubsection{")
bt_intro     = _bt[:_k].strip()
bt_cuerpo    = bajar(_bt[_k:])
tecnologicas = bajar(bloque(r"\subsection{Bases tecnológicas}", r"\subsection{Bases metodológicas}"))
metodologicas= bloque(r"\subsection{Bases metodológicas}", r"\subsection{Modelos matemáticos}")
modelos      = bloque(r"\subsection{Modelos matemáticos}", r"\subsection{Criterios, parámetros y especificaciones}")
# los modelos M1..M14 quedan sin número: su etiqueta Mn ya es su número
modelos      = re.sub(r"^\\subsubsection\{(M\d+ --- .*?)\}", r"\\encabezado{\1}", modelos, flags=re.M)
criterios    = bloque(r"\subsection{Criterios, parámetros y especificaciones}", r"\subsection{Normas y estándares}")
normas       = bajar(bloque(r"\subsection{Normas y estándares}", r"\subsection{Marco conceptual}"))
conceptual   = bloque(r"\subsection{Marco conceptual}", r"\subsection{Variables de investigación}")
variables    = bloque(r"\subsection{Variables de investigación}", r"\section{CAPÍTULO III. DESARROLLO DEL TRABAJO DE INVESTIGACIÓN}")

# ---------------------------------------------------------------- Capítulos III y IV
cap3_intro = bloque(r"\section{CAPÍTULO III. DESARROLLO DEL TRABAJO DE INVESTIGACIÓN}", r"\subsection{Metodología general de desarrollo}")
cap3       = bloque(r"\subsection{Metodología general de desarrollo}", r"\section{CAPÍTULO IV. ANÁLISIS Y DISCUSIÓN DE RESULTADOS}", True)
cap4       = bloque(r"\section{CAPÍTULO IV. ANÁLISIS Y DISCUSIÓN DE RESULTADOS}", r"\section*{CONCLUSIONES}")
conclusiones = bloque(r"\section*{CONCLUSIONES}", r"\section*{RECOMENDACIONES}")
conclusiones = conclusiones.replace("{CONCLUSIONES}", "{Conclusiones}")
recomendaciones = bloque(r"\section*{RECOMENDACIONES}", r"\section*{REFERENCIAS BIBLIOGRÁFICAS}")
recomendaciones = recomendaciones.replace("{RECOMENDACIONES}", "{Recomendaciones}")

# ---------------------------------------------------------------- Referencias: una sola lista alfabética
refs_txt = bloque(r"\section*{REFERENCIAS BIBLIOGRÁFICAS}", r"\section*{ANEXOS}", True)
items = [i.strip() for i in re.findall(r"\\item\s+(.*?)(?=\n\s*\n\\item|\n\s*\n\\end\{list\})", refs_txt, flags=re.S)]
NUEVAS = [
 r"Arias Chao, M., Kulkarni, C., Goebel, K., \& Fink, O. (2020). \textit{Aircraft engine run-to-failure dataset under real flight conditions} [Documentación técnica del conjunto de datos]. NASA Ames Research Center, Prognostics Center of Excellence. \url{https://www.nasa.gov/intelligent-systems-division/discovery-and-systems-health/pcoe/pcoe-data-set-repository/}",
 r"Biggio, L., Wieland, A., Arias Chao, M., Kastanis, I., \& Fink, O. (2021). Uncertainty-aware prognosis via deep Gaussian process. \textit{IEEE Access, 9}, 123517--123527. \url{https://doi.org/10.1109/ACCESS.2021.3110049}",
 r"Wang, Z. (2026). \textit{Uncertainty-aware sequential decision rules for event-triggered LLM invocation in streaming systems} [Preprint]. arXiv. \url{https://arxiv.org/abs/2607.13048}",
]
items += NUEVAS
import unicodedata
def clave(s):
    s = re.sub(r"\\[a-zA-Z]+\{?|[{}\\]", "", s)
    s = unicodedata.normalize("NFD", s)
    s = "".join(c for c in s if unicodedata.category(c) != "Mn").lower()
    return s
items = sorted(set(items), key=clave)
REFERENCIAS = ("\\section*{Referencias Bibliográficas}\n"
  "\\addcontentsline{toc}{section}{Referencias Bibliográficas}\n\n"
  "\\begin{list}{}{\\setlength{\\leftmargin}{1.27cm}\\setlength{\\itemindent}{-1.27cm}\\setlength{\\itemsep}{0pt}\\setlength{\\parsep}{0pt}}\n\n"
  + "\n\n".join("\\item " + i for i in items) + "\n\n\\end{list}")

# ---------------------------------------------------------------- Anexos con letra
anexos = bloque(r"\section*{ANEXOS}", r"\end{document}")
anexos = anexos.replace(r"\end{document}", "")
# el índice general solo lista «Anexos», como la plantilla
anexos = quitar_linea(anexos, r"\\addcontentsline")
titulos = re.findall(r"\\subsection\*?\{Anexo (\d+): (.*?)\}", anexos)
letra = {n: chr(64+int(n)) for n, _ in titulos}
for n, t in titulos:
    anexos = re.sub(r"\\subsection\*?\{Anexo " + n + ": " + re.escape(t) + r"\}",
                    lambda _m, n=n, t=t: f"\\section*{{Anexo {letra[n]}: {t}}}\\label{{anexo:{letra[n]}}}", anexos)
# título del anexo dentro de la página apaisada, para no dejar una hoja con solo el título
anexos = re.sub(r"(\\section\*\{Anexo [A-Z]: [^}]*\}\\label\{[^}]*\})\s*\n((?:\s*%[^\n]*\n|\s*\n)*)\s*\\begin\{landscape\}",
                r"\\begin{landscape}\n\1\n", anexos)
lista = "\n".join(f"Anexo {letra[n]}: {t} \\dotfill \\pageref{{anexo:{letra[n]}}}\\\\" for n, t in titulos)
ANEXOS = ("\\section*{Anexos}\n\\addcontentsline{toc}{section}{Anexos}\n\n"
          "\\noindent " + lista + "\n\n" + anexos)

# ---------------------------------------------------------------- ensamblaje
partes = [
 PREAMBULO, r"\begin{document}", "", PORTADA, "",
 r"\pagenumbering{Roman}", r"\setcounter{page}{2}", "",
 resumen, "", r"\newpage", abstract, "", r"\newpage",
 r"\addtocontents{toc}{\protect\hfill\textbf{Pág.}\par}", r"\tableofcontents", r"\newpage", r"\listoftables", r"\newpage", r"\listoffigures", r"\newpage",
 simbolos, "",
 r"\clearpage", r"\pagenumbering{arabic}", "",
 r"\section{Parte Introductoria del Trabajo de Investigación}", "",
 r"\subsection{Generalidades}", "", intro, "", ESTRUCTURA, "",
 r"\subsection{Descripción del Problema de Investigación}", "", CONTEXTO_NACIONAL, "", descripcion, "",
 r"\subsubsection{Formulación del Problema}", "", formulacion, "",
 r"\subsection{Objetivos del Estudio}", "", objetivos, "",
 r"\subsection{Antecedentes Investigativos}", "", ANTECEDENTES, "",
 r"\subsection{Hipótesis}", "", hipotesis, "",
 r"\subsection{Justificación}", "", justificacion, "",
 r"\subsection{Alcances y Limitaciones}", "",
 r"\subsubsection{Alcances}", "", alcances, "",
 r"\subsubsection{Limitaciones}", "", limitaciones, "",
 r"\section{Marco Teórico}", "",
 r"\subsection{Bases Teóricas}", "", bt_intro, "",
 r"\subsubsection{Fundamentos de aprendizaje estadístico}", "", bt_cuerpo, "",
 r"\subsubsection{Bases tecnológicas}", "", tecnologicas, "",
 r"\subsubsection{Modelos matemáticos}", "", modelos, "",
 r"\subsubsection{Normas y estándares}", "", normas, "",
 r"\subsection{Marco Conceptual}", "", conceptual, "",
 r"\subsection{Criterios, parámetros y especificaciones}", "", criterios, "",
 r"\subsection{Variables de investigación}", "", variables, "",
 r"\section{Desarrollo de la Investigación}", "", cap3_intro, "",
 r"\subsection{Metodología de la investigación}", "", metodologicas, "",
 cap3, "",
 r"\section{Análisis y Discusión de Resultados}", "", cap4, "",
 r"\section*{Conclusiones}", conclusiones, "",
 r"\section*{Recomendaciones}", recomendaciones, "",
 REFERENCIAS, "",
 ANEXOS, "",
 r"\end{document}", ""]
doc = "\n".join(partes)

# ---------------------------------------------------------------- ajustes de redacción
# 1. «tesis» -> «investigación»: correcto sea tesis o trabajo de investigación (ambos femeninos)
for a, b in [("la presente tesis", "la presente investigación"), ("esta tesis", "esta investigación"),
             ("Esta tesis", "Esta investigación"), ("de la tesis", "de la investigación"),
             ("objeto de la tesis", "objeto de la investigación"), ("La tesis aborda", "La investigación aborda"),
             ("Una tesis\nque", "Una investigación\nque"), ("parte central de la tesis", "parte central de la investigación")]:
    doc = doc.replace(a, b)
# 2. los antecedentes ahora están en el Capítulo I
# (la tabla de precisión de referencia sigue en el Capítulo II, apartado 2.3)
# 2b. títulos de fase en el mismo estilo que el resto
doc = doc.replace(r"\subsection{FASE ", r"\subsection{Fase ")
# 2c. la sangría de párrafo completo se reserva para citas: fuera los entornos quote
doc = doc.replace("\\begin{quote}\n", "").replace("\n\\end{quote}", "")
# 2d. separación entre elementos de lista: la fija el preámbulo
doc = re.sub(r",\s*itemsep=\d+pt", "", doc)
# 2e. el ancho útil pasó de 16,0 a 15,46 cm al fijar los márgenes de la plantilla:
#     las columnas de tabla se escalan en la misma proporción
FACTOR = 15.46 / 16.0
def escala_cols(m):
    spec = m.group(0)
    return re.sub(r"p\{(\d+(?:\.\d+)?)cm\}", lambda k: "p{%.2fcm}" % (float(k.group(1)) * FACTOR), spec)
doc = re.sub(r"\\begin\{(?:tabular|longtable)\}\{[^\n]*\}", escala_cols, doc)
# 3. letra de 9 pt en tablas: \small -> \footnotesize
doc = re.sub(r"^\\small$", r"\\footnotesize", doc, flags=re.M)
# 4. figuras: leyenda arriba (APA)
def leyenda_arriba(m):
    cuerpo = m.group(1)
    cap = re.search(r"\\caption\{.*?\}\s*\n\\label\{[^}]*\}", cuerpo, flags=re.S)
    if not cap: return m.group(0)
    resto = cuerpo.replace(cap.group(0), "").rstrip()
    resto = re.sub(r"\\centering\n", "", resto, count=1)
    return "\\begin{figure}[H]\n" + cap.group(0) + "\n\\centering" + resto + "\n\\end{figure}"
doc = re.sub(r"\\begin\{figure\}\[H\]\n(.*?)\n\\end\{figure\}", leyenda_arriba, doc, flags=re.S)
# 5. campos en blanco del autor
doc = doc.replace(r"\blanco{} a \blanco{}", r"\pendiente{mes y año de inicio} a \pendiente{mes y año de término}")
doc = doc.replace(r"\blanco{} meses", r"\pendiente{N} meses")
doc = doc.replace(r"\blanco", r"\pendiente{\_\_\_}")

# 6. contenido pendiente del 40_PENDIENTES (punto 3) y cita de Biggio
def exige(viejo, nuevo):
    global doc
    if doc.count(viejo) != 1:
        sys.exit(f"EDICIÓN NO APLICABLE ({doc.count(viejo)} coincidencias): {viejo[:70]}")
    doc = doc.replace(viejo, nuevo)

# 6a. ponderaciones de la fidelidad, junto a M14
exige(r"""\textbf{Descripción.} El conjunto de datos no contiene diagnósticos de referencia, por lo que no es verificable que el texto sea verdadero.""",
      r"""Las ponderaciones adoptadas son $\beta_1 = 0{,}40$ para la preservación de la incertidumbre, $\beta_2 = 0{,}40$ para el anclaje y $\beta_3 = 0{,}20$ para la estabilidad ante repetición. Las dos primeras pesan igual y más que la tercera porque son las propiedades cuya violación pasa inadvertida para el destinatario del diagnóstico: un texto que afirma más certeza que la calculada, o que cita una referencia que no fue recuperada, se lee igual que uno fiel. La inestabilidad ante repetición, en cambio, se detecta con solo repetir la consulta.

\textbf{Descripción.} El conjunto de datos no contiene diagnósticos de referencia, por lo que no es verificable que el texto sea verdadero.""")

# 6b. parámetros de la Fase 4: ponderaciones y modelo de lenguaje explícitos
exige("ponderaciones de las tres componentes de la fidelidad, declaradas por el investigador.",
      r"ponderaciones de las tres componentes de la fidelidad $\beta = (0{,}40;\ 0{,}40;\ 0{,}20)$. Modelo de lenguaje: \texttt{gemini-3.1-flash-lite}, de Google, invocado mediante su interfaz compatible con la de OpenAI; tres repeticiones por caso y un límite de doce solicitudes por minuto. El resultado de fidelidad es propio de este modelo: otro modelo de lenguaje puede producir otro valor.")

# 6c. convención de redondeo del índice integrado
exige(r"""I_{CG} = 0{,}8932^{0{,}30} \times 1{,}000^{0{,}20} \times 0{,}973^{0{,}25} \times 0{,}933^{0{,}25} = 0{,}9436
\end{equation}
""",
      r"""I_{CG} = 0{,}8932^{0{,}30} \times 1{,}000^{0{,}20} \times 0{,}973^{0{,}25} \times 0{,}933^{0{,}25} = 0{,}9436
\end{equation}

Los indicadores se toman con la precisión con que se reportan en sus fases. Con precisión completa \textemdash{}$I_3 = 0{,}9736$ y $I_4 = 0{,}9333$\textemdash{} el índice resulta 0,9438. La diferencia, de dos diezmilésimas, no altera ninguna conclusión.
""")

# 6d. el desplazamiento de covariables es deliberado: ahora con su fuente
exige("Este desplazamiento es deliberado por parte de los autores del conjunto \\textemdash{}evalúa la",
      "Este desplazamiento es deliberado por parte de los autores del conjunto (Biggio et al., 2021) \\textemdash{}evalúa la")

DST.write_text(doc, encoding="utf-8")
print(f"{DST.name}: {len(doc.splitlines())} líneas; {len(items)} referencias; anexos {list(letra.values())}")
