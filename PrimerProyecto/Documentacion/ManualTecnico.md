# Manual Técnico

## 1. Guía de Instalación

Esta sección detalla los requerimientos, la puesta en marcha de la infraestructura distribuida y la inicialización de los datos del proyecto.

### Requisitos del Sistema
Para el despliegue y operación de los servicios se requiere:
- Docker y Docker Compose versión compatible con especificación 3.8.
- Python 3.10 o superior.
- Administrador de paquetes pip.
- Cliente cqlsh para interactuar con Apache Cassandra.

### Dependencias de Python
Para ejecutar el script de carga de datos se deben instalar las siguientes bibliotecas:
```bash
pip install cassandra-driver faker tqdm
```

### Despliegue del Clúster de Cassandra
El archivo `docker-compose.yaml` ubicado en el directorio `Prototipo` orquesta un clúster de tres nodos con la imagen `cassandra:4.1`.

Para iniciar los contenedores de forma ordenada:
```bash
cd Prototipo
docker compose up -d
```

Los tres nodos se levantan de forma secuencial:
1. `cassandra-node1`: Nodo semilla principal expuesto en el puerto 9042 del anfitrión.
2. `cassandra-node2`: Segundo nodo semilla expuesto en el puerto 9043, condicionado al estado saludable del nodo 1.
3. `cassandra-node3`: Tercer nodo expuesto en el puerto 9044, condicionado al estado saludable del nodo 2.

Para verificar el estado de los nodos en el clúster:
```bash
docker exec -it cassandra-node1 nodetool status
```

### Creación del Keyspace y Tablas
Una vez que los tres nodos se encuentren en estado Up and Normal, se ejecuta el archivo `Codigo/CreateDB.cql` contra el nodo 1:
```bash
cqlsh localhost 9042 -f Codigo/CreateDB.cql
```
Este script crea el keyspace `aerolinea_db` y las cinco tablas optimizadas para las consultas del sistema.

### Carga Masiva de Datos
Con el keyspace y las tablas creadas, se procede a ejecutar el script `Codigo/SeedAerolinea.py`:
```bash
python Codigo/SeedAerolinea.py
```
El script genera 35,000 pasajeros, una flota de 60 aeronaves distribuidas en 12 aerolíneas, 12 aeropuertos y 2,500 vuelos entre 2018 y agosto de 2026. Posteriormente simula más de 100,000 reservas e inserta concurrentemente los registros en las cinco tablas de Cassandra.

### Verificación de Consultas
Para validar que los datos se cargaron correctamente, se pueden ejecutar las consultas de prueba contenidas en `Codigo/Consultas.cql`:
```bash
cqlsh localhost 9042 -f Codigo/Consultas.cql
```

---

## 2. Modelo Entidad-Relación

El modelo conceptual del negocio representa las entidades transaccionales y maestras de una aerolínea comercial, abarcando pasajeros, flota, vuelos, reservas y transacciones de pago.

### Diagrama del Negocio

```mermaid
erDiagram
    pasajero ||--o{ reserva : "realiza"
    vuelo ||--o{ reserva : "asociado a"
    asiento ||--o{ reserva : "asignado a"
    estado_reserva ||--o{ reserva : "define estado de"

    reserva ||--o{ pago : "genera"

    metodo_pago ||--o{ pago : "usado en"
    estado_pago ||--o{ pago : "determina estado de"

    vuelo ||--o{ asiento : "tiene"
    clase_vuelo ||--o{ asiento : "define clase de"
    estado_asiento ||--o{ asiento : "define estado de"

    aeronave ||--o{ vuelo : "opera"
    aeropuerto ||--o{ vuelo : "es origen"
    aeropuerto ||--o{ vuelo : "es destino"
    estado_vuelo ||--o{ vuelo : "define estado de"

    modelos_aeronave ||--o{ aeronave : "clasifica"
    aerolinea ||--o{ aeronave : "pertenece a"

    pasajero {
        int id PK
        string nombre
        string email
        string pasaporte
        string dpi
        string telefono
        string nacionalidad
    }

    reserva {
        int reserva_id PK
        int pasajero_id PK,FK
        int vuelo_id PK,FK
        int asiento_id PK,FK
        date fecha
        int estado_reserva_id FK
    }

    estado_reserva {
        int id PK
        string descripcion
    }

    pago {
        int pago_id PK
        int pasajero_id PK,FK
        int vuelo_id PK,FK
        int asiento_id PK,FK
        decimal monto
        int metodo_pago_id FK
        date fecha
        int estado_pago_id FK
    }

    metodo_pago {
        int id PK
        string nombre
    }

    estado_pago {
        int id PK
        string descripcion
    }

    asiento {
        int id PK
        int vuelo_id FK
        string numero_asiento
        int clase_vuelo_id FK
        int estado_asiento_id FK
    }

    clase_vuelo {
        int id PK
        string nombre
    }

    estado_asiento {
        int id PK
        string descripcion
    }

    vuelo {
        int id PK
        int aeronave_id FK
        int aeropuerto_origen_id FK
        int aeropuerto_destino_id FK
        datetime fecha_salida
        datetime fecha_llegada
        int estado_vuelo_id FK
    }

    aeronave {
        int id PK
        int modelo_id FK
        int aerolinea_id FK
        string numero_matricula
        int capacidad_max
    }

    modelos_aeronave {
        int id PK
        string modelo
        string descripcion
    }

    aerolinea {
        int id PK
        string nombre
    }

    aeropuerto {
        int id PK
        string nombre
        string ubicacion
    }

    estado_vuelo {
        int id PK
        string descripcion
    }
```

### Descripción de Entidades

#### pasajero
Almacena los datos personales y de identificación de los usuarios del servicio aéreo.
- `id`: Identificador numérico único del pasajero.
- `nombre`: Nombre y apellido del pasajero.
- `email`: Correo electrónico de contacto.
- `pasaporte`: Código alfanumérico de pasaporte.
- `dpi`: Documento personal de identificación.
- `telefono`: Número de teléfono con código de país.
- `nacionalidad`: País de origen o nacionalidad registrada.

#### reserva
Representa la separación de un asiento para un pasajero en un vuelo específico.
- `reserva_id`: Identificador secuencial de la reserva.
- `pasajero_id`: Identificador foráneo del pasajero.
- `vuelo_id`: Identificador foráneo del vuelo asignado.
- `asiento_id`: Identificador foráneo del asiento reservado.
- `fecha`: Fecha en que se realizó la reserva.
- `estado_reserva_id`: Referencia al estado de la reserva.

#### estado_reserva
Catálogo de estados de una reserva: pendiente, confirmada y cancelada.
- `id`: Identificador numérico del estado.
- `descripcion`: Nombre descriptivo del estado.

#### pago
Registra la transacción monetaria asociada a una reserva confirmada o cancelada.
- `pago_id`: Identificador numérico de la transacción.
- `pasajero_id`: Pasajero asociado al cobro.
- `vuelo_id`: Vuelo pagado.
- `asiento_id`: Asiento correspondiente al boleto.
- `monto`: Monto económico cancelado en la operación.
- `metodo_pago_id`: Método de pago empleado.
- `fecha`: Fecha de ejecución del pago.
- `estado_pago_id`: Estado del pago.

#### metodo_pago
Catálogo de vías de pago: Tarjeta de Crédito Visa, Tarjeta de Crédito Mastercard, Tarjeta de Débito, Transferencia Bancaria, PayPal y Efectivo en Ventanilla.
- `id`: Identificador del medio de pago.
- `nombre`: Nombre del método de pago.

#### estado_pago
Catálogo del estado financiero: pendiente, pagado y reembolsado.
- `id`: Identificador numérico del estado.
- `descripcion`: Descripción del estado.

#### asiento
Representa cada ubicación física en la cabina para un vuelo determinado.
- `id`: Identificador del asiento.
- `vuelo_id`: Vuelo al cual pertenece la asignación.
- `numero_asiento`: Posición o código de asiento dentro del avión.
- `clase_vuelo_id`: Clase de servicio asignada.
- `estado_asiento_id`: Estado actual del asiento.

#### clase_vuelo
Catálogo de cabinas de viaje: económica, ejecutiva y primera clase.
- `id`: Identificador numérico de la clase.
- `nombre`: Nombre de la clase.

#### estado_asiento
Catálogo que define si un asiento se encuentra disponible, ocupado o bloqueado.
- `id`: Identificador del estado.
- `descripcion`: Nombre del estado.

#### vuelo
Unidad operativa que vincula una aeronave, una ruta y un horario de salida y llegada.
- `id`: Identificador único del vuelo.
- `aeronave_id`: Aeronave física asignada para el trayecto.
- `aeropuerto_origen_id`: Terminal aérea de partida.
- `aeropuerto_destino_id`: Terminal aérea de destino.
- `fecha_salida`: Fecha y hora de despegue programada.
- `fecha_llegada`: Fecha y hora de aterrizaje estimada.
- `estado_vuelo_id`: Estado operativo del vuelo.

#### estado_vuelo
Catálogo de operación de vuelos: programado, retrasado, cancelado y completado.
- `id`: Identificador del estado.
- `descripcion`: Denominación del estado.

#### aeronave
Avión que integra la flota disponible para operar trayectos.
- `id`: Identificador único de la unidad aérea.
- `modelo_id`: Modelo de fabricación técnica de la aeronave.
- `aerolinea_id`: Aerolínea propietaria u operadora del avión.
- `numero_matricula`: Matrícula civil internacional.
- `capacidad_max`: Cantidad máxima total de pasajeros que puede transportar.

#### modelos_aeronave
Catálogo de especificaciones técnicas del fabricante del avión.
- `id`: Identificador del modelo.
- `modelo`: Nombre técnico comercial del modelo.
- `descripcion`: Reseña del perfil de alcance y fuselaje.

#### aerolinea
Empresa de transporte aéreo que gestiona aeronaves y opera vuelos comerciales.
- `id`: Identificador de la aerolínea.
- `nombre`: Razón social de la aerolínea.

#### aeropuerto
Instalación aeroportuaria donde despegan y aterrizan los vuelos.
- `id`: Identificador de la terminal aérea.
- `nombre`: Nombre oficial del aeropuerto.
- `ubicacion`: Ciudad y país de localización física.

---

## 3. Modelo Lógico Basado en Queries para Cassandra

El modelado en Apache Cassandra sigue una metodología orientada por consultas, donde cada tabla se diseña de forma desnormalizada para responder a un caso de uso analítico u operacional sin recurrir a uniones de tablas.

### Creación del Keyspace
```sql
CREATE KEYSPACE IF NOT EXISTS aerolinea_db 
WITH replication = {
    'class': 'SimpleStrategy', 
    'replication_factor': 3
};
USE aerolinea_db;
```

---

### Tabla 1: asientos_por_clase

#### Definición DDL
```sql
CREATE TABLE IF NOT EXISTS asientos_por_clase (
    vuelo_id uuid,
    clase text,
    asientos_disponibles counter,
    asientos_ocupados counter,
    PRIMARY KEY ((vuelo_id), clase)
);
```

#### Query que Responde la Tabla
Esta tabla responde a la Consulta 1 del negocio, la cual consulta la disponibilidad y ocupación de asientos agrupados por clase para un vuelo específico:
```sql
SELECT
    vuelo_id,
    clase,
    asientos_disponibles,
    asientos_ocupados
FROM asientos_por_clase
WHERE vuelo_id = c332d729-3a8b-45bd-a715-f6824a886030;
```

#### Justificación de Llaves
- Partition Key: `vuelo_id`. La consulta filtra exclusivamente por el identificador del vuelo. Con esta partición, todas las clases de cabina asociadas al vuelo se guardan en el mismo nodo, evitando dispersión en la red.
- Clustering Key: `clase`. Garantiza la unicidad del registro compuesto por vuelo y tipo de clase, permitiendo persistir contadores separados por categoría de servicio.

---

### Tabla 2: historial_pasajero

#### Definición DDL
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

#### Query que Responde la Tabla
Esta tabla responde a la Consulta 2 del negocio, la cual recupera el historial cronológico descendente de las reservas y vuelos realizados por un pasajero en un rango de fechas:
```sql
SELECT
    pasajero_id,
    fecha,
    reserva_id,
    nombre_pasajero,
    numero_reserva,
    numero_vuelo,
    estado_pago
FROM historial_pasajero
WHERE pasajero_id = bcf3fee4-2e76-4e8e-9b4e-2aa82bf0d747
    AND fecha >= '2017-01-01' 
    AND fecha <= '2024-12-31';
```

#### Justificación de Llaves
- Partition Key: `pasajero_id`. Centraliza todo el registro histórico de un cliente en una única partición, haciendo óptima la lectura de viajes del usuario.
- Clustering Key: `fecha` y `reserva_id`. La columna fecha permite aplicar filtros por rango temporal y ordena los registros en disco de manera descendente. La columna reserva_id asegura la unicidad cuando existen múltiples reservas de un mismo cliente en la misma fecha.

---

### Tabla 3: manifiesto_vuelo

#### Definición DDL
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

#### Query que Responde la Tabla
Esta tabla responde a la Consulta 3 del negocio, la cual genera la lista completa de pasajeros asignados a un vuelo, ordenada de forma ascendente por número de asiento:
```sql
SELECT
    vuelo_id,
    no_asiento,
    clase,
    pasajero_id,
    nombre_pasajero,
    estado_reserva,
    estado_pago
FROM manifiesto_vuelo
WHERE vuelo_id = c332d729-3a8b-45bd-a715-f6824a886030;
```

#### Justificación de Llaves
- Partition Key: `vuelo_id`. Agrupa todos los asientos y pasajeros del vuelo en una sola partición de almacenamiento.
- Clustering Key: `no_asiento`. Mantiene las filas ordenadas físicamente de forma ascendente según la numeración del asiento, entregando el manifiesto listo para visualización sin procesamiento extra en la capa de aplicación.

---

### Tabla 4: porcentaje_ocupacion

#### Definición DDL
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

#### Query que Responde la Tabla
Esta tabla responde a la Consulta 4 del negocio, la cual calcula y recupera el porcentaje de ocupación para una ruta aérea delimitada por aeropuerto de origen y destino en un período temporal:
```sql
SELECT
    aeropuerto_origen,
    aeropuerto_destino,
    periodo,
    fecha,
    vuelo_id,
    porcentaje_ocupacion
FROM porcentaje_ocupacion
WHERE aeropuerto_origen = 'John F. Kennedy International Airport'
    AND aeropuerto_destino = 'Aeropuerto Internacional de Cancún'
    AND periodo = '2023-08';
```

#### Justificación de Llaves
- Partition Key: Compuesta por `aeropuerto_origen`, `aeropuerto_destino` y `periodo`. La combinación de aeropuertos filtra directamente la ruta evaluada. La columna periodo implementa bucketing temporal para evitar el crecimiento desmedido de particiones en rutas de alta frecuencia.
- Clustering Key: `fecha` y `vuelo_id`. La columna fecha permite ordenar cronológicamente de forma descendente los vuelos de la ruta y aplicar rangos temporales. El identificador vuelo_id evita sobreescritura cuando existen vuelos repetidos en una misma fecha para la misma ruta.

---

### Tabla 5: top_vuelos

#### Definición DDL
```sql
CREATE TABLE IF NOT EXISTS top_vuelos (
    periodo text,
    total_ingresos decimal,
    vuelo_id uuid,
    fecha date,
    PRIMARY KEY ((periodo), total_ingresos, vuelo_id)
) WITH CLUSTERING ORDER BY (total_ingresos DESC, vuelo_id ASC);
```

#### Query que Responde la Tabla
Esta tabla responde a la Consulta 5 del negocio, orientada a obtener el escalafón de vuelos con mayor recaudación económica dentro de un período dado:
```sql
SELECT
    periodo,
    total_ingresos,
    vuelo_id,
    fecha
FROM top_vuelos
WHERE periodo = '2020-01';
```

#### Justificación de Llaves
- Partition Key: `periodo`. Aísla los registros económicos dentro de un bloque temporal específico, permitiendo balancear las estadísticas del negocio a través de los nodos del clúster.
- Clustering Key: `total_ingresos` y `vuelo_id`. Al definir total_ingresos como primera clave de ordenamiento con dirección descendente, el motor de almacenamiento ubica los vuelos de mayores ingresos en las primeras posiciones de la partición. Esto permite resolver consultas Top N mediante la cláusula LIMIT directamente desde disco. El campo vuelo_id desempata registros con ingresos idénticos.

---

### Mapeo con el Modelo Relacional

#### 1. Tabla asientos_por_clase
| Columna de Cassandra | Entidad Relacional | Atributo Relacional |
| :--- | :--- | :--- |
| vuelo_id | vuelo | id |
| clase | clase_vuelo | nombre |
| asientos_disponibles | Calculado | capacidad_max menos conteo de reservas |
| asientos_ocupados | reserva | Conteo de reservas confirmadas |

#### 2. Tabla historial_pasajero
| Columna de Cassandra | Entidad Relacional | Atributo Relacional |
| :--- | :--- | :--- |
| pasajero_id | pasajero | id |
| fecha | reserva | fecha |
| reserva_id | reserva | reserva_id |
| nombre_pasajero | pasajero | nombre |
| numero_reserva | reserva | reserva_id |
| numero_vuelo | vuelo | id |
| estado_pago | estado_pago | descripcion |

#### 3. Tabla manifiesto_vuelo
| Columna de Cassandra | Entidad Relacional | Atributo Relacional |
| :--- | :--- | :--- |
| vuelo_id | vuelo | id |
| no_asiento | asiento | numero_asiento |
| clase | clase_vuelo | nombre |
| pasajero_id | pasajero | id |
| nombre_pasajero | pasajero | nombre |
| estado_reserva | estado_reserva | descripcion |
| estado_pago | estado_pago | descripcion |

#### 4. Tabla porcentaje_ocupacion
| Columna de Cassandra | Entidad Relacional | Atributo Relacional |
| :--- | :--- | :--- |
| aeropuerto_origen | aeropuerto | nombre |
| aeropuerto_destino | aeropuerto | nombre |
| periodo | Calculado | Cadena de año y mes de la fecha de salida |
| fecha | vuelo | fecha_salida |
| vuelo_id | vuelo | id |
| porcentaje_ocupacion | Calculado | Ocupados entre capacidad total multiplicado por cien |

#### 5. Tabla top_vuelos
| Columna de Cassandra | Entidad Relacional | Atributo Relacional |
| :--- | :--- | :--- |
| periodo | Calculado | Cadena de año y mes de la fecha de salida |
| total_ingresos | pago | Suma de montos pagados |
| vuelo_id | vuelo | id |
| fecha | vuelo | fecha_salida |

---

## 4. Descripción del Proceso de Diseño y Configuración

### Configuración de la Infraestructura en Contenedores
La infraestructura de persistencia se configuró en `Prototipo/docker-compose.yaml` mediante un clúster denominado `CoworkingCluster`. La topología comprende tres nodos distribuidos en el centro de datos `datacenter1` y en el bastidor `rack1`.

#### Parámetros del Clúster
- `CASSANDRA_CLUSTER_NAME`: Define el nombre lógico del clúster compartido por todos los nodos.
- `CASSANDRA_ENDPOINT_SNITCH`: Se configuró `GossipingPropertyFileSnitch`, el cual propaga la información del centro de datos y rack a través del protocolo Gossip de Cassandra.
- `CASSANDRA_SEEDS`: Se designaron como semillas estáticas `cassandra-node1` y `cassandra-node2`, permitiendo a los nodos nuevos descubrir la topología global de forma convergente.
- `MAX_HEAP_SIZE` y `HEAP_NEWSIZE`: Se asignaron 1024 megabytes de memoria heap general y 256 megabytes de heap de nueva generación para garantizar un consumo controlado de memoria RAM en entornos locales.
- Mecanismo de comprobación de salud: Se estableció un chequeo que ejecuta `cqlsh -e "describe keyspaces"` cada 30 segundos con 15 segundos de límite de espera, 10 reintentos y 60 segundos de gracia inicial. Los nodos 2 y 3 cuentan con directivas `depends_on` condicionadas a la salud del nodo previo.
- Red y Almacenamiento: Se utilizó una red puente denominada `cassandra-net` y volúmenes nombrados individuales para persistir la información del directorio `/var/lib/cassandra` de cada contenedor.

### Configuración del Keyspace
El keyspace `aerolinea_db` se estableció con la estrategia de replicación `SimpleStrategy` y un factor de replicación igual a 3. Al disponer de tres nodos en un único centro de datos local, cada bloque de datos y cada partición se replica íntegramente en todos los nodos del clúster, otorgando tolerancia a fallos ante la caída de un nodo sin pérdida de información.

### Selección y Justificación de Estrategia de Replicación

En Apache Cassandra, la estrategia de replicación determina cómo y en qué nodos del clúster se distribuyen las copias de los datos (réplicas). Las dos estrategias principales provistas por el motor son `SimpleStrategy` y `NetworkTopologyStrategy`.

#### Superioridad de `NetworkTopologyStrategy` en Producción y Entornos Empresariales

En arquitecturas distribuidas reales y entornos corporativos de producción, **`NetworkTopologyStrategy` es indudablemente la opción superior, más robusta y recomendada por las mejores prácticas de Apache Cassandra**, debido a las siguientes razones técnicas:

1. **Conciencia de Topología Física (Rack y Datacenter Awareness):**
   A diferencia de estrategias básicas, `NetworkTopologyStrategy` comprende la infraestructura física subyacente. Puede distribuir réplicas a través de diferentes bastidores (*racks*) dentro de un mismo centro de datos, garantizando que si un rack experimenta un corte eléctrico, falla de switch de red o mantenimiento físico, las réplicas restantes continúen operativas en racks independientes.

2. **Soporte Multi-Datacenter y Alta Disponibilidad Geográfica:**
   Permite definir factores de replicación independientes por cada centro de datos (por ejemplo, `{'dc-us-east': 3, 'dc-eu-west': 3}`). Esto posibilita arquitecturas activo-activo multirregión y asegura la continuidad de operaciones (*Disaster Recovery*) en caso de una catástrofe que inhabilite un centro de datos regional por completo.

3. **Optimización de Latencia y Consistencia Local:**
   En conjunto con niveles de consistencia como `LOCAL_QUORUM` o `LOCAL_ONE`, permite que los clientes lean y escriban datos coordinando únicamente contra los nodos de su centro de datos más cercano, evitando penalizaciones de latencia provocadas por enlaces WAN (intercontinentales) y sincronizando las réplicas remotas de manera asíncrona en segundo plano.

4. **Aislamiento de Cargas de Trabajo (*Workload Isolation*):**
   Facilita dedicar centros de datos específicos a tareas transaccionales OLTP en tiempo real y otros centros de datos a procesamiento analítico pesado (e.g., Apache Spark, batch reporting), sin degradar el rendimiento del servicio principal.

#### Justificación de la Elección de `SimpleStrategy` para este Proyecto

A pesar de las ventajas indiscutibles de `NetworkTopologyStrategy`, para el presente proyecto **se seleccionó justificadamente `SimpleStrategy` con un factor de replicación de 3 (`replication_factor: 3`)**, atendiendo a las características concretas del entorno:

1. **Entorno de Clúster Local y Monomáquina:**
   El clúster está desplegado en una sola máquina anfitriona utilizando contenedores Docker en una red virtual puente (`cassandra-net`). Todos los nodos residen físicamente en el mismo equipo, compartiendo el mismo centro de datos por defecto (`datacenter1`) y rack (`rack1`). En este contexto, no existen zonas de disponibilidad, racks físicos ni centros de datos remotos que justifiquen el particionamiento topológico de réplicas.

2. **Simplicidad Operativa y Cero Sobrecarga de Configuración:**
   `SimpleStrategy` está diseñada específicamente para entornos de desarrollo, pruebas y clústeres de un único centro de datos. Requiere únicamente definir un parámetro entero (`replication_factor: 3`), eliminando el riesgo de discrepancias o errores de resolución entre los nombres de los datacenters definidos en el CQL y los reportados por el Snitch (`GossipingPropertyFileSnitch`), facilitando el arranque inmediato y la reproducibilidad del entorno.

3. **Distribución Determinista y Cobertura Completa del Anillo:**
   `SimpleStrategy` toma el token asignado a la partición por el algoritmo particionador (`Murmur3Partitioner`) para ubicar el primer nodo réplica, y coloca las siguientes réplicas en los nodos adyacentes en sentido horario a lo largo del anillo de tokens (*token ring*). Dado que el clúster consta de exactamente 3 nodos y se configuró un factor de replicación de 3, **el 100% de los datos reside replicado en la totalidad de los nodos del clúster**.

4. **Tolerancia a Fallos Adecuada para Validación Local:**
   Esta configuración garantiza que cualquier nodo del clúster pueda fallar o ser detenido manualmente (e.g., `docker stop cassandra-node2`) sin interrumpir la disponibilidad de los datos ni comprometer la consistencia en lecturas y escrituras bajo consistencia `ONE` o `QUORUM`, cumpliendo con rigor los requerimientos de resiliencia funcional del proyecto sin añadir complejidad artificial.

5. **Ruta de Migración Transparente hacia Producción:**
   Si la solución evoluciona hacia una infraestructura de nube pública con múltiples regiones, la transición no requiere reestructurar tablas ni recargar datos; Cassandra permite alternar la estrategia en caliente mediante la sentencia:
   ```sql
   ALTER KEYSPACE aerolinea_db WITH replication = {
       'class': 'NetworkTopologyStrategy',
       'datacenter1': 3
   };
   ```
   seguida de la ejecución de `nodetool repair` en los nodos correspondientes.

#### Cuadro Comparativo de Estrategias

| Criterio | SimpleStrategy | NetworkTopologyStrategy |
| :--- | :--- | :--- |
| **Entorno Recomendado** | Desarrollo local, entornos de prueba y clústeres de un único centro de datos. | Producción empresarial y entornos multi-datacenter / multirregión. |
| **Conocimiento de Topología** | No tiene noción de racks ni centros de datos (asume un solo datacenter homogéneo). | Totalmente consciente de datacenters y racks (*Rack/DC Aware*). |
| **Configuración** | Sencilla; únicamente requiere `replication_factor: <entero>`. | Requiere especificar réplicas por nombre de cada datacenter (e.g., `{'DC1': 3, 'DC2': 2}`). |
| **Distribución de Réplicas** | Sucesiva en sentido horario a través del anillo de tokens (*token ring*). | Distribuida entre racks diferentes dentro del datacenter para evitar puntos únicos de falla. |
| **Aislamiento de Cargas / DR** | No soportado directamente. | Soporta replicación geográfica para recuperación ante desastres y aislamiento analítico/OLTP. |
| **Aplicación en este Proyecto** | **Seleccionada:** Ideal para clúster Docker de 3 nodos locales sobre una misma máquina. | Descartada por complejidad innecesaria para un clúster local sin múltiples datacenters físicos. |

### Proceso de Diseño de las Estructuras NoSQL
A diferencia de un diseño puramente relacional donde se normalizan las entidades para mitigar la redundancia, en Cassandra el diseño se fundamentó en los requerimientos específicos de acceso:
1. Análisis de patrones de acceso: Se aislaron las cinco consultas operativas principales del sistema de aviación.
2. Selección de llaves de partición: Se eligió como clave de distribución aquel atributo invariable que define el filtro estricto de la consulta, asegurando que un nodo coordinador dirija la solicitud a un solo nodo poseedor de la partición.
3. Ordenamiento mediante llaves de agrupamiento: Se colocaron atributos temporales o numéricos en la clave de agrupamiento con sentido ascendente o descendente según la necesidad, delegando el trabajo de ordenamiento al motor de almacenamiento en disco SSTable.
4. Particionamiento con Bucketing: En rutas y métricas agregadas por período se implementó el formato de año y mes como parte de la partición, previniendo que particiones activas superen el límite operativo recomendado en Cassandra.

### Proceso de Generación y Carga Masiva de Datos
El pipeline de población implementado en `Codigo/SeedAerolinea.py` se estructuró en cinco etapas consecutivas:
1. Generación sintética de pasajeros: Creación de 35,000 registros deterministas con Faker empleando una semilla fija para asegurar reproducibilidad.
2. Definición de flota y catálogo de vuelos: Creación de 60 aeronaves a partir de 8 configuraciones de modelos comerciales, y generación de 2,500 vuelos distribuidos cronológicamente entre 2018 y 2026.
3. Simulación estocástica de reservas: Generación de más de 100,000 reservas controlando que cada pasajero del catálogo cuente con un mínimo de 1 vuelo y un límite estricto de no superar 20 vuelos. En esta fase se calcularon en memoria los porcentajes de ocupación por ruta, los ingresos totales por vuelo y los saldos de asientos por cabina.
4. Conexión y preparación de sentencias: Conexión mediante el controlador oficial de Cassandra al puerto 9042 con un tiempo de espera de conexión de 20 segundos y 30 segundos por sentencia. Se compilaron sentencias preparadas para las inserciones y actualizaciones de contadores.
5. Ingesta concurrente por bloques: Se empleó la función `execute_concurrent_with_args` por bloques de entre 3,000 y 5,000 tuplas, manteniendo un nivel de concurrencia de entre 50 y 100 operaciones simultáneas. Para la tabla `asientos_por_clase` se utilizaron sentencias de tipo UPDATE con columnas counter, mientras que para las restantes se ejecutaron sentencias INSERT optimizadas.
