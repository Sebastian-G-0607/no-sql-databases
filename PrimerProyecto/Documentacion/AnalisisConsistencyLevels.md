# Análisis Comparativo de Consistency Levels y Tolerancia a Fallos en Apache Cassandra

---

## 1. Fundamentos Teóricos y Arquitectura de Consistencia

En las bases de datos distribuidas como Apache Cassandra, fundamentadas en la arquitectura sin nodo maestro originada en Dynamo, no existe un servidor centralizado encargado de procesar de forma exclusiva las transacciones. Cada nodo dentro del anillo asume responsabilidades idénticas, actuando de forma simultánea como coordinador frente a las peticiones del cliente y como réplica encargada del almacenamiento local de datos.

### 1.1 Consistencia Sintonizable
A diferencia de los motores relacionales donde el nivel de aislamiento constituye una propiedad estática del motor, y a diferencia del factor de replicación que se establece de forma estructural durante la creación del keyspace, en Cassandra prevalece el principio de consistencia sintonizable:
- El nivel de consistencia no se declara dentro del esquema de las tablas ni en el keyspace.
- Se define directamente para peticiones individuales de lectura o escritura, así como a nivel de sesión desde la capa del cliente o driver de conexión.
- Otorga a la aplicación la facultad de balancear en tiempo real la latencia de respuesta frente a la rigurosidad de la consistencia deseada.

### 1.2 Regla de Consistencia Fuerte: R + W > RF
Para alcanzar una consistencia estricta y linealizable en todo el clúster, la suma de las réplicas consultadas durante una lectura más las réplicas que confirman una escritura debe superar estrictamente el factor de replicación configurado:

$$\mathbf{R} + \mathbf{W} > \mathbf{RF}$$

Al considerar que este entorno de trabajo cuenta con un factor de replicación igual a tres:
- Cuando la escritura exige nivel QUORUM con dos réplicas y la lectura demanda nivel QUORUM con dos réplicas, la suma total asciende a cuatro. Al ser cuatro estrictamente mayor que tres, la consistencia fuerte queda matemáticamente garantizada. El principio del palomar asegura que al menos uno de los nodos consultados contendrá la mutación más reciente respaldada por su marca de tiempo o timestamp.
- Cuando la escritura emplea nivel ONE con una réplica y la lectura utiliza nivel ONE con una réplica, la suma alcanza únicamente dos unidades. Al ser dos menor o igual a tres, el sistema opera bajo consistencia eventual, admitiendo la posibilidad transitoria de recuperar datos previos si la réplica consultada aún no procesa la actualización en segundo plano.

---

## 2. Definición de los Niveles de Consistencia Evaluados

En un clúster integrado por tres nodos y configurado con factor de replicación igual a tres, la topología opera según la distribución descrita a continuación:

```
                             ANILLO DE TOKENS CON RF = 3
                              ┌─────────────────────┐
                              │   cassandra-node1   │
                              │     172.27.0.2      │
                              └──────────┬──────────┘
                                         │
                   ┌─────────────────────┴─────────────────────┐
                   │                                           │
         ┌─────────▼───────────┐                     ┌─────────▼───────────┐
         │   cassandra-node2   │◄───────────────────►│   cassandra-node3   │
         │     172.27.0.3      │                     │     172.27.0.4      │
         └─────────────────────┘                     └─────────────────────┘
```

| Consistency Level | Réplicas Requeridas | Fórmula de Quorum | Nodos que Pueden Caer sin Falla | Comportamiento |
| :--- | :---: | :---: | :---: | :--- |
| **ONE** | **1** | 1 | **2 nodos caídos** | Retorna el resultado tan pronto como la primera réplica confirme la operación, ofreciendo mínima latencia y máxima disponibilidad operativa. |
| **QUORUM** | **2** | Mayoría absoluta de réplicas | **1 nodo caído** | Exige la confirmación de la mayoría de réplicas en el clúster, logrando un balance ideal entre consistencia fuerte y resiliencia ante caídas. |
| **ALL** | **3** | Totalidad de réplicas | **0 nodos caídos** | Requiere la confirmación unánime del total de réplicas, lo cual elimina la tolerancia a fallos puesto que la caída de un único servidor provoca el rechazo inmediato de la petición. |

---

## 3. Metodología de Pruebas y Tolerancia a Fallos

La evaluación de tolerancia a fallos y la recopilación de tiempos de respuesta se implementaron mediante el script automatizado ubicado en **Codigo/TestConsistencyLevels.py**.

### Entorno de Evaluación:
- **Clúster:** CoworkingCluster compuesto por tres contenedores Docker denominados cassandra-node1, cassandra-node2 y cassandra-node3.
- **Keyspace:** aerolinea_db con factor de replicación fijado en tres mediante SimpleStrategy.
- **Volumen de Muestreo:** Treinta iteraciones por cada nivel de consistencia tanto para operaciones de lectura sobre la tabla asientos_por_clase como para operaciones de escritura hacia la tabla historial_pasajero aplicando un tiempo de vida de sesenta segundos.
- **Métricas Registradas:** Porcentaje de disponibilidad computado a partir de solicitudes exitosas sobre el total evaluado, latencia promedio expresada en milisegundos, percentil noventa y cinco, y el diagnóstico arrojado por el motor distribuido en situaciones de error.

---

## 4. Resultados Empíricos y Análisis por Escenario

### Escenario 1: Clúster Óptimo con Tres de Tres Nodos Activos
El estado inicial reportado por la herramienta nodetool presenta a los nodos cassandra-node1, cassandra-node2 y cassandra-node3 en condición saludable Up Normal.

| Operación | Consistency Level | Disponibilidad | Latencia Media | Percentil 95 | Diagnóstico Técnico |
| :--- | :---: | :---: | :---: | :---: | :--- |
| **Lectura** | ONE | **100.0%** | **1.36 ms** | 2.01 ms | El coordinador responde inmediatamente al completar la lectura en el almacenamiento local. |
| **Lectura** | QUORUM | **100.0%** | **2.00 ms** | 2.60 ms | Intercambia mensajes RPC internodales para validar el checksum entre dos réplicas. |
| **Lectura** | ALL | **100.0%** | **2.26 ms** | 3.11 ms | Espera la confirmación síncrona proveniente de las tres réplicas del anillo. |
| **Escritura** | ONE | **100.0%** | **1.59 ms** | 1.91 ms | Confirma el éxito apenas la mutación ingresa en el registro de confirmación y en memoria de una réplica. |
| **Escritura** | QUORUM | **100.0%** | **1.76 ms** | 3.16 ms | Espera el asentamiento en dos nodos antes de responder afirmativamente al cliente. |
| **Escritura** | ALL | **100.0%** | **2.05 ms** | 2.65 ms | Requiere confirmación completa en los tres nodos, reflejando un mayor costo en tráfico de red. |

Bajo condiciones normales y con la totalidad de la infraestructura operativa, el clúster alcanza una tasa de éxito perfecta en todos los niveles. Conforme se incrementa el grado de consistencia desde ONE hacia QUORUM y posteriormente hacia ALL, la latencia media experimenta un aumento gradual atribuible al intercambio de tramas de red entre nodos distantes.

---

## 5. Escenario 2: Falla de un Nodo con Dos de Tres Nodos Activos
Para simular este incidente se detiene el contenedor cassandra-node3 mediante el comando de parada en Docker. La herramienta nodetool reporta a los nodos uno y dos en estado Up Normal, mientras que el nodo tres pasa a estado caído Down Normal.

| Operación | Consistency Level | Disponibilidad | Latencia Media | Percentil 95 | Diagnóstico Técnico |
| :--- | :---: | :---: | :---: | :---: | :--- |
| **Lectura** | ONE | **100.0%** | **1.64 ms** | 2.39 ms | Operación exitosa debido a que basta con una réplica disponible para responder. |
| **Lectura** | QUORUM | **100.0%** | **1.92 ms** | 2.82 ms | Operación exitosa pues el cálculo de mayoría requiere dos réplicas y existen dos réplicas vivas. |
| **Lectura** | ALL | **0.0%** | **N/A** | **N/A** | Rechazo inmediato mediante excepción de indisponibilidad al requerir tres réplicas existiendo solo dos. |
| **Escritura** | ONE | **100.0%** | **1.88 ms** | 4.13 ms | Operación exitosa y confirmada. |
| **Escritura** | QUORUM | **100.0%** | **1.86 ms** | 2.50 ms | Operación exitosa al alcanzar quorum con los dos nodos restantes. |
| **Escritura** | ALL | **0.0%** | **N/A** | **N/A** | Rechazo inmediato mediante excepción de indisponibilidad al no poder alcanzar tres réplicas vivas. |

La caída de un solo servidor degrada la disponibilidad de ALL al cero por ciento, confirmando que este nivel resulta incompatible con arquitecturas orientadas a alta disponibilidad. Por el contrario, QUORUM conserva el cien por ciento de disponibilidad y sostiene una consistencia robusta sin penalizaciones significativas en el tiempo de respuesta.

---

## 6. Escenario 3: Falla de Dos Nodos con Uno de Tres Nodos Activos
En esta etapa se detiene adicionalmente el contenedor cassandra-node2. La topología resultante mantiene únicamente al nodo cassandra-node1 en estado Up Normal, figurando los dos nodos restantes como Down Normal.

| Operación | Consistency Level | Disponibilidad | Latencia Media | Percentil 95 | Diagnóstico Técnico |
| :--- | :---: | :---: | :---: | :---: | :--- |
| **Lectura** | ONE | **100.0%** | **1.09 ms** | 1.56 ms | Totalmente disponible con respuesta ágil al residir los datos íntegros en el nodo local sin incurrir en esperas remotas. |
| **Lectura** | QUORUM | **0.0%** | **N/A** | **N/A** | Falla por falta de servidores suficientes al exigir dos réplicas contando únicamente con una. |
| **Lectura** | ALL | **0.0%** | **N/A** | **N/A** | Falla por indisponibilidad crítica al demandar tres réplicas activas. |
| **Escritura** | ONE | **100.0%** | **1.08 ms** | 1.94 ms | Disponible; la mutación se escribe en el nodo local y el motor genera pistas diferidas para los nodos desconectados. |
| **Escritura** | QUORUM | **0.0%** | **N/A** | **N/A** | Falla al no completarse la cuota de dos réplicas mínimas. |
| **Escritura** | ALL | **0.0%** | **N/A** | **N/A** | Falla al no encontrarse activas las tres réplicas del clúster. |

El nivel ONE destaca como el único mecanismo capaz de preservar el servicio ante la pérdida crítica de dos tercios de la infraestructura, garantizando disponibilidad ininterrumpida frente a desastres severos.

---

## 7. Resumen de Disponibilidad y Rendimiento

### Tabla Resumen de Tolerancia y Disponibilidad:

| Nodos Vivos | Nodos Caídos | CONSISTENCY ONE | CONSISTENCY QUORUM | CONSISTENCY ALL |
| :---: | :---: | :---: | :---: | :---: |
| **3 de 3 activos** | 0 caídos | **100% Disponible** - 1.36 ms | **100% Disponible** - 2.00 ms | **100% Disponible** - 2.26 ms |
| **2 de 3 activos** | 1 caído | **100% Disponible** - 1.64 ms | **100% Disponible** - 1.92 ms | **0% Inoperable** |
| **1 de 3 activos** | 2 caídos | **100% Disponible** - 1.09 ms | **0% Inoperable** | **0% Inoperable** |

---

## 8. Conclusiones y Recomendaciones de Arquitectura para la Aerolínea

1. **QUORUM como Estándar de Producción:**
   Para transacciones fundamentales relacionadas con la integridad financiera y la venta de pasajes, tales como la generación de registros en manifiesto_vuelo, el control de asientos en asientos_por_clase o la inserción cronológica en historial_pasajero, QUORUM representa la elección idónea indiscutible. Garantiza consistencia fuerte al cumplir la condición matemática y soporta la caída imprevista de un nodo completo sin degradar la experiencia transaccional.

2. **ONE para Consultas de Alto Tráfico y Métricas Agregadas:**
   En reportes consolidados y paneles de visualización como top_vuelos o porcentaje_ocupacion, adoptar CONSISTENCY ONE permite recortar la latencia a cerca de un milisegundo y ampliar sensiblemente la tasa de peticiones atendidas por segundo, tolerando la interrupción de hasta dos nodos simultáneamente.

3. **Inviabilidad de ALL en Entornos de Alta Concurrencia:**
   El nivel ALL neutraliza las virtudes esenciales de una solución distribuida tolerante a fallos, ya que cualquier incidente transitorio en la red o pausas prolongadas en la gestión de memoria interna provocan la suspensión inmediata del servicio para los usuarios finales.

4. **Capacidad de Auto-Recuperación mediante Mensajería Internodal:**
   Al reincorporar los contenedores detenidos mediante el comando de inicio en Docker, el protocolo de comunicación internodal Gossip requirió menos de veinte segundos para sincronizar las réplicas y restituir el clúster a un estado completamente saludable y normal.
