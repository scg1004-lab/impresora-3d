"""El lapicero del Madrid, con el nombre que quieras.

Parte del modelo descargado, que trae los escudos, la figura y un nombre
grabado de fábrica. Lo que hace esta pieza es quitarle ese nombre y poner
el tuyo, sin tocar nada más.

**Cómo se le quita el nombre sin romper la malla.** La pared del bote es
un cilindro limpio de radio 42 mm, y el relieve sobresale 0,9 mm de él.
El nombre vive solo en su hueco —de 236° a 303° y de 82 a 95 mm de
alto—, sin escudos ni figura alrededor. Así que no hace falta recortar
nada: a los vértices de esa ventana que sobresalen se les empuja de
vuelta al radio 42 y las letras se hunden en la pared. Sin agujeros que
tapar y sin operaciones booleanas, que es lo que importa aquí: la malla
descargada **no es cerrada** (tiene 67 aristas compartidas por 4, 6 y
hasta 10 triángulos), y sobre una malla así las booleanas no fallan, que
sería lo honrado: devuelven basura.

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

# El cilindro de la pared, medido sobre el propio modelo.
CENTRO = (16.2, -28.0)
RADIO = 42.0
# Por encima de este radio ya es relieve y no pared.
RELIEVE_DESDE = RADIO + 0.25

# Dónde vive el nombre de fábrica, con un margen por los lados. Debajo de
# los 81 mm empieza la figura, y a estos ángulos no hay ningún escudo.
VENTANA_ANG = (234.0, 306.0)
VENTANA_Z = (81.0, 97.0)

# Dónde se pone el nuevo: centrado en el hueco que deja el viejo.
ANG_CENTRO = 269.75
Z_CENTRO = 86.5
# Lo que cabe: 66° de arco a radio 42 son unos 48 mm; se dejan 46.
ARCO_UTIL = 46.0
ALTO_UTIL = 10.0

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
    Param("relieve", "Altura del relieve", 0.9, minimum=0.3, maximum=2.5, step=0.1,
          help="Lo que sobresalen las letras. El original trae 0,9 mm"),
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
    exactamente lo que hace una etiqueta al pegarse en un bote.
    """
    vertices, triangulos = solido.tessellate(0.05)
    caja = solido.BoundingBox()
    cx = (caja.xmin + caja.xmax) / 2
    cy = (caja.ymin + caja.ymax) / 2

    curvados = []
    for v in vertices:
        ang = math.radians(ANG_CENTRO) + (v.x - cx) / RADIO
        radio = RADIO + v.z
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
        letras = _letras_planas(rotulo, tamano_letra, relieve)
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
        patron = _letras_planas(rotulo, 10.0, relieve)
        caja = patron.BoundingBox()
        if caja.xlen <= 0 or caja.ylen <= 0:
            raise ValueError(f"«{rotulo}» no deja ninguna letra que poner")
        tamano_letra = 10.0 * min(ARCO_UTIL / caja.xlen, ALTO_UTIL / caja.ylen)
        if tamano_letra < 3:
            raise ValueError(
                f"«{rotulo}» no cabe en el hueco del nombre ni a letra "
                "pequeña: son 46 mm de arco. Pon menos letras"
            )
        letras = _letras_planas(rotulo, round(tamano_letra, 1), relieve)

    return Mesh(
        np.vstack([tri, _curvar(letras, relieve)]),
        name=f"lapicero del madrid {rotulo}",
    )
