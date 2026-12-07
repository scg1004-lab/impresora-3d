r"""Un «cancelada» a secas tiene que decir por qué, cuando se sabe por qué.

    .venv\Scripts\python.exe pruebas\test_aviso_cancelada.py

Pasó el 07/12/2026: un trabajo se canceló solo y en la pantalla de la
impresora solo ponía «cancelada». Los datos lo decían todo —capa 0, cero
segundos, y el sensor de la boquilla sin filamento—, pero había que ir a
buscarlos a mano. Es el caso de la bobina que no llega a cargar, y pasa
sobre todo con una bahía recién cambiada.

Lo que se prueba aquí es que la app lo diga **solo** cuando de verdad es
eso, y se calle en los demás casos: un trabajo cancelado a mitad sí lo
paró alguien, y decirle que es el filamento sería mandarle a mirar donde
no hay nada.
"""
from __future__ import annotations

import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from ad5x.printer import Status  # noqa: E402

fallos: list[str] = []


def estado(**crudo) -> Status:
    """Un Status con lo justo: lo que mira `aviso` sale del crudo."""
    base = {
        "status": "cancel",
        "printLayer": 0,
        "hasRightFilament": False,
        "printFileName": "lucia-name.gcode.3mf",
    }
    base.update(crudo)
    return Status(
        state=base["status"],
        machine="AD5X",
        nozzle_temp=166.8,
        bed_temp=58.3,
        job=base.get("printFileName"),
        progress=0.0,
        layer=base.get("printLayer"),
        total_layers=35,
        elapsed_s=0,
        remaining_s=None,
        grams=0.0,
        slots=[],
        raw=base,
    )


CASOS = [
    ("cancelada en la capa 0 sin filamento: el caso de verdad",
     {}, True),
    ("cancelada a mitad: eso lo paró alguien",
     {"printLayer": 17}, False),
    ("cancelada en la capa 0 pero CON filamento: será otra cosa",
     {"hasRightFilament": True}, False),
    ("imprimiendo tan tranquila",
     {"status": "printing", "printLayer": 3}, False),
    ("parada y lista",
     {"status": "ready", "printLayer": 0}, False),
    ("terminada",
     {"status": "completed", "printLayer": 35}, False),
]


def main() -> int:
    for titulo, crudo, debe_avisar in CASOS:
        aviso = estado(**crudo).aviso
        if bool(aviso) != debe_avisar:
            fallos.append(
                f"{titulo}: {'no ha avisado' if debe_avisar else 'avisa sin motivo'}"
            )
            print(f"   FALLA  {titulo}")
        else:
            print(f"   OK     {titulo}")

    # Y que el aviso sirva para algo: que diga el fichero y qué hacer.
    aviso = estado().aviso
    for pista in ("lucia-name", "capa 0", "filamento", "bahía"):
        if pista not in aviso:
            fallos.append(f"el aviso no menciona «{pista}»")
            print(f"   FALLA  el aviso no dice «{pista}»")
    if not fallos:
        print("   OK     el aviso dice el fichero, el síntoma y qué hacer")

    print("\n" + ("TODO CORRECTO" if not fallos else f"{len(fallos)} FALLOS"))
    for f in fallos:
        print("  ·", f)
    return 1 if fallos else 0


if __name__ == "__main__":
    sys.exit(main())
