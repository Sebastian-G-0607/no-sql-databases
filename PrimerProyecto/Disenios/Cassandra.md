# MODELO DE CASSANDRA

```sql
CREATE KEYSPACE IF NOT EXISTS aerolinea_db 
WITH replication = {
    'class': 'SimpleStrategy', 
    'replication_factor': 3
};

USE aerolinea_db;

CREATE TABLE IF NOT EXISTS asientos_por_clase (
    vuelo_id uuid,
    clase text,
    asientos_disponibles counter,
    asientos_ocupados counter,
    PRIMARY KEY ((vuelo_id), clase)
);

CREATE TABLE IF NOT EXISTS historial_pasajero (
    pasajero_id uuid,
    fecha date,
    reserva_id uuid,
    nombre_pasajero text,
    numero_reserva varint,
    numero_vuelo varint,
    estado_pago text,
    PRIMARY KEY ((pasajero_id), fecha, reserva_id)
) WITH CLUSTERING ORDER BY (fecha DESC, reserva_id ASC);

CREATE TABLE IF NOT EXISTS manifiesto_vuelo (
    vuelo_id uuid,
    no_asiento smallint,
    clase text,
    pasajero_id uuid,
    nombre_pasajero text,
    estado_reserva text,
    estado_pago text,
    PRIMARY KEY ((vuelo_id), no_asiento)
) WITH CLUSTERING ORDER BY (no_asiento ASC);

CREATE TABLE IF NOT EXISTS porcentaje_ocupacion (
    aeropuerto_origen text,
    aeropuerto_destino text,
    periodo text,
    fecha date,
    vuelo_id uuid,
    porcentaje_ocupacion decimal,
    PRIMARY KEY ((aeropuerto_origen, aeropuerto_destino, periodo), fecha, vuelo_id)
) WITH CLUSTERING ORDER BY (fecha DESC, vuelo_id ASC);

CREATE TABLE IF NOT EXISTS top_vuelos (
    periodo text,
    total_ingresos decimal,
    vuelo_id uuid,
    fecha date,
    PRIMARY KEY ((periodo), total_ingresos, vuelo_id)
) WITH CLUSTERING ORDER BY (total_ingresos DESC, vuelo_id ASC);
```

## JUSTIFICACIÓN DE LAS LLAVES DE LAS TABLAS

### 1. asientos_por_clase

La PK está compuesta por vuelo_id y clase

#### PARTITION KEY

Se seleccionó vuelo_id porque la consulta se hará filtrando por medio del id del vuelo. No se consultaran rangos ni se harán ordenamientos, por lo que vuelo_id es la columna ideal para formar la PARTITION KEY

#### CLUSTERING KEY

Adicional a vuelo_id, la llave primaria está compuesta por la columna 'clase' para que el registro (vuelo_id, clase) sea único

### 2. historial_pasajero

La PK está compuesta por pasajero_id, fecha y reserva_id

#### PARTITION KEY

Se seleccionó pasajero_id porque la consulta requiere obtener el historial filtrando por un pasajero específico. Toda la información de vuelos y reservas de ese pasajero se almacena en la misma partición, permitiendo una lectura rápida y localizada.

#### CLUSTERING KEY

Se seleccionaron fecha y reserva_id:
- fecha: Permite aplicar filtros por rango de fechas (mediante operadores >= y <=) y mantiene los registros ordenados cronológicamente de forma descendente (ORDER BY fecha DESC) directamente en disco.
- reserva_id: Se incluye para garantizar la unicidad de cada registro dentro de la partición, en caso de que un pasajero tenga más de una reserva en la misma fecha.

### 3. manifiesto_vuelo

La PK está compuesta por vuelo_id y no_asiento

#### PARTITION KEY

Se seleccionó vuelo_id debido a que la consulta filtra por un vuelo específico para generar su manifiesto. De esta manera, todos los pasajeros y asientos pertenecientes al mismo vuelo quedan agrupados en una sola partición.

#### CLUSTERING KEY

Se seleccionó no_asiento para que los registros se almacenen ordenados físicamente por número de asiento de forma ascendente (ORDER BY no_asiento ASC), respondiendo la consulta ya ordenada sin costo adicional en el cliente y garantizando a la vez la unicidad de cada asiento por vuelo.

### 4. porcentaje_ocupacion

La PK está compuesta por aeropuerto_origen, aeropuerto_destino, periodo, fecha y vuelo_id

#### PARTITION KEY

Está compuesta de forma compuesta por aeropuerto_origen, aeropuerto_destino y periodo:
- La ruta (aeropuerto_origen, aeropuerto_destino) permite filtrar de forma directa el trayecto solicitado en la consulta.
- Se implementó la técnica de bucketing agregando la columna periodo (por ejemplo, mes y año) para evitar particiones muy grandes a lo largo del tiempo en rutas de alta frecuencia, asegurando una distribución balanceada de los datos en el cluster.

#### CLUSTERING KEY

Se seleccionaron fecha y vuelo_id:
- fecha: Permite realizar búsquedas por rangos de fechas (con operadores >= y <=) para la ruta y período consultados, manteniendo los registros ordenados cronológicamente (ORDER BY fecha DESC).
- vuelo_id: Garantiza la unicidad de cada fila dentro de la partición para aquellos casos en donde existan múltiples vuelos en la misma fecha para la misma ruta.

### 5. top_vuelos

La PK está compuesta por periodo, total_ingresos y vuelo_id

#### PARTITION KEY

Se seleccionó periodo para aislar los ingresos generados dentro de una ventana de tiempo específica en una misma partición, evitando concentrar todas las estadísticas globales del sistema en una única partición.

#### CLUSTERING KEY

Se seleccionaron total_ingresos y vuelo_id:
- total_ingresos: Permite que los vuelos se almacenen ordenados físicamente de mayor a menor ingreso (ORDER BY total_ingresos DESC). Esto hace posible resolver la consulta de "Top N" mediante un simple LIMIT N directamente desde el motor de almacenamiento, sin necesidad de ordenar en memoria ni transferir datos innecesarios al cliente.
- vuelo_id: Asegura la unicidad de cada registro dentro de la partición ante empates de ingresos entre vuelos distintos en el mismo período.

## RELACIÓN CON EL MODELO SQL

### 1. TABLA asientos_por_clase

| Columna de Cassandra  | Entidad a la que pertenece | Atributo                          |
|-----------------------|--------------------------- |-----------------------------------|
| vuelo_id              | vuelo                      | id                                |
| clase                 | asiento                    | clase_vuelo_id                    |
| asientos_disponibles  | Campo Calculado            | capacidad_max - COUNT(reserva_id) |
| asientos_ocupados     | reserva                    | COUNT(reserva_id)                 |

### 2. TABLA historial_pasajero

| Columna de Cassandra  | Entidad a la que pertenece | Atributo                          |
|-----------------------|--------------------------- |-----------------------------------|
| pasajero_id           | pasajero                   | id                                |
| fecha                 | reserva                    | fecha                             |
| reserva_id            | reserva                    | id                                |
| nombre_pasajero       | pasajero                   | nombre                            |
| numero_reserva        | reserva                    | reserva_id                        |
| numero_vuelo          | reserva                    | vuelo_id                          |
| estado_pago           | pago                       | estado_pago_id                    |

### 3. TABLA manifiesto_vuelo

| Columna de Cassandra  | Entidad a la que pertenece | Atributo                          |
|-----------------------|--------------------------- |-----------------------------------|
| vuelo_id              | vuelo                      | id                                |
| no_asiento            | asiento                    | numero_asiento                    |
| clase                 | clase_vuelo                | nombre                            |
| pasajero_id           | pasajero                   | id                                |
| nombre_pasajero       | pasajero                   | nombre                            |
| estado_reserva        | reserva                    | estado                            |
| estado_pago           | estado_pago                | descripcion                       |

### 4. TABLA porcentaje_ocupacion

| Columna de Cassandra  | Entidad a la que pertenece | Atributo                                                      |
|-----------------------|--------------------------- |---------------------------------------------------------------|
| aeropuerto_origen     | aeropuerto                 | nombre                                                        |
| aeropuerto_destino    | aeropuerto                 | nombre                                                        |
| periodo               | Campo calculado            | Agrupación temporal (mes/año derivado de vuelo.fecha_salida)  |
| fecha                 | vuelo                      | fecha_salida                                                  |
| vuelo_id              | vuelo                      | id                                                            |
| porcentaje_ocupacion  | Campo calculado            | (COUNT(reserva.reserva_id) / aeronave.capacidad_max) * 100    |

### 5. TABLA top_vuelos

| Columna de Cassandra  | Entidad a la que pertenece | Atributo                                                      |
|-----------------------|--------------------------- |---------------------------------------------------------------|
| periodo               | Campo calculado            | Agrupación temporal (mes/año derivado de vuelo.fecha_salida)  |
| total_ingresos        | pago                       | SUM(monto)                                                    |
| vuelo_id              | vuelo                      | id                                                            |
| fecha                 | vuelo                      | fecha_salida                                                  |