# Manual de Usuario Final

## 1. Introducción al Sistema

El sistema implementa una solución de persistencia distribuida y análisis operacional para una aerolínea comercial, utilizando Apache Cassandra como base de datos NoSQL orientada a columnas anchas. La arquitectura está diseñada para ofrecer alta disponibilidad, tolerancia a fallos y respuestas inmediatas a consultas de alta demanda.

### Componentes del Repositorio
- `Prototipo/docker-compose.yaml`: Archivo de orquestación de contenedores para desplegar un clúster local de tres nodos de Apache Cassandra 4.1 interconectados en una red dedicada.
- `Codigo/CreateDB.cql`: Script CQL que inicializa el keyspace `aerolinea_db` con factor de replicación 3 y crea las cinco tablas optimizadas para las consultas del negocio.
- `Codigo/SeedAerolinea.py`: Programa en Python que genera datos realistas y realiza la carga masiva y concurrente de pasajeros, aeronaves, vuelos, reservas y transacciones de pago.
- `Codigo/Consultas.cql`: Catálogo de consultas CQL preconfiguradas que responden a los casos de uso operativos y analíticos clave de la aerolínea.

---

## 2. Requisitos Previos

Antes de comenzar la instalación y uso del sistema, asegúrate de contar con las siguientes herramientas en tu equipo anfitrión:

### Requisitos de Hardware
- Memoria RAM: Mínimo 6 GB de memoria disponible para el entorno de contenedores y procesos.
- Espacio en Disco: Mínimo 5 GB de espacio libre para imágenes de Docker, registros y almacenamiento de Cassandra.

### Requisitos de Software
- Sistema Operativo: Linux, macOS o Windows con WSL2.
- Docker Engine y Docker Compose: Versión 20.10 o superior compatible con la especificación de Compose 3.8.
- Python: Versión 3.10 o superior con el módulo `venv` instalado.
- Herramienta cqlsh: Cliente de línea de comandos de CQL. Si no cuentas con cqlsh instalado en tu sistema operativo anfitrión, podrás utilizarlo directamente dentro de los contenedores Docker mediante `docker exec`.

---

## 3. Despliegue del Clúster de Base de Datos

El clúster está compuesto por tres nodos ejecutando Apache Cassandra 4.1 dentro de una red tipo puente llamada `cassandra-net`. Cada nodo cuenta con su propio volumen persistente para resguardar los datos.

### Topología de Nodos y Puertos
- `cassandra-node1`: Nodo semilla principal. Puerto expuesto en el anfitrión: `9042`.
- `cassandra-node2`: Segundo nodo semilla. Puerto expuesto en el anfitrión: `9043`.
- `cassandra-node3`: Tercer nodo del clúster. Puerto expuesto en el anfitrión: `9044`.

### Pasos para Iniciar el Clúster

1. Abre una terminal y navega hasta el directorio `Prototipo`:
   ```bash
   cd Prototipo
   ```

2. Ejecuta el comando de inicio en segundo plano:
   ```bash
   docker compose up -d
   ```

3. El despliegue se realiza de forma secuencial y coordinada:
   - El contenedor `cassandra-node1` inicia primero.
   - El contenedor `cassandra-node2` espera a que el nodo 1 pase su prueba de salud.
   - El contenedor `cassandra-node3` espera a que el nodo 2 esté completamente saludable.

4. Verifica el estado de los contenedores en ejecución:
   ```bash
   docker compose ps
   ```
   Asegúrate de que los tres servicios muestren el estado `healthy`. Este proceso suele tomar entre 60 y 90 segundos en el primer arranque.

5. Verifica el estado de la topología distribuida con la herramienta `nodetool`:
   ```bash
   docker exec -it cassandra-node1 nodetool status
   ```
   La salida debe mostrar los tres nodos con el indicador `UN` que significa Up y Normal:
   ```text
   Datacenter: datacenter1
   =======================
   Status=Up/Down
   |/ State=Normal/Leaving/Joining/Moving
   --  Address     Load       Tokens  Owns (effective)  Host ID                               Rack
   UN  172.x.x.x   ...        16      100.0%            ...                                   rack1
   UN  172.x.x.x   ...        16      100.0%            ...                                   rack1
   UN  172.x.x.x   ...        16      100.0%            ...                                   rack1
   ```

---

## 4. Conexión a la Base de Datos y Creación del Esquema

Una vez que el clúster se encuentre activo con sus tres nodos en estado `UN`, debes crear el keyspace y las tablas.

### Métodos de Conexión a Cassandra

#### Método A: Mediante Docker Exec (Recomendado)
No requieres instalar herramientas adicionales en tu máquina física:
```bash
docker exec -it cassandra-node1 cqlsh
```

#### Método B: Mediante cqlsh local
Si tienes cqlsh instalado en tu máquina anfitriona:
```bash
cqlsh localhost 9042
```

### Aplicación del Esquema DDL

Para crear el keyspace `aerolinea_db` y las cinco tablas de la aplicación:

#### Opción 1: Aplicación directa desde tu máquina anfitriona
Si dispones de `cqlsh` en tu terminal:
```bash
cqlsh localhost 9042 -f Codigo/CreateDB.cql
```

#### Opción 2: Aplicación mediante Docker
Si no tienes `cqlsh` en el anfitrión, copia el archivo al contenedor y ejecútalo:
```bash
docker cp Codigo/CreateDB.cql cassandra-node1:/tmp/CreateDB.cql
docker exec -it cassandra-node1 cqlsh -f /tmp/CreateDB.cql
```

### Comprobación del Esquema
Para confirmar que las estructuras fueron creadas correctamente:
1. Conéctate a la consola interactiva:
   ```bash
   docker exec -it cassandra-node1 cqlsh
   ```
2. Ejecuta los comandos de inspección:
   ```sql
   USE aerolinea_db;
   DESCRIBE TABLES;
   ```
3. Deberás ver listadas las siguientes cinco tablas:
   - `asientos_por_clase`
   - `historial_pasajero`
   - `manifiesto_vuelo`
   - `porcentaje_ocupacion`
   - `top_vuelos`
4. Escribe `exit` para salir de la consola cqlsh.

---

## 5. Configuración del Entorno Virtual de Python y Carga de Datos (Seed)

Para poblar la base de datos con un volumen realista de información de prueba, utiliza el script `Codigo/SeedAerolinea.py`.

### Paso 1: Crear el Entorno Virtual de Python
Desde la carpeta raíz del proyecto, ejecuta:
```bash
python3 -m venv .venv
```

### Paso 2: Activar el Entorno Virtual
Dependiendo de tu sistema operativo, ejecuta el comando correspondiente:

- En Linux y macOS:
  ```bash
  source .venv/bin/activate
  ```
- En Windows con PowerShell:
  ```powershell
  .venv\Scripts\Activate.ps1
  ```
- En Windows con Command Prompt (CMD):
  ```cmd
  .venv\Scripts\activate.bat
  ```

Una vez activado, el indicador de tu terminal mostrará el prefijo `(.venv)`.

### Paso 3: Instalar las Dependencias
Con el entorno virtual activo, instala los paquetes requeridos por el script:
```bash
pip install --upgrade pip
pip install cassandra-driver faker tqdm
```

### Paso 4: Ejecutar el Script de Carga Masiva
Asegúrate de que el clúster de Cassandra esté en ejecución y conectado en el puerto 9042 de tu máquina local, luego ejecuta:
```bash
python Codigo/SeedAerolinea.py
```

### Qué Sucede Durante la Ejecución
El script ejecuta las siguientes etapas automáticas:
1. Generación de 35,000 pasajeros con nombres, correos, documentos de identificación y teléfonos utilizando Faker con semilla determinista.
2. Construcción de una flota de 60 aeronaves vinculadas a 12 aerolíneas reconocidas y 8 modelos de fuselaje con sus capacidades específicas de asientos.
3. Creación de 2,500 vuelos programados entre enero de 2018 y agosto de 2026 conectando 12 aeropuertos internacionales.
4. Simulación estocástica de más de 100,000 reservas, asegurando que el 100% de los pasajeros tengan al menos 1 vuelo asignado y ningún pasajero supere los 20 vuelos.
5. Inserción concurrente por bloques a través del driver oficial de Cassandra, con barras de progreso en tiempo real para cada una de las tablas.

Al finalizar, la consola te mostrará un mensaje confirmando que el proceso fue exitoso junto con el total de filas registradas en cada tabla.

---

## 6. Guía de Uso de Consultas CQL

El archivo `Codigo/Consultas.cql` contiene cinco consultas predefinidas diseñadas para resolver las preguntas esenciales del negocio. A continuación se describe el propósito, la sintaxis y la interpretación de cada una.

### Consulta 1: Disponibilidad de Asientos por Clase en un Vuelo

#### Propósito
Permite al personal de ventas o al sistema de reservas consultar de inmediato la cantidad de asientos ocupados y disponibles en cada clase de cabina (económica, ejecutiva, primera clase) para un vuelo en particular.

#### Sentencia CQL
```sql
SELECT
    vuelo_id,
    clase,
    asientos_disponibles,
    asientos_ocupados
FROM aerolinea_db.asientos_por_clase
WHERE vuelo_id = c332d729-3a8b-45bd-a715-f6824a886030;
```

#### Parámetros Modificables
- `vuelo_id`: Sustituye el UUID por el identificador del vuelo que deseas consultar.

#### Interpretación de Resultados
La consulta devuelve una fila por cada clase configurada en el avión, indicando el número exacto de asientos que quedan para la venta y los que ya han sido reservados.

---

### Consulta 2: Historial Cronológico de Reservas de un Pasajero

#### Propósito
Permite a los agentes de atención al cliente obtener el registro histórico completo de vuelos y reservas de un pasajero específico dentro de un rango de fechas, ordenado cronológicamente desde el viaje más reciente hacia el más antiguo.

#### Sentencia CQL
```sql
SELECT
    pasajero_id,
    fecha,
    reserva_id,
    nombre_pasajero,
    numero_reserva,
    numero_vuelo,
    estado_pago
FROM aerolinea_db.historial_pasajero
WHERE pasajero_id = bcf3fee4-2e76-4e8e-9b4e-2aa82bf0d747
    AND fecha >= '2017-01-01' 
    AND fecha <= '2024-12-31';
```

#### Parámetros Modificables
- `pasajero_id`: UUID del cliente que deseas consultar.
- `fecha >= 'YYYY-MM-DD'` y `fecha <= 'YYYY-MM-DD'`: Rango de fechas de tu interés.

#### Interpretación de Resultados
Cada fila detalla la fecha en que se reservó el boleto, el código de reserva, el número de vuelo y el estado financiero de la transacción (pagado, pendiente o reembolsado).

---

### Consulta 3: Manifiesto de Vuelo Ordenado por Asiento

#### Propósito
Genera la lista oficial de pasajeros a bordo para la tripulación y personal de puerta de embarque, ordenada de forma ascendente según el número de asiento asignado.

#### Sentencia CQL
```sql
SELECT
    vuelo_id,
    no_asiento,
    clase,
    pasajero_id,
    nombre_pasajero,
    estado_reserva,
    estado_pago
FROM aerolinea_db.manifiesto_vuelo
WHERE vuelo_id = c332d729-3a8b-45bd-a715-f6824a886030;
```

#### Parámetros Modificables
- `vuelo_id`: UUID del vuelo para el que deseas emitir el manifiesto.

#### Interpretación de Resultados
Presenta el mapa secuencial de la aeronave asiento por asiento (1, 2, 3, etc.), indicando el nombre del viajero asignado, la cabina correspondiente, si la reserva está confirmada y si el boleto fue pagado.

---

### Consulta 4: Porcentaje de Ocupación por Ruta y Período

#### Propósito
Proporciona al departamento de operaciones y planificación de rutas el porcentaje de ocupación alcanzado por cada vuelo en una ruta específica durante un mes y año determinado.

#### Sentencia CQL
```sql
SELECT
    aeropuerto_origen,
    aeropuerto_destino,
    periodo,
    fecha,
    vuelo_id,
    porcentaje_ocupacion
FROM aerolinea_db.porcentaje_ocupacion
WHERE aeropuerto_origen = 'John F. Kennedy International Airport'
    AND aeropuerto_destino = 'Aeropuerto Internacional de Cancún'
    AND periodo = '2023-08';
```

#### Parámetros Modificables
- `aeropuerto_origen`: Nombre textual del aeropuerto de salida.
- `aeropuerto_destino`: Nombre textual del aeropuerto de llegada.
- `periodo`: Cadena en formato `AAAA-MM` correspondiente al año y mes que deseas analizar.

#### Interpretación de Resultados
Permite evaluar el rendimiento comercial de la ruta observando la tasa porcentual de asientos vendidos frente a la capacidad total de la aeronave en cada fecha del mes.

---

### Consulta 5: Top de Vuelos por Ingresos Generados

#### Propósito
Permite al equipo financiero identificar cuáles fueron los vuelos con mayor facturación bruta dentro de un período mensual específico.

#### Sentencia CQL
```sql
SELECT
    periodo,
    total_ingresos,
    vuelo_id,
    fecha
FROM aerolinea_db.top_vuelos
WHERE periodo = '2020-01'
LIMIT 10;
```

#### Parámetros Modificables
- `periodo`: Cadena en formato `AAAA-MM` que define el mes de corte.
- `LIMIT N`: Número de vuelos destacados que deseas listar (por ejemplo, los 5 o 10 vuelos más rentables).

#### Interpretación de Resultados
Los registros se devuelven ordenados automáticamente de mayor a menor ingreso directamente desde el almacenamiento físico en disco, agilizando la toma de decisiones gerenciales.

---

### Cómo Ejecutar las Consultas

#### De Forma Interactiva
Abre la consola de cqlsh:
```bash
docker exec -it cassandra-node1 cqlsh
```
Selecciona el keyspace y pega la consulta deseada:
```sql
USE aerolinea_db;
SELECT * FROM top_vuelos WHERE periodo = '2020-01' LIMIT 5;
```

#### Por Lote desde Archivo
Para ejecutar todo el archivo de consultas preconfiguradas:
```bash
docker exec -i cassandra-node1 cqlsh < Codigo/Consultas.cql
```

---

## 7. Mantenimiento y Comandos Frecuentes

### Detener el Clúster
Para pausar los contenedores sin perder los datos almacenados en los volúmenes:
```bash
cd Prototipo
docker compose stop
```

### Reanudar el Clúster
Para volver a encender los contenedores previamente pausados:
```bash
cd Prototipo
docker compose start
```

### Reiniciar el Clúster
En caso de requerir un reinicio completo de los servicios:
```bash
cd Prototipo
docker compose restart
```

### Ver Registros de los Nodos (Logs)
Para auditar la actividad o depurar el funcionamiento del nodo principal:
```bash
docker compose logs -f cassandra-node1
```

### Desactivar el Entorno Virtual de Python
Cuando hayas terminado de ejecutar scripts de Python:
```bash
deactivate
```

---

## 8. Resolución de Problemas Comunes (Troubleshooting)

### 1. El clúster tarda en iniciar y los nodos figuran en estado unhealthy
- **Causa**: Apache Cassandra requiere tiempo para inicializar su máquina virtual Java, verificar el almacenamiento en disco y sincronizarse con los nodos semilla a través del protocolo Gossip.
- **Solución**: El archivo `docker-compose.yaml` incluye un `start_period` de 60 segundos y 10 reintentos cada 30 segundos. Espera al menos dos minutos tras ejecutar `docker compose up -d`. Comprueba los logs con `docker compose logs -f cassandra-node1`.

### 2. Error "NoHostAvailable" o "ConnectionRefused" al ejecutar el script de Python
- **Causa**: El script intenta conectarse a `127.0.0.1:9042` antes de que el nodo 1 haya habilitado el servicio nativo de transporte.
- **Solución**: Verifica el estado del nodo con `docker exec -it cassandra-node1 nodetool status`. Si no figura en estado `UN`, aguarda a que concluya la inicialización antes de lanzar el script `SeedAerolinea.py`.

### 3. Error de memoria "OutOfMemoryError" o contenedor detenido con código 137
- **Causa**: El motor de Docker se quedó sin memoria RAM suficiente en el anfitrión. Cada nodo tiene asignado un límite de memoria heap de 1024 MB y 256 MB para nueva generación.
- **Solución**: Si trabajas en Docker Desktop, aumenta la memoria asignada a la máquina virtual a un mínimo de 6 GB en las preferencias de Docker. En Linux, asegúrate de contar con swap suficiente o reduce los valores de `MAX_HEAP_SIZE` en `Prototipo/docker-compose.yaml` a `512M` si dispones de recursos limitados.

### 4. Error "Keyspace 'aerolinea_db' does not exist"
- **Causa**: Se intentó ejecutar el script de carga masiva o las consultas CQL sin haber ejecutado previamente el archivo de creación del esquema.
- **Solución**: Ejecuta `Codigo/CreateDB.cql` siguiendo las instrucciones de la sección 4 de este manual.

### 5. Reinicio Completo y Limpieza de Datos desde Cero
- **Causa**: Deseas descartar los datos cargados y volver a inicializar todo el clúster con volúmenes limpios.
- **Solución**:
  1. Detén y elimina los contenedores junto con sus volúmenes asociados:
     ```bash
     cd Prototipo
     docker compose down -v
     ```
  2. Vuelve a levantar el clúster:
     ```bash
     docker compose up -d
     ```
  3. Espera a que los tres nodos alcancen el estado saludable.
  4. Vuelve a aplicar el esquema `Codigo/CreateDB.cql`.
  5. Vuelve a ejecutar la carga de datos con `python Codigo/SeedAerolinea.py`.
