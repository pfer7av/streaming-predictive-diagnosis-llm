# Firmas de falla en las señales del motor

## Síntomas: residuo respecto del estado sano
Procedencia: propio — definición del sistema (D-33). Paráfrasis del autor.

Cada señal física se compara con el valor que tendría un motor sano en la misma condición
de vuelo (altitud, Mach, palanca de empuje y temperatura de entrada). La diferencia es el
síntoma de la señal. Se expresa en desviaciones típicas del estado sano: un síntoma de +3
indica que la señal está tres desviaciones típicas por encima de lo esperado. Un síntoma
cercano a cero indica que la señal se comporta como en un motor sano. Al final de la vida
útil los síntomas de las señales afectadas alcanzan decenas de desviaciones típicas; los
valores de una o dos desviaciones no permiten concluir sobre un componente.

## Regulación del motor y compensación del deterioro
Procedencia: propio — análisis de las unidades de desarrollo de DS02 (scripts/17_firmas_falla.py); interpretación física del autor, coherente con Saravanamuttoo et al. (2017). No validado por un fabricante.

En los datos de DS02 la velocidad del ventilador (Nf) no muestra síntoma en ninguna unidad:
el control del motor la mantiene en el valor que pide la palanca de empuje. Cuando un
componente se deteriora, el control compensa aumentando el flujo de combustible (Wf), y el
deterioro aparece en cómo se redistribuyen la presión, la temperatura y la velocidad entre
el núcleo y el eje de baja. Por eso el flujo de combustible y la temperatura a la salida de
la turbina de alta presión (T48) suben con cualquier deterioro de la sección caliente y no
sirven, por sí solos, para distinguir qué turbina se degrada.

## Firma de la turbina de alta presión
Procedencia: propio — análisis de las unidades de desarrollo de DS02 con degradación solo de la turbina de alta presión (scripts/17_firmas_falla.py); interpretación física del autor. No validado por un fabricante.

La pérdida de eficiencia de la turbina de alta presión reduce el trabajo que entrega al
compresor de alta. El núcleo gira más despacio: la velocidad del núcleo (Nc) baja con
fuerza, y bajan también la presión estática a la salida del compresor de alta (Ps30), la
presión a la salida del combustor (P40) y la temperatura a la salida del compresor de alta
(T30). El compresor de baja trabaja más cargado: suben su temperatura (T24) y su presión
(P24) de salida. En las unidades de desarrollo con esta falla, al final de la vida, Nc
queda unas 40 desviaciones típicas por debajo del estado sano, Ps30 y P40 unas 20 por
debajo, T24 unas 24 y P24 unas 17 por encima, y la presión a la salida de la turbina de
baja (P50) algo por debajo.

## Firma de la turbina de baja presión
Procedencia: propio — análisis de las unidades de desarrollo de DS02 con degradación de las turbinas de alta y de baja presión (scripts/17_firmas_falla.py); interpretación física del autor. No validado por un fabricante.

La pérdida de eficiencia de la turbina de baja presión reduce el trabajo que llega al
ventilador. Para sostener la velocidad del ventilador el control añade combustible, y esa
energía adicional empuja al núcleo: la velocidad del núcleo (Nc) baja poco o nada, y la
presión estática a la salida del compresor de alta (Ps30), la presión a la salida del
combustor (P40) y, sobre todo, la presión a la salida de la turbina de baja (P50) suben
por encima del estado sano. La temperatura a la salida de la turbina de baja (T50) sube
más que con la falla de la turbina de alta, y el flujo de combustible (Wf) también. En las
unidades de desarrollo donde domina esta falla, al final de la vida, P50 queda unas 30
desviaciones típicas por encima, Ps30 unas 14 por encima, Nc solo unas 9 por debajo y Wf
unas 43 por encima.

## Cómo concluir sobre el componente
Procedencia: propio — criterio del sistema derivado de las firmas anteriores. No validado por un fabricante.

Las señales que distinguen las dos turbinas son las que se mueven en sentidos opuestos en
sus firmas: Nc, Ps30, P40, P50, T30, T24 y P24. Si Nc baja con fuerza, Ps30 y P40 bajan y
P50 no sube, la firma corresponde a la turbina de alta presión. Si P50, Ps30 y P40 suben y
Nc apenas baja, corresponde a la turbina de baja presión. Cuando ambas turbinas se
degradan, las firmas se superponen y domina la del componente con mayor pérdida; si las
señales discriminantes se contradicen entre sí, el diagnóstico debe declararse no
concluyente. Ninguna conclusión sobre el componente sustituye la inspección boroscópica,
que es la que confirma el daño.
