"""Imprimir varias copias de una pieza en la misma tanda.

Dos cosas que hacen falta siempre que una pieza se imprime a pares o a
docenas —repartir los nombres entre las copias y colocarlas en la cama— y
que no conviene que cada pieza resuelva por su cuenta: el reparto por la
cama ya se equivocó una vez, mirando solo el ancho y dejando que las copias
se salieran por el fondo.
"""
import math

# La cama de la AD5X mide 220 por lado. Se dejan 10 mm de aire al borde.
MAX_CAMA = 220.0 - 10.0


def nombres_por_copia(texto: str, unidades: int) -> list[str]:
    """Reparte «Héctor, Carlota, Dani» entre las copias que se van a hacer.

    Si hay más nombres que copias manda la lista de nombres, no el número:
    escribir cuatro nombres y que salgan tres piezas es perder una sin que
    nadie avise. Al revés sí se repiten, para hacer dos de cada.
    """
    lista = [t.strip().upper() for t in texto.split(",") if t.strip()]
    unidades = max(1, int(unidades))
    if not lista:
        return [""] * unidades
    total = max(unidades, len(lista))
    return [lista[i % len(lista)] for i in range(total)]


def _columnas(n: int, paso_x: float, paso_y: float, sep: float) -> int:
    """En cuántas columnas caben n copias.

    Se prueban todos los repartos y se escoge el más compacto de los que
    caben; si no cabe ninguno, el que menos se pasa —y entonces el aviso lo
    da el laminador, que es quien sabe de faldillas y de bordes.
    """
    def medida(columnas: int) -> tuple[float, float]:
        filas = math.ceil(n / columnas)
        return columnas * paso_x - sep, filas * paso_y - sep

    candidatos = range(1, n + 1)
    caben = [c for c in candidatos if max(medida(c)) <= MAX_CAMA]
    if caben:
        return min(caben, key=lambda c: (sum(medida(c)), max(medida(c))))
    return min(candidatos, key=lambda c: max(medida(c)))


def rejilla(n: int, ancho: float, alto: float, sep: float) -> list[tuple[float, float]]:
    """Dónde va cada copia, centrada la tanda en el origen.

    `ancho` y `alto` son los de UNA copia; la separación se añade aquí.
    """
    paso_x, paso_y = ancho + sep, alto + sep
    columnas = _columnas(n, paso_x, paso_y, sep)
    filas = math.ceil(n / columnas)
    ancho_total = (columnas - 1) * paso_x
    alto_total = (filas - 1) * paso_y
    sitios = []
    for i in range(n):
        fila, columna = divmod(i, columnas)
        sitios.append((
            columna * paso_x - ancho_total / 2.0,
            alto_total / 2.0 - fila * paso_y,
        ))
    return sitios
