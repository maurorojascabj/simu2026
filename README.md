# simu2026

## Version Python

- Python 3.14.2

## Pasos para ejecutar el proyecto

- python3.14 -m venv venv
- source venv/bin/activate
- python3 main.py workloads/example.csv

## Uso del simulador

El punto de entrada es `main.py`. Requiere un CSV (sin encabezado, separado por `;`) con las columnas `PID;TA;TI;Mem` donde:

- PID: id del proceso
- TA: tiempo de arribo
- TI: tiempo de irrupción
- Mem: tamaño en Kb del proceso

Hay cargas de prueba en `/workloads`.

La simulación avanza con **Enter** cada vez que llega un proceso o termina otro (`q` + Enter para salir).

## Aspectos técnicos del simulador (simu2026)

- Planificación de CPU **SRTF** (con expropiación): corre el proceso listo con menor tiempo restante.
- Memoria con **particiones variables (MVT)**: 100 kB para el SO y **450 kB** para usuarios (un único bloque inicial
  que se divide al asignar y se une con los vecinos al liberar).
- Política de asignación **best-fit** (el bloque libre más pequeño donde entra el proceso).
- Máximo **10 procesos** en la carga de trabajo.
- En todo momento, Ejecución + Listos + Listos/Suspendidos **≤ 5** procesos.
- Estados: Nuevo, Listo, Listo/Suspendido, Ejecución, Terminado (más `Rechazado`, ver abajo).
- Informe final: tiempos de retorno y espera por proceso y promedios, y rendimiento (terminados / tiempo total).

Decisiones de diseño:

- Un proceso que arriba con 5 procesos ya en el sistema queda en Nuevo y se reintenta en cada instante.
- Si al admitir un proceso no hay un bloque libre suficiente, queda **Listo/Suspendido** (sin memoria). Se le asigna
  memoria (best-fit) apenas se libera un bloque, antes de admitir nuevos procesos. No se expulsan procesos en memoria.
- Los Listos/Suspendidos no pueden ejecutar hasta tener memoria.
- Estado `Rechazado`: procesos de más de 450 kB, que nunca podrían ser admitidos. No cuentan en los promedios.
- Tiempo de retorno = fin − arribo
- Tiempo de espera = retorno − irrupción.
- En la tabla de memoria, "Fragmentación" es el tamaño de los bloques libres (en MVT no hay fragmentación interna).
