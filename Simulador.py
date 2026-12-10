from typing import Optional, List

from tabulate import tabulate

from CargaTrabajo import CargaTrabajo
from Particion import Particion
from Proceso import Estado, Proceso
from utils import bytes_a_kb, kb_a_bytes, colorear_lista, colorear

MEM_SO_KB = 100
MEM_USUARIOS_KB = 450


class Simulador:
    """Representa una simulación. Interconecta al resto de clases y se
    encarga de la planificación de la CPU (SRTF) y la administración de memoria (MVT, best-fit)."""

    def __init__(self, carga_trabajo: CargaTrabajo):
        """Inicializa un Simulador con una CargaTrabajo y la memoria de usuarios (un único bloque de 450K)."""
        self.carga_trabajo = carga_trabajo
        self.cola_listos: List[Proceso] = []  # Listos, con memoria asignada.
        self.cola_suspendidos: List[Proceso] = []  # Listos y suspendidos, sin memoria asignada.
        self.ejecutando: Optional[Proceso] = None

        # Memoria de particiones variables: arranca como un único bloque libre tras los 100K del SO.
        self.mem_principal: List[Particion] = [Particion(kb_a_bytes(MEM_SO_KB), kb_a_bytes(MEM_USUARIOS_KB))]
        self.max_multiprogramacion: int = 5

        self.t: int = 0
        self._rechazados = set()  # Para avisar una sola vez que un proceso fue rechazado por falta de cupo.

    def terminado(self) -> bool:
        """Si retorna `True` es porque la simulación terminó."""
        return self.carga_trabajo.terminada()

    def grado_multiprogramacion(self) -> int:
        """Retorna la cantidad de procesos en Ejecución + Listos + Listos y Suspendidos."""
        ejecutando = 1 if self.ejecutando else 0
        return ejecutando + len(self.cola_listos) + len(self.cola_suspendidos)

    def procesos_nuevos(self) -> List[Proceso]:
        """Retorna los procesos nuevos de la carga de trabajo con tiempos de arribo alcanzados."""
        return [p for p in self.carga_trabajo.procesos if p.t_arribo <= self.t and p.estado == Estado.NUEVO]

    # ---------------------------------------------------------------- Memoria (MVT)

    def encontrar_particion_libre(self, proceso: Proceso) -> Optional[Particion]:
        """Retorna el bloque libre más pequeño donde entra el proceso (best-fit)."""
        mejor_part: Optional[Particion] = None
        for part in self.mem_principal:
            if part.proceso is None and part.memoria >= proceso.memoria:
                if mejor_part is None or part.memoria < mejor_part.memoria:
                    mejor_part = part
        return mejor_part

    def encontrar_particion_proceso(self, proceso: Proceso) -> Optional[Particion]:
        """Retorna la partición que está asignada al proceso pasado por parámetro."""
        for part in self.mem_principal:
            if part.proceso == proceso:
                return part
        return None

    def asignar_memoria(self, proceso: Proceso) -> bool:
        """Asigna memoria al proceso con best-fit. Divide el bloque elegido en partición + bloque sobrante."""
        bloque = self.encontrar_particion_libre(proceso)
        if bloque is None:
            return False
        sobrante = bloque.memoria - proceso.memoria
        if sobrante > 0:
            resto = Particion(bloque.dir_inicio + proceso.memoria, sobrante)
            self.mem_principal.insert(self.mem_principal.index(bloque) + 1, resto)
            bloque.memoria = proceso.memoria
        bloque.proceso = proceso
        return True

    def liberar_memoria(self, part: Particion):
        """Libera una partición y la une con los bloques libres contiguos."""
        part.proceso = None
        i = self.mem_principal.index(part)
        if i + 1 < len(self.mem_principal) and self.mem_principal[i + 1].proceso is None:
            part.memoria += self.mem_principal.pop(i + 1).memoria
        if i > 0 and self.mem_principal[i - 1].proceso is None:
            self.mem_principal[i - 1].memoria += self.mem_principal.pop(i).memoria

    # ---------------------------------------------------------------- Admisión

    def admitir_proceso(self, proceso: Proceso) -> Optional[str]:
        """Intenta admitir un proceso nuevo. Retorna un texto del evento, o None si quedó rechazado."""
        if self.grado_multiprogramacion() >= self.max_multiprogramacion:
            # Rechazado: sigue NUEVO y se reintenta en el siguiente instante.
            if proceso.id not in self._rechazados:
                self._rechazados.add(proceso.id)
                return f"Proceso P{proceso.id} arribó pero espera: ya hay {self.max_multiprogramacion} procesos en el sistema"
            return None

        if proceso.memoria > kb_a_bytes(MEM_USUARIOS_KB):
            proceso.estado = Estado.RECHAZADO
            return f"Proceso P{proceso.id} rechazado: su tamaño supera los {MEM_USUARIOS_KB}K de memoria de usuarios"

        if self.asignar_memoria(proceso):
            proceso.estado = Estado.LISTO
            self.cola_listos.append(proceso)
            return f"Proceso P{proceso.id} admitido (Listo)"

        # No hay bloque suficiente ahora: queda Listo y Suspendido (sin memoria asignada).
        proceso.estado = Estado.LISTOSUSPENDIDO
        self.cola_suspendidos.append(proceso)
        return f"Proceso P{proceso.id} admitido como Listo/Suspendido (sin bloque en memoria)"

    def cargar_suspendidos(self) -> List[str]:
        """Intenta pasar los Listos/Suspendidos a memoria (primero los de menor tiempo restante)."""
        eventos = []
        for proceso in sorted(self.cola_suspendidos, key=lambda p: (p.restante(), p.t_arribo)):
            if self.asignar_memoria(proceso):
                self.cola_suspendidos.remove(proceso)
                proceso.estado = Estado.LISTO
                self.cola_listos.append(proceso)
                eventos.append(f"Proceso P{proceso.id} pasó de Listo/Suspendido a Listo (se le asignó memoria)")
        return eventos

    # ---------------------------------------------------------------- CPU (SRTF)

    def terminar_proceso(self):
        """Termina el proceso en ejecución y libera su partición de memoria."""
        self.liberar_memoria(self.encontrar_particion_proceso(self.ejecutando))
        self.ejecutando.estado = Estado.TERMINADO
        self.ejecutando.finalizar(self.t)
        self.ejecutando = None

    def despachar(self):
        """SRTF: ejecuta el proceso listo con menor tiempo restante, expropiando al actual si corresponde."""
        if not self.cola_listos:
            return
        candidato = min(self.cola_listos, key=lambda p: (p.restante(), p.t_arribo))
        if self.ejecutando is not None:
            if candidato.restante() >= self.ejecutando.restante():
                return
            self.ejecutando.estado = Estado.LISTO
            self.cola_listos.append(self.ejecutando)
        self.cola_listos.remove(candidato)
        candidato.estado = Estado.EJECUTANDO
        self.ejecutando = candidato

    def planificar(self) -> List[str]:
        """Admite procesos, carga suspendidos y despacha la CPU. Retorna los eventos ocurridos."""
        eventos = self.cargar_suspendidos()
        for nuevo in self.procesos_nuevos():
            evento = self.admitir_proceso(nuevo)
            if evento:
                eventos.append(evento)
        eventos += self.cargar_suspendidos()
        self.despachar()
        return eventos

    def avanzar(self) -> List[str]:
        """Avanza un instante de tiempo. Retorna los eventos (arribos, terminaciones) que ocurrieron."""
        eventos = []
        self.t += 1
        if self.ejecutando:
            self.ejecutando.tick_ejecutando()
            if self.ejecutando.terminado():
                eventos.append(f"Proceso P{self.ejecutando.id} terminó en t = {self.t}")
                self.terminar_proceso()
        eventos += self.planificar()
        return eventos

    # ---------------------------------------------------------------- Salida

    def mostrar_estado(self):
        """Imprime el estado del simulador."""
        cpu = colorear(f"P{self.ejecutando.id}", self.ejecutando.estado) if self.ejecutando else "(libre)"
        print(f"\n(t = {self.t})  Procesador: [{cpu}]")

        listos = " <-- ".join(colorear(f"P{p.id}", p.estado) for p in self.cola_listos) or "(vacía)"
        susp = " <-- ".join(colorear(f"P{p.id}", p.estado) for p in self.cola_suspendidos) or "(vacía)"
        print(f"Cola de Listos:             {listos}")
        print(f"Cola de Listos/Suspendidos: {susp}")

        tabla_memoria = []
        for pos, part in enumerate(self.mem_principal, start=1):
            pid = f"P{part.proceso.id}" if part.proceso else "-"
            tabla_memoria.append(
                colorear_lista([pos, part.dir_inicio, part.memoria, bytes_a_kb(part.memoria), pid, part.fragmentacion()],
                               part.proceso.estado if part.proceso else Estado.NUEVO))
        print(f"\nTabla de particiones de memoria (los primeros {MEM_SO_KB}K son del SO):")
        print(f"\nMemoria total: {MEM_USUARIOS_KB}Kb")
        
        print(tabulate(tabla_memoria,
                       headers=["Partición", "Dir. Inicio (Bytes)", "Tamaño (Bytes)", "Tamaño (Kb)", "Proceso", "Fragmentación"],
                       tablefmt="fancy_grid"))

        print(f"\n Carga de trabajo: (procesos en el sistema = {self.grado_multiprogramacion()}/{self.max_multiprogramacion})")
        print(self.carga_trabajo)

    def mostrar_reporte_final(self):
        """Imprime un reporte estadístico de la simulación."""
        terminados = [p for p in self.carga_trabajo.procesos if p.estado == Estado.TERMINADO]
        rechazados = [p for p in self.carga_trabajo.procesos if p.estado == Estado.RECHAZADO]

        tabla = [[p.id, p.t_arribo, p.t_irrup, p.t_fin, p.t_espera, p.t_retorno] for p in terminados]
        print("\n Reporte estadístico final:")
        print(tabulate(tabla, headers=["Proceso", "TA", "TI", "T. Fin", "T. Espera", "T. Retorno"],
                       tablefmt="fancy_grid"))
        if rechazados:
            print("Procesos rechazados (no entran en memoria):", ", ".join(f"P{p.id}" for p in rechazados))
        print("Instante de tiempo final:", self.t)
        if terminados:
            n = len(terminados)
            print("Tiempo de espera promedio:", sum(p.t_espera for p in terminados) / n)
            print("Tiempo de retorno promedio:", sum(p.t_retorno for p in terminados) / n)
            if self.t > 0:
                print(f"Rendimiento del sistema: {n / self.t:.4f} trabajos terminados por unidad de tiempo "
                      f"({n} trabajos en {self.t})")
