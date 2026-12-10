from typing import Optional

from Proceso import Proceso


class Particion:
    """Representa una partición variable (MVT) de la memoria principal.
    Si no tiene proceso asignado, es un bloque libre."""

    def __init__(self, dir_inicio: int, memoria: int, proceso: Optional[Proceso] = None):
        self.dir_inicio = dir_inicio
        self.memoria = memoria
        self.proceso = proceso

    def fragmentacion(self) -> int:
        """Retorna la fragmentación (externa) de la partición: su tamaño si es un bloque libre, 0 si está ocupada.
        En MVT la partición se ajusta al tamaño del proceso, por lo que no hay fragmentación interna."""
        return self.memoria if self.proceso is None else 0

    def __repr__(self):
        return f"Particion({self.dir_inicio}, {self.memoria}, {self.proceso})"
