"""Adorno de Navidad para el árbol, con el nombre de cada uno.

Una silueta plana que se cuelga de un cordel. Cuatro formas —bola,
estrella, árbol y copo de nieve— y el nombre encima, en relieve o grabado.
Con varios nombres separados por comas sale uno por cada uno en la misma
tanda, que es como se hace la familia entera de una vez.

Por qué es plano y no una bola de verdad: una esfera hueca de 8 cm son
horas, soportes por dentro y una costura por el ecuador. Una silueta de
4 mm se imprime tumbada en minutos, se ve igual de bien colgada del árbol
y pesa lo que debe pesar algo que cuelga de una rama.

Tres decisiones que vienen de cómo se imprime:

- **Tumbado y sin un solo soporte.** La cara buena es la de arriba, que es
  donde va el nombre; la de abajo queda lisa contra la cama.
- **El agujero del cordel va dentro de la masa**, nunca mordiendo el borde.
  Un agujero al filo deja dos lengüetas de milímetro y medio que se abren
  al primer tirón: en la bola va en el capuchón, en la estrella dentro de
  la punta de arriba y en el copo en un ojal propio.
- **El nombre se encoge hasta caber** en el hueco de cada forma, pero no se
  parte en dos líneas: un nombre en dos renglones dentro de una estrella no
  se lee a dos metros, que es la distancia a la que se mira esto.
"""
import math
from typing import Any

import cadquery as cq

from ad5x.catalog import Param
from ad5x.tandas import nombres_por_copia, rejilla

BOLA = "Bola"
ESTRELLA = "Estrella"
ARBOL = "Árbol"
COPO = "Copo de nieve"
FORMAS = (BOLA, ESTRELLA, ARBOL, COPO)

NAME = "Adorno de Navidad"
DESCRIPTION = "Colgante para el árbol con el nombre. Bola, estrella, árbol o copo."
NOTES = (
    "Se imprime tumbado, sin soportes y en minutos. Al tamaño de 90 mm y "
    "4 mm de grosor, la estrella, el árbol y el copo son unos 12 g; la "
    "bola, que es maciza, se va a 27 g. "
    "En «Nombres» pon uno por adorno separados por comas —«Adriana, Héctor, "
    "Carlota»— y sale el de cada uno en la misma tanda. Si escribes más "
    "nombres que copias, se hacen tantas como nombres. "
    "En la cama caben cuatro al tamaño de 90 mm y nueve a 60 mm; si pides "
    "más, el laminador avisa de que se salen y hay que hacerlos en dos "
    "tandas o bajar el tamaño. "
    "Para nombres largos, la bola y la estrella lucen más: en el copo el "
    "nombre va dentro del centro y sale pequeño. "
    "El relieve de 1 mm se lee bien de lejos; el grabado en hueco luce más "
    "si luego pasas un rotulador dorado por encima. "
    "No bajes de 2,4 mm de grosor: colgado de una rama y con las puertas "
    "dando portazos, un adorno más fino se parte por el agujero. "
    "En PLA Silk queda como de cristal, y es de lo poco en lo que ese "
    "filamento brilla de verdad."
)

PARAMS = [
    Param("forma", "Forma", BOLA, unit="", options=FORMAS),
    Param("texto", "Nombres", "Adriana", unit="", maximum=80,
          help="Uno por adorno, separados por comas. Vacío, sale liso"),
    Param("unidades", "Cuántos", 1, unit="", minimum=1, maximum=12, step=1,
          help="Si pones más nombres que copias, manda la lista de nombres"),
    Param("tamano", "Tamaño", 90.0, minimum=45, maximum=170, step=1.0),
    Param("grosor", "Grosor", 4.0, minimum=2.4, maximum=10, step=0.2),
    Param("relieve", "Altura del nombre", 1.0, minimum=0.4, maximum=3, step=0.1),
    Param("grabado", "Nombre grabado en hueco", False),
    Param("cordel", "Agujero del cordel", 4.0, minimum=2, maximum=10, step=0.5),
    Param("separacion", "Separación entre copias", 8.0, minimum=4, maximum=30,
          step=1.0),
]


def _letras(texto: str, altura: float, fondo: float):
    dibujo = cq.Workplane("XY").text(texto, altura, fondo, combine=False)
    solidos = dibujo.vals()
    if not solidos:
        raise ValueError(f"No se ha podido dibujar «{texto}» con la fuente del sistema")
    return cq.Compound.makeCompound(solidos)


def _encajar(letras, ancho: float, alto: float):
    """Encoge el texto —sin tocar su grosor— hasta que entre en el hueco."""
    caja = letras.BoundingBox()
    if caja.xlen <= 0 or caja.ylen <= 0:
        return letras
    factor = min(ancho / caja.xlen, alto / caja.ylen, 1.0)
    if factor < 1.0:
        letras = letras.scale(factor)
    return letras


def _poligono(puntos, grosor: float):
    return cq.Workplane("XY").polyline(puntos).close().extrude(grosor)


def _bola(T: float, grosor: float, cordel: float):
    r = T * 0.46
    centro_y = -T * 0.05
    cuerpo = cq.Workplane("XY").center(0, centro_y).circle(r).extrude(grosor)

    # El capuchón: la chapita metálica de una bola de verdad. Aquí además
    # es lo que da carne alrededor del agujero.
    ancho_cap = max(T * 0.20, cordel * 3.2)
    alto_cap = max(T * 0.13, cordel * 2.4)
    tapa_y = centro_y + r
    tapa = (
        cq.Workplane("XY")
        .center(0, tapa_y + alto_cap / 2.0 - alto_cap * 0.25)
        .box(ancho_cap, alto_cap, grosor, centered=(True, True, False))
    )
    try:
        tapa = tapa.edges("|Z").fillet(ancho_cap * 0.22)
    except Exception:  # noqa: BLE001
        pass
    cuerpo = cuerpo.union(tapa)

    agujero_y = tapa_y + alto_cap * 0.52
    hueco = (r * 1.52, r * 0.52, centro_y)
    return cuerpo, hueco, (0.0, agujero_y)


def _estrella(T: float, grosor: float, cordel: float):
    r_ext = T / 2.0
    r_int = r_ext * 0.46
    puntos = []
    for i in range(10):
        ang = math.pi / 2.0 + i * math.pi / 5.0
        r = r_ext if i % 2 == 0 else r_int
        puntos.append((r * math.cos(ang), r * math.sin(ang)))
    cuerpo = _poligono(puntos, grosor)

    # Dentro de la punta de arriba, no en su filo: ahí la punta ya se ha
    # ensanchado lo bastante para que quede pared alrededor del agujero.
    agujero_y = r_ext * 0.70
    hueco = (r_ext * 1.30, r_ext * 0.38, -r_ext * 0.06)
    return cuerpo, hueco, (0.0, agujero_y)


def _arbol(T: float, grosor: float, cordel: float):
    W = T * 0.80
    cuerpo = None
    # Tres faldones que se solapan. Cada uno arranca por debajo del anterior
    # para que la silueta salga de una pieza y no en tres islas.
    for i, (ancho, abajo, arriba) in enumerate((
        (W, -T * 0.34, -T * 0.04),
        (W * 0.78, -T * 0.10, T * 0.20),
        (W * 0.54, T * 0.14, T * 0.50),
    )):
        faldon = _poligono(
            [(-ancho / 2.0, abajo), (ancho / 2.0, abajo), (0.0, arriba)], grosor
        )
        cuerpo = faldon if cuerpo is None else cuerpo.union(faldon)

    tronco = (
        cq.Workplane("XY")
        .center(0, -T * 0.42)
        .box(W * 0.20, T * 0.18, grosor, centered=(True, True, False))
    )
    cuerpo = cuerpo.union(tronco)

    # En el faldón de arriba, que es donde hay carne; la punta de un árbol
    # es un pico y ahí el agujero se sale por el lado.
    agujero_y = T * 0.30
    hueco = (W * 0.66, T * 0.13, -T * 0.20)
    return cuerpo, hueco, (0.0, agujero_y)


def _copo(T: float, grosor: float, cordel: float):
    r = T * 0.46
    r_centro = r * 0.42
    brazo = T * 0.075

    # Las puntas van a 90°, 150°, 210°… y no a 0°, 60°, 120°: hace falta un
    # brazo mirando hacia arriba, porque de su punta cuelga el ojal del
    # cordel. Sin él, el ojal queda flotando al lado del copo.
    puntas = [math.pi / 2.0 + i * math.pi / 3.0 for i in range(6)]

    cuerpo = cq.Workplane("XY").circle(r_centro).extrude(grosor)
    for ang in puntas[:3]:
        barra = (
            cq.Workplane("XY")
            .box(r * 2.0, brazo, grosor, centered=(True, True, False))
            .rotate((0, 0, 0), (0, 0, 1), math.degrees(ang))
        )
        cuerpo = cuerpo.union(barra)

    # Las ramitas: dos pares por brazo, en V hacia afuera. Son lo que hace
    # que se lea «copo» y no «asterisco».
    for ang in puntas:
        for dist, largo in ((r * 0.52, r * 0.26), (r * 0.76, r * 0.18)):
            base = (dist * math.cos(ang), dist * math.sin(ang))
            for lado in (+1, -1):
                giro = ang + lado * math.pi / 4.0
                rama = (
                    cq.Workplane("XY")
                    .box(largo, brazo * 0.72, grosor, centered=(False, True, False))
                    .rotate((0, 0, 0), (0, 0, 1), math.degrees(giro))
                    .translate((base[0], base[1], 0))
                )
                cuerpo = cuerpo.union(rama)

    # El brazo de arriba acaba en un ojal: un agujero en una barra de 7 mm
    # dejaría metro y medio de pared a cada lado.
    ojal_y = r + brazo * 0.10
    ojal = (
        cq.Workplane("XY")
        .center(0, ojal_y)
        .circle(max(brazo * 0.85, cordel * 0.5 + 2.2))
        .extrude(grosor)
    )
    cuerpo = cuerpo.union(ojal)

    hueco = (r_centro * 1.70, r_centro * 0.80, 0.0)
    return cuerpo, hueco, (0.0, ojal_y)


_FORMAS = {BOLA: _bola, ESTRELLA: _estrella, ARBOL: _arbol, COPO: _copo}


def _uno(forma, tamano, grosor, nombre, relieve, grabado, cordel):
    cuerpo, (hueco_x, hueco_y, hueco_cy), (ax, ay) = _FORMAS[forma](
        tamano, grosor, cordel
    )

    cuerpo = cuerpo.cut(
        cq.Workplane("XY").center(ax, ay).circle(cordel / 2.0).extrude(grosor)
    )

    if nombre:
        # El fondo del texto se saca con holgura y luego se coloca: así vale
        # igual para el relieve (se suma encima) que para el hueco (se resta).
        letras = _letras(nombre, hueco_y, relieve + 0.6)
        letras = _encajar(letras, hueco_x, hueco_y)
        caja = letras.BoundingBox()
        letras = letras.translate((
            -(caja.xmin + caja.xlen / 2.0),
            hueco_cy - (caja.ymin + caja.ylen / 2.0),
            grosor - relieve if grabado else grosor - 0.6,
        ))
        bloque = cq.Workplane("XY").add(letras)
        cuerpo = cuerpo.cut(bloque) if grabado else cuerpo.union(bloque)

    return cuerpo


def build(
    forma: str = BOLA,
    texto: str = "Adriana",
    unidades: int = 1,
    tamano: float = 90.0,
    grosor: float = 4.0,
    relieve: float = 1.0,
    grabado: bool = False,
    cordel: float = 4.0,
    separacion: float = 8.0,
):
    if forma not in _FORMAS:
        raise ValueError(f"No conozco la forma «{forma}»")

    nombres = nombres_por_copia(texto, unidades)

    cache: dict[str, Any] = {}

    def solido_de(nombre: str):
        if nombre not in cache:
            cache[nombre] = _uno(
                forma, tamano, grosor, nombre, relieve, grabado, cordel
            ).val()
        return cache[nombre]

    if len(nombres) == 1:
        return cq.Workplane("XY").add(solido_de(nombres[0]))

    medida = cq.Compound.makeCompound([solido_de(nombres[0])]).BoundingBox()
    sitios = rejilla(len(nombres), medida.xlen, medida.ylen, separacion)
    copias = [
        solido_de(nombre).located(cq.Location(cq.Vector(dx, dy, 0)))
        for nombre, (dx, dy) in zip(nombres, sitios)
    ]
    return cq.Workplane("XY").add(copias)
