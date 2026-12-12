"""Tapa basculante para la papelera: se empuja y vuelve sola.

Son dos piezas y van en dos impresiones, porque juntas no caben en la
cama: el **marco**, que se encaja en la boca de la papelera, y la
**tapa**, que bascula dentro de él sobre dos pasadores.

Cuatro decisiones que son el mecanismo entero:

**El eje va por encima del centro de la tapa.** Si pasa justo por el
medio, la tapa se queda donde la dejes. Subiéndolo un milímetro, el peso
queda por debajo y vuelve sola a la horizontal al soltar. Es la
diferencia entre una tapa y una trampilla.

**Los pasadores tienen la base plana.** Un cilindro que sale del canto de
una plancha se imprime colgando en el aire. Aquí se recorta por abajo a
ras de la plancha: sin voladizo, y en una articulación tan holgada rueda
igual que uno redondo.

**El marco se imprime del revés**, con la pestaña apoyada en la cama y el
faldón creciendo hacia arriba; luego se le da la vuelta para ponerlo. Y
la pestaña se abre justo por donde empieza el faldón: si se abriera por
dentro, al imprimirla quedaría un alero de un centímetro colgando sobre
nada.

**Los agujeros del eje están en el faldón**, que al imprimir es pared
vertical: un agujero horizontal de 5 mm ahí lo salva el laminador con un
puente. La tapa entra abriendo un poco el faldón con los dedos.
"""
import cadquery as cq

from ad5x.catalog import Param

MARCO = "El marco"
TAPA = "La tapa"

NAME = "Tapa basculante"
DESCRIPTION = "Tapa que bascula a un lado y a otro, para la papelera."
NOTES = (
    "Se imprimen por separado: elige «El marco», imprímelo, y luego «La "
    "tapa», con el MISMO ancho que le pusiste a la papelera. "
    "El marco sale del revés a propósito: al ponerlo se le da la vuelta y "
    "el faldón entra en la papelera. "
    "La holgura es lo único delicado: 0,4 mm va bien en PLA; si la tapa roza, "
    "súbela a 0,5; si baila, bájala a 0,3. "
    "Haz estas dos antes que la papelera: son un par de horas y, si el "
    "mecanismo no encaja, te ahorras descubrirlo después de quince."
)

PARAMS = [
    Param("pieza", "Qué imprimes ahora", MARCO, unit="", options=(MARCO, TAPA),
          help="Van en dos impresiones: juntas no caben en la cama"),
    Param("lado", "Ancho de la papelera", 180.0, minimum=80, maximum=210, step=1.0,
          help="El mismo que le pusiste a la papelera"),
    Param("pared_papelera", "Espesor de pared de la papelera", 2.0,
          minimum=1.2, maximum=6, step=0.2),
    Param("esquina", "Radio de esquina", 20.0, minimum=0, maximum=60, step=1.0),
    Param("pared", "Espesor del faldón", 2.4, minimum=1.6, maximum=5, step=0.2),
    Param("pestana", "Pestaña que sobresale por fuera", 4.0,
          minimum=0, maximum=15, step=0.5,
          help="El reborde que se ve desde fuera, apoyado en el canto"),
    Param("faldon", "Faldón que entra en la papelera", 18.0,
          minimum=8, maximum=40, step=1.0),
    Param("grueso", "Espesor de la tapa y la pestaña", 3.0,
          minimum=2, maximum=8, step=0.5),
    Param("eje", "Diámetro del pasador", 5.0, minimum=3, maximum=10, step=0.5),
    Param("hondo", "A qué hondura va el eje", 9.0, minimum=5, maximum=30, step=0.5,
          help="Desde la pestaña hacia dentro. Cuanto más hondo, más se "
               "hunde la tapa al bascular"),
    Param("desvio", "Cuánto sube el eje sobre el centro", 1.0,
          minimum=0, maximum=3, step=0.1,
          help="0 = la tapa se queda abierta. 1 mm = vuelve sola"),
    Param("holgura", "Holgura", 0.4, minimum=0.1, maximum=1.0, step=0.05),
]


def _prisma(lado, alto, radio):
    forma = cq.Workplane("XY").box(lado, lado, alto, centered=(True, True, False))
    radio = min(radio, lado / 2 - 0.1)
    if radio > 0.05:
        forma = forma.edges("|Z").fillet(radio)
    return forma


def _medidas(lado, pared_papelera, pared, holgura):
    """De fuera hacia dentro: boca de la papelera, faldón, hueco útil."""
    fuera = lado - 2 * pared_papelera - 2 * holgura   # exterior del faldón
    dentro = fuera - 2 * pared                        # por donde se tira
    return fuera, dentro


def _agujeros(lado, dentro, radio, eje, holgura, z, largo):
    """Los dos agujeros del eje, enfrentados, atravesando el faldón."""
    huecos = None
    for signo in (1, -1):
        uno = (
            cq.Workplane("XZ")
            .circle((eje + 2 * holgura) / 2)
            .extrude(largo, both=True)
            .translate((0, signo * (dentro / 2 + largo / 2), z))
        )
        huecos = uno if huecos is None else huecos.union(uno)
    return huecos


def _marco(lado, pared_papelera, esquina, pared, pestana, faldon, grueso,
           eje, hondo, desvio, holgura):
    fuera, dentro = _medidas(lado, pared_papelera, pared, holgura)
    if dentro < 40:
        raise ValueError(
            f"El hueco por donde se tira la basura queda en {dentro:.0f} mm. "
            "Esa papelera es muy pequeña para una tapa basculante"
        )

    radio_fuera = min(esquina + pestana, (lado + 2 * pestana) / 2 - 0.1)
    radio_faldon = max(esquina - pared_papelera, 0)

    # La pestaña: un anillo que apoya en el canto de la papelera. Se abre
    # justo por donde empieza el faldón, ni un milímetro más adentro: lo
    # que sobresaliera hacia dentro quedaría colgando al imprimir.
    anillo = _prisma(lado + 2 * pestana, grueso, radio_fuera).cut(
        _prisma(dentro, grueso * 3, max(radio_faldon - pared, 0))
        .translate((0, 0, -grueso))
    )

    # El faldón, creciendo hacia arriba desde la pestaña: así se imprime
    # sin un solo voladizo. Al ponerlo se le da la vuelta.
    falda = (
        _prisma(fuera, faldon, radio_faldon)
        .cut(_prisma(dentro, faldon * 3, max(radio_faldon - pared, 0))
             .translate((0, 0, -faldon)))
        .translate((0, 0, grueso))
    )

    cuerpo = anillo.union(falda)
    return cuerpo.cut(_agujeros(
        lado, dentro, radio_faldon, eje, holgura,
        z=grueso + hondo, largo=pared * 4,
    ))


def _tapa(lado, pared_papelera, esquina, pared, grueso, eje, desvio, holgura):
    _, dentro = _medidas(lado, pared_papelera, pared, holgura)
    ancho = dentro - 2 * holgura
    radio = max(min(esquina - pared_papelera - pared, ancho / 2 - 0.1), 0)
    plancha = _prisma(ancho, grueso, radio)

    # Los pasadores, uno a cada lado, con lo que sobresaldría por debajo
    # recortado: así la plancha y el pasador apoyan en la cama a la vez.
    centro_z = grueso / 2 + desvio
    # Lo justo para cruzar el faldón y asomar medio milímetro: más largo
    # sobresale por fuera y se ve, y encima estorba al meter el marco.
    largo = holgura + pared + 0.5
    # El pasador muerde un milímetro dentro de la plancha. Apoyado justo
    # en el canto, las dos caras quedan en el mismo plano y a veces no
    # sueldan: salen dos cuerpos sueltos que al imprimir se separan.
    muerde = 1.0
    # Ojo: el plano XZ de CadQuery extruye hacia -Y, no hacia +Y. Así que
    # el cilindro se coloca por su extremo MÁS POSITIVO y crece hacia
    # atrás. Puesto al revés, un pasador se mete dentro de la plancha y el
    # otro queda flotando en el aire a tres milímetros.
    for signo in (1, -1):
        punta = (ancho / 2 + largo) if signo > 0 else -(ancho / 2 - muerde)
        pasador = (
            cq.Workplane("XZ")
            .circle(eje / 2)
            .extrude(largo + muerde)
            .translate((0, punta, centro_z))
        )
        pasador = pasador.cut(
            cq.Workplane("XY")
            .box(eje * 3, largo * 3, grueso * 4, centered=(True, True, False))
            .translate((0, signo * (ancho / 2 + largo / 2), -grueso * 4))
        )
        plancha = plancha.union(pasador)
    return plancha


def build(pieza, lado, pared_papelera, esquina, pared, pestana, faldon,
          grueso, eje, hondo, desvio, holgura):
    if eje >= grueso * 2:
        raise ValueError(
            f"Un pasador de {eje:g} mm en una tapa de {grueso:g} mm no agarra: "
            "engorda la tapa o adelgaza el pasador"
        )
    if desvio > grueso / 2:
        raise ValueError(
            f"El eje no puede subir {desvio:g} mm sobre una tapa de "
            f"{grueso:g} mm: se saldría por arriba"
        )
    if pieza == MARCO and hondo + eje / 2 + 2 > faldon:
        raise ValueError(
            f"Con el eje a {hondo:g} mm de hondo, el agujero se sale por el "
            f"borde de un faldón de {faldon:g} mm. Sube el faldón o baja la "
            "hondura"
        )

    if pieza == MARCO:
        return _marco(lado, pared_papelera, esquina, pared, pestana, faldon,
                      grueso, eje, hondo, desvio, holgura)
    return _tapa(lado, pared_papelera, esquina, pared, grueso, eje, desvio,
                 holgura)
