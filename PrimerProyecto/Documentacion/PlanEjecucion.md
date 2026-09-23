# Plan de Ejecución y Análisis de Trazabilidad de Consultas en Apache Cassandra

## 1. Introducción y Marco Teórico

### 1.1 El Plan de Ejecución en Apache Cassandra vs. Motores RDBMS

Al habilitar `TRACING ON;` en la consola interactiva `cqlsh`, Cassandra instrumenta cada fase del ciclo de vida de la petición a nivel de microsegundos ($\mu\text{s}$), exponiendo:
1. **Identificación de la Partición y Cálculo de Token:** Conversión de la clave de partición mediante la función hash `Murmur3Partitioner` para determinar el rango y los nodos réplica responsables en el anillo (*Token Ring*).
2. **Rol del Nodo Coordinador:** El nodo que recibe la conexión del cliente actúa como orquestador, evaluando la política de retintento de lectura especulativa (*speculative read retry*) y despachando peticiones internas.
3. **Pilas de Hilos (*Thread Pools*) del Servidor:**
   - `Native-Transport-Requests`: Recepción del frame binario del protocolo CQL, análisis léxico/sintáctico (*Parsing*) y preparación de la sentencia.
   - `ReadStage`: Ejecución de la lectura local en el nodo sobre las estructuras de almacenamiento.
   - `Messaging-EventLoop`: Envío y recepción no bloqueante de mensajes RPC internodales (`READ_REQ`, `READ_RSP`) a través del puerto inter-nodo (7000).
   - `RequestResponseStage`: Deserialización y procesamiento de respuestas remotas en el coordinador.
4. **Jerarquía de Almacenamiento (I/O y Memoria):**
   - **Key Cache:** Verificación de aciertos en la memoria caché de claves para evitar buscar en los índices de partición de las SSTables.
   - **Memtables:** Recuperación de registros recientes que aún residen en memoria volátil.
   - **SSTables (Sorted String Tables):** Inspección de archivos inmutables en disco, descartando ficheros no pertinentes mediante *Bloom Filters* y rangos de clustering keys (*non-slice-intersecting sstables*).
   - **Filtrado de Tombstones:** Validación de celdas eliminadas lógicamente para garantizar que no penalicen el rendimiento de la lectura.

### 1.2 Entorno del Clúster de Evaluación
Las pruebas y capturas de trazabilidad fueron realizadas en el clúster local orquestado con Docker Compose:
- **Clúster:** `CoworkingCluster`
- **Keyspace:** `aerolinea_db` (Estrategia: `SimpleStrategy`, Factor de Replicación: 3)
- **Nodo Coordinador Observado:** `172.27.0.2` (`cassandra-node1`)
- **Nodo Réplica Involucrado:** `172.27.0.4` (`cassandra-node3`)
- **Cliente:** `127.0.0.1` (`cqlsh`)

---

## 2. Análisis Detallado por Consulta

### Consulta 1: Disponibilidad de Asientos por Clase

#### Propósito del Negocio
Verificar en tiempo real la disponibilidad y ocupación de asientos en cada una de las cabinas (económica, ejecutiva, primera clase) de un vuelo comercial dado.

#### Sentencia CQL Ejecutada
```sql
SELECT
    vuelo_id,
    numero_vuelo,
    clase,
    asientos_disponibles,
    asientos_ocupados
FROM asientos_por_clase
WHERE vuelo_id = 112f8271-8801-420b-b1c6-6be32fb3c206;
```

#### Conjunto de Resultados
```text
 vuelo_id                             | numero_vuelo | clase         | asientos_disponibles | asientos_ocupados
--------------------------------------+--------------+---------------+----------------------+-------------------
 112f8271-8801-420b-b1c6-6be32fb3c206 |         7983 |     económica |                  118 |                92
 112f8271-8801-420b-b1c6-6be32fb3c206 |         7983 |     ejecutiva |                   22 |                28
 112f8271-8801-420b-b1c6-6be32fb3c206 |         7983 | primera clase |                   12 |                 8

(3 rows)
```

#### Metadatos de Trazabilidad
- **Identificador de Sesión:** `b24f9800-b70b-11f1-8608-090a3029f228`
- **Nodo Coordinador:** `172.27.0.2`
- **Dirección Cliente:** `127.0.0.1`
- **Duración Total:** $1,108\ \mu\text{s}$ ($1.11\text{ ms}$)

#### Registro de Actividades (Trace Log)
| Actividad | Timestamp | Origen | Tiempo Transcurrido ($\mu\text{s}$) | Cliente |
| :--- | :--- | :--- | :---: | :--- |
| `Execute CQL3 query` | 2026-09-23 05:00:28.928000 | 172.27.0.2 | 0 | 127.0.0.1 |
| `Parsing SELECT... FROM asientos_por_clase WHERE vuelo_id = ... [Native-Transport-Requests-1]` | 2026-09-23 05:00:28.928001 | 172.27.0.2 | 125 | 127.0.0.1 |
| `Preparing statement [Native-Transport-Requests-1]` | 2026-09-23 05:00:28.928002 | 172.27.0.2 | 250 | 127.0.0.1 |
| `speculating read retry on Full(/172.27.0.4:7000,(9076989837716494234,-8808010817633431137]) [Native-Transport-Requests-1]` | 2026-09-23 05:00:28.928003 | 172.27.0.2 | 592 | 127.0.0.1 |
| `Executing single-partition query on asientos_por_clase [ReadStage-3]` | 2026-09-23 05:00:28.928004 | 172.27.0.2 | 622 | 127.0.0.1 |
| `Acquiring sstable references [ReadStage-3]` | 2026-09-23 05:00:28.928005 | 172.27.0.2 | 688 | 127.0.0.1 |
| `Skipped 0/0 non-slice-intersecting sstables, included 0 due to tombstones [ReadStage-3]` | 2026-09-23 05:00:28.928006 | 172.27.0.2 | 738 | 127.0.0.1 |
| `Sending READ_REQ message to /172.27.0.4:7000 message size 175 bytes [Messaging-EventLoop-3-8]` | 2026-09-23 05:00:28.928007 | 172.27.0.2 | 778 | 127.0.0.1 |
| `Merged data from memtables and 0 sstables [ReadStage-3]` | 2026-09-23 05:00:28.928008 | 172.27.0.2 | 835 | 127.0.0.1 |
| `Read 3 live rows and 0 tombstone cells [ReadStage-3]` | 2026-09-23 05:00:28.928009 | 172.27.0.2 | 885 | 127.0.0.1 |
| `READ_REQ message received from /172.27.0.2:7000 [Messaging-EventLoop-3-10]` | 2026-09-23 05:00:28.930000 | 172.27.0.4 | 317 | 127.0.0.1 |
| `READ_RSP message received from /172.27.0.4:7000 [Messaging-EventLoop-3-11]` | 2026-09-23 05:00:28.932000 | 172.27.0.2 | 38 | 127.0.0.1 |
| `Request complete` | 2026-09-23 05:00:28.929108 | 172.27.0.2 | 1108 | 127.0.0.1 |

#### Diagnóstico Técnico del Plan de Ejecución
1. **Acceso a Partición Única (*Single-Partition Query*):** Al filtrar directamente por la clave de partición `vuelo_id`, el motor ejecuta una consulta localizada sobre una única partición, eliminando cualquier necesidad de barrido distribuido (*scatter-gather*).
2. **Eficiencia en Memoria:** La traza reporta `Merged data from memtables and 0 sstables`. Esto demuestra que los datos de contadores actualizados recientemente residen directamente en la Memtable del nodo, evitando lecturas físicas a disco (*zero disk reads*).
3. **Ausencia de Penalización por Tombstones:** Se leyeron exactamente 3 filas vivas (`3 live rows`) y 0 celdas tombstone (`0 tombstone cells`), lo que confirma la óptima salud de la partición sin degradación por registros borrados.
4. **Coordinación y Mensajería:** El coordinador (`172.27.0.2`) determinó mediante el hash de token que el nodo `172.27.0.4` es réplica válida dentro del rango `(9076989837716494234, -8808010817633431137]`, despachando un mensaje `READ_REQ` de 175 bytes y concluyendo la operación total en apenas **1.11 ms**.

---

### Consulta 2: Historial Cronológico de un Pasajero

#### Propósito del Negocio
Consultar todas las reservaciones históricas y vuelos tomados por un pasajero específico dentro de un rango temporal delimitado (2018 a 2025), visualizando el estado de la reserva, el TTL remanente y el estado financiero del boleto.

#### Sentencia CQL Ejecutada
```sql
SELECT
    pasajero_id,
    nombre_pasajero,
    fecha,
    vuelo_id,
    numero_vuelo,
    reserva_id,
    numero_reserva,
    aeropuerto_origen,
    aeropuerto_destino,
    no_asiento,
    clase,
    estado_reserva,
    TTL(estado_reserva),
    estado_pago,
    monto
FROM historial_pasajero
WHERE pasajero_id = 2e7c69cb-f58a-41d5-b8db-0417903197ff
    AND fecha >= '2018-01-01' 
    AND fecha <= '2025-12-31';
```

#### Conjunto de Resultados
```text
 pasajero_id                          | nombre_pasajero            | fecha      | vuelo_id                             | numero_vuelo | reserva_id                           | numero_reserva | aeropuerto_origen                       | aeropuerto_destino                       | no_asiento | clase     | estado_reserva | ttl(estado_reserva) | estado_pago | monto
--------------------------------------+----------------------------+------------+--------------------------------------+--------------+--------------------------------------+----------------+-----------------------------------------+------------------------------------------+------------+-----------+----------------+---------------------+-------------+--------
 2e7c69cb-f58a-41d5-b8db-0417903197ff | Rosaura Jimenez Echevarría | 2025-07-10 | fc860a22-60fc-4a96-8cca-e77219f7a8c8 |          177 | fb8981a3-8f1c-408c-95ee-06882caf4202 |        1064975 |             Miami International Airport |       Aeropuerto Internacional El Dorado |        249 | económica |     confirmada |              861053 |      pagado | 259.93
 2e7c69cb-f58a-41d5-b8db-0417903197ff | Rosaura Jimenez Echevarría | 2022-05-19 | 2015695e-2cdd-44de-82e0-3a616ba9c6b0 |         7166 | 0f3fcdcb-dc00-40e6-abf7-ad8b4c9d93c5 |        1210030 | Aeropuerto Adolfo Suárez Madrid-Barajas |   Aeropuerto Internacional Benito Juárez |         84 | económica |     confirmada |              861077 |      pagado | 212.44
 2e7c69cb-f58a-41d5-b8db-0417903197ff | Rosaura Jimenez Echevarría | 2021-10-22 | 357f91e2-e0fe-4e54-9d0d-5dbae6d5c3c9 |         3021 | 8da4fca5-a4a3-4a8e-96d7-4cb8474e3b20 |        1013884 |  Aeropuerto Internacional Benito Juárez |  Aeropuerto Internacional de El Salvador |        197 | económica |     confirmada |              861043 |      pagado | 255.26
 2e7c69cb-f58a-41d5-b8db-0417903197ff | Rosaura Jimenez Echevarría | 2018-11-06 | 8d50e3f3-76d8-4fdc-80a8-3b0a886963e1 |         6903 | 817c0eef-af25-49d5-ac4d-763a49318d1c |        1187275 |      Aeropuerto Internacional El Dorado |    Aeropuerto Internacional Jorge Chávez |         73 | económica |     confirmada |              861072 |      pagado | 341.96
 2e7c69cb-f58a-41d5-b8db-0417903197ff | Rosaura Jimenez Echevarría | 2018-01-29 | 76c0df5e-8fc4-4988-a236-9eb4ba7a88b6 |         8140 | 3fc1b483-ec6e-4685-b254-a4d9de0ead3a |        1039938 |  Aeropuerto Internacional Benito Juárez | Aeropuerto Internacional Juan Santamaría |         16 | ejecutiva |      pendiente |              861048 |   pendiente | 927.62

(5 rows)
```

#### Metadatos de Trazabilidad
- **Identificador de Sesión:** `c331cc60-b70b-11f1-8608-090a3029f228`
- **Nodo Coordinador:** `172.27.0.2`
- **Dirección Cliente:** `127.0.0.1`
- **Duración Total:** $1,953\ \mu\text{s}$ ($1.95\text{ ms}$)

#### Registro de Actividades (Trace Log)
| Actividad | Timestamp | Origen | Tiempo Transcurrido ($\mu\text{s}$) | Cliente |
| :--- | :--- | :--- | :---: | :--- |
| `Execute CQL3 query` | 2026-09-23 05:00:57.254000 | 172.27.0.2 | 0 | 127.0.0.1 |
| `Parsing SELECT... FROM historial_pasajero WHERE pasajero_id = ... [Native-Transport-Requests-1]` | 2026-09-23 05:00:57.254001 | 172.27.0.2 | 216 | 127.0.0.1 |
| `Preparing statement [Native-Transport-Requests-1]` | 2026-09-23 05:00:57.255000 | 172.27.0.2 | 475 | 127.0.0.1 |
| `Executing single-partition query on historial_pasajero [ReadStage-2]` | 2026-09-23 05:00:57.255001 | 172.27.0.2 | 1224 | 127.0.0.1 |
| `speculating read retry on Full(/172.27.0.4:7000,(9076989837716494234,-8808010817633431137]) [Native-Transport-Requests-1]` | 2026-09-23 05:00:57.255002 | 172.27.0.2 | 1232 | 127.0.0.1 |
| `Acquiring sstable references [ReadStage-2]` | 2026-09-23 05:00:57.255003 | 172.27.0.2 | 1272 | 127.0.0.1 |
| `Key cache hit for sstable 7 [ReadStage-2]` | 2026-09-23 05:00:57.256000 | 172.27.0.2 | 1335 | 127.0.0.1 |
| `READ_REQ message received from /172.27.0.2:7000 [Messaging-EventLoop-3-10]` | 2026-09-23 05:00:57.256000 | 172.27.0.4 | 14 | 127.0.0.1 |
| `Key cache hit for sstable 6 [ReadStage-2]` | 2026-09-23 05:00:57.256001 | 172.27.0.2 | 1377 | 127.0.0.1 |
| `Executing single-partition query on historial_pasajero [ReadStage-3]` | 2026-09-23 05:00:57.256001 | 172.27.0.4 | 196 | 127.0.0.1 |
| `Key cache hit for sstable 5 [ReadStage-2]` | 2026-09-23 05:00:57.256002 | 172.27.0.2 | 1400 | 127.0.0.1 |
| `Acquiring sstable references [ReadStage-3]` | 2026-09-23 05:00:57.256002 | 172.27.0.4 | 286 | 127.0.0.1 |
| `Sending READ_REQ message to /172.27.0.4:7000 message size 389 bytes [Messaging-EventLoop-3-8]` | 2026-09-23 05:00:57.256003 | 172.27.0.2 | 1394 | 127.0.0.1 |
| `Key cache hit for sstable 7 [ReadStage-3]` | 2026-09-23 05:00:57.256003 | 172.27.0.4 | 462 | 127.0.0.1 |
| `Skipped 0/3 non-slice-intersecting sstables, included 0 due to tombstones [ReadStage-2]` | 2026-09-23 05:00:57.256004 | 172.27.0.2 | 1423 | 127.0.0.1 |
| `Merged data from memtables and 3 sstables [ReadStage-2]` | 2026-09-23 05:00:57.256005 | 172.27.0.2 | 1540 | 127.0.0.1 |
| `Read 5 live rows and 0 tombstone cells [ReadStage-2]` | 2026-09-23 05:00:57.256006 | 172.27.0.2 | 1580 | 127.0.0.1 |
| `Key cache hit for sstable 6 [ReadStage-3]` | 2026-09-23 05:00:57.257000 | 172.27.0.4 | 575 | 127.0.0.1 |
| `Key cache hit for sstable 5 [ReadStage-3]` | 2026-09-23 05:00:57.257001 | 172.27.0.4 | 651 | 127.0.0.1 |
| `Skipped 0/3 non-slice-intersecting sstables, included 0 due to tombstones [ReadStage-3]` | 2026-09-23 05:00:57.257002 | 172.27.0.4 | 710 | 127.0.0.1 |
| `Merged data from memtables and 3 sstables [ReadStage-3]` | 2026-09-23 05:00:57.257003 | 172.27.0.4 | 1200 | 127.0.0.1 |
| `Read 5 live rows and 0 tombstone cells [ReadStage-3]` | 2026-09-23 05:00:57.257004 | 172.27.0.4 | 1358 | 127.0.0.1 |
| `Enqueuing response to /172.27.0.2:7000 [ReadStage-3]` | 2026-09-23 05:00:57.257005 | 172.27.0.4 | 1421 | 127.0.0.1 |
| `Sending READ_RSP message to cassandra-node1/172.27.0.2:7000 message size 1111 bytes [Messaging-EventLoop-3-1]` | 2026-09-23 05:00:57.257006 | 172.27.0.4 | 1569 | 127.0.0.1 |
| `READ_RSP message received from /172.27.0.4:7000 [Messaging-EventLoop-3-11]` | 2026-09-23 05:00:57.258000 | 172.27.0.2 | 16 | 127.0.0.1 |
| `Processing response from /172.27.0.4:7000 [RequestResponseStage-1]` | 2026-09-23 05:00:57.258001 | 172.27.0.2 | 148 | 127.0.0.1 |
| `Request complete` | 2026-09-23 05:00:57.255953 | 172.27.0.2 | 1953 | 127.0.0.1 |

#### Diagnóstico Técnico del Plan de Ejecución
1. **Efectividad del Key Cache:** Tanto el coordinador local (`172.27.0.2`) como el nodo réplica (`172.27.0.4`) registran aciertos directos en caché: `Key cache hit for sstable 7`, `sstable 6` y `sstable 5`. Esto eliminó la necesidad de leer el índice de partición en disco (*Partition Summary & Index*), pasando directamente al offset exacto de las filas.
2. **Corte por Rango en Clustering Key (*Slice Query*):** La cláusula `AND fecha >= '2018-01-01' AND fecha <= '2025-12-31'` opera sobre la primera clustering key `fecha`. Al estar físicamente ordenadas las filas en disco bajo `CLUSTERING ORDER BY (fecha DESC)`, Cassandra realiza una búsqueda secuencial de rango acotado sin evaluar registros fuera del período solicitado.
3. **Fusión de Múltiples SSTables:** El motor fusionó los datos de la Memtable y 3 SSTables (`Merged data from memtables and 3 sstables`), consolidando las 5 reservas de la pasajera Rosaura Jiménez Echevarría en orden cronológico descendente.
4. **Inspección de TTL:** La función `TTL(estado_reserva)` reportó valores dinámicos alrededor de 861,050 segundos (~9.96 días remanentes de expiración), confirmando que las políticas de retención temporal operan a nivel de celda sin sobrecosto de I/O en la consulta.
5. **Latencia Total:** La coordinación distribuida y la resolución con fusión de 3 SSTables concluyeron en un tiempo de **1.95 ms**.

---

### Consulta 3: Manifiesto de Vuelo Ordenado y Enriquecido

#### Propósito del Negocio
Emitir el manifiesto oficial de abordaje para un vuelo específico, requiriendo la lista íntegra de pasajeros, sus números de asiento asignados de menor a mayor, clase de cabina y estado de pago/reserva.

#### Sentencia CQL Ejecutada
```sql
SELECT
    vuelo_id,
    numero_vuelo,
    no_asiento,
    clase,
    pasajero_id,
    nombre_pasajero,
    reserva_id,
    numero_reserva,
    estado_reserva,
    estado_pago
FROM manifiesto_vuelo
WHERE vuelo_id = 112f8271-8801-420b-b1c6-6be32fb3c206;
```

#### Conjunto de Resultados
Devolvió un total de **128 filas** ordenadas físicamente de forma ascendente por el campo `no_asiento` (del asiento 1 al asiento 280 ocupado). Debido a que la herramienta `cqlsh` implementa un tamaño de página nativo (*page size*) por defecto de 100 registros, el resultado se entregó en dos páginas consecutivas separadas por la señal interactiva `---MORE---`.

*Extracto de la primera página (filas 1 a 100):*
```text
 vuelo_id                             | numero_vuelo | no_asiento | clase         | pasajero_id                          | nombre_pasajero                       | reserva_id                           | numero_reserva | estado_reserva | estado_pago
--------------------------------------+--------------+------------+---------------+--------------------------------------+---------------------------------------+--------------------------------------+----------------+----------------+-------------
 112f8271-8801-420b-b1c6-6be32fb3c206 |         7983 |          1 | primera clase | 28e35b5b-ae53-4f6f-ae42-cda1bc6a330a |             Vasco Salvador Cobo Jover | 6818e868-af1d-41d6-b928-3090f233518c |        1295382 |     confirmada |      pagado
 112f8271-8801-420b-b1c6-6be32fb3c206 |         7983 |          2 | primera clase | 9fa8fb04-864d-48cb-a58d-52d7a8cddbe8 |                  Alcides Rubio Pareja | 8791702a-cc24-4f61-8dc7-4b20e0e2a0d5 |        1295383 |     confirmada |      pagado
 ... (filas intermedias 3 a 99) ...
 112f8271-8801-420b-b1c6-6be32fb3c206 |         7983 |        212 | económica     | 8288d4b6-8a54-402a-a4f4-e717bf503af3 |              Asunción Segura Campillo | aea57b30-3c3f-4b6e-a8f0-6e2d2d825614 |        1295481 |     confirmada |      pagado
```

*Extracto de la segunda página tras presionar paginación (filas 101 a 128):*
```text
---MORE---
 vuelo_id                             | numero_vuelo | no_asiento | clase     | pasajero_id                          | nombre_pasajero               | reserva_id                           | numero_reserva | estado_reserva | estado_pago
--------------------------------------+--------------+------------+-----------+--------------------------------------+-------------------------------+--------------------------------------+----------------+----------------+-------------
 112f8271-8801-420b-b1c6-6be32fb3c206 |         7983 |        215 | económica | 73ab5d76-aa2b-46f4-8a41-bfc71288d36d |         Toribio Peña Aragonés | 17705ae9-f0c1-41e1-954f-bd9ceeac1218 |        1295482 |     confirmada |      pagado
 ... (filas intermedias) ...
 112f8271-8801-420b-b1c6-6be32fb3c206 |         7983 |        280 | económica | c0a6672f-8433-45d7-bddf-ee24a43cd5c4 |            Lic. Flavio Dávila | 1c4a4796-0d30-49b8-bff4-b2d4ad76a76c |        1295509 |     confirmada |      pagado

(128 rows)
```

#### Análisis de Paginación CQL y Doble Sesión de Trazabilidad
Debido a la paginación nativa del protocolo binario de Cassandra, la ejecución de la Consulta 3 generó **dos sesiones de tracing independientes**:
1. **Sesión 1 (`f29c7860-b70b-11f1-8608-090a3029f228`):** Recuperó las primeras 100 filas y retornó el token de paginación (*paging state*) al cliente.
2. **Sesión 2 (`f45488a0-b70b-11f1-8608-090a3029f228`):** Reanudó la lectura exactamente a partir del offset del registro 100 consumiendo las 28 filas remanentes.

#### Registro de Actividades - Sesión 1 (Primeras 100 Filas)
- **ID Sesión:** `f29c7860-b70b-11f1-8608-090a3029f228` | **Duración:** $1,367\ \mu\text{s}$ ($1.37\text{ ms}$)

| Actividad | Timestamp | Origen | Tiempo Transcurrido ($\mu\text{s}$) | Cliente |
| :--- | :--- | :--- | :---: | :--- |
| `Execute CQL3 query` | 2026-09-23 05:02:16.806000 | 172.27.0.2 | 0 | 127.0.0.1 |
| `Parsing SELECT... FROM manifiesto_vuelo WHERE vuelo_id = ... [Native-Transport-Requests-1]` | 2026-09-23 05:02:16.806001 | 172.27.0.2 | 113 | 127.0.0.1 |
| `Preparing statement [Native-Transport-Requests-1]` | 2026-09-23 05:02:16.806002 | 172.27.0.2 | 220 | 127.0.0.1 |
| `Executing single-partition query on manifiesto_vuelo [ReadStage-2]` | 2026-09-23 05:02:16.806003 | 172.27.0.2 | 583 | 127.0.0.1 |
| `Acquiring sstable references [ReadStage-2]` | 2026-09-23 05:02:16.806004 | 172.27.0.2 | 633 | 127.0.0.1 |
| `Skipped 0/0 non-slice-intersecting sstables, included 0 due to tombstones [ReadStage-2]` | 2026-09-23 05:02:16.806005 | 172.27.0.2 | 666 | 127.0.0.1 |
| `Merged data from memtables and 0 sstables [ReadStage-2]` | 2026-09-23 05:02:16.806006 | 172.27.0.2 | 827 | 127.0.0.1 |
| `Read 100 live rows and 0 tombstone cells [ReadStage-2]` | 2026-09-23 05:02:16.806007 | 172.27.0.2 | 850 | 127.0.0.1 |
| `Request complete` | 2026-09-23 05:02:16.807367 | 172.27.0.2 | 1367 | 127.0.0.1 |

#### Registro de Actividades - Sesión 2 (28 Filas Restantes)
- **ID Sesión:** `f45488a0-b70b-11f1-8608-090a3029f228` | **Duración:** $1,606\ \mu\text{s}$ ($1.61\text{ ms}$)

| Actividad | Timestamp | Origen | Tiempo Transcurrido ($\mu\text{s}$) | Cliente |
| :--- | :--- | :--- | :---: | :--- |
| `Execute CQL3 query` | 2026-09-23 05:02:19.690000 | 172.27.0.2 | 0 | 127.0.0.1 |
| `Parsing SELECT... FROM manifiesto_vuelo WHERE vuelo_id = ... [Native-Transport-Requests-1]` | 2026-09-23 05:02:19.690001 | 172.27.0.2 | 161 | 127.0.0.1 |
| `Preparing statement [Native-Transport-Requests-1]` | 2026-09-23 05:02:19.690002 | 172.27.0.2 | 337 | 127.0.0.1 |
| `Executing single-partition query on manifiesto_vuelo [ReadStage-2]` | 2026-09-23 05:02:19.691000 | 172.27.0.2 | 895 | 127.0.0.1 |
| `READ_REQ message received from /172.27.0.2:7000 [Messaging-EventLoop-3-10]` | 2026-09-23 05:02:19.691000 | 172.27.0.4 | 22 | 127.0.0.1 |
| `speculating read retry on Full(/172.27.0.4:7000,(9076989837716494234,-8808010817633431137]) [Native-Transport-Requests-1]` | 2026-09-23 05:02:19.691001 | 172.27.0.2 | 895 | 127.0.0.1 |
| `Acquiring sstable references [ReadStage-2]` | 2026-09-23 05:02:19.691002 | 172.27.0.2 | 986 | 127.0.0.1 |
| `Skipped 0/0 non-slice-intersecting sstables, included 0 due to tombstones [ReadStage-2]` | 2026-09-23 05:02:19.691003 | 172.27.0.2 | 1041 | 127.0.0.1 |
| `Sending READ_REQ message to /172.27.0.4:7000 message size 323 bytes [Messaging-EventLoop-3-8]` | 2026-09-23 05:02:19.691004 | 172.27.0.2 | 1127 | 127.0.0.1 |
| `Merged data from memtables and 0 sstables [ReadStage-2]` | 2026-09-23 05:02:19.691005 | 172.27.0.2 | 1170 | 127.0.0.1 |
| `Read 28 live rows and 0 tombstone cells [ReadStage-2]` | 2026-09-23 05:02:19.691006 | 172.27.0.2 | 1202 | 127.0.0.1 |
| `Executing single-partition query on manifiesto_vuelo [ReadStage-1]` | 2026-09-23 05:02:19.692000 | 172.27.0.4 | 218 | 127.0.0.1 |
| `Acquiring sstable references [ReadStage-1]` | 2026-09-23 05:02:19.692001 | 172.27.0.4 | 323 | 127.0.0.1 |
| `Skipped 0/0 non-slice-intersecting sstables, included 0 due to tombstones [ReadStage-1]` | 2026-09-23 05:02:19.692002 | 172.27.0.4 | 419 | 127.0.0.1 |
| `Merged data from memtables and 0 sstables [ReadStage-1]` | 2026-09-23 05:02:19.692003 | 172.27.0.4 | 634 | 127.0.0.1 |
| `Read 28 live rows and 0 tombstone cells [ReadStage-1]` | 2026-09-23 05:02:19.692004 | 172.27.0.4 | 772 | 127.0.0.1 |
| `Enqueuing response to /172.27.0.2:7000 [ReadStage-1]` | 2026-09-23 05:02:19.692005 | 172.27.0.4 | 819 | 127.0.0.1 |
| `Sending READ_RSP message to cassandra-node1/172.27.0.2:7000 message size 2974 bytes [Messaging-EventLoop-3-1]` | 2026-09-23 05:02:19.692006 | 172.27.0.4 | 940 | 127.0.0.1 |
| `READ_RSP message received from /172.27.0.4:7000 [Messaging-EventLoop-3-11]` | 2026-09-23 05:02:19.693000 | 172.27.0.2 | 22 | 127.0.0.1 |
| `Processing response from /172.27.0.4:7000 [RequestResponseStage-2]` | 2026-09-23 05:02:19.693001 | 172.27.0.2 | 320 | 127.0.0.1 |
| `Request complete` | 2026-09-23 05:02:19.691606 | 172.27.0.2 | 1606 | 127.0.0.1 |

#### Diagnóstico Técnico del Plan de Ejecución
1. **Orden Físico Cero-Costo (*Zero-Cost Sorting*):** La consulta no requirió ningún algoritmo de ordenamiento en memoria (`ORDER BY` en caliente). Los registros ya estaban ordenados en disco por `no_asiento ASC` gracias a la clave de agrupamiento definida en el DDL.
2. **Paginación Eficiente:** La primera llamada devolvió exactamente 100 registros en **1.37 ms**. La segunda llamada, invocada tras el consentimiento del usuario en consola, tardó **1.61 ms** en recuperar las 28 filas finales, involucrando la réplica remota `172.27.0.4` con un mensaje de respuesta de 2,974 bytes.
3. **Cero Tombstones:** Entre ambas páginas se leyeron $100 + 28 = 128$ celdas vivas y **0 tombstones**, demostrando una densidad de datos del 100%.

---

### Consulta 4: Porcentaje de Ocupación por Ruta y Rango de Fechas

#### Propósito del Negocio
Analizar el rendimiento operativo de una ruta aérea (John F. Kennedy $\rightarrow$ Cancún) durante un mes específico (agosto de 2023), evaluando el factor de ocupación de cada vuelo programado.

#### Sentencia CQL Ejecutada
```sql
SELECT
    aeropuerto_origen,
    aeropuerto_destino,
    periodo,
    fecha,
    vuelo_id,
    numero_vuelo,
    porcentaje_ocupacion
FROM porcentaje_ocupacion
WHERE aeropuerto_origen = 'John F. Kennedy International Airport'
    AND aeropuerto_destino = 'Aeropuerto Internacional de Cancún'
    AND periodo = '2023-08';
```

#### Conjunto de Resultados
```text
 aeropuerto_origen                     | aeropuerto_destino                 | periodo | fecha      | vuelo_id                             | numero_vuelo | porcentaje_ocupacion
---------------------------------------+------------------------------------+---------+------------+--------------------------------------+--------------+----------------------
 John F. Kennedy International Airport | Aeropuerto Internacional de Cancún | 2023-08 | 2023-08-14 | f7c2aa27-6a0b-42d4-a92d-e684b970fb51 |         9164 |                68.42
 John F. Kennedy International Airport | Aeropuerto Internacional de Cancún | 2023-08 | 2023-08-03 | 46bf7fd0-8546-4623-9019-37177de09961 |         4309 |                48.00

(2 rows)
```

#### Metadatos de Trazabilidad
- **Identificador de Sesión:** `08ee1fb0-b70c-11f1-8608-090a3029f228`
- **Nodo Coordinador:** `172.27.0.2`
- **Dirección Cliente:** `127.0.0.1`
- **Duración Total:** $1,060\ \mu\text{s}$ ($1.06\text{ ms}$)

#### Registro de Actividades (Trace Log)
| Actividad | Timestamp | Origen | Tiempo Transcurrido ($\mu\text{s}$) | Cliente |
| :--- | :--- | :--- | :---: | :--- |
| `Execute CQL3 query` | 2026-09-23 05:02:54.251000 | 172.27.0.2 | 0 | 127.0.0.1 |
| `Parsing SELECT... FROM porcentaje_ocupacion WHERE ... [Native-Transport-Requests-1]` | 2026-09-23 05:02:54.251001 | 172.27.0.2 | 128 | 127.0.0.1 |
| `Preparing statement [Native-Transport-Requests-1]` | 2026-09-23 05:02:54.251002 | 172.27.0.2 | 316 | 127.0.0.1 |
| `speculating read retry on Full(/172.27.0.4:7000,(-5691680101382741500,-5260668620452073416]) [Native-Transport-Requests-1]` | 2026-09-23 05:02:54.251003 | 172.27.0.2 | 713 | 127.0.0.1 |
| `Executing single-partition query on porcentaje_ocupacion [ReadStage-2]` | 2026-09-23 05:02:54.251004 | 172.27.0.2 | 701 | 127.0.0.1 |
| `Acquiring sstable references [ReadStage-2]` | 2026-09-23 05:02:54.252000 | 172.27.0.2 | 765 | 127.0.0.1 |
| `READ_REQ message received from /172.27.0.2:7000 [Messaging-EventLoop-3-10]` | 2026-09-23 05:02:54.252000 | 172.27.0.4 | 13 | 127.0.0.1 |
| `Skipped 0/0 non-slice-intersecting sstables, included 0 due to tombstones [ReadStage-2]` | 2026-09-23 05:02:54.252001 | 172.27.0.2 | 810 | 127.0.0.1 |
| `Executing single-partition query on porcentaje_ocupacion [ReadStage-1]` | 2026-09-23 05:02:54.252001 | 172.27.0.4 | 196 | 127.0.0.1 |
| `Merged data from memtables and 0 sstables [ReadStage-2]` | 2026-09-23 05:02:54.252002 | 172.27.0.2 | 882 | 127.0.0.1 |
| `Acquiring sstable references [ReadStage-1]` | 2026-09-23 05:02:54.252002 | 172.27.0.4 | 276 | 127.0.0.1 |
| `Sending READ_REQ message to /172.27.0.4:7000 message size 238 bytes [Messaging-EventLoop-3-8]` | 2026-09-23 05:02:54.252003 | 172.27.0.2 | 918 | 127.0.0.1 |
| `Skipped 0/0 non-slice-intersecting sstables, included 0 due to tombstones [ReadStage-1]` | 2026-09-23 05:02:54.252003 | 172.27.0.4 | 351 | 127.0.0.1 |
| `Read 2 live rows and 0 tombstone cells [ReadStage-2]` | 2026-09-23 05:02:54.252004 | 172.27.0.2 | 926 | 127.0.0.1 |
| `Merged data from memtables and 0 sstables [ReadStage-1]` | 2026-09-23 05:02:54.252004 | 172.27.0.4 | 459 | 127.0.0.1 |
| `Read 2 live rows and 0 tombstone cells [ReadStage-1]` | 2026-09-23 05:02:54.252005 | 172.27.0.4 | 570 | 127.0.0.1 |
| `Enqueuing response to /172.27.0.2:7000 [ReadStage-1]` | 2026-09-23 05:02:54.252006 | 172.27.0.4 | 620 | 127.0.0.1 |
| `READ_RSP message received from /172.27.0.4:7000 [Messaging-EventLoop-3-11]` | 2026-09-23 05:02:54.253000 | 172.27.0.2 | 17 | 127.0.0.1 |
| `Sending READ_RSP message to cassandra-node1/172.27.0.2:7000 message size 217 bytes [Messaging-EventLoop-3-1]` | 2026-09-23 05:02:54.253000 | 172.27.0.4 | 688 | 127.0.0.1 |
| `Processing response from /172.27.0.4:7000 [RequestResponseStage-1]` | 2026-09-23 05:02:54.253001 | 172.27.0.2 | 133 | 127.0.0.1 |
| `Request complete` | 2026-09-23 05:02:54.252060 | 172.27.0.2 | 1060 | 127.0.0.1 |

#### Diagnóstico Técnico del Plan de Ejecución
1. **Partición Compuesta y Bucketing:** La Partition Key está formada por `((aeropuerto_origen, aeropuerto_destino, periodo))`. Al suministrar los tres valores exactos en el `WHERE`, Cassandra convierte la tupla completa en un único hash token, ejecutando una búsqueda O(1) de partición única.
2. **Orden Descendente de Fechas:** Los vuelos se entregan directamente ordenados por `fecha DESC` (el vuelo del 14 de agosto antes que el del 03 de agosto) debido al agrupamiento físico.
3. **Mínima Latencia Global:** La consulta fue la más veloz de todas las evaluadas, con un tiempo total de **1.06 ms**, resolviéndose íntegramente en Memtables y comunicando a la réplica mediante un mensaje compacto de 238 bytes.

---

### Consulta 5: Top N Vuelos por Ingresos Generados

#### Propósito del Negocio
Identificar los 10 vuelos más rentables de la compañía aérea durante un período mensual (enero de 2020), para soporte en la toma de decisiones financieras y comerciales.

#### Sentencia CQL Ejecutada
```sql
SELECT
    periodo,
    total_ingresos,
    vuelo_id,
    numero_vuelo,
    fecha
FROM top_vuelos
WHERE periodo = '2020-01'
LIMIT 10;
```

#### Conjunto de Resultados
```text
 periodo | total_ingresos | vuelo_id                             | numero_vuelo | fecha
---------+----------------+--------------------------------------+--------------+------------
 2020-01 |      100798.73 | 93210e28-9701-4ecd-bc80-be1475af6ec6 |          294 | 2020-01-01
 2020-01 |       74758.07 | ad57b256-d7f1-4dbd-9181-6d5dc428a135 |         6049 | 2020-01-27
 2020-01 |       69976.81 | 53f2e022-1e88-410b-86f4-fcf35843cc6c |         9807 | 2020-01-08
 2020-01 |       61013.40 | 88497793-dca9-46d7-b379-2eb18291e67f |         4973 | 2020-01-08
 2020-01 |       53924.55 | 71aa7ba5-4266-4c4a-a7b7-fb68e6d97d04 |         6718 | 2020-01-26
 2020-01 |       52835.86 | 15711292-ee21-4e16-93fe-196c43af4b9a |         4442 | 2020-01-16
 2020-01 |       50366.68 | 60618f14-bb69-4ff0-a371-4126cd86688d |         9876 | 2020-01-24
 2020-01 |       49111.98 | 23bba221-98e1-4466-8cb3-867d6482d854 |         4015 | 2020-01-29
 2020-01 |       48344.83 | 910d21e2-8637-45bd-aa4e-2a9af3a0d912 |         1164 | 2020-01-28
 2020-01 |       45210.88 | b4861c50-e28a-494f-9430-c2d73213f413 |         4296 | 2020-01-19

(10 rows)
```

#### Metadatos de Trazabilidad
- **Identificador de Sesión:** `1e9dbaa0-b70c-11f1-8608-090a3029f228`
- **Nodo Coordinador:** `172.27.0.2`
- **Dirección Cliente:** `127.0.0.1`
- **Duración Total:** $1,097\ \mu\text{s}$ ($1.10\text{ ms}$)

#### Registro de Actividades (Trace Log)
| Actividad | Timestamp | Origen | Tiempo Transcurrido ($\mu\text{s}$) | Cliente |
| :--- | :--- | :--- | :---: | :--- |
| `Execute CQL3 query` | 2026-09-23 05:03:30.634000 | 172.27.0.2 | 0 | 127.0.0.1 |
| `Parsing SELECT... FROM top_vuelos WHERE periodo = '2020-01' LIMIT 10; [Native-Transport-Requests-1]` | 2026-09-23 05:03:30.634001 | 172.27.0.2 | 184 | 127.0.0.1 |
| `Preparing statement [Native-Transport-Requests-1]` | 2026-09-23 05:03:30.634002 | 172.27.0.2 | 458 | 127.0.0.1 |
| `Executing single-partition query on top_vuelos [ReadStage-2]` | 2026-09-23 05:03:30.635000 | 172.27.0.2 | 825 | 127.0.0.1 |
| `READ_REQ message received from /172.27.0.2:7000 [Messaging-EventLoop-3-10]` | 2026-09-23 05:03:30.635000 | 172.27.0.4 | 25 | 127.0.0.1 |
| `Acquiring sstable references [ReadStage-2]` | 2026-09-23 05:03:30.635001 | 172.27.0.2 | 865 | 127.0.0.1 |
| `Executing single-partition query on top_vuelos [ReadStage-1]` | 2026-09-23 05:03:30.635001 | 172.27.0.4 | 201 | 127.0.0.1 |
| `speculating read retry on Full(/172.27.0.4:7000,(4857423353532778566,5276101036443468125]) [Native-Transport-Requests-1]` | 2026-09-23 05:03:30.635002 | 172.27.0.2 | 857 | 127.0.0.1 |
| `Acquiring sstable references [ReadStage-1]` | 2026-09-23 05:03:30.635002 | 172.27.0.4 | 278 | 127.0.0.1 |
| `Skipped 0/0 non-slice-intersecting sstables, included 0 due to tombstones [ReadStage-2]` | 2026-09-23 05:03:30.635003 | 172.27.0.2 | 890 | 127.0.0.1 |
| `Skipped 0/0 non-slice-intersecting sstables, included 0 due to tombstones [ReadStage-1]` | 2026-09-23 05:03:30.635003 | 172.27.0.4 | 336 | 127.0.0.1 |
| `Merged data from memtables and 0 sstables [ReadStage-2]` | 2026-09-23 05:03:30.635004 | 172.27.0.2 | 943 | 127.0.0.1 |
| `Merged data from memtables and 0 sstables [ReadStage-1]` | 2026-09-23 05:03:30.635004 | 172.27.0.4 | 454 | 127.0.0.1 |
| `Read 10 live rows and 0 tombstone cells [ReadStage-2]` | 2026-09-23 05:03:30.635005 | 172.27.0.2 | 966 | 127.0.0.1 |
| `Sending READ_REQ message to /172.27.0.4:7000 message size 126 bytes [Messaging-EventLoop-3-8]` | 2026-09-23 05:03:30.635006 | 172.27.0.2 | 986 | 127.0.0.1 |
| `READ_RSP message received from /172.27.0.4:7000 [Messaging-EventLoop-3-11]` | 2026-09-23 05:03:30.636000 | 172.27.0.2 | 15 | 127.0.0.1 |
| `Read 10 live rows and 0 tombstone cells [ReadStage-1]` | 2026-09-23 05:03:30.636000 | 172.27.0.4 | 521 | 127.0.0.1 |
| `Processing response from /172.27.0.4:7000 [RequestResponseStage-6]` | 2026-09-23 05:03:30.636001 | 172.27.0.2 | 103 | 127.0.0.1 |
| `Enqueuing response to /172.27.0.2:7000 [ReadStage-1]` | 2026-09-23 05:03:30.636001 | 172.27.0.4 | 567 | 127.0.0.1 |
| `Sending READ_RSP message to cassandra-node1/172.27.0.2:7000 message size 462 bytes [Messaging-EventLoop-3-1]` | 2026-09-23 05:03:30.636002 | 172.27.0.4 | 640 | 127.0.0.1 |
| `Request complete` | 2026-09-23 05:03:30.635097 | 172.27.0.2 | 1097 | 127.0.0.1 |

#### Diagnóstico Técnico del Plan de Ejecución
1. **Optimización Extrema de Cláusula LIMIT:** En un sistema relacional, una consulta `ORDER BY ingresos DESC LIMIT 10` forzaría ordenar todas las tuplas del mes antes de descartar el resto (Top-N Sort con coste $O(N \log k)$). En Cassandra, debido a `CLUSTERING ORDER BY (total_ingresos DESC)`, los registros están preordenados físicamente.
2. **Lectura Estrictamente Necesaria:** La traza muestra `Read 10 live rows and 0 tombstone cells`. Cassandra leyó únicamente las primeras 10 posiciones de la partición y detuvo inmediatamente el cursor de lectura (*short-circuit scan*), sin recorrer el resto de los vuelos del mes.
3. **Desempeño Excepcional:** La respuesta completa se construyó en **1.10 ms**, demostrando la idoneidad del modelo tabular para tableros de control ejecutivos y analítica operativa en tiempo real.

---

## 3. Matriz Comparativa y Consolidado de Rendimiento

A continuación se resume el comportamiento de los planes de ejecución observados a través de las 5 consultas de la solución:

| Métrica de Ejecución | Q1: Asientos por Clase | Q2: Historial Pasajero | Q3 (Página 1): Manifiesto | Q3 (Página 2): Manifiesto | Q4: Ocupación Ruta | Q5: Top 10 Ingresos |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Tabla Destino** | `asientos_por_clase` | `historial_pasajero` | `manifiesto_vuelo` | `manifiesto_vuelo` | `porcentaje_ocupacion` | `top_vuelos` |
| **Tipo de Consulta** | Single Partition | Single Partition | Single Partition | Single Partition | Single Partition | Single Partition |
| **Filas Devueltas** | 3 | 5 | 100 | 28 | 2 | 10 |
| **Filas Vivas Leídas** | 3 | 5 | 100 | 28 | 2 | 10 |
| **Celdas Tombstone** | 0 | 0 | 0 | 0 | 0 | 0 |
| **Origen de Datos** | Memtable | Memtable + 3 SSTables | Memtable | Memtable | Memtable | Memtable |
| **Key Cache Hits** | N/A (Memtable) | **3 (SSTables 5, 6, 7)** | N/A (Memtable) | N/A (Memtable) | N/A (Memtable) | N/A (Memtable) |
| **Tráfico RPC (Bytes)** | REQ: 175 B | REQ: 389 B / RSP: 1111 B | Local | REQ: 323 B / RSP: 2974 B | REQ: 238 B / RSP: 217 B | REQ: 126 B / RSP: 462 B |
| **Latencia Total ($\mu\text{s}$)**| **$1,108\ \mu\text{s}$** | **$1,953\ \mu\text{s}$** | **$1,367\ \mu\text{s}$** | **$1,606\ \mu\text{s}$** | **$1,060\ \mu\text{s}$** | **$1,097\ \mu\text{s}$** |
| **Latencia Total (ms)** | **$1.11\text{ ms}$** | **$1.95\text{ ms}$** | **$1.37\text{ ms}$** | **$1.61\text{ ms}$** | **$1.06\text{ ms}$** | **$1.10\text{ ms}$** |

```mermaid
xychart-beta
    title "Latencia Total de Ejecución por Consulta (milisegundos)"
    x-axis ["Q1: Asientos", "Q2: Historial", "Q3: Manifiesto P1", "Q3: Manifiesto P2", "Q4: Ocupación", "Q5: Top Vuelos"]
    y-axis "Latencia (ms)" 0.0 --> 2.5
    bar [1.11, 1.95, 1.37, 1.61, 1.06, 1.10]
```

---

## 4. Conclusiones y Validación de la Arquitectura NoSQL

1. **Garantía de Acceso Localizado (Single-Partition Execution):**
   El 100% de las consultas analizadas ejecutaron el plan `Executing single-partition query`. Esto confirma que ninguna consulta incurrió en escaneos globales (*full table scan*), barridos en múltiples particiones ni requirió la directiva `ALLOW FILTERING`, asegurando una complejidad de búsqueda O(1) independiente del volumen total de datos en el clúster.

2. **Ordenamiento Gratuito en Disco (Clustering Order):**
   Las consultas Q2 (orden descendente por fecha), Q3 (orden ascendente por número de asiento) y Q5 (orden descendente por ingresos) no realizaron procesamiento de ordenamiento algorítmico en CPU durante la consulta. La delegación del ordenamiento a las *Clustering Keys* de Cassandra garantiza que el motor entregue las tuplas preordenadas directamente desde las estructuras de datos.

3. **Eficiencia en Capas de Caché y Fusión de SSTables:**
   En la consulta Q2, donde los datos estaban persistidos en disco, se evidenció la eficacia del *Key Cache* con 100% de aciertos en las SSTables involucradas (5, 6 y 7), reduciendo el tiempo de acceso físico a menos de 2 milisegundos en un clúster distribuido.

4. **Integridad y Ausencia de Tombstones:**
   En todas las sesiones de trazabilidad el recuento de celdas tombstone fue estrictamente **0** (`0 tombstone cells`). Esto certifica que la base de datos no sufre degradación por lecturas de registros borrados o actualizaciones recurrentes sobre columnas fijas, manteniendo la relación óptima de 1 fila viva leída por cada fila retornada.

5. **Paginación Transparente y Tráfico de Red Óptimo:**
   El comportamiento observado en Q3 evidenció cómo el protocolo CQL gestiona la paginación de particiones medianas y grandes, enviando paquetes de red ajustados (entre 126 y 2,974 bytes) que protegen la memoria del cliente y del coordinador frente a saturaciones por desbordamiento de búfer.
