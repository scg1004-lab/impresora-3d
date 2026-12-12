"""Papelera: el cubo más grande que cabe en la cama, con el nombre delante.

Pared recta y esquinas redondeadas. Recta y no cónica a propósito: una
papelera de verdad se abre hacia arriba, pero eso aquí son 200 mm de
pared inclinada apoyada en el aire, y además obliga a dibujarla con un
loft que luego no deja redondear los cantos. Recta sale bien a la
primera y de pie, sin un solo soporte.

El nombre va en una cara, en relieve o grabado. Por eso la forma es
cuadrada con los cantos redondeados y no redonda: sobre una pared curva
de 20 cm las letras no apoyan —una placa plana de 10 cm de ancho sobre un
radio de 10 cm se queda despegada 13 mm por los extremos—, y aplanar una
cara de esa anchura ya no es una papelera, es un armario.

Avisando de lo que hay: a tamaño máximo esto es más de medio día de
impresora y varios cientos de gramos. El tamaño por defecto es grande
pero no el máximo; sube las cotas sabiendo lo que cuestan.
"""
import cadquery as cq

from ad5x.catalog import Param

# La cama mide 220 por lado. Se dejan 10 de aire: la faldilla que lleva
# una pieza tan alta ocupa 5 mm por fuera de la pieza.
MAX_LADO = 210.0
MAX_ALTO = 215.0

NAME = "Papelera"
DESCRIPTION = "Cubo de basura con el nombre, lo más grande que cabe en la cama."
NOTES = (
    "Se imprime de pie y abierta por arriba: ni soportes ni puentes. "
    "El nombre va en una cara, que por eso es plana. "
    "Con 2 mm de pared aguanta de sobra para papeles; engordarla solo "
    "añade horas. "
    "Imprime con faldilla: es alta y, si se despega una esquina a media "
    "altura, se pierde todo lo hecho. "
    "A tamaño máximo son muchas horas: mira el tiempo que te dice al "
    "laminar antes de mandarla."
)

PARAMS = [
    Param("texto", "Nombre", "CARLOTA", unit="", maximum=14,
          help="Déjalo vacío y sale lisa"),
    Param("lado", "Ancho", 180.0, minimum=80, maximum=MAX_LADO, step=1.0,
          help=f"El máximo que cabe son {MAX_LADO:.0f} mm, dejando sitio "
               "para la faldilla"),
    Param("alto", "Altura", 190.0, minimum=80, maximum=MAX_ALTO, step=1.0),
    Param("pared", "Espesor de pared", 2.0, minimum=1.2, maximum=6, step=0.2),
    Param("fondo", "Espesor del fondo", 3.0, minimum=1.5, maximum=12, step=0.5),
    Param("esquina", "Radio de esquina", 20.0, minimum=0, maximum=60, step=1.0),
    Param("tamano_letra", "Tamaño de letra", 0.0, minimum=0, maximum=120, step=1.0,
          help="0 = el mayor que quepa en la cara"),
    Param("relieve", "Altura del relieve", 1.5, minimum=0.4, maximum=5, step=0.1),
    Param("grabado", "Letras grabadas en hueco", False),
    Param("dos_colores", "Letras de otro color", False),
]

# Aire alrededor de las letras, en proporción a la cara.
MARGEN = 0.12


def _letras(texto, puntos, relieve):
    trazos = cq.Workplane("XZ").text(texto, puntos, relieve, combine=False).vals()
    if not trazos:
        raise ValueError(
            f"No se ha podido dibujar «{texto}» con la fuente del sistema"
        )
    return cq.Compound.makeCompound(trazos)


def _cubo(lado, alto, pared, esquina):
    """La caja por fuera y su hueco, los dos con los cantos redondeados."""
    fuera = cq.Workplane("XY").box(lado, lado, alto, centered=(True, True, False))
    hueco = cq.Workplane("XY").box(
        lado - 2 * pared, lado - 2 * pared, alto, centered=(True, True, False)
    )
    radio = min(esquina, lado / 2 - 0.1)
    if radio > 0.05:
        fuera = fuera.edges("|Z").fillet(radio)
        if radio - pared > 0.05:
            hueco = hueco.edges("|Z").fillet(radio - pared)
    return fuera, hueco


def build(texto, lado, alto, pared, fondo, esquina, tamano_letra, relieve,
          grabado, dos_colores):
    if fondo >= alto:
        raise ValueError("El fondo es más alto que la papelera entera")
    if 2 * pared >= lado:
        raise ValueError(
            f"Con paredes de {pared:g} mm no queda hueco dentro de {lado:g} mm"
        )
    if relieve >= pared and not grabado:
        raise ValueError(
            f"El relieve ({relieve:g} mm) no puede ser tan hondo como la "
            f"pared ({pared:g} mm): bájalo o engorda la pared"
        )

    fuera, hueco = _cubo(lado, alto, pared, esquina)
    papelera = fuera.cut(hueco.translate((0, 0, fondo)))

    nombre = str(texto).strip()
    if not nombre:
        if dos_colores:
            raise ValueError(
                "Has pedido las letras de otro color pero no has escrito "
                "ningún nombre"
            )
        return papelera

    # La cara plana que queda entre los dos cantos redondeados: es ahí
    # donde las letras apoyan de verdad.
    plano = lado - 2 * min(esquina, lado / 2 - 0.1)
    if plano < 20:
        raise ValueError(
            f"Con un radio de esquina de {esquina:g} mm no queda cara plana "
            f"donde poner el nombre (quedan {plano:.0f} mm). Baja el radio"
        )
    ancho_util = plano * (1 - 2 * MARGEN)
    alto_util = (alto - fondo) * 0.3

    if tamano_letra and tamano_letra > 0:
        letras = _letras(nombre, tamano_letra, relieve)
        caja = letras.BoundingBox()
        if caja.xlen > ancho_util or caja.zlen > alto_util:
            raise ValueError(
                f"«{nombre}» a {tamano_letra:g} mm no cabe en la cara: "
                f"ocuparía {caja.xlen:.0f}×{caja.zlen:.0f} mm y hay "
                f"{ancho_util:.0f}×{alto_util:.0f}. Pon 0 y lo calculo yo"
            )
    else:
        patron = _letras(nombre, 20.0, relieve)
        caja = patron.BoundingBox()
        if caja.xlen <= 0 or caja.zlen <= 0:
            raise ValueError(f"«{nombre}» no deja ninguna letra que poner")
        tamano_letra = 20.0 * min(ancho_util / caja.xlen, alto_util / caja.zlen)
        letras = _letras(nombre, round(tamano_letra, 1), relieve)
        caja = letras.BoundingBox()

    # Centradas en la cara y a media altura de la pared, que es donde se
    # leen de pie: una papelera se mira desde arriba y de lado.
    cara = -lado / 2
    puestas = cq.Workplane(obj=letras).translate((
        -caja.center.x,
        cara - caja.ymin - (relieve if not grabado else 0.0),
        alto * 0.55 - caja.center.z,
    ))

    if grabado:
        return papelera.cut(puestas)
    if dos_colores:
        return {"Papelera": papelera, "Letras": puestas}
    return papelera.union(puestas)
