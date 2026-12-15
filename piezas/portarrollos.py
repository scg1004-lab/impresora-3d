"""Portarrollos de papel de cocina: funda acanalada y poste central.

Son dos piezas que encajan sin tornillos: el **cuerpo**, un cilindro de
pared estriada con una ventana en U por delante, y el **poste**, que entra
a presión en el centro de la base y es lo que aguanta el rollo. Van en dos
impresiones; el poste solo cabe de pie al lado del cuerpo si el cuerpo es
bajo, y no merece la pena arriesgar quince horas por ahorrar una.

Las estrías no son adorno. Una pared lisa de 19 cm impresa de pie se ondula
sola —cada capa tira de la de abajo mientras enfría— y se nota muchísimo a
la luz. Plegada en ciento y pico nervios verticales, esa misma pared queda
rígida, disimula las capas y no hace falta engordarla.

Tres cosas que vienen de cómo se imprime:

- **La ventana se abre hacia arriba**, nunca como un ojo cerrado en medio
  de la pared: así no hay nada en voladizo y no necesita soportes. Su fondo
  va redondeado, que es donde se concentraría la grieta.
- **Por dentro la pared es lisa** y las ondas van por fuera. Al revés, el
  rollo rozaría contra los nervios y se engancharía al tirar.
- **La base es maciza y el cuerpo crece de ella**, sin ningún puente. Lo
  que cuesta tiempo es justo eso: es un disco de 15 cm, y cada capa sólida
  de ese tamaño son varios minutos.

El poste lleva una espiga más estrecha que entra en la base y un hombro que
apoya encima: así queda a plomo aunque el agujero salga un pelo ancho.
"""
import math

import cadquery as cq

from ad5x.catalog import Param

CUERPO = "El cuerpo"
POSTE = "El poste"

# Lo que se deja entre el rollo y la pared, para meterlo y sacarlo sin pelear.
HOLGURA_ROLLO = 10.0
# Lo que el poste asoma por encima del borde del cuerpo. Es lo que se ve y
# lo que sujeta el rollo cuando ya queda poco papel.
POSTE_SOBRE_BORDE = 25.0
# Cuánto sube el buje de la base alrededor del agujero del poste.
BUJE = 10.0
MAX_ALTO = 212.0
MAX_ANCHO = 210.0

NAME = "Portarrollos"
DESCRIPTION = "Portarrollos de cocina acanalado, con poste central. Dos piezas."
NOTES = (
    "Se imprime en dos veces: elige «El cuerpo», imprímelo, y después «El "
    "poste» —con las mismas cotas, que la espiga se calcula a partir de "
    "ellas—. "
    "El rollo de cocina normal mide unos 130 mm de diámetro; mide el tuyo "
    "antes, que los hay de 110 y de 150. "
    "El poste asoma un par de centímetros por encima del borde. Con el "
    "cuerpo a su altura máxima se queda a ras, porque de pie no cabe más. "
    "El cuerpo es alto: imprime con faldilla y no abras la ventana de la "
    "habitación a media impresión, que se despega. "
    "Cuenta con bastantes horas y unos 300 g: es una pieza grande. "
    "Ponle 3 perímetros y relleno al 15 %; lo que da rigidez aquí son las "
    "estrías, no el relleno. "
    "Si el poste baila en su agujero, súbele 0,2 mm a la espiga; si no "
    "entra, bájasela otro tanto."
)

PARAMS = [
    Param("pieza", "Qué imprimes ahora", CUERPO, unit="", options=(CUERPO, POSTE),
          help="Dos impresiones distintas: elige una, y luego la otra con las mismas cotas"),
    Param("rollo", "Diámetro del rollo", 130.0, minimum=80, maximum=170, step=1.0,
          help="Mide el tuyo: el de cocina ronda los 130 mm"),
    Param("alto", "Alto del cuerpo", 190.0, minimum=80, maximum=MAX_ALTO, step=1.0,
          help="El rollo puede asomar por arriba: queda bien y ahorra horas"),
    Param("estrias", "Cuántas estrías", 110, unit="", minimum=0, maximum=200, step=1,
          help="A cero sale liso, y entonces engorda la pared"),
    Param("hondura", "Hondura de las estrías", 1.2, minimum=0, maximum=3, step=0.1),
    Param("pared", "Espesor de pared", 2.4, minimum=1.6, maximum=6, step=0.2),
    Param("suelo", "Espesor de la base", 6.0, minimum=3, maximum=15, step=0.5),
    Param("ventana", "Ancho de la ventana", 95.0, minimum=0, maximum=200, step=1.0,
          help="El hueco de delante por el que se coge el papel. A cero, cerrado"),
    Param("poste", "Grosor del poste", 28.0, minimum=16, maximum=60, step=1.0),
    Param("holgura", "Holgura de la espiga", 0.3, minimum=0.0, maximum=1.0, step=0.1,
          help="Si el poste baila, súbela; si no entra, bájala"),
]


def _perfil(r_valle: float, hondura: float, estrias: int):
    """Contorno estriado: una circunferencia con ondas de r_valle a r_valle+hondura.

    Se dibuja punto a punto porque una onda no es un arco: con seis puntos
    por estría la cresta y el valle caen justo donde toca y entremedias no
    se nota el quiebro. Con menos, las estrías salen en pico de sierra.
    """
    if estrias <= 0 or hondura <= 0:
        return None
    total = int(estrias) * 6
    puntos = []
    for i in range(total):
        th = 2.0 * math.pi * i / total
        r = r_valle + hondura * (0.5 - 0.5 * math.cos(estrias * th))
        puntos.append((r * math.cos(th), r * math.sin(th)))
    return puntos


def _tubo_estriado(r_valle: float, hondura: float, estrias: int, alto: float):
    """Macizo exterior del cuerpo o del poste, con sus estrías."""
    puntos = _perfil(r_valle, hondura, estrias)
    if puntos is None:
        return cq.Workplane("XY").circle(r_valle).extrude(alto)
    return cq.Workplane("XY").polyline(puntos).close().extrude(alto)


def _ventana(ancho: float, r_fuera: float, desde: float, alto: float):
    """El hueco de delante: un prisma con el fondo redondeado.

    Abierto por arriba a propósito. Un hueco cerrado en mitad de la pared
    tendría un dintel de 11 cm colgando en el aire.
    """
    hondo = r_fuera * 2.0
    altura = alto - desde + 10.0
    radio = min(ancho / 2.0 - 0.1, (alto - desde) / 2.0 - 0.1, 30.0)
    corte = cq.Workplane("XY").box(ancho, hondo, altura, centered=(True, False, False))
    if radio > 0.5:
        try:
            corte = corte.edges("|Y and <Z").fillet(radio)
        except Exception:  # noqa: BLE001 - con ventanas muy bajas no cierra
            pass
    return corte.translate((0, 0, desde))


def _cuerpo(rollo, alto, estrias, hondura, pared, suelo, ventana, poste, holgura):
    r_dentro = rollo / 2.0 + HOLGURA_ROLLO / 2.0
    r_valle = r_dentro + pared

    pieza = _tubo_estriado(r_valle, hondura, int(estrias), alto)

    # El hueco del rollo: liso, y desde el suelo hacia arriba.
    hueco = cq.Workplane("XY").circle(r_dentro).extrude(alto + 1.0).translate((0, 0, suelo))
    pieza = pieza.cut(hueco)

    # El buje que sujeta el poste, con su agujero.
    r_espiga = poste / 2.0 - 2.5
    pieza = pieza.union(
        cq.Workplane("XY").circle(r_espiga + 3.0).extrude(suelo + BUJE)
    )
    pieza = pieza.cut(
        cq.Workplane("XY").circle(r_espiga + holgura / 2.0).extrude(suelo + BUJE + 1.0)
    )

    if ventana > 0:
        ancho = min(ventana, r_valle * 1.9)
        pieza = pieza.cut(
            _ventana(ancho, r_valle + hondura, suelo + 15.0, alto)
        )

    # El canto de arriba, matado: es el que roza la mano al meter el rollo.
    try:
        pieza = pieza.edges(">Z").fillet(min(0.8, pared / 3.0))
    except Exception:  # noqa: BLE001 - con la ventana abierta el canto se parte en dos
        pass
    return pieza


def _poste(rollo, alto, estrias, hondura, pared, suelo, poste, holgura):
    r_fuera = poste / 2.0
    r_espiga = r_fuera - 2.5
    entra = suelo + BUJE
    # Asoma por encima del borde, pero sin pasarse de lo que cabe de pie en
    # la cama: con el cuerpo al máximo, el poste se queda a ras y ya está.
    largo = max(40.0, min(alto + POSTE_SOBRE_BORDE - entra, MAX_ALTO - entra))

    # Estrías del poste: las mismas de ancho que las del cuerpo, no las
    # mismas de número. Un poste de 28 mm con 110 estrías sería una lima.
    r_dentro = rollo / 2.0 + HOLGURA_ROLLO / 2.0
    if estrias > 0:
        suyas = max(8, int(round(estrias * r_fuera / (r_dentro + pared))))
    else:
        suyas = 0

    pieza = _tubo_estriado(r_fuera, hondura * 0.7, suyas, largo)
    pieza = pieza.union(
        cq.Workplane("XY")
        .circle(r_espiga - holgura / 2.0)
        .extrude(entra)
        .translate((0, 0, -entra))
    )
    # La punta, redondeada: queda a la vista y es donde se engancha la manga.
    try:
        pieza = pieza.edges(">Z").fillet(min(3.0, r_fuera / 3.0))
    except Exception:  # noqa: BLE001
        pass
    # Se imprime con la espiga abajo, apoyada en la cama.
    return pieza.translate((0, 0, entra))


def build(
    pieza: str = CUERPO,
    rollo: float = 130.0,
    alto: float = 190.0,
    estrias: int = 110,
    hondura: float = 1.2,
    pared: float = 2.4,
    suelo: float = 6.0,
    ventana: float = 95.0,
    poste: float = 28.0,
    holgura: float = 0.3,
):
    estrias = max(0, int(estrias))
    # Sin estrías la pared se queda sola aguantando: se engorda.
    if estrias == 0 or hondura <= 0:
        pared = max(pared, 3.0)

    if pieza == POSTE:
        return _poste(rollo, alto, estrias, hondura, pared, suelo, poste, holgura)
    return _cuerpo(
        rollo, alto, estrias, hondura, pared, suelo, ventana, poste, holgura
    )
