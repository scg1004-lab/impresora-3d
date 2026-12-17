"""A name in display lettering that slots into a small stand."""
import math

import cadquery as cq
from OCP.BRepExtrema import BRepExtrema_DistShapeShape

from ad5x.catalog import Param

NAME = "Nombre con peana"
DESCRIPTION = "Un nombre en letras artísticas, de pie sobre una peana pequeña."
NOTES = (
    "Salen las dos piezas en el mismo plato y las dos apoyan planas: las "
    "letras tumbadas y la peana en su postura. Cero soportes. Al acabar, se "
    "encaja la pestaña de las letras en la ranura de la peana, a presión; si "
    "queda floja, una gota de pegamento.\n"
    "La tilde de la ñ y el punto de la i son trozos sueltos en cualquier "
    "fuente, así que la pieza los une con un puentecillo que solo existe en "
    "la cara que toca la cama: pon esa cara hacia atrás y por delante no se "
    "ve nada.\n"
    "Las caligráficas muy finas (Lucida, Corsiva) piden letras de 45 mm para "
    "arriba; por debajo el trazo no llega a dos perímetros. Las gordas "
    "(Cooper Black, Script MT Bold, Bauhaus) aguantan cualquier tamaño."
)

FUENTES = (
    "Brush Script MT",
    "Segoe Script",
    "Script MT Bold",
    "Monotype Corsiva",
    "Lucida Calligraphy",
    "Ink Free",
    "Comic Sans MS",
    "Cooper Black",
    "Bauhaus 93",
    "Georgia",
)

SOLAPE = 0.6          # how far a bridge sinks into what it joins
HOLGURA_FONDO = 0.4   # extra depth in the slot, so the tab bottoms out on air
MAX_CAMA = 210.0

PARAMS = [
    Param("texto", "Nombre", "Toñi", unit="",
          help="Un nombre por pieza. Las mayúsculas y los acentos salen tal cual se escriban."),
    Param("fuente", "Letra", FUENTES[0], options=list(FUENTES),
          help="Todas tienen Ñ y acentos. Las primeras son manuscritas; las últimas, de trazo grueso. "
               "Segoe Script es la más ancha: con un nombre largo obliga a encogerlo."),
    Param("altura", "Alto de las letras", 45.0, unit="mm", minimum=20, maximum=120, step=1,
          help="Lo que mide el nombre de arriba abajo, tildes incluidas. Si con ese alto el "
               "nombre no cabe a lo ancho de la cama, se encoge solo hasta que quepa."),
    Param("grosor", "Grueso de las letras", 10.0, unit="mm", minimum=4, maximum=25, step=0.5,
          help="El fondo de la pieza. Por debajo de 8 mm el nombre se dobla al tocarlo."),
    Param("peana_alto", "Alto de la peana", 12.0, unit="mm", minimum=6, maximum=30, step=1),
    Param("peana_margen", "Vuelo de la peana", 8.0, unit="mm", minimum=3, maximum=30, step=1,
          help="Lo que sobresale la peana por delante y por los lados."),
    Param("pestana", "Pestaña que encaja", 6.0, unit="mm", minimum=3, maximum=15, step=0.5,
          help="Lo que se mete el nombre dentro de la peana."),
    Param("holgura", "Holgura del encaje", 0.25, unit="mm", minimum=0, maximum=1, step=0.05,
          help="Por cada lado. 0,25 entra a presión; 0,4 entra con la mano."),
    Param("puente", "Ancho del puentecillo", 1.4, unit="mm", minimum=0.8, maximum=4, step=0.2,
          help="El hilo que sujeta la tilde y el punto."),
    Param("puente_espesor", "Grueso del puentecillo", 1.6, unit="mm", minimum=0.8, maximum=6, step=0.2,
          help="Solo en la cara que toca la cama, para que no se vea de frente."),
    Param("separacion", "Separación en el plato", 8.0, unit="mm", minimum=2, maximum=40, step=1),
    Param("negrita", "Letra más gorda", False,
          help="Solo si la fuente trae versión negrita; si no, se queda como está."),
]


def _dibujar(texto, tamano, grosor, fuente, negrita):
    """The text as loose solids, sitting on z=0."""
    kinds = ("bold", "regular") if negrita else ("regular",)
    for kind in kinds:
        try:
            w = cq.Workplane("XY").text(
                texto, tamano, grosor, font=fuente, kind=kind,
                combine=False, halign="center", valign="center",
            )
        except Exception:  # noqa: BLE001 - the font may not have that weight
            continue
        solidos = w.solids().vals()
        if solidos:
            return solidos
    return []


def _letras(texto, altura, grosor, fuente, negrita):
    """Text scaled so the whole thing measures `altura` top to bottom."""
    tamano = altura
    solidos = []
    for _ in range(4):
        solidos = _dibujar(texto, tamano, grosor, fuente, negrita)
        if not solidos:
            raise ValueError(
                f"No se ha podido dibujar «{texto}» con la letra «{fuente}»"
            )
        alto = cq.Compound.makeCompound(solidos).BoundingBox().ylen
        if alto <= 0.01:
            raise ValueError(f"«{texto}» no ha dado ninguna letra")
        if abs(alto - altura) < 0.05:
            break
        tamano *= altura / alto
    return solidos


def _proporcion(texto, fuente, negrita):
    """How wide the name is for each mm of height.

    Measured on a throwaway 40 mm draft so the real size can be worked out
    before building anything heavy: a long name in a sloping font runs off the
    bed long before it runs out of height.
    """
    solidos = _dibujar(texto, 40.0, 1.0, fuente, negrita)
    if not solidos:
        raise ValueError(
            f"No se ha podido dibujar «{texto}» con la letra «{fuente}»"
        )
    caja = cq.Compound.makeCompound(solidos).BoundingBox()
    if caja.ylen <= 0.01:
        raise ValueError(f"«{texto}» no ha dado ninguna letra")
    return caja.xlen / caja.ylen


def _linea_base(cajas):
    """Where the bar has to reach for every letter to meet it.

    A handwriting font has no straight baseline: in Segoe Script the letters of
    SANTI rest at heights 2,3 mm apart. So the bar goes up to the HIGHEST of
    those feet — the ones that hang lower simply sink further into the stand,
    the way wooden letters would. The tilde and the dot of an i are left out of
    the count, or the bar would swallow half the name.
    """
    bajo = min(c.ymin for c in cajas)
    alto = max(c.ymax for c in cajas)
    pies = [c.ymin for c in cajas if c.ymin <= bajo + (alto - bajo) * 0.35]
    return max(pies) if pies else bajo


def _solape(a, b):
    """Shared span in X of two bounding boxes, and its middle."""
    izq, der = max(a.xmin, b.xmin), min(a.xmax, b.xmax)
    return der - izq, (izq + der) / 2.0


def _mas_cerca(isla, resto):
    """The two closest points between a loose island and the rest of the piece.

    Measured on the real surfaces. Dropping a vertical column from the island
    and seeing what it lands on does not work: in a sloping hand the dot of an
    i runs ahead of its stem and a tilde sits off to one side, so the column
    finds nothing and the bridge grows all the way down to the base. This
    finds the actual shortest gap, however it is angled.
    """
    medida = BRepExtrema_DistShapeShape(isla.wrapped, resto.wrapped)
    medida.Perform()
    if not medida.IsDone() or medida.NbSolution() < 1:
        return None
    a, b = medida.PointOnShape1(1), medida.PointOnShape2(1)
    return (a.X(), a.Y()), (b.X(), b.Y())


def _puente(desde, hasta, ancho, espesor):
    """A flat bar joining two points, overlapping a little at both ends."""
    (x1, y1), (x2, y2) = desde, hasta
    largo = math.hypot(x2 - x1, y2 - y1) + 2 * SOLAPE
    return (
        cq.Workplane("XY")
        .box(largo, ancho, espesor, centered=(True, True, False))
        .rotate((0, 0, 0), (0, 0, 1), math.degrees(math.atan2(y2 - y1, x2 - x1)))
        .translate(((x1 + x2) / 2.0, (y1 + y2) / 2.0, 0))
        .val()
    )


def _coser(cuerpo, ancho, espesor):
    """Join whatever is still loose with the shortest possible bridge.

    A tilde and the dot of an i are their own islands in every font there is.
    Each one gets a thread to the nearest point of the body — which is its own
    letter, a couple of millimetres away — so it reads as a hairline and not as
    a post running down to the base.

    The bridge only occupies the first millimetres in Z, the face that printed
    against the bed: turn that face to the back and the front stays clean.
    """
    for _ in range(3):
        trozos = sorted(cuerpo.Solids(), key=lambda s: s.Volume(), reverse=True)
        if len(trozos) <= 1:
            return cuerpo
        # Always to the main body, never to a neighbouring island: let the
        # tilde reach for the dot of the i and they end up strung together by
        # a little horizontal bar hanging in mid-air.
        puentes = []
        for isla in trozos[1:]:
            par = _mas_cerca(isla, trozos[0])
            if par is None:
                continue
            puentes.append(_puente(par[0], par[1], ancho, espesor))
        if not puentes:
            return cuerpo
        cuerpo = cuerpo.fuse(*puentes)
    return cuerpo


def _nombre(texto, altura, grosor, fuente, negrita, pestana, puente, puente_espesor):
    """The lettering plus the tab that slots into the stand, as one solid."""
    solidos = _letras(texto, altura, grosor, fuente, negrita)
    cajas = [s.BoundingBox() for s in solidos]
    base_y = _linea_base(cajas)
    ancho = max(c.xmax for c in cajas) - min(c.xmin for c in cajas)
    centro_x = (max(c.xmax for c in cajas) + min(c.xmin for c in cajas)) / 2.0

    cuerpo = solidos[0].fuse(*solidos[1:]) if len(solidos) > 1 else solidos[0]

    suelo_y = base_y - pestana
    barra = (
        cq.Workplane("XY")
        .box(ancho, pestana + SOLAPE, grosor, centered=(True, True, False))
        .translate((centro_x, suelo_y + (pestana + SOLAPE) / 2.0, 0))
        .val()
    )
    cuerpo = cuerpo.fuse(barra)
    cuerpo = _coser(cuerpo, puente, min(puente_espesor, grosor))

    # A descender would hang below the tab and foul the slot: trim it flush.
    hondo = altura + pestana * 2
    sobra = (
        cq.Workplane("XY")
        .box(ancho * 3 + 40, hondo, grosor * 3, centered=(True, True, False))
        .translate((centro_x, suelo_y - hondo / 2.0, -grosor))
        .val()
    )
    cuerpo = cuerpo.cut(sobra)
    return cuerpo, ancho, base_y


def _peana(ancho_pestana, grosor, alto, margen, pestana, holgura):
    largo = ancho_pestana + 2 * margen
    fondo = grosor + 2 * margen
    cuerpo = cq.Workplane("XY").box(largo, fondo, alto, centered=(True, True, False))

    radio = min(margen * 0.8, fondo / 4.0, 6.0)
    if radio > 0.4:
        try:
            cuerpo = cuerpo.edges("|Z").fillet(radio)
        except Exception:  # noqa: BLE001 - a tight stand may refuse the round
            pass

    ranura = (
        cq.Workplane("XY")
        .box(ancho_pestana + 2 * holgura, grosor + 2 * holgura,
             pestana + HOLGURA_FONDO, centered=(True, True, False))
        .translate((0, 0, alto - pestana - HOLGURA_FONDO))
    )
    cuerpo = cuerpo.cut(ranura)

    pared = min(margen, (fondo - grosor) / 2.0)
    if pared < 1.2:
        raise ValueError(
            f"La pared de la peana queda en {pared:.1f} mm: sube el vuelo "
            "o baja el grueso de las letras"
        )
    return cuerpo.val()


def build(texto, fuente, altura, grosor, peana_alto, peana_margen, pestana,
          holgura, puente, puente_espesor, separacion, negrita):
    nombre = str(texto).strip()
    if not nombre:
        raise ValueError("El nombre está vacío")
    if pestana >= peana_alto - 1.5:
        raise ValueError(
            f"La pestaña ({pestana:.1f} mm) no cabe en una peana de "
            f"{peana_alto:.1f} mm: deja al menos 1,5 mm de suelo"
        )

    # Fit it to the bed before building: a long name in a sloping font is far
    # wider than it is tall, so the height asked for may be impossible.
    proporcion = _proporcion(nombre, fuente, negrita)
    alto_util = MAX_CAMA - pestana - separacion - (grosor + 2 * peana_margen)
    ancho_util = MAX_CAMA - 2 * peana_margen
    if alto_util < 15 or ancho_util < 15:
        raise ValueError(
            "Con ese vuelo de peana y ese grueso de letra no queda sitio en "
            "la cama: baja uno de los dos"
        )
    tope = min(altura, alto_util, ancho_util / proporcion)
    if tope < altura - 0.05:
        altura = tope * 0.99
    if altura < 12:
        raise ValueError(
            f"«{nombre}» no cabe en la cama ni a 12 mm de alto: son "
            f"{proporcion:.1f} veces más ancho que alto. Pártelo en dos piezas"
        )

    letras, ancho, base_y = _nombre(
        nombre, altura, grosor, fuente, negrita, pestana, puente, puente_espesor
    )
    peana = _peana(ancho, grosor, peana_alto, peana_margen, pestana, holgura)

    caja = letras.BoundingBox()
    letras = cq.Workplane(obj=letras).translate(
        (-(caja.xmin + caja.xmax) / 2.0, -caja.ymin, 0)
    ).val()

    # Both pieces flat on the bed, the stand behind the lettering.
    fondo_peana = grosor + 2 * peana_margen
    peana = cq.Workplane(obj=peana).translate(
        (0, caja.ylen + separacion + fondo_peana / 2.0, 0)
    ).val()

    plato = cq.Compound.makeCompound([letras, peana])
    medida = plato.BoundingBox()
    if max(medida.xlen, medida.ylen) > MAX_CAMA:
        raise ValueError(
            f"No cabe en la cama: {medida.xlen:.0f} × {medida.ylen:.0f} mm. "
            "Baja el alto de las letras o acorta el nombre"
        )
    return plato
