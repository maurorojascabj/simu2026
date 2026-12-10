import sys

from CargaTrabajo import CargaTrabajo
from Simulador import Simulador


def input_avanzar(prompt: str):
    """Pide al usuario una acción para avanzar o terminar la simulación."""
    try:
        inp = input(prompt)
        if inp == "q":
            exit(0)
    except EOFError:
        exit(0)


def mostrar_eventos(simulador: Simulador, eventos):
    """Presenta el estado del simulador junto con los eventos que lo motivaron."""
    print("\n" + "=" * 60)
    for e in eventos:
        print(f"* {e}")
    simulador.mostrar_estado()


def main():
    if len(sys.argv) < 2:
        print("""Falta el segundo parámetro que es el archivo con la carga de trabajo.
La carga de trabajo debe ser un CSV (sin encabezado) con las columnas 'PID;TA;TI;Mem(kB)'.
Ej:   1;0;5;15
      2;0;4;20
      3;0;10;12
      4;1;3;5
NOTA: Máximo 10 procesos. Procesos que requieran más de 450 kB de memoria serán rechazados.""")
        exit(1)

    carga_trabajo = CargaTrabajo(sys.argv[1])
    simulador = Simulador(carga_trabajo)

    print("Carga de trabajo:")
    print(carga_trabajo)
    print("Presione q + Enter para terminar el programa.")
    input_avanzar("Presione Enter para comenzar la simulación...")

    eventos = simulador.planificar()
    mostrar_eventos(simulador, eventos or ["Inicio de la simulación"])
    input_avanzar("Presione Enter para avanzar o q + Enter para salir...")

    while not simulador.terminado():
        eventos = simulador.avanzar()
        # Solo se presenta la salida cuando llega un proceso o termina uno.
        if eventos:
            mostrar_eventos(simulador, eventos)
            if not simulador.terminado():
                input_avanzar("Presione Enter para avanzar o q + Enter para salir...")

    print("\n================ ¡Simulación terminada! ================")
    simulador.mostrar_reporte_final()


if __name__ == "__main__":
    main()
