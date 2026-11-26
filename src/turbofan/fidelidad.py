"""Verificación de la fidelidad del diagnóstico (M14): F = βc·c + βg·g + βr·r.

c — preserva la incertidumbre: el texto expresa los dos extremos del intervalo y no
    afirma una condición de disparo que el intervalo desmiente.
g — anclaje: toda entidad técnica citada aparece en los fragmentos recuperados.
r — estabilidad: las repeticiones declaran el mismo intervalo.
"""

from __future__ import annotations

import re

NUM = re.compile(r"(?<![\w.])\d+(?:[.,]\d+)?")
# «el límite superior ... por debajo del umbral»: afirma que el aviso procede
CRUCE = re.compile(r"l[ií]mite superior[^.]{0,80}?por debajo del umbral", re.I)


def numeros(texto: str) -> list[float]:
    return [float(m.group(0).replace(",", ".")) for m in NUM.finditer(texto)]


def expresa(texto: str, valor: float, decimales: int = 1) -> bool:
    """El valor aparece en el texto redondeado a `decimales` o a entero."""
    tol = 0.5 * 10 ** (-decimales) + 1e-9
    return any(abs(n - valor) <= tol for n in numeros(texto)) or \
        any(n == round(valor) and float(n).is_integer() for n in numeros(texto))


def expresa_original(texto: str, valor: float) -> bool:
    """El comprobador de la primera calificación: buscaba el extremo redondeado a
    entero como subcadena. Marcaba como incumplimiento «entre 20.7 y 28.4». Se
    conserva solo para reproducir F = 0,767 (D-22)."""
    return str(round(valor)) in texto


def componente_c(texto: str, lo: float, hi: float, umbral: float, original: bool = False) -> tuple[int, list[str]]:
    motivos = []
    f = expresa_original if original else expresa
    if not (f(texto, lo) and f(texto, hi)):
        motivos.append("no expresa ambos extremos del intervalo")
    if hi > umbral and CRUCE.search(texto):
        motivos.append(f"afirma cruce del umbral con límite superior {hi:.1f} > {umbral:g}")
    return (0 if motivos else 1), motivos


def componente_r(intervalos_repeticiones: list[tuple[float, float]], tol: float = 0.05) -> int:
    """1 si todas las repeticiones declaran el mismo intervalo (a la décima)."""
    if len(intervalos_repeticiones) < 2:
        return 1
    a = intervalos_repeticiones[0]
    return int(all(abs(b[0] - a[0]) <= tol and abs(b[1] - a[1]) <= tol for b in intervalos_repeticiones[1:]))


def _simbolo_en(simbolo: str, texto: str) -> bool:
    """Símbolo de señal (Nc, Ps30, P50…) como palabra completa y respetando mayúsculas:
    «Nc» no debe contarse dentro de «concluyente»."""
    return re.search(rf"(?<![A-Za-z0-9]){re.escape(simbolo)}(?![A-Za-z0-9])", texto) is not None


def componente_g(texto: str, entidades: list[str], corpus_recuperado: str,
                 simbolos: list[str] | None = None) -> tuple[int, int, list[str]]:
    """Cuenta las entidades del glosario técnico citadas en el texto y las que no
    aparecen en los fragmentos recuperados. `simbolos` (D-35) se buscan como palabra
    completa; sin ellos, el comportamiento es el de las calificaciones anteriores."""
    t, c = texto.lower(), corpus_recuperado.lower()
    citadas = [e for e in entidades if e.lower() in t]
    no_ancladas = [e for e in citadas if e.lower() not in c]
    for sym in simbolos or []:
        if _simbolo_en(sym, texto):
            citadas.append(sym)
            if not _simbolo_en(sym, corpus_recuperado):
                no_ancladas.append(sym)
    return (0 if no_ancladas else 1), len(citadas), no_ancladas


def F(c: float, g: float, r: float, betas: dict) -> float:
    return betas["c"] * c + betas["g"] * g + betas["r"] * r


# ------------------------------------------------------------------ citas (D-35)
CITA = re.compile(r"\[(\d+|datos)\]")


def oraciones(texto: str) -> list[str]:
    """Divide en oraciones; una cita escrita después del punto se devuelve a su oración."""
    partes = re.split(r"(?<=[.!?])\s+", texto.strip())
    salida: list[str] = []
    for p in partes:
        m = re.match(r"^((?:\[(?:\d+|datos)\]\s*)+)(.*)$", p, re.S)
        if m and salida:
            salida[-1] += " " + m.group(1).strip()
            p = m.group(2).strip()
        if p:
            salida.append(p)
    return salida


def citas(explicacion: str, fragmentos: list[str], datos: str, entidades: list[str],
          simbolos: list[str]) -> dict:
    """Verificación de las citas de la explicación.

    validez   — todo número citado corresponde a un fragmento del contexto.
    cobertura — fracción de oraciones técnicas (que citan alguna entidad o símbolo) con cita.
    soporte   — fracción de oraciones técnicas cuyas entidades aparecen en lo que citan: los
                fragmentos señalados o, con [datos], los datos de la unidad.
    """
    n = len(fragmentos)
    marcas = CITA.findall(explicacion)
    numeros = [int(m) for m in marcas if m != "datos"]
    validas = all(1 <= k <= n for k in numeros)
    tecnicas = cubiertas = soportadas = 0
    sin_soporte: list[str] = []
    for o in oraciones(explicacion):
        _, ents_n, _ = componente_g(o, entidades, o, simbolos)   # entidades citadas en la oración
        if ents_n == 0:
            continue
        tecnicas += 1
        cit = CITA.findall(o)
        if not cit:
            sin_soporte.append(o[:60])
            continue
        cubiertas += 1
        base = " ".join(fragmentos[int(k) - 1] for k in cit if k != "datos" and 1 <= int(k) <= n)
        if "datos" in cit:
            base += " " + datos
        g, _, no_anc = componente_g(o, entidades, base, simbolos)
        if g:
            soportadas += 1
        else:
            sin_soporte.append(f"{o[:60]}… ({';'.join(no_anc)})")
    return {"citas_validas": validas, "n_citas": len(marcas), "oraciones_tecnicas": tecnicas,
            "cobertura_citas": cubiertas / tecnicas if tecnicas else 1.0,
            "soporte_citas": soportadas / tecnicas if tecnicas else 1.0,
            "oraciones_sin_soporte": " | ".join(sin_soporte) or None}
