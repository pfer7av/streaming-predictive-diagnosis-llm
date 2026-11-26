import re, sys, collections, pathlib
orig = pathlib.Path(sys.argv[1]).read_text(encoding="utf-8")
new  = pathlib.Path(sys.argv[2]).read_text(encoding="utf-8")
def cuerpo(t):  # sin preámbulo ni portada ni la nota de estado
    t = t[t.index(r"\begin{document}"):]
    t = re.sub(r"\\begin\{titlepage\}.*?\\end\{titlepage\}", "", t, flags=re.S)
    t = re.sub(r"\\section\*\{Nota sobre el estado de este borrador\}.*?(?=\\section\*\{RESUMEN\})", "", t, flags=re.S)
    return t
def nums(t):
    t = t.replace("\\,", "").replace("{,}", ",")
    return collections.Counter(re.findall(r"(?<![\w.])\d+(?:,\d+)+|(?<![\w.,])\d{2,}(?![\w,])", t))
a, b = nums(cuerpo(orig)), nums(cuerpo(new))
perdidos = {k: (a[k], b.get(k, 0)) for k in a if b.get(k, 0) < a[k]}
nuevos   = {k: (a.get(k, 0), b[k]) for k in b if b[k] > a.get(k, 0)}
print(f"valores numéricos en el original: {sum(a.values())}")
print("PERDIDOS (aparecen menos veces que en el original):")
for k, v in sorted(perdidos.items()): print(f"   {k:>12}  original {v[0]}  nuevo {v[1]}")
print("AÑADIDOS:")
for k, v in sorted(nuevos.items()): print(f"   {k:>12}  original {v[0]}  nuevo {v[1]}")
