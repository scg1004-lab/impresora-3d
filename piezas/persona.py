"""Un muñeco de una persona, de pie en su peana y con el nombre delante.

**Está pensado para salir sin soportes**, que es lo que estropea una figura:
el soporte deja marcas justo en la cara y en el pelo, que es donde se mira.
Por eso aquí nada vuela en el aire. El tronco se ensancha de la cadera a los
hombros cinco grados, los brazos cuelgan casi verticales y pegados al
cuerpo, la cabeza no es una bola apoyada en un palo sino un cono que sube
desde el cuello y se redondea arriba, y el moño y la coleta se apoyan en el
pelo en vez de salir volando por detrás.

**El nombre no va curvado en el canto de la peana**, aunque sea lo bonito: en
una peana de 28 mm de radio, un nombre de 45 mm de ancho se hunde 11 mm por
los extremos y las letras de los lados desaparecen. La peana lleva un corte
plano por delante —queda como una placa— y ahí el nombre se lee entero y se
imprime de canto, que es la orientación en la que mejor salen las letras.
La peana crece sola si el nombre no cabe.

Las proporciones son de muñeco, no de persona: con «cabeza grande» la cabeza
es un tercio de la figura. Es a propósito; a escala real, a 95 mm de alto, la
cabeza saldría de 20 mm y la cara no se vería.
"""
import cadquery as cq

from ad5x.catalog import Param

SIN = "Sin pelo"
CORTO = "Corto"
MELENA = "Media melena"
COLETA = "Coleta"
MONO = "Moño"
PELOS = (CORTO, MELENA, COLETA, MONO, SIN)

NAME = "Persona"
DESCRIPTION = "Un muñeco de pie en su peana, con pelo y con el nombre delante."
NOTES = (
    "Sale sin soportes: nada vuela en el aire. "
    "La peana lleva un corte plano por delante y ahí va el nombre, que se "
    "lee entero; si no cabe, la peana se hace más grande sola. "
    "Con «cabeza grande» la cabeza es un tercio de la figura, que es lo que "
    "hace que se le vea la cara; sin ella sale con proporciones de persona. "
    "Por debajo de 70 mm de alto los ojos y la boca se pierden: son hoyos de "
    "menos de milímetro y medio."
)

PARAMS = [
    Param("nombre", "Nombre", "MIGUEL", unit="", maximum=14,
          help="Déjalo vacío y la peana se queda lisa"),
    Param("altura", "Altura de la figura", 95.0, minimum=50, maximum=200, step=5,
          help="De los pies a la coronilla, sin contar la peana"),
    Param("pelo", "Pelo", CORTO, unit="", options=PELOS),
    Param("cabezona", "Cabeza grande, de muñeco", True,
          help="La cabeza pasa de ser un cuarto de la figura a un tercio"),
    Param("cara", "Ojos y boca", True,
          help="Hoyos, no relieve: en la impresión se ven mejor"),
    Param("grabado", "Nombre grabado en hueco", False),
]

# Lo que sobresale el nombre de la cara plana de la peana, o lo que se hunde.
RELIEVE = 1.2
HUECO = 1.0
# A esta fracción del radio se corta el frente de la peana. Más cerca del
# centro daría más sitio para el nombre, pero se come la peana.
CORTE_FRENTE = 0.78
# Lo que los pies se clavan dentro de la peana. Dos sólidos que solo se tocan
# por una cara no se unen: la booleana devuelve un cuerpo vacío, sin avisar.
# Tienen que solaparse de verdad, aunque sea poco.
MORDIDA = 2.0


def _letras(texto: str, alto: float, espesor: float):
    trazos = cq.Workplane("XY").text(texto, alto, espesor, combine=False).vals()
    if not trazos:
        raise ValueError(f"No se ha podido dibujar «{texto}» con la fuente del sistema")
    return cq.Compound.makeCompound(trazos)


def _cuerpo(a: float, z0: float, medidas: dict):
    """Piernas, tronco y brazos, de la peana al cuello."""
    m = medidas
    # Una pierna cada vez. Dos círculos sueltos en el mismo plano no son dos
    # piernas para CadQuery: toma el segundo por un agujero del primero y
    # devuelve un sólido de volumen negativo que estropea todo lo que toca.
    piernas = None
    for signo in (-1, 1):
        pata = (
            cq.Workplane("XY").workplane(offset=z0 - MORDIDA)
            .center(signo * m["sep"], 0)
            .circle(m["r_pierna"]).extrude(m["piernas"] + MORDIDA)
        )
        piernas = pata if piernas is None else piernas.union(pata)
    z_cadera = z0 + m["piernas"] * 0.82
    tronco = (
        cq.Workplane("XY").workplane(offset=z_cadera)
        .ellipse(m["a_cadera"], m["b_cadera"])
        .workplane(offset=z0 + m["piernas"] + m["tronco"] - z_cadera)
        .ellipse(m["a_hombro"], m["b_hombro"])
        .loft()
    )

    z_hombro = z0 + m["piernas"] + m["tronco"]
    largo = m["tronco"] * 0.92
    r_brazo = a * 0.034
    # El brazo arranca dentro del tronco para que no quede junta, y se abre
    # ocho grados: lo justo para que se vea que es un brazo y no un bulto.
    brazos = None
    for signo in (-1, 1):
        # La mano cuelga del plano del propio brazo, no de una posición
        # calculada aparte: así cae siempre en su extremo, mire hacia donde
        # mire la inclinación, y no queda una mano suelta en el aire.
        # El brazo asoma: puesto a 0,80 del semieje del tronco quedaba
        # enterrado dentro de él y la figura no tenía brazos, tenía bultos.
        x_brazo = m["a_hombro"] * 0.92 + r_brazo * 0.5
        eje = cq.Workplane("XY").transformed(
            offset=cq.Vector(signo * x_brazo, 0, z_hombro - r_brazo),
            rotate=cq.Vector(0, signo * 8, 0),
        )
        brazo = eje.circle(r_brazo).extrude(-largo)
        mano = eje.transformed(
            offset=cq.Vector(0, 0, -largo + r_brazo * 0.5)
        ).sphere(r_brazo * 1.18)
        miembro = brazo.union(mano)
        brazos = miembro if brazos is None else brazos.union(miembro)

    hombros = (
        cq.Workplane("XY").workplane(offset=z_hombro - r_brazo)
        .pushPoints([(-x_brazo, 0), (x_brazo, 0)])
        .sphere(r_brazo * 1.25)
    )
    return piernas.union(tronco).union(brazos).union(hombros)


def _cabeza(z_cuello: float, medidas: dict):
    """Cuello, mandíbula y cráneo, en una sola pieza que sube sin volar."""
    m = medidas
    cuello = (
        cq.Workplane("XY").workplane(offset=z_cuello)
        .circle(m["r_cuello"]).extrude(m["cuello"] + m["r_cab"] * 0.1)
    )
    # De la garganta a la mandíbula, un cono de 38° con la vertical: por
    # debajo de 45° la impresora no necesita que le sujeten nada.
    mandibula = (
        cq.Workplane("XY").workplane(offset=z_cuello + m["cuello"])
        .circle(m["r_cuello"])
        .workplane(offset=m["z_centro"] - (z_cuello + m["cuello"]))
        .circle(m["r_cab"] * 0.88)
        .loft()
    )
    craneo = cq.Workplane("XY").workplane(offset=m["z_centro"]).sphere(m["r_cab"])
    return cuello.union(mandibula).union(craneo)


def _pelo(tipo: str, medidas: dict, z_hombro: float):
    """El casquete y sus variantes. Siempre apoyado, nunca en el aire."""
    m = medidas
    r_cab, r_pelo, zc = m["r_cab"], m["r_pelo"], m["z_centro"]

    casquete = cq.Workplane("XY").workplane(offset=zc).sphere(r_pelo)
    # Por debajo de la nuca no hay pelo, y por delante se recorta la cara.
    casquete = casquete.cut(
        cq.Workplane("XY").box(
            r_pelo * 3, r_pelo * 3, r_pelo * 3,
            centered=(True, True, False),
        ).translate((0, 0, zc - r_pelo * 3 - r_cab * 0.35))
    )
    # El hueco de la cara es estrecho a propósito: si se corta todo el ancho
    # de la cabeza, el pelo se queda en dos pestañas rectas a los lados y no
    # parece pelo. Así baja por las sienes y enmarca la cara.
    cara = cq.Workplane("XY").box(
        r_cab * 1.26, r_pelo * 2, r_cab * 2.4, centered=(True, False, False)
    ).translate((0, -r_pelo * 2, zc - r_cab * 2.4 + r_cab * 0.20))
    casquete = casquete.cut(cara)

    if tipo == MELENA:
        # Un faldón que cae por detrás y por los lados, hasta cerca de los
        # hombros. Se cierra un poco hacia abajo: un cilindro recto con el
        # borde plano no parece pelo, parece un casco.
        alto = zc - r_cab * 0.35 - (z_hombro + r_cab * 0.12)
        if alto > 2:
            z_bajo = z_hombro + r_cab * 0.12
            fuera = (
                cq.Workplane("XY").workplane(offset=z_bajo)
                .circle(r_pelo * 0.90)
                .workplane(offset=alto).circle(r_pelo)
                .loft()
            )
            faldon = fuera.cut(
                cq.Workplane("XY").workplane(offset=z_bajo - 1)
                .circle(r_cab * 0.93).extrude(alto + 2)
            )
            faldon = faldon.cut(
                cq.Workplane("XY").box(
                    r_cab * 1.26, r_pelo * 2, alto * 1.4, centered=(True, False, False)
                ).translate((0, -r_pelo * 2, z_bajo - alto * 0.2))
            )
            casquete = casquete.union(faldon)
    elif tipo == COLETA:
        casquete = casquete.union(
            cq.Workplane("XY")
            .workplane(offset=zc + r_cab * 0.45)
            .center(0, r_pelo * 0.72).sphere(r_cab * 0.42)
        )
    elif tipo == MONO:
        casquete = casquete.union(
            cq.Workplane("XY")
            .workplane(offset=zc + r_pelo * 0.82)
            .center(0, r_cab * 0.18).sphere(r_cab * 0.44)
        )
    return casquete


def _cara(medidas: dict):
    """Los hoyos de los ojos y de la boca, para restar de la cabeza.

    Cilindros, no esferas. Una esfera cortando otra esfera se tocan por
    superficies curvas que casi coinciden, y la resta sale con geometría
    degenerada: el sólido deja de ser válido y el laminador contesta «no
    layers were detected». Un cilindro apuntando al centro de la cabeza la
    corta en un círculo limpio.

    Vuelve una lista, y se restan de uno en uno: restar los tres a la vez,
    como un cuerpo con tres trozos, vuelve a dar un sólido inválido.
    """
    r_cab, zc = medidas["r_cab"], medidas["z_centro"]
    # El plano XZ mira hacia −Y, que es la cara. El fondo del hoyo queda a
    # esta distancia del centro de la cabeza; la piel está a 0,93·r.
    fondo_ojo = r_cab * 0.80
    fondo_boca = r_cab * 0.80

    hoyos = []
    for signo in (-1, 1):
        hoyos.append(
            cq.Workplane("XZ").workplane(offset=fondo_ojo)
            .center(signo * r_cab * 0.34, zc + r_cab * 0.08)
            .circle(r_cab * 0.17).extrude(r_cab)
        )
    hoyos.append(
        cq.Workplane("XZ").workplane(offset=fondo_boca)
        .center(0, zc - r_cab * 0.36)
        .ellipse(r_cab * 0.26, r_cab * 0.10).extrude(r_cab)
    )
    return hoyos


def _peana(nombre: str, grabado: bool, r_min: float, alto_letra: float):
    """Cilindro con un corte plano por delante, y el nombre en esa cara."""
    ancho = 0.0
    if nombre:
        ancho = _letras(nombre, alto_letra, 1.0).BoundingBox().xlen + 6.0
    # El ancho de la cara plana son 2·r·√(1−0,78²) = 1,2516·r.
    r = max(r_min, ancho / 1.2516, alto_letra * 2.6)
    alto = max(8.0, alto_letra + 5.0)
    frente = r * CORTE_FRENTE

    base = cq.Workplane("XY").circle(r).extrude(alto)
    base = base.cut(
        cq.Workplane("XY").box(r * 3, r * 3, alto * 3, centered=(True, False, False))
        .translate((0, -r * 3 - frente, -alto))
    )
    base = base.edges(">Z").fillet(min(1.5, alto * 0.18))
    if not nombre:
        return base, alto

    # El plano XZ de CadQuery mira hacia −Y, que aquí es justo el frente, y
    # su eje vertical es la Z de verdad. Grabado, el prisma arranca dentro de
    # la peana y acaba justo en la cara; en relieve, al revés.
    hondo = HUECO if grabado else RELIEVE
    salida = frente - hondo if grabado else frente
    letras = (
        cq.Workplane("XZ").workplane(offset=salida)
        .center(0, alto / 2)
        .text(nombre, alto_letra, hondo, combine=False)
    )
    return (base.cut(letras) if grabado else base.union(letras)), alto


def build(nombre, altura, pelo, cabezona, cara, grabado):
    a = float(altura)
    rotulo = str(nombre).strip()

    d_cab = a * (0.34 if cabezona else 0.23)
    m = {
        "r_cab": d_cab / 2,
        "cuello": a * 0.052,
        "tronco": a * 0.32,
        # Las piernas tienen que separarse más que su propio radio o se
        # funden en un tubo: con 4,0 de separación y 4,3 de radio no había
        # dos piernas, había un pedestal.
        "r_pierna": a * 0.042,
        "sep": a * 0.055,
        "a_cadera": a * 0.100,
        "b_cadera": a * 0.058,
        "a_hombro": a * 0.115,
        "b_hombro": a * 0.070,
        "r_cuello": a * 0.045,
    }
    m["piernas"] = a - d_cab - m["cuello"] - m["tronco"]
    if m["piernas"] < a * 0.12:
        raise ValueError(
            "Con la cabeza tan grande no quedan piernas: quita «cabeza grande» "
            "o sube la altura"
        )
    m["r_pelo"] = m["r_cab"] + max(2.2, m["r_cab"] * 0.18)

    alto_letra = max(4.0, a * 0.062)
    base, alto_peana = _peana(
        rotulo, bool(grabado), m["a_hombro"] + 4.0, alto_letra
    )

    z0 = alto_peana
    z_cuello = z0 + m["piernas"] + m["tronco"]
    m["z_centro"] = z_cuello + m["cuello"] + m["r_cab"] * 0.86

    figura = _cuerpo(a, z0, m).union(_cabeza(z_cuello, m))
    if pelo != SIN:
        figura = figura.union(_pelo(pelo, m, z_cuello))
    if cara:
        for hoyo in _cara(m):
            figura = figura.cut(hoyo)

    return base.union(figura)
