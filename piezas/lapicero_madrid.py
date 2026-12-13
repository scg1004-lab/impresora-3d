"""El lapicero del Madrid, con el nombre que quieras.

Parte del modelo descargado, que trae los escudos, la figura y un nombre
grabado de fábrica. Lo que hace esta pieza es quitarle ese nombre y poner
el tuyo, sin tocar nada más.

**Las medidas del bote, tomadas del propio modelo.** La pared es un
cilindro de radio 40,0 mm (por dentro 37,9, o sea 2,1 mm de grosor) y
todo el relieve —escudos, figura y nombre— sobresale de ahí hasta 2,9 mm.
Esas medidas hay que sacarlas pesando cada triángulo por su área, no
contando vértices: una pared lisa se teja con cuatro triángulos enormes y
un escudo con miles de triángulos diminutos, así que al contar vértices el
escudo parece ser la pieza entera. Contándolos salía un radio de 42 y es
mentira; con 42 el nombre viejo no se hunde, se queda a ras de una pared
levantada 2 mm, y en el plástico se leen los dos nombres, uno encima del
otro. Pasó una vez.

**Cómo se le quita el nombre.** El nombre vive solo en su hueco —de 236°
a 303° y de 81 a 95 mm de alto—, sin escudos ni figura alrededor. A los
vértices que sobresalen ahí se les empuja de vuelta al radio 40 y las
letras se hunden en la pared. No hacen falta booleanas, que es lo que
importa aquí: la malla descargada **no es cerrada** (tiene 67 aristas
compartidas por 4, 6 y hasta 10 triángulos), y sobre una malla así las
booleanas no fallan, que sería lo honrado: devuelven basura.

Y hay un regalo: bajo cada letra no hay pared, porque el original se hizo
con una unión booleana y dejó el hueco. Al empujar la letra al radio 40,
su cara de delante aterriza justo en ese hueco y lo tapa. La letra se
convierte en su propio parche.

**Y cómo se pone el nuevo.** Las letras se dibujan planas y luego se
curvan sobre ese mismo cilindro: cada punto va a su ángulo y su radio. Se
añaden como cuerpo aparte, apoyadas en la pared; el laminador funde los
cuerpos que se solapan, así que tampoco hace falta booleana.

El modelo base no viaja con el programa: es de otro autor y se baja desde
el buscador de la app. Tiene que estar en `modelos/` con el nombre que
dice BASE.
"""
import math
from pathlib import Path

import cadquery as cq
import numpy as np

from ad5x.cad import Mesh
from ad5x.catalog import Param

BASE = Path(__file__).resolve().parent.parent / "modelos" / "lapicero-real-madrid.stl"

# El cilindro de la pared, medido sobre el propio modelo pesando por área.
CENTRO = (16.2, -28.0)
RADIO = 40.0
# Por encima de este radio ya es relieve y no pared.
RELIEVE_DESDE = RADIO + 0.25

# Dónde vive el nombre de fábrica, con un margen por los lados. El nombre
# ocupa 236,5°-303° y de 81 a 95 mm; justo debajo, a 75-77, hay otro
# relieve que no es suyo, así que la ventana no baja de 79,5.
VENTANA_ANG = (235.0, 305.0)
VENTANA_Z = (79.5, 96.0)

# Dónde se pone el nuevo: en la línea del viejo, centrado en su hueco.
ANG_CENTRO = 269.78
Z_CENTRO = 86.5
# Lo que cabe: 66,5° de arco a radio 40 son 46,4 mm; se dejan 44.
ARCO_UTIL = 44.0
ALTO_UTIL = 12.0

NAME = "Lapicero del Madrid"
DESCRIPTION = "El bote con los escudos y la figura, con el nombre que tú pongas."
NOTES = (
    "Hace falta el modelo base en la carpeta modelos/: búscalo en el "
    "buscador de la app como «Lapicero Real Madrid Cristiano Ronaldo» "
    "y guárdalo ahí como lapicero-real-madrid.stl. "
    "El nombre de fábrica se hunde en la pared y el tuyo se pone encima, "
    "en el mismo sitio. Déjalo vacío y el bote se queda sin nombre. "
    "La letra no es la misma que la del original: se usa una del sistema. "
    "Imprime con faldilla: son 110 mm de alto apoyados en poco."
)

PARAMS = [
    Param("nombre", "Nombre", "ALVARO", unit="", maximum=14,
          help="Déjalo vacío y quita el nombre sin poner otro"),
    Param("tamano_letra", "Tamaño de letra", 0.0, minimum=0, maximum=14, step=0.5,
          help="0 = el mayor que quepa en el hueco del nombre viejo"),
    Param("relieve", "Altura del relieve", 1.5, minimum=0.3, maximum=3.0, step=0.1,
          help="Lo que sobresalen las letras. El original trae 2,8 mm"),
]


def _leer_stl(ruta: Path) -> np.ndarray:
    with ruta.open("rb") as f:
        f.seek(80)
        cuantos = int.from_bytes(f.read(4), "little")
        crudo = np.frombuffer(
            f.read(cuantos * 50), dtype=[("f", "<12f4"), ("a", "<u2")]
        )
    return crudo["f"][:, 3:12].reshape(-1, 3, 3).astype(np.float64)


def _sin_el_nombre_viejo(tri: np.ndarray) -> np.ndarray:
    """Empuja contra la pared el relieve que haya en la ventana del nombre."""
    puntos = tri.reshape(-1, 3).copy()
    radial = puntos[:, :2] - np.array(CENTRO)
    radio = np.linalg.norm(radial, axis=1)
    angulo = np.degrees(np.arctan2(radial[:, 1], radial[:, 0])) % 360

    dentro = (
        (angulo >= VENTANA_ANG[0]) & (angulo <= VENTANA_ANG[1])
        & (puntos[:, 2] >= VENTANA_Z[0]) & (puntos[:, 2] <= VENTANA_Z[1])
        & (radio > RELIEVE_DESDE)
    )
    if dentro.any():
        # Al radio de la pared, por la misma dirección: el vértice no se
        # mueve de sitio, solo deja de sobresalir.
        puntos[dentro, :2] = (
            np.array(CENTRO) + radial[dentro] / radio[dentro, None] * RADIO
        )

    limpio = puntos.reshape(-1, 3, 3)
    # Lo que se aplanó deja triángulos de área cero: no estorban al laminar,
    # pero ensucian el fichero y algún visor los pinta como artefactos.
    area = np.linalg.norm(
        np.cross(limpio[:, 1] - limpio[:, 0], limpio[:, 2] - limpio[:, 0]), axis=1
    ) / 2
    return limpio[area > 1e-9]


def _letras_planas(nombre: str, puntos: float, relieve: float):
    trazos = cq.Workplane("XY").text(
        nombre, puntos, relieve, combine=False
    ).vals()
    if not trazos:
        raise ValueError(
            f"No se ha podido dibujar «{nombre}» con la fuente del sistema"
        )
    return cq.Compound.makeCompound(trazos)


def _curvar(solido, relieve: float) -> np.ndarray:
    """Dobla el texto plano sobre el cilindro de la pared.

    Del texto plano, la X es el recorrido por el arco, la Y la altura y la
    Z lo que sobresale. Cada punto se lleva a su ángulo y su radio, que es
    exactamente lo que hace una etiqueta al pegarse en un bote. Las letras
    arrancan un poco por dentro de la pared para que no quede una junta a
    hueso entre el cuerpo del texto y el del bote.
    """
    vertices, triangulos = solido.tessellate(0.05)
    caja = solido.BoundingBox()
    cx = (caja.xmin + caja.xmax) / 2
    cy = (caja.ymin + caja.ymax) / 2

    curvados = []
    for v in vertices:
        ang = math.radians(ANG_CENTRO) + (v.x - cx) / RADIO
        radio = RADIO - 0.4 + v.z
        curvados.append((
            CENTRO[0] + radio * math.cos(ang),
            CENTRO[1] + radio * math.sin(ang),
            Z_CENTRO + (v.y - cy),
        ))
    curvados = np.array(curvados, dtype=np.float64)
    return curvados[np.array(triangulos, dtype=np.int64)]


def build(nombre, tamano_letra, relieve):
    if not BASE.is_file():
        raise ValueError(
            f"Falta el modelo base en {BASE.parent.name}/{BASE.name}. "
            "Búscalo en el buscador de la app como «Lapicero Real Madrid "
            "Cristiano Ronaldo» y guárdalo ahí con ese nombre."
        )

    tri = _sin_el_nombre_viejo(_leer_stl(BASE))

    rotulo = str(nombre).strip()
    if not rotulo:
        return Mesh(tri, name="lapicero del madrid sin nombre")

    if tamano_letra and tamano_letra > 0:
        letras = _letras_planas(rotulo, tamano_letra, relieve + 0.4)
        caja = letras.BoundingBox()
        if caja.xlen > ARCO_UTIL or caja.ylen > ALTO_UTIL:
            raise ValueError(
                f"«{rotulo}» a {tamano_letra:g} mm no cabe en el hueco del "
                f"nombre: ocuparía {caja.xlen:.0f}×{caja.ylen:.0f} mm y hay "
                f"{ARCO_UTIL:.0f}×{ALTO_UTIL:.0f}. Pon 0 y lo calculo yo"
            )
    else:
        # Una pasada a 10 mm para medir, y una regla de tres: el texto crece
        # proporcional a los puntos.
        patron = _letras_planas(rotulo, 10.0, relieve + 0.4)
        caja = patron.BoundingBox()
        if caja.xlen <= 0 or caja.ylen <= 0:
            raise ValueError(f"«{rotulo}» no deja ninguna letra que poner")
        tamano_letra = 10.0 * min(ARCO_UTIL / caja.xlen, ALTO_UTIL / caja.ylen)
        if tamano_letra < 3:
            raise ValueError(
                f"«{rotulo}» no cabe en el hueco del nombre ni a letra "
                f"pequeña: son {ARCO_UTIL:.0f} mm de arco. Pon menos letras"
            )
        letras = _letras_planas(rotulo, round(tamano_letra, 1), relieve + 0.4)

    return Mesh(
        np.vstack([tri, _curvar(letras, relieve)]),
        name=f"lapicero del madrid {rotulo}",
    )
