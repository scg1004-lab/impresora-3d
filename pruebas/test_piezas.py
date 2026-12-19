r"""Comprueba que todas las piezas del catálogo se construyen de verdad.

    .venv\Scripts\python.exe pruebas\test_piezas.py

No mira que la pieza sea bonita, que eso no se puede automatizar. Mira lo que
sí se puede: que no revienta, que tiene volumen, que cabe en la cama, y cuántos
cuerpos sueltos deja.

Eso último es lo que más vale. Hay piezas que dejan varios a propósito —la caja
va con su tapa al lado, el separador salen cuatro en la misma placa— y para
esas se declara el número aquí abajo. En las demás, dos cuerpos sueltos
significa que algo que debía estar soldado no lo está: unas letras flotando un
pelo por encima de su chapa se ven perfectas en el visor y salen despegadas de
la impresora.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import cadquery as cq  # noqa: E402

from ad5x.cad import Mesh  # noqa: E402
from ad5x.catalog import MAX_BUILD_MM, discover  # noqa: E402

PIEZAS = Path(__file__).resolve().parent.parent / "piezas"

# Casos que merecen una pasada además de los valores por defecto: los que han
# dado problemas alguna vez, o los que cambian de forma por completo.
# «_trozos» es cuántos cuerpos sueltos debe dejar ese caso (1 si no se dice).
VARIANTES: dict[str, list[dict]] = {
    "animal_generado": [
        # Los tres bichos de bolsillo llevan los ojos y la boca excavados, y
        # un corte mal puesto parte la figura o deja una burbuja cerrada
        # dentro, que no se ve en el visor y sale mal impresa.
        {"especie": "Brotón"},
        {"especie": "Ascua"},
        {"especie": "Burbujo"},
        {"especie": "Burbujo", "ojos": False},
        {"especie": "Ascua", "medida": 90.0, "modo": "Altura"},
        {"especie": "Brotón", "medida": 12.0},
        {"especie": "Tortuguita"},
        {"especie": "Rana", "medida": 110.0},
    ],
    "nombre_peana": [
        # La tilde de la ñ y el punto de la i son islas sueltas en cualquier
        # fuente: lo que se vigila aquí es que el cosido las deje unidas, en
        # letras muy distintas y con nombres que traen descendentes o varios
        # puntos a la vez.
        {"_trozos": 2, "fuente": "Script MT Bold"},
        {"_trozos": 2, "fuente": "Monotype Corsiva"},
        {"_trozos": 2, "fuente": "Cooper Black"},
        {"_trozos": 2, "fuente": "Georgia"},
        {"_trozos": 2, "texto": "Jorge"},
        {"_trozos": 2, "texto": "jiji"},
        {"_trozos": 2, "texto": "José"},
        {"_trozos": 2, "texto": "Begoña", "fuente": "Segoe Script"},
        {"_trozos": 2, "texto": "SANTI"},
        {"_trozos": 2, "texto": "A"},
        {"_trozos": 2, "texto": "Adriana"},          # tan ancho que hay que encogerlo solo
        {"_trozos": 2, "altura": 25.0, "grosor": 6.0},
        {"_trozos": 2, "altura": 90.0, "grosor": 16.0},
        {"_trozos": 2, "peana_alto": 25.0, "pestana": 12.0},
        {"_trozos": 2, "peana_margen": 3.0},
        {"_trozos": 2, "puente": 3.0, "puente_espesor": 4.0},
        {"_trozos": 2, "negrita": True},
    ],
    "adorno_navidad": [
        # Cada forma es un dibujo distinto, y el agujero del cordel cuelga
        # de un sitio distinto en cada una: es donde se suelta en islas.
        {"forma": "Estrella"},
        {"forma": "Árbol"},
        {"forma": "Copo de nieve"},
        {"forma": "Copo de nieve", "tamano": 45.0},
        {"forma": "Copo de nieve", "cordel": 10.0},
        {"grabado": True},
        {"forma": "Árbol", "grabado": True},
        {"texto": ""},
        {"texto": "ALEJANDRA", "forma": "Copo de nieve"},
        {"tamano": 45.0, "grosor": 2.4},
        {"tamano": 170.0, "grosor": 10.0, "forma": "Estrella"},
        {"texto": "Adriana, Héctor, Carlota, Dani"},
    ],
    "abrelatas": [
        # Lo que se rompe aquí es el reparto por la cama: con una sola copia
        # no hay rejilla, y con muchas o muy separadas se salía por el fondo.
        {"unidades": 1},
        {"unidades": 1, "texto": "HECTOR"},
        {"unidades": 10},
        {"unidades": 6, "separacion": 30.0},
        # Un nombre por copia, y la lista mandando sobre «cuántos».
        {"texto": "Héctor, Carlota, Dani, Lucía"},
        {"texto": "Héctor, Carlota", "unidades": 4},
        {"texto": "A, B, C, D, E", "unidades": 2},
        # El anillo, en sus dos extremos de tamaño: ahí es donde el redondeo
        # del canto y el hueco del nombre dejan de caber.
        {"tamano": 35.0, "unidades": 2},
        {"tamano": 35.0, "texto": "ANA", "unidades": 1},
        {"tamano": 75.0, "texto": "ALEJANDRO", "unidades": 1},
        # Y la palanca, que es la otra forma entera.
        {"forma": "Palanca de mango"},
        {"forma": "Palanca de mango", "unidades": 1, "texto": "CARLOTA"},
        {"forma": "Palanca de mango", "llavero": False},
        {"forma": "Palanca de mango", "texto": "ALEJANDRO", "relieve": 1.6},
        {"forma": "Palanca de mango", "largo": 45.0, "ancho": 18.0,
         "grosor": 7.0, "unidades": 2},
        {"forma": "Palanca de mango", "largo": 90.0, "ancho": 36.0,
         "grosor": 16.0, "texto": "LUCIA"},
    ],
    "portarrollos": [
        # Cada combinación de estas cuesta segundos de reloj: el contorno
        # estriado son cientos de aristas y las booleanas van una a una.
        # Por eso se prueban los caminos, no todas las cotas.
        {"pieza": "El poste"},
        {"pieza": "El poste", "alto": 80.0},
        {"estrias": 0},
        {"estrias": 8},
        {"ventana": 0.0, "estrias": 20},
        {"alto": 80.0, "estrias": 20},
        {"rollo": 170.0, "alto": 212.0, "estrias": 30},
    ],
    "llavero": [
        {"forma": "Placa con nombre", "texto": "ANA"},
        {"forma": "Pastilla", "texto": "LUCIA"},
        {"forma": "Círculo", "texto": "MARIA", "tamano_letra": 28},
        {"forma": "Corazón", "texto": "MAMA"},
        {"forma": "Corazón", "texto": "PAPA", "grabado": True},
        {"forma": "Placa con nombre", "texto": "ANA", "dos_colores": True},
    ],
    "anillo": [
        {"modo": "Talla española", "medida": 12},
        {"sello": True, "texto": "ANA"},
        {"sello": True, "texto": "LUCIA", "ancho": 9, "grabado": True},
        {"sello": True, "texto": "S", "dos_colores": True},
    ],
    "capuchon_llave": [
        {"texto": "A"},
        {"texto": "A", "grabado": False},
        {"texto": "A", "dos_colores": True},
        {"texto": "CASA"},
        # Sin agujero aguanta solo a presión, y entonces la letra dispone
        # de toda la cara.
        {"texto": "B", "agujero": 0.0},
        # Una llave de coche: cabeza ancha y gorda.
        {"texto": "C", "ancho_cabeza": 35.0, "grosor_llave": 6.0, "cubrir": 30.0},
    ],
    "caja": [
        {"with_lid": False},
        {"dos_colores": True},
        # El nombre de la tapa: calculado solo, a medida, y con bobina aparte.
        # Siguen siendo dos cuerpos, la caja y la tapa: el nombre es un hueco.
        {"nombre": "LUCIA", "_trozos": 2},
        {"nombre": "MAMA", "nombre_tamano": 14.0, "_trozos": 2},
        {"nombre": "ANA", "dos_colores": True},
        # Caja pequeña con nombre largo: que quepa a base de letra chica.
        {"nombre": "ROBERTO", "width": 40.0, "depth": 30.0, "height": 20.0,
         "_trozos": 2},
    ],
    "persona": [
        # Cada pelo cambia la cabeza entera, y el corte de la cara y el
        # faldón de la melena son los que más veces han dejado el sólido
        # inválido o partido en dos.
        {"pelo": "Media melena"},
        {"pelo": "Coleta"},
        {"pelo": "Moño"},
        {"pelo": "Sin pelo"},
        {"cabezona": False},
        {"cara": False},
        {"grabado": True},
        # Sin nombre la peana se queda lisa, y es otro camino en el código.
        {"nombre": ""},
        # La pequeña del catálogo y la grande: la peana tiene que crecer con
        # el nombre y las piernas no pueden desaparecer.
        {"nombre": "ANA", "altura": 50.0, "pelo": "Coleta", "cabezona": False},
        {"nombre": "ALEJANDRO", "altura": 150.0, "pelo": "Moño"},
    ],
    "soporte_cascos": [
        {"forma": "Bajo la mesa"},
        {"forma": "Bajo la mesa", "hueco": 60.0, "caida": 15.0, "grueso": 25.0},
        {"altura": 215.0, "cuna": 140.0, "hueco": 60.0},
    ],
    "marcapaginas": [
        {"modo": "Letras caladas"},
        # Nombres con hueco dentro: es donde se caen los trozos si no hay
        # puente. Si alguna vez vuelve a fallar, sera aqui.
        {"texto": "ANA", "modo": "Letras caladas"},
        {"texto": "ROBERTO", "modo": "Letras caladas"},
        {"texto": "88", "modo": "Letras caladas"},
        {"dos_colores": True},
        {"texto": "E", "largo": 80.0, "ancho": 20.0, "agujero": 0.0, "esquina": 0.0},
        {"texto": "SANTIAGO CASTRO", "largo": 210.0, "ancho": 80.0},
    ],
    "tapa_basculante": [
        {"pieza": "La tapa"},
        {"lado": 210.0},
        {"pieza": "La tapa", "lado": 210.0},
        {"lado": 80.0},
        # El eje no puede ir tan hondo que el agujero se salga del faldon.
        {"hondo": 14.0, "faldon": 25.0},
    ],
    "papelera": [
        {"texto": ""},
        {"grabado": True},
        {"dos_colores": True},
        # La mas grande que cabe, y una esquina tan redonda que casi no
        # deja cara plana para el nombre.
        {"lado": 210.0, "alto": 215.0},
        {"esquina": 60.0},
    ],
    "lapicero_madrid": [
        {"nombre": "LUCIA"},
        # Sin nombre: se queda el bote con sus escudos y su figura, y el
        # nombre de fabrica hundido en la pared.
        {"nombre": ""},
        {"nombre": "ANA", "tamano_letra": 8.0},
    ],
    "lapicero": [
        # Sin nombre sale un bote liso, y el redondo pierde la cara plana,
        # que estaba ahi solo para que las letras no salieran torcidas.
        {"texto": ""},
        {"texto": "", "forma": "Redondo"},
        {"texto": "", "separador": True},
        {"forma": "Redondo"},
        {"forma": "Redondo", "separador": True},
        {"separador": True, "grabado": True},
        {"dos_colores": True},
        {"texto": "A", "lado": 40.0, "tamano_letra": 90.0},
    ],
    "placa_texto": [{"engraved": True}, {"dos_colores": True}],
}

# Lo que deja cada pieza con sus valores por defecto, cuando no es un cuerpo.
TROZOS_POR_DEFECTO = {
    "caja": 2,          # la caja y su tapa, separadas en la misma placa
    "separador": 4,     # cuatro separadores de una tacada
    "nombre_peana": 2,  # el nombre y su peana, los dos tumbados en el plato
}

fallos: list[str] = []


def _solidos(forma) -> int:
    return len(forma.Solids())


def revisar(etiqueta: str, resultado, trozos: int, varias_partes: bool) -> None:
    if isinstance(resultado, Mesh):
        # Una figura descargada llega como triángulos, no como sólidos.
        if len(resultado.triangles) == 0:
            fallos.append(f"{etiqueta}: la malla ha salido vacía")
        return

    if isinstance(resultado, dict):
        if not varias_partes:
            fallos.append(f"{etiqueta}: ha devuelto partes sin pedírselo")
        piezas = [v.val() if hasattr(v, "val") else v for v in resultado.values()]
        # Cada parte va a una bobina distinta: ninguna puede salir vacía.
        for nombre, parte in zip(resultado, piezas):
            if parte.Volume() <= 0:
                fallos.append(f"{etiqueta}: la parte «{nombre}» no tiene volumen")
        forma = cq.Compound.makeCompound(piezas)
    else:
        forma = resultado.val() if hasattr(resultado, "val") else resultado
        if varias_partes:
            fallos.append(f"{etiqueta}: se esperaban partes con nombre")
        if _solidos(forma) != trozos:
            fallos.append(
                f"{etiqueta}: {_solidos(forma)} cuerpos sueltos, se esperaban {trozos}"
            )

    # Un sólido inválido se construye igual, se ve bien en el visor y revienta
    # al laminar con «no layers were detected», que no dice nada de dónde está
    # el problema. Pasó con un perfil de diez puntos dibujado de una tirada.
    if not forma.isValid():
        fallos.append(f"{etiqueta}: el sólido no es válido, no se podrá laminar")
    if forma.Volume() <= 0:
        fallos.append(f"{etiqueta}: volumen cero")
    caja = forma.BoundingBox()
    for eje, largo in zip("XYZ", (caja.xlen, caja.ylen, caja.zlen)):
        if largo > MAX_BUILD_MM:
            fallos.append(f"{etiqueta}: {largo:.0f} mm en {eje}, no cabe en la cama")


def _rejilla(pieza, slug: str) -> None:
    """El navegador valida los números como min + n*paso.

    Un valor por defecto que no caiga en esa rejilla bloquea el formulario:
    sale «los dos valores más próximos son 2,2 y 2,7» y de ahí no pasa. El
    fallo no está en el código de la pieza, así que no lo caza nada más.
    """
    for p in pieza.params:
        if p.kind != "number" or p.minimum is None:
            continue
        paso = p.step or 1
        resto = (float(p.default) - float(p.minimum)) % paso
        if min(resto, paso - resto) > 1e-9:
            fallos.append(
                f"{slug}: «{p.name}» vale {p.default} por defecto, pero con "
                f"mínimo {p.minimum} y paso {paso} el navegador no lo acepta"
            )


def main() -> int:
    partes, rotas = discover(PIEZAS)
    for slug, error in rotas.items():
        fallos.append(f"{slug}: no carga ({error})")

    print(f"{len(partes)} piezas en el catálogo\n")
    for slug, pieza in sorted(partes.items()):
        _rejilla(pieza, slug)
        for extra in [{}] + VARIANTES.get(slug, []):
            extra = dict(extra)
            trozos = extra.pop("_trozos", None)
            if trozos is None:
                trozos = TROZOS_POR_DEFECTO.get(slug, 1) if not extra else 1
            valores = pieza.defaults() | extra
            etiqueta = f"{slug} {extra or '(por defecto)'}"
            antes = len(fallos)
            try:
                revisar(etiqueta, pieza.build(**valores), trozos,
                        varias_partes=bool(valores.get("dos_colores")))
            except Exception as exc:  # noqa: BLE001 - es justo lo que se busca
                # Hay piezas que parten de un modelo descargado, y ese no
                # viaja con el programa: es de otro autor. Sin el fichero
                # no se puede probar, pero tampoco esta rota.
                if str(exc).startswith("Falta el modelo base"):
                    print(f"  salta  {etiqueta} (falta el modelo base)")
                    continue
                fallos.append(f"{etiqueta}: {type(exc).__name__}: {exc}")
            print(("  FALLA " if len(fallos) > antes else "  ok    ") + etiqueta)

    print()
    if fallos:
        print(f"{len(fallos)} FALLOS:")
        for f in fallos:
            print("  ·", f)
        return 1
    print("Todas las piezas se construyen bien.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
