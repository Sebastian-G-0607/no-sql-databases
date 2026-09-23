# Modelo Físico de Datos (Apache Cassandra)

El presente documento describe el **Modelo Físico de Datos** implementado en Apache Cassandra para el keyspace `aerolinea_db`, derivado del análisis de patrones de acceso del negocio.

---

## 1. Diagrama Físico de Cassandra

```mermaid
erDiagram
    asientos_por_clase {
        uuid vuelo_id PK "((K)) Partition Key"
        text clase PK "[C (asc)] Clustering Key"
        counter asientos_disponibles "Counter"
        counter asientos_ocupados "Counter"
    }

    historial_pasajero {
        uuid pasajero_id PK "((K)) Partition Key"
        date fecha PK "[C (desc)] Clustering Key"
        uuid reserva_id PK "[C (asc)] Clustering Key"
        text nombre_pasajero "Regular"
        varint numero_reserva "Regular"
        varint numero_vuelo "Regular"
        text estado_pago "Regular"
    }

    manifiesto_vuelo {
        uuid vuelo_id PK "((K)) Partition Key"
        smallint no_asiento PK "[C (asc)] Clustering Key"
        text clase "Regular"
        uuid pasajero_id "Regular"
        text nombre_pasajero "Regular"
        text estado_reserva "Regular"
        text estado_pago "Regular"
    }

    porcentaje_ocupacion {
        text aeropuerto_origen PK "((K)) Partition Key"
        text aeropuerto_destino PK "((K)) Partition Key"
        text periodo PK "((K)) Partition Key (Bucket)"
        date fecha PK "[C (desc)] Clustering Key"
        uuid vuelo_id PK "[C (asc)] Clustering Key"
        decimal porcentaje_ocupacion "Regular"
    }

    top_vuelos {
        text periodo PK "((K)) Partition Key (Bucket)"
        decimal total_ingresos PK "[C (desc)] Clustering Key"
        uuid vuelo_id PK "[C (asc)] Clustering Key"
        date fecha "Regular"
    }
```

---

## 2. Especificación Detallada de Tablas Físicas

### Tabla 1: `asientos_por_clase`
* **Patrón de Acceso (Q1):** Consultar la disponibilidad y ocupación de asientos agrupados por clase para un vuelo específico.
* **Clave Primaria:** `PRIMARY KEY ((vuelo_id), clase)`

| Rol | Atributo | Tipo CQL | Orden | Justificación |
| :--- | :--- | :--- | :---: | :--- |
| **`((K))`** | `vuelo_id` | `uuid` | - | Aísla la búsqueda en una única partición por vuelo. |
| **`[C ↑]`** | `clase` | `text` | `ASC` | Garantiza unicidad por cada clase (Económica, Ejecutiva, Primera). |
| Regular | `asientos_disponibles` | `counter` | - | Contador atómico de asientos desocupados. |
| Regular | `asientos_ocupados` | `counter` | - | Contador atómico de reservas confirmadas. |

```sql
CREATE TABLE IF NOT EXISTS asientos_por_clase (
    vuelo_id uuid,
    clase text,
    asientos_disponibles counter,
    asientos_ocupados counter,
    PRIMARY KEY ((vuelo_id), clase)
);
```

---

### Tabla 2: `historial_pasajero`
* **Patrón de Acceso (Q2):** Obtener el histórico cronológico de reservas y vuelos realizados por un pasajero, permitiendo filtros por rango de fechas.
* **Clave Primaria:** `PRIMARY KEY ((pasajero_id), fecha, reserva_id)`
* **Clustering Order:** `WITH CLUSTERING ORDER BY (fecha DESC, reserva_id ASC)`

| Rol | Atributo | Tipo CQL | Orden | Justificación |
| :--- | :--- | :--- | :---: | :--- |
| **`((K))`** | `pasajero_id` | `uuid` | - | Toda la actividad de un cliente reside en una única partición. |
| **`[C ↓]`** | `fecha` | `date` | `DESC` | Ordenamiento físico cronológico descendente (vuelos recientes primero). |
| **`[C ↑]`** | `reserva_id` | `uuid` | `ASC` | Desempate y garantía de unicidad para múltiples reservas en la misma fecha. |
| Regular | `nombre_pasajero` | `text` | - | Desnormalizado para evitar lectura a tabla de pasajeros. |
| Regular | `numero_reserva` | `varint` | - | Identificador de ticket legible. |
| Regular | `numero_vuelo` | `varint` | - | Código de vuelo correspondiente. |
| Regular | `estado_pago` | `text` | - | Estado actual de la transacción asociada. |

```sql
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
```

---

### Tabla 3: `manifiesto_vuelo`
* **Patrón de Acceso (Q3):** Generar el manifiesto de pasajeros para un vuelo, ordenado físicamente por número de asiento.
* **Clave Primaria:** `PRIMARY KEY ((vuelo_id), no_asiento)`
* **Clustering Order:** `WITH CLUSTERING ORDER BY (no_asiento ASC)`

| Rol | Atributo | Tipo CQL | Orden | Justificación |
| :--- | :--- | :--- | :---: | :--- |
| **`((K))`** | `vuelo_id` | `uuid` | - | Agrupa todos los asientos y pasajeros de un mismo vuelo en un solo nodo. |
| **`[C ↑]`** | `no_asiento` | `smallint` | `ASC` | Almacena y retorna las filas ordenadas por número de asiento sin coste de CPU. |
| Regular | `clase` | `text` | - | Clase del asiento asignado. |
| Regular | `pasajero_id` | `uuid` | - | Identificador único del pasajero. |
| Regular | `nombre_pasajero` | `text` | - | Nombre completo del pasajero a bordo. |
| Regular | `estado_reserva` | `text` | - | Estado de la reserva (ej. Confirmada, Abordado). |
| Regular | `estado_pago` | `text` | - | Estado del pago de dicho asiento. |

```sql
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
```

---

### Tabla 4: `porcentaje_ocupacion`
* **Patrón de Acceso (Q4):** Consultar el porcentaje de ocupación por ruta (origen-destino) y ventana temporal, soportando consultas por rango de fechas.
* **Clave Primaria:** `PRIMARY KEY ((aeropuerto_origen, aeropuerto_destino, periodo), fecha, vuelo_id)`
* **Clustering Order:** `WITH CLUSTERING ORDER BY (fecha DESC, vuelo_id ASC)`

| Rol | Atributo | Tipo CQL | Orden | Justificación |
| :--- | :--- | :--- | :---: | :--- |
| **`((K))`** | `aeropuerto_origen` | `text` | - | Primer componente de la ruta aérea. |
| **`((K))`** | `aeropuerto_destino` | `text` | - | Segundo componente de la ruta aérea. |
| **`((K))`** | `periodo` | `text` | - | Técnica de *Bucketing* (ej. `YYYY-MM`) para limitar el crecimiento ilimitado de la partición. |
| **`[C ↓]`** | `fecha` | `date` | `DESC` | Permite búsquedas con operadores `>=` y `<=` ordenadas cronológicamente. |
| **`[C ↑]`** | `vuelo_id` | `uuid` | `ASC` | Garantiza unicidad ante múltiples vuelos en el mismo día para la ruta. |
| Regular | `porcentaje_ocupacion` | `decimal` | - | Valor métrico precalculado del factor de ocupación. |

```sql
CREATE TABLE IF NOT EXISTS porcentaje_ocupacion (
    aeropuerto_origen text,
    aeropuerto_destino text,
    periodo text,
    fecha date,
    vuelo_id uuid,
    porcentaje_ocupacion decimal,
    PRIMARY KEY ((aeropuerto_origen, aeropuerto_destino, periodo), fecha, vuelo_id)
) WITH CLUSTERING ORDER BY (fecha DESC, vuelo_id ASC);
```

---

### Tabla 5: `top_vuelos`
* **Patrón de Acceso (Q5):** Obtener el ranking de vuelos con mayores ingresos en un período específico mediante un simple `LIMIT N`.
* **Clave Primaria:** `PRIMARY KEY ((periodo), total_ingresos, vuelo_id)`
* **Clustering Order:** `WITH CLUSTERING ORDER BY (total_ingresos DESC, vuelo_id ASC)`

| Rol | Atributo | Tipo CQL | Orden | Justificación |
| :--- | :--- | :--- | :---: | :--- |
| **`((K))`** | `periodo` | `text` | - | Particiona las estadísticas por mes/año para evitar puntos calientes (*hotspots*). |
| **`[C ↓]`** | `total_ingresos` | `decimal` | `DESC` | Ordena físicamente en disco los ingresos de mayor a menor; resuelve `LIMIT N` en tiempo constante sin ordenar en memoria. |
| **`[C ↑]`** | `vuelo_id` | `uuid` | `ASC` | Desempata registros si dos vuelos generan el mismo ingreso. |
| Regular | `fecha` | `date` | - | Fecha de salida del vuelo. |

```sql
CREATE TABLE IF NOT EXISTS top_vuelos (
    periodo text,
    total_ingresos decimal,
    vuelo_id uuid,
    fecha date,
    PRIMARY KEY ((periodo), total_ingresos, vuelo_id)
) WITH CLUSTERING ORDER BY (total_ingresos DESC, vuelo_id ASC);
```
