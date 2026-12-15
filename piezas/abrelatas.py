"""Abrelatas de palanca: levanta la anilla de la lata sin romperte la uña.

Esto no corta la tapa. Un abrelatas de rueda necesita una cuchilla de acero
y en plástico no existe. Lo que sí funciona —y es lo que casi siempre hace
falta— es levantar la anilla de un refresco o de una conserva de abrefácil:
el pico entra por el hueco de la anilla, el escalón del mango apoya en el
borde de la lata y se bascula. La fuerza la hace la palanca, no los dedos.

Tres decisiones que vienen de cómo se imprime, no de cómo se dibuja:

- **Se imprime tumbado y sin un solo soporte.** El pico nace a ras de la
  cama, no a media altura del mango: así no queda nada en el aire.
- **El pico va en cuña** (2,8 mm donde nace, 1,2 mm en la punta), hecho
  extruyendo el perfil de lado. Un pico recto no se cuela bajo la anilla y
  uno fino entero se parte.
- **Tumbado es además lo fuerte.** Al hacer palanca el pico trabaja a
  flexión: la tensión va a lo largo de la pieza, en el plano de las capas.
  De pie, esa misma fuerza las separaría una de otra.

Imprime varios de una tanda: tarda prácticamente lo mismo que uno y así hay
en cada cajón. Se colocan solos en dos columnas, que es como mejor caben.
"""
import math
from typing import Any

import cadquery as cq

from ad5x.catalog import Param

# El pico es la parte que trabaja: sus medidas no dependen del mango.
PICO_FUERA = 18.0      # lo que sobresale del mango
PICO_ANCHO = 8.0       # entra por el hueco de la anilla, que son unos 10 mm
PICO_RAIZ = 2.8        # grosor donde nace
PICO_PUNTA = 1.2       # grosor en la punta
SOLAPE = 5.0           # lo que el pico se mete dentro del mango

NAME = "Abrelatas"
DESCRIPTION = "Palanca para levantar la anilla de las latas, con tu nombre."
NOTES = (
    "No corta la tapa: levanta la anilla de refrescos y de conservas de "
    "abrefácil. Para una lata sin anilla hace falta un abrelatas de acero. "
    "Se imprime tumbado y sin soportes. "
    "En PLA aguanta de sobra; si lo quieres para el llavero o el coche, "
    "hazlo en PETG, que el PLA se ablanda al sol. "
    "En «Nombres» puedes poner uno por copia separados por comas —«Héctor, "
    "Carlota, Dani»— y sale el de cada uno; con un solo nombre van todos "
    "iguales. Si escribes más nombres que copias, se hacen tantas como "
    "nombres. "
    "Las copias se reparten solas por la cama y se laminan de una vez: "
    "cuatro tardan lo mismo que uno más el tiempo de los saltos. "
    "Relleno al 25 % y tres perímetros; con menos pared el pico cede."
)

PARAMS = [
    Param("unidades", "Cuántos", 4, unit="", minimum=1, maximum=10, step=1,
          help="Se reparten solos por la cama, en dos columnas"),
    Param("largo", "Largo del mango", 64.0, minimum=45, maximum=90, step=1.0),
    Param("ancho", "Ancho del mango", 26.0, minimum=18, maximum=36, step=1.0,
          help="Cuanto más ancho, menos fuerza hay que hacer"),
    Param("grosor", "Grosor del mango", 11.0, minimum=7, maximum=16, step=0.5),
    Param("texto", "Nombres", "", unit="", maximum=60,
          help="Uno por copia, separados por comas: «Héctor, Carlota, Dani». "
               "Uno solo va en todas; vacío, salen lisos"),
    Param("relieve", "Hondura del grabado", 0.8, minimum=0.4, maximum=1.6, step=0.1),
    Param("llavero", "Agujero para el llavero", True),
    Param("separacion", "Separación entre copias", 10.0, minimum=5, maximum=30,
          step=1.0),
]

# La cama mide 220; se dejan 10 mm de aire por los bordes.
MAX_CAMA = 210.0


def _letras(texto: str, altura: float, hondura: float):
    """Texto en sólido, para restarlo luego de la cara de arriba."""
    dibujo = cq.Workplane("XY").text(texto, altura, hondura, combine=False)
    solidos = dibujo.vals()
    if not solidos:
        raise ValueError(f"No se ha podido dibujar «{texto}» con la fuente del sistema")
    return cq.Compound.makeCompound(solidos)


def _mango(largo: float, ancho: float, grosor: float):
    """Óvalo tumbado, con el canto de arriba redondeado para la mano."""
    a = largo / 2.0
    b = ancho / 2.0
    cuerpo = cq.Workplane("XY").ellipse(a, b).extrude(grosor)

    # Solo el canto de arriba. El de abajo se queda vivo a propósito: un
    # redondeo en la base deja la primera capa en un hilo y se despega.
    radio = min(2.5, b * 0.2, grosor * 0.2)
    try:
        cuerpo = cuerpo.edges(">Z").fillet(radio)
    except Exception:  # noqa: BLE001 - con cotas extremas OCC no cierra el redondeo
        pass
    return cuerpo


def _pico(a: float):
    """La cuña que entra por la anilla.

    Se dibuja de perfil —en el plano XZ— y se extruye a lo ancho. Es la
    única forma de que el grosor baje de la raíz a la punta: extruyendo la
    planta en Z, el grosor sería el mismo en todas partes.
    """
    x0 = a - SOLAPE
    x1 = a + PICO_FUERA
    perfil = [(x0, 0.0), (x1, 0.0), (x1, PICO_PUNTA), (x0, PICO_RAIZ)]
    pico = (
        cq.Workplane("XZ")
        .polyline(perfil)
        .close()
        .extrude(PICO_ANCHO / 2.0, both=True)
    )
    # Las dos esquinas de la punta, redondeadas: en vivo arañan la tapa de la
    # lata y el dedo al empujar.
    try:
        pico = pico.edges("|Z and >X").fillet(PICO_ANCHO / 4.0)
    except Exception:  # noqa: BLE001 - si OCC no cierra el redondeo, punta recta
        pass
    return pico


def _una(largo, ancho, grosor, texto, relieve, llavero):
    pieza = _mango(largo, ancho, grosor).union(_pico(largo / 2.0))

    if llavero:
        x = -largo / 2.0 + 9.0
        taladro = cq.Workplane("XY").center(x, 0).circle(3.0).extrude(grosor)
        pieza = pieza.cut(taladro)

    if texto:
        # La cara de arriba, ya redondeada, es un óvalo más pequeño que la
        # planta: el texto se mide contra ese óvalo, no contra el mango.
        hueco_x = largo * 0.52
        hueco_y = ancho * 0.52
        altura = min(hueco_y, hueco_x / max(len(texto), 1) * 1.55)
        letras = _letras(texto, altura, relieve + 0.4)
        caja = letras.BoundingBox()
        if caja.xlen > hueco_x:
            letras = letras.scale(hueco_x / caja.xlen)
            caja = letras.BoundingBox()
        # El llavero se come la cola del mango: el texto se centra en lo que
        # queda, no en la pieza.
        centro = 4.0 if llavero else 0.0
        letras = letras.translate((
            centro - (caja.xmin + caja.xlen / 2.0),
            -(caja.ymin + caja.ylen / 2.0),
            grosor - relieve,
        ))
        pieza = pieza.cut(cq.Workplane("XY").add(letras))

    return pieza


def _reparto(n: int, paso_x: float, paso_y: float, sep: float) -> int:
    """En cuántas columnas se ponen n copias para que quepan en la cama.

    No vale con mirar solo el ancho: con mucha separación caben dos columnas
    a lo ancho pero las copias en fila se salen por el fondo. Se prueban
    todos los repartos y se escoge el más cuadrado de los que caben; si no
    cabe ninguno, el que menos se pasa —y entonces avisa el laminador.
    """
    def medida(columnas: int) -> tuple[float, float]:
        filas = math.ceil(n / columnas)
        return columnas * paso_x - sep, filas * paso_y - sep

    candidatos = range(1, n + 1)
    caben = [c for c in candidatos if max(medida(c)) <= MAX_CAMA]
    if caben:
        return min(caben, key=lambda c: (sum(medida(c)), max(medida(c))))
    return min(candidatos, key=lambda c: max(medida(c)))


def _rejilla(n: int, paso_x: float, paso_y: float, sep: float):
    """Dónde va cada copia."""
    columnas = _reparto(n, paso_x, paso_y, sep)
    filas = math.ceil(n / columnas)
    ancho = (columnas - 1) * paso_x
    alto = (filas - 1) * paso_y
    sitios = []
    for i in range(n):
        fila, columna = divmod(i, columnas)
        sitios.append((columna * paso_x - ancho / 2.0, alto / 2.0 - fila * paso_y))
    return sitios


def _nombres(texto: str, unidades: int) -> list[str]:
    """Reparte los nombres entre las copias.

    Si hay más nombres que copias manda la lista de nombres, no el número:
    escribir cuatro nombres y que salgan tres piezas es perder una sin que
    nadie avise. Al revés sí se repiten, para hacer dos de cada.
    """
    lista = [t.strip().upper() for t in texto.split(",") if t.strip()]
    if not lista:
        return [""] * unidades
    total = max(unidades, len(lista))
    return [lista[i % len(lista)] for i in range(total)]


def build(
    unidades: int = 4,
    largo: float = 64.0,
    ancho: float = 26.0,
    grosor: float = 11.0,
    texto: str = "",
    relieve: float = 0.8,
    llavero: bool = True,
    separacion: float = 10.0,
):
    nombres = _nombres(texto, max(1, int(unidades)))

    # Dibujar es lo caro: si todas llevan lo mismo se dibuja una y se copia.
    cache: dict[str, Any] = {}

    def solido_de(nombre: str):
        if nombre not in cache:
            cache[nombre] = _una(largo, ancho, grosor, nombre, relieve, llavero).val()
        return cache[nombre]

    if len(nombres) == 1:
        return cq.Workplane("XY").add(solido_de(nombres[0]))

    largo_total = largo + PICO_FUERA
    sitios = _rejilla(
        len(nombres), largo_total + separacion, ancho + separacion, separacion
    )
    copias = [
        solido_de(nombre).located(cq.Location(cq.Vector(dx, dy, 0)))
        for nombre, (dx, dy) in zip(nombres, sitios)
    ]
    return cq.Workplane("XY").add(copias)
