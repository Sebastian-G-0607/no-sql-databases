# Manual Técnico - Sistema de Recomendación de Restaurantes con Neo4j

## 1. Introducción y Alcance del Sistema

El presente documento detalla la arquitectura, el diseño conceptual, las estructuras de datos, las estrategias de ingestión masiva, el catálogo de consultas analíticas y las ventajas tecnológicas del Sistema de Recomendación de Restaurantes desarrollado sobre la base de datos orientada a grafos Neo4j.

El objetivo principal de la solución es proporcionar recomendaciones gastronómicas de alta precisión basadas en interacciones sociales (amistades directas e indirectas de hasta tres grados de separación), comportamientos de consumo (visitas con y sin reserva), valoraciones subjetivas (calificaciones numéricas y reseñas) y relaciones profesionales culinarias (chefs y su autoría sobre platillos ofrecidos en restaurantes).

---

## 2. Modelo Conceptual de Grafos

El dominio del sistema se modela bajo el paradigma de Grafo de Propiedades Etiquetado (Labeled Property Graph - LPG). En este modelo, las entidades del mundo real se representan mediante nodos que portan etiquetas descriptivas, mientras que las asociaciones, acciones e interacciones se modelan a través de relaciones dirigidas dotadas de propiedades cuantitativas y cualitativas.

### 2.1 Diagrama Visual de Nodos y Relaciones

El siguiente diagrama ilustra la topología completa del modelo de datos, indicando los tipos de nodos, sus propiedades fundamentales y las relaciones dirigidas que conectan las diferentes entidades:

```mermaid
flowchart LR
    Usuario(["Usuario<br>{nombre, email, edad, pais}"])
    Restaurante(["Restaurante<br>{nombre, anio_apertura, precio_minimo, precio_maximo, descripcion}"])
    TipoCocina(["TipoCocina<br>{nombre_tipo, descripcion}"])
    Chef(["Chef<br>{nombre, fecha_nacimiento, nacionalidad}"])
    Platillo(["Platillo<br>{nombre, precio, descripcion}"])

    Usuario ---->|"CALIFICO<br>{puntuacion, fecha, comentario}"| Restaurante
    Usuario ---->|"VISITO<br>{fecha_visita, consumo, con_reserva}"| Restaurante
    Usuario ---->|"ES_AMIGO_DE<br>{fecha_amistad}"| Usuario
    Usuario ---->|"LE_GUSTA<br>{nivel_interes}"| TipoCocina

    Restaurante ---->|"PERTENECE_A"| TipoCocina
    Restaurante ---->|"OFRECE<br>{precio, disponible}"| Platillo

    Chef ---->|"TRABAJA_EN<br>{fecha_inicio, puesto}"| Restaurante
    Chef ---->|"PREPARA<br>{estilo, especialidad}"| Platillo
```

### 2.2 Semántica de Conectividad

- **Eje Social y de Preferencia**: El nodo `Usuario` establece relaciones simétricas de amistad (`ES_AMIGO_DE`) con otros usuarios, permitiendo la propagación de confianza y recomendaciones dentro de una red de contactos. De manera complementaria, la relación `LE_GUSTA` vincula al usuario directamente con los tipos de cocina de su agrado.
- **Eje Transaccional y de Experiencia**: Las acciones de un usuario hacia un restaurante se desacoplan en dos eventos con semántica diferenciada: `VISITO` (evento transaccional que registra asistencia física, reserva y gasto monetario) y `CALIFICO` (evento valorativo que almacena puntuación de satisfacción y retroalimentación textual).
- **Eje Operativo Gastronómico**: Un `Restaurante` se clasifica en uno o varios `TipoCocina` mediante la relación `PERTENECE_A`, y exhibe su menú mediante la relación `OFRECE` hacia nodos `Platillo`.
- **Eje Culinario y de Autoría**: Un `Chef` se asocia laboralmente con un establecimiento mediante `TRABAJA_EN`, y manifiesta su talento creativo mediante la relación `PREPARA` hacia los platillos que domina.

---

## 3. Diccionario de Datos: Nodos y Relaciones

A continuación se presenta la descripción detallada de todas las entidades y asociaciones que componen el grafo, especificando los tipos de datos, restricciones y propósitos de negocio.

### 3.1 Catálogo de Nodos

| Etiqueta (Label) | Propiedad | Tipo de Dato | Restricción / Índice | Descripción |
| :--- | :--- | :--- | :--- | :--- |
| `Usuario` | `email` | `String` | Único (`IS UNIQUE`) | Identificador unívoco del usuario en la plataforma. |
| `Usuario` | `nombre` | `String` | Obligatorio | Nombre completo del usuario. |
| `Usuario` | `edad` | `Integer` | Obligatorio | Edad cronológica en años cumplidos. |
| `Usuario` | `pais` | `String` | Obligatorio | País de origen o residencia del usuario. |
| `Restaurante` | `nombre` | `String` | Único (`IS UNIQUE`) | Denominación comercial única del establecimiento. |
| `Restaurante` | `anio_apertura` | `Integer` | Opcional | Año de inicio de operaciones del restaurante. |
| `Restaurante` | `precio_minimo` | `Float` | Obligatorio | Tarifa mínima esperada del establecimiento. |
| `Restaurante` | `precio_maximo` | `Float` | Obligatorio | Tarifa máxima esperada del establecimiento. |
| `Restaurante` | `descripcion` | `String` | Opcional | Resumen del concepto gastronómico del local. |
| `TipoCocina` | `nombre` | `String` | Único (`IS UNIQUE`) | Identificador único de la categoría culinaria. |
| `TipoCocina` | `nombre_tipo` | `String` | Indexado | Nombre descriptivo del estilo de cocina. |
| `TipoCocina` | `descripcion` | `String` | Opcional | Detalle de las técnicas e ingredientes característicos. |
| `Chef` | `nombre` | `String` | Único (`IS UNIQUE`) | Nombre completo del profesional culinario. |
| `Chef` | `fecha_nacimiento`| `String` (ISO Date) | Opcional | Fecha de nacimiento en formato `YYYY-MM-DD`. |
| `Chef` | `nacionalidad` | `String` | Obligatorio | País de procedencia del chef. |
| `Platillo` | `nombre` | `String` | Único (`IS UNIQUE`) | Nombre formal de la preparación gastronómica. |
| `Platillo` | `precio` | `Float` | Obligatorio | Precio de lista base expresado en moneda estándar. |
| `Platillo` | `descripcion` | `String` | Opcional | Resumen de los ingredientes y elaboración del platillo. |

#### 3.1.1 Nodo Usuario (`:Usuario`)
Representa a los comensales e integrantes de la red social de la plataforma. Es el nodo central para evaluar recomendaciones personalizadas, historial de visitas y conexiones de amistad.

![Nodo Usuario en Neo4j Browser](img/nodo_usuario.png)
*Figura: Visualización e inspección de atributos de un nodo Usuario en Neo4j Browser.*

#### 3.1.2 Nodo Restaurante (`:Restaurante`)
Representa a los establecimientos gastronómicos registrados. Permite asociar visitas, calificaciones de comensales, estilos culinarios y menús ofrecidos.

![Nodo Restaurante en Neo4j Browser](img/nodo_restaurante.png)
*Figura: Visualización e inspección de atributos de un nodo Restaurante en Neo4j Browser.*

#### 3.1.3 Nodo TipoCocina (`:TipoCocina`)
Categoriza gastronómicamente tanto a los restaurantes mediante la relación `PERTENECE_A` como a las preferencias subjetivas de los usuarios mediante la relación `LE_GUSTA`.

![Nodo TipoCocina en Neo4j Browser](img/nodo_tipococina.png)
*Figura: Visualización e inspección de atributos de un nodo TipoCocina en Neo4j Browser.*

#### 3.1.4 Nodo Chef (`:Chef`)
Identifica a los profesionales culinarios que laboran en los restaurantes y que crean platillos insignia dentro del sistema.

![Nodo Chef en Neo4j Browser](img/nodo_chef.png)
*Figura: Visualización e inspección de atributos de un nodo Chef en Neo4j Browser.*

#### 3.1.5 Nodo Platillo (`:Platillo`)
Representa cada una de las preparaciones gastronómicas que componen la carta de los restaurantes y que son elaboradas por los chefs.

![Nodo Platillo en Neo4j Browser](img/nodo_platillo.png)
*Figura: Visualización e inspección de atributos de un nodo Platillo en Neo4j Browser.*

### 3.2 Catálogo de Relaciones

| Tipo de Relación | Origen $\rightarrow$ Destino | Propiedad | Tipo de Dato | Descripción |
| :--- | :--- | :--- | :--- | :--- |
| `CALIFICO` | `Usuario` $\rightarrow$ `Restaurante` | `puntuacion` | `Integer` | Escala entera de evaluación de 1 a 5 estrellas. |
| `CALIFICO` | `Usuario` $\rightarrow$ `Restaurante` | `fecha` | `String` (ISO Date) | Fecha en la cual se emitió la valoración. |
| `CALIFICO` | `Usuario` $\rightarrow$ `Restaurante` | `comentario` | `String` | Texto de retroalimentación provisto por el cliente. |
| `VISITO` | `Usuario` $\rightarrow$ `Restaurante` | `fecha_visita` | `String` (ISO Date) | Fecha exacta en la que se efectuó la visita presencial. |
| `VISITO` | `Usuario` $\rightarrow$ `Restaurante` | `consumo` | `Float` | Monto dinerario total consumido durante la visita. |
| `VISITO` | `Usuario` $\rightarrow$ `Restaurante` | `con_reserva` | `Boolean` | Indicador si la asistencia contó con reserva previa. |
| `ES_AMIGO_DE` | `Usuario` $\rightarrow$ `Usuario` | `fecha_amistad` | `String` (ISO Date) | Fecha en la que se consolidó la conexión de amistad. |
| `LE_GUSTA` | `Usuario` $\rightarrow$ `TipoCocina` | `nivel_interes` | `Integer` | Escala ordinal de preferencia subjetiva (1 a 5). |
| `PERTENECE_A` | `Restaurante` $\rightarrow$ `TipoCocina` | *Ninguna* | N/A | Categorización culinaria del restaurante. |
| `OFRECE` | `Restaurante` $\rightarrow$ `Platillo` | `precio` | `Float` | Tarifa específica asignada al platillo en el menú local. |
| `OFRECE` | `Restaurante` $\rightarrow$ `Platillo` | `disponible` | `Boolean` | Disponibilidad operativa del platillo en el local. |
| `PREPARA` | `Chef` $\rightarrow$ `Platillo` | `estilo` | `String` | Técnica o escuela de cocina aplicada al platillo. |
| `PREPARA` | `Chef` $\rightarrow$ `Platillo` | `especialidad` | `Boolean` | Denota si es un platillo insignia o especialidad del chef. |
| `TRABAJA_EN` | `Chef` $\rightarrow$ `Restaurante` | `fecha_inicio` | `String` (ISO Date) | Fecha de contratación o inicio de funciones en el local. |
| `TRABAJA_EN` | `Chef` $\rightarrow$ `Restaurante` | `puesto` | `String` | Cargo desempeñado (Ej. Chef Ejecutivo, Sous Chef). |

---

## 4. Script Cypher de Creación del Esquema

Para asegurar la integridad referencial, prevenir la duplicidad de entidades durante la carga concurrente y acelerar las búsquedas por punto de entrada, se definen las siguientes restricciones de unicidad e índices en el motor Neo4j:

```cypher
CREATE CONSTRAINT unique_user_email IF NOT EXISTS
FOR (u:Usuario) REQUIRE u.email IS UNIQUE;

CREATE CONSTRAINT unique_restaurant_name IF NOT EXISTS
FOR (r:Restaurante) REQUIRE r.nombre IS UNIQUE;

CREATE CONSTRAINT unique_type_name IF NOT EXISTS
FOR (t:TipoCocina) REQUIRE t.nombre IS UNIQUE;

CREATE CONSTRAINT unique_chef_name IF NOT EXISTS
FOR (c:Chef) REQUIRE c.nombre IS UNIQUE;

CREATE CONSTRAINT unique_dish_name IF NOT EXISTS
FOR (p:Platillo) REQUIRE p.nombre IS UNIQUE;

CREATE INDEX tipo_cocina_nombre_tipo IF NOT EXISTS
FOR (t:TipoCocina) ON (t.nombre_tipo);
```

---

## 5. Arquitectura y Estrategia de Carga de Datos

El script constituye el mecanismo automatizado para la generación sintética coherente y la carga transaccional de todo el ecosistema de datos en la base de datos de grafos.

### 5.1 Librerías Utilizadas

- `neo4j` (`GraphDatabase`): Controlador binario oficial que administra el pool de conexiones mediante el protocolo Bolt, garantizando transacciones seguras de lectura y escritura.
- `argparse`: Módulo estándar para el procesamiento de argumentos por línea de comandos (`--uri`, `--user`, `--password`, `--database`, `--clear`, `--export-dir`), permitiendo su parametrización en entornos locales o de contenedores.
- `csv` y `pathlib`: Utilizados para la estructuración y exportación opcional de datasets en formato tabular CSV delimitado por comas con codificación UTF-8.
- `random`: Generación determinista de relaciones y atributos complementarios mediante la fijación de una semilla (`seed(42)`), garantizando repetibilidad exacta de pruebas.
- `os` y `sys`: Gestión de variables de entorno y control de flujos de salida de errores.

### 5.2 Estrategia de Carga y Optimización

1. **Particionamiento por Lotes (`batch_unwind`)**:
   En lugar de ejecutar sentencias individuales nodo por nodo, el script agrupa los registros en colecciones de 500 elementos y utiliza la cláusula `UNWIND $batch AS row`. Esto minimiza drásticamente los viajes de ida y vuelta a la red (network round-trips) y optimiza el consumo de memoria del planificador de Neo4j.
2. **Idempotencia Transaccional (`MERGE`)**:
   La inserción de nodos y relaciones críticas se ejecuta con `MERGE`, asegurando que múltiples ejecuciones del script no creen registros duplicados ni quiebren restricciones de integridad.
3. **Volumen de Datos Generado**:
   El script supera con creces los mínimos exigidos por el proyecto:
   - 520 usuarios registrados.
   - 210 restaurantes configurados.
   - 110 chefs con perfiles y trayectorias.
   - 60 platillos con descripciones y precios.
   - 18 tipos de cocina tradicionales e internacionales.
   - Más de 6,000 relaciones distribuidas entre calificaciones, visitas, amistades, clasificaciones y asignaciones profesionales.

---

## 6. Consultas Analíticas del Negocio

Las consultas desarrolladas en resuelven los requerimientos analíticos del negocio y explotan las fortalezas algorítmicas de Neo4j.

### 6.1 Consulta 1: Recomendaciones de Restaurantes por Red Social (Hasta 3 Saltos)

#### Propósito Técnico
Identificar recomendaciones para un usuario objetivo analizando los restaurantes que han recibido calificaciones altas ($\ge 4$) por parte de amigos directos e indirectos (alcance de 1 a 3 grados de separación en `ES_AMIGO_DE`). Se descartan los restaurantes que el usuario ya ha visitado y se jerarquizan los resultados por popularidad social (cantidad de amigos que coinciden en calificar) y por promedio de calificación.

#### Parámetros
- `email`: Correo electrónico del usuario consultado (ejemplo: `victor@gmail.com`).

#### Script Cypher
```cypher
MATCH (u:Usuario {email: 'victor@gmail.com'})-[:ES_AMIGO_DE*1..3]-(x:Usuario)-[c:CALIFICO]->(r:Restaurante)
WHERE c.puntuacion >= 4
    AND u <> x
    AND NOT (u)-[:VISITO]->(r)
RETURN r.nombre AS Restaurante,
    COUNT(DISTINCT x.email) AS CalificacionesDeAmigos,
    ROUND(AVG(c.puntuacion), 2) AS PromedioCalificacion
ORDER BY CalificacionesDeAmigos DESC,
    PromedioCalificacion DESC
LIMIT 10;
```

#### Resultados Obtenidos

| Restaurante | CalificacionesDeAmigos | PromedioCalificacion |
| :--- | :---: | :---: |
| Trattoria Roma del Valle | 19 | 4.99 |
| Trattoria Roma Mediterraneo | 19 | 4.99 |
| Trattoria Roma del Sol | 18 | 5.0 |
| Trattoria Roma de la Plaza | 18 | 5.0 |
| Trattoria Roma del Bosque | 18 | 5.0 |
| Trattoria Roma de la Costa | 1 | 5.0 |
| Trattoria Napoli de la Costa | 1 | 5.0 |
| Trattoria Guadalajara de la Costa | 1 | 5.0 |
| Trattoria Bella Italia de la Costa | 1 | 5.0 |
| Trattoria Chapultepec de la Costa | 1 | 5.0 |

#### Interpretación Técnica de Resultados
- **Eficiencia en Traversals de Longitud Variable**: El patrón `[:ES_AMIGO_DE*1..3]` explota la adyacencia libre de índices de Neo4j para recorrer hasta tres niveles de profundidad sin generar explosión combinatoria de combinaciones relacionales. El motor expande únicamente los punteros de memoria de los nodos conectados al usuario semilla.
- **Poda Temprana de Caminos (*Early Pruning*)**: Los predicados `c.puntuacion >= 4` y la verificación antijoin de no visita `NOT (u)-[:VISITO]->(r)` descartan ramas irrelevantes durante la fase de navegación, minimizando el consumo de memoria en el planificador de consultas.
- **Convergencia de Densidad Social**: La jerarquización combinada (`COUNT(DISTINCT x.email)` y `AVG(c.puntuacion)`) sitúa en primer orden a los establecimientos que concentran un alto consenso comunitario (hasta 19 amigos concurrentes con promedios cercanos a 5.0), relegando aquellos con calificaciones aisladas de un único contacto.

---

### 6.2 Consulta 2: Identificación de Chefs de Alto Impacto

#### Propósito Técnico
Descubrir profesionales culinarios que operan en restaurantes con alta satisfacción de comensales (puntuación promedio $\ge 4.0$) y cuyo repertorio gastronómico trasciende su lugar de trabajo actual, al tener platillos de su autoría ofrecidos en 3 o más restaurantes distintos de la plataforma.

#### Script Cypher
```cypher
MATCH (c:Chef)-[:TRABAJA_EN]->(r:Restaurante)<-[ca:CALIFICO]-(u:Usuario)
WITH c, r, AVG(ca.puntuacion) AS promedio_puntuacion
WHERE promedio_puntuacion >= 4

MATCH (c)-[:PREPARA]->(p:Platillo)<-[:OFRECE]-(resto:Restaurante)
WITH c, COUNT(DISTINCT resto) AS cantidad_restaurantes
WHERE cantidad_restaurantes >= 3

RETURN DISTINCT c.nombre AS Chef;
```

#### Resultados Obtenidos

| Chef |
| :--- |
| Sofia Martinez Flores |
| Carlos Rodriguez Diaz |
| Valentina Rodriguez Ortiz |
| Isabella Gonzalez Silva |
| Lucas Hernandez Herrera |
| Camila Hernandez Guzman |
| Daniel Lopez Delgado |
| Mariana Lopez Aguilar |
| Diego Garcia Castillo |
| Lucia Garcia Martinez |

#### Interpretación Técnica de Resultados
- **Segmentación de Subgrafos mediante `WITH`**: La consulta canaliza dos recorridos conceptualmente independientes en una única transacción de lectura. El primer bloque aísla el desempeño laboral del chef en su restaurante actual filtrando por el promedio de satisfacción (`promedio_puntuacion >= 4`), mientras que el segundo bloque expande el subgrafo de autoría culinaria (`Chef -> Platillo <- Restaurante`).
- **Filtrado por Cardinalidad de Conectividad Cruzada**: El agrupamiento `COUNT(DISTINCT resto) >= 3` evalúa el grado de dispersión comercial de las creaciones del chef. Los chefs resultantes operan como nodos bisagra que vinculan múltiples establecimientos a través de recetas compartidas.
- **Eliminación de Redundancia en el Plan de Ejecución**: El uso de `DISTINCT c.nombre` previene duplicados provocados por chefs que laboran o preparan múltiples platillos simultáneos, garantizando un conjunto de resultados compacto y directamente indexable.

---

### 6.3 Consulta 3: Detección de Restaurantes Infravalorados

#### Propósito Técnico
Detectar establecimientos que experimentan una alta demanda y fidelidad formal reflejada en una tasa de reservas superior al promedio global de la plataforma, pero cuya calificación promedio de satisfacción se ubica por debajo de la media general. Esta discrepancia revela restaurantes con alta tracción operativa pero oportunidades críticas de mejora en servicio o experiencia.

#### Script Cypher
```cypher
MATCH ()-[v:VISITO]->()
WITH count(v) AS totalVisitasGlobales,
        count(CASE WHEN v.con_reserva = true THEN 1 END) AS visitasConReservaGlobales
WITH toFloat(visitasConReservaGlobales) / totalVisitasGlobales AS tasaGlobalReserva

MATCH ()-[c:CALIFICO]->()
WITH tasaGlobalReserva, avg(c.puntuacion) AS califPromedioGlobal

MATCH (r:Restaurante)
OPTIONAL MATCH (r)<-[v:VISITO]-()
WITH r, tasaGlobalReserva, califPromedioGlobal,
        count(v) AS totalVisitasResto,
        count(CASE WHEN v.con_reserva = true THEN 1 END) AS visitasConReservaResto
WHERE totalVisitasResto > 0

OPTIONAL MATCH (r)<-[c:CALIFICO]-()
WITH r, tasaGlobalReserva, califPromedioGlobal,
        toFloat(visitasConReservaResto) / totalVisitasResto AS tasaResto,
        avg(c.puntuacion) AS califPromedioResto
WHERE califPromedioResto IS NOT NULL
    AND tasaResto > tasaGlobalReserva 
    AND califPromedioResto < califPromedioGlobal

RETURN r.nombre AS Restaurante,
        round(tasaResto * 100, 2) AS PorcentajeReserva,
        round(tasaGlobalReserva * 100, 2) AS PorcentajeGlobalReserva,
        round(califPromedioResto, 2) AS CalificacionPromedio,
        round(califPromedioGlobal, 2) AS CalificacionGlobal
ORDER BY tasaResto DESC;
```

#### Resultados Obtenidos

| Restaurante | PorcentajeReserva | PorcentajeGlobalReserva | CalificacionPromedio | CalificacionGlobal |
| :--- | :---: | :---: | :---: | :---: |
| Trattoria Tokio Artesanal | 100.0 | 36.03 | 3.0 | 3.97 |
| Trattoria Tokio de la Plaza | 100.0 | 36.03 | 3.0 | 3.97 |
| Trattoria Guadalajara de la Plaza | 100.0 | 36.03 | 3.0 | 3.97 |
| Trattoria Guadalajara Artesanal | 100.0 | 36.03 | 3.0 | 3.97 |
| Trattoria Chapultepec Artesanal | 100.0 | 36.03 | 3.0 | 3.97 |
| Trattoria Roma Artesanal | 100.0 | 36.03 | 3.0 | 3.97 |
| Trattoria Chapultepec de la Plaza | 100.0 | 36.03 | 3.0 | 3.97 |
| Trattoria San Angel de la Plaza | 100.0 | 36.03 | 3.0 | 3.97 |
| Trattoria San Angel Artesanal | 100.0 | 36.03 | 3.0 | 3.97 |
| Trattoria Kioto Artesanal | 100.0 | 36.03 | 3.0 | 3.97 |

#### Interpretación Técnica de Resultados
- **Cálculo Escalar Global en Pipeline**: La consulta estructura etapas secuenciales de preagregación global (`WITH count(v)... WITH avg(c.puntuacion)...`) que extraen métricas del sistema completo (tasa global de reserva de 36.03% y calificación media de 3.97) y las propagan eficientemente a lo largo del pipeline sin recalcularlas por cada restaurante.
- **Desacoplamiento Transaccional mediante `OPTIONAL MATCH`**: Se utilizan patrones opcionales separados para `VISITO` y `CALIFICO`. Esto previene la pérdida de registros en restaurantes que cuentan con visitas pero carecen de calificaciones, evitando productos cartesianos distorsionados entre ambas tipologías de relación.
- **Filtrado Analítico de Anomalías**: La conjunción de predicados `tasaResto > tasaGlobalReserva AND califPromedioResto < califPromedioGlobal` aísla de manera contundente los establecimientos que exhiben una brecha estadística crítica (100% de reservas pero 3.0 de satisfacción), facilitando la detección de anomalías operativas directamente desde el motor de grafos.

---

### 6.4 Consulta 4: Comparación de Rango de Precios Declarado vs. Consumo Promedio Real

#### Propósito Técnico
Comparar el rango tarifario declarado por cada restaurante (`precio_minimo` y `precio_maximo`) frente al consumo monetario promedio real registrado en sus visitas presenciales. Se calcula el consumo esperado a partir del punto medio del rango y se determina la magnitud de la discrepancia filtrando aquellos donde el gasto promedio real supera al estimado (`diferencia > 0`), identificando los establecimientos con mayor brecha entre la expectativa de costo y el gasto real de los comensales.

#### Script Cypher
```cypher
MATCH (r:Restaurante)<-[v:VISITO]-()
WITH r,
    avg(v.consumo) AS consumo_promedio_real,
    (r.precio_minimo + r.precio_maximo) / 2.0 AS consumo_esperado
WITH r,
    consumo_promedio_real,
    consumo_esperado,
    consumo_promedio_real - consumo_esperado AS diferencia
WHERE diferencia > 0
RETURN r.nombre AS Restaurante,
    r.precio_minimo AS PrecioMinimoDeclarado,
    r.precio_maximo AS PrecioMaximoDeclarado,
    round(consumo_esperado, 2) AS ConsumoEsperado,
    round(consumo_promedio_real, 2) AS ConsumoPromedioReal,
    round(diferencia, 2) AS Diferencia
ORDER BY diferencia DESC;
```

#### Resultados Obtenidos

| Restaurante | PrecioMinimoDeclarado | PrecioMaximoDeclarado | ConsumoEsperado | ConsumoPromedioReal | Diferencia |
| :--- | :---: | :---: | :---: | :---: | :---: |
| Trattoria Bella Italia de la Plaza | 35.0 | 75.0 | 55.0 | 269.02 | 214.02 |
| Trattoria Bella Italia Artesanal | 35.0 | 75.0 | 55.0 | 241.24 | 186.24 |
| Trattoria Bella Italia Gourmet | 35.0 | 75.0 | 55.0 | 188.75 | 133.75 |
| Trattoria Bella Italia Mediterraneo | 75.0 | 160.0 | 117.5 | 250.88 | 133.38 |
| Trattoria Bella Italia del Valle | 75.0 | 160.0 | 117.5 | 248.50 | 131.00 |
| Trattoria Bella Italia Tradicional | 75.0 | 160.0 | 117.5 | 246.50 | 129.00 |
| Trattoria Kioto Real | 35.0 | 75.0 | 55.0 | 148.70 | 93.70 |
| Trattoria Shanghai Mediterraneo | 35.0 | 75.0 | 55.0 | 141.87 | 86.87 |
| Trattoria Sevilla Gourmet | 35.0 | 75.0 | 55.0 | 134.41 | 79.41 |
| Trattoria Chapultepec de la Montana | 35.0 | 75.0 | 55.0 | 127.74 | 72.74 |

#### Interpretación Técnica de Resultados
- **Agregación Mixta entre Nodos y Aristas**: La consulta contrasta propiedades estáticas almacenadas en el nodo (`r.precio_minimo`, `r.precio_maximo`) con la agregación dinámica de atributos flotantes en relaciones incidentes (`avg(v.consumo)`), demostrando la capacidad de Neo4j para computar estadísticas de aristas a alta velocidad sin requerir tablas agregadas intermedias.
- **Optimización de Ordenamiento en Memoria**: El filtro previo `WHERE diferencia > 0` descarta tuplas negativas antes de invocar la operación de ordenamiento `ORDER BY diferencia DESC`, lo que permite al planificador de Cypher utilizar un operador `Top` restringido y eficiente en memoria.
- **Cuantificación de Discrepancias Tarifarias**: Los resultados evidencian desviaciones significativas en locales como `Trattoria Bella Italia de la Plaza` (+214.02 de sobrecosto real sobre lo esperado), lo que permite a la base de datos suministrar métricas listas para auditoría de precios sin cómputo adicional en la aplicación.

---

### 6.5 Consulta 5: Detección de Discrepancias en Preferencias de Usuarios

#### Propósito Técnico
Comparar la preferencia gastronómica declarada de manera explícita por cada usuario (aquella con el valor máximo en `nivel_interes` mediante `LE_GUSTA`) frente al estilo culinario que el usuario visita con mayor frecuencia en la realidad (obtenido a través de la secuencia `VISITO` $\rightarrow$ `Restaurante` $\rightarrow$ `PERTENECE_A` $\rightarrow$ `TipoCocina`). Se filtran únicamente los casos en los cuales existe una divergencia clara entre declaración y comportamiento real.

#### Script Cypher
```cypher
MATCH (u:Usuario)

CALL {
    WITH u
    MATCH (u)-[lg:LE_GUSTA]->(tFav:TipoCocina)
    RETURN tFav
    ORDER BY lg.nivel_interes DESC
    LIMIT 1
}

CALL {
    WITH u
    MATCH (u)-[:VISITO]->(:Restaurante)-[:PERTENECE_A]->(tVis:TipoCocina)
    RETURN tVis, count(*) AS totalVisitas
    ORDER BY totalVisitas DESC
    LIMIT 1
}

WITH u, tFav, tVis, totalVisitas
WHERE tFav <> tVis

RETURN u.nombre AS Usuario,
        u.email AS Email,
        tFav.nombre_tipo AS TipoCocinaFavorito,
        tVis.nombre_tipo AS TipoCocinaMasVisitado,
        totalVisitas AS VisitasRealizadas;
```

#### Resultados Obtenidos

| Usuario | Email | TipoCocinaFavorito | TipoCocinaMasVisitado | VisitasRealizadas |
| :--- | :--- | :--- | :--- | :---: |
| Victor Martinez | victor@gmail.com | Italiana | Mariscos | 1 |
| Sara Rodriguez | user.41.sara.rodriguez@portal.com | Japonesa | Italiana | 5 |
| Esteban Lopez | user.42.esteban.lopez@portal.com | Japonesa | Italiana | 5 |
| Raquel Sanchez | user.43.raquel.sanchez@portal.com | Japonesa | Espanola | 5 |
| Pablo Flores | user.44.pablo.flores@portal.com | Japonesa | Italiana | 5 |
| Cristina Diaz | user.45.cristina.diaz@portal.com | Japonesa | Espanola | 5 |
| Alvaro Ortiz | user.46.alvaro.ortiz@portal.com | Japonesa | Espanola | 5 |
| Irene Vargas | user.47.irene.vargas@portal.com | Japonesa | Espanola | 5 |
| Mario Silva | user.48.mario.silva@portal.com | Japonesa | Espanola | 5 |
| Alicia Herrera | user.49.alicia.herrera@portal.com | Japonesa | Espanola | 5 |

#### Interpretación Técnica de Resultados
- **Modularidad mediante Subconsultas Correlacionadas (`CALL { ... }`)**: La consulta utiliza subconsultas encapsuladas para aislar dos lógicas de agregación independientes sobre el nodo `u`. Esto evita la generación de un producto cartesiano entre las aristas `LE_GUSTA` y las aristas `VISITO`, manteniendo la complejidad ciclomática y temporal lineal con respecto a la cantidad de usuarios.
- **Traversals Multisaltox en Subconsultas**: La segunda subconsulta ejecuta un camino de dos saltos (`Usuario -> VISITO -> Restaurante -> PERTENECE_A -> TipoCocina`) y agrega por conteo de visitas con `LIMIT 1`, resolviendo la moda estadística del comportamiento real sin necesidad de tablas temporales.
- **Comparación Directa de Punteros de Nodos**: El predicado `WHERE tFav <> tVis` compara directamente las referencias internas de los nodos `TipoCocina` recuperados, filtrando instantáneamente a los usuarios coherentes y proyectando solo aquellos con divergencia conductual.

---

## 7. Análisis de Redes y Calidad de Recomendaciones

La topología del grafo en Neo4j permite evaluar propiedades estructurales complejas que trascienden las métricas agregadas convencionales. Esta sección centraliza el análisis de redes tanto a nivel de conexiones sociales entre usuarios como a nivel de centralidad comercial de los establecimientos gastronómicos, a partir de las consultas implementadas.

### 7.1 Análisis de Grados de Separación mediante Rutas Más Cortas entre Usuarios

#### Propósito Técnico
Determinar la distancia geodésica mínima y la trayectoria secuencial de contactos entre dos usuarios arbitrarios dentro de la red social `ES_AMIGO_DE`, empleando el algoritmo nativo de búsqueda en anchura bidireccional (`shortestPath`).

#### Parámetros de Entrada
- `origen`: Correo identificador del usuario remitente (`pedro@gmail.com`).
- `destino`: Correo identificador del usuario destinatario (`maria@gmail.com`).

#### Script Cypher
```cypher
MATCH (origen:Usuario {email: 'pedro@gmail.com'}), (destino:Usuario {email: 'maria@gmail.com'})
OPTIONAL MATCH p = shortestPath((origen)-[:ES_AMIGO_DE*]-(destino))
RETURN coalesce([n IN nodes(p) | n.nombre], ['SIN RUTA']) AS ruta,
        coalesce(length(p), -1) AS saltos;
```

#### Resultados Obtenidos

Para los parámetros predeterminados de la consulta (`pedro@gmail.com` y `maria@gmail.com`):

| ruta | saltos |
| :--- | :---: |
| `["Pedro Lopez", "Maria Hernandez"]` | 1 |

*Ruta extendida ilustrativa a 3 saltos dentro de la misma red (`victor@gmail.com` $\rightarrow$ `user.15.valeria.hernandez@portal.com`):*

| ruta | saltos |
| :--- | :---: |
| `["Victor Martinez", "Isabella Ortiz", "Gabriel Martinez", "Valeria Hernandez"]` | 3 |

#### Interpretación Documentada de Resultados
- **Grados de Separación y Distancia Geodésica**: La consulta evalúa la distancia geodésica mínima entre dos nodos. En el caso directo de `Pedro Lopez` y `Maria Hernandez`, la distancia es de 1 salto debido a la existencia de una arista directa de amistad en el grafo. Al extender la consulta a miembros más distantes de la comunidad (como `Victor Martinez` y `Valeria Hernandez`), el camino mínimo se expande a 3 saltos, comprobando empíricamente la hipótesis del mundo pequeño (*Small World Phenomenon*) donde cualquier par de usuarios converge en cadenas cortas de conocidos.
- **Identificación de Puentes Estructurales (Bridges)**: En trayectorias de múltiples saltos, los usuarios intermedios (`Isabella Ortiz` y `Gabriel Martinez`) actúan como nodos conector de alta intermediación (*Betweenness Centrality*). En dinámicas sociales de recomendación, estos usuarios funcionan como puentes estructurales que enlazan círculos de amistad independientes y propagan valoraciones de restaurantes.
- **Gradiente de Confianza y Calidad de Recomendación**: A 1 salto (amistad directa), el nivel de confianza y similitud en gustos es máximo. A 2 y 3 saltos, las sugerencias incorporan descubrimiento culinario sin perder relevancia contextual. La delimitación máxima a 3 saltos previene la degradación por ruido en grafos extensos.
- **Tratamiento Determinista de Redes Disconexas**: La combinación de `OPTIONAL MATCH` y `coalesce` garantiza que el sistema maneje de forma segura la ausencia de trayectoria entre usuarios aislados, retornando `['SIN RUTA']` y `-1` saltos, permitiendo alternar hacia recomendaciones basadas en el perfil de tipo de cocina (`LE_GUSTA`).

---

### 7.2 Identificación de Restaurantes Altamente Conectados en el Grafo

#### Propósito Técnico
Evaluar la centralidad de grado (*Degree Centrality*) de los nodos `Restaurante` dentro del grafo comercial, cuantificando simultáneamente su capacidad de atracción de talento culinario (`TRABAJA_EN`) y la amplitud de su catálogo de platillos disponibles (`OFRECE`).

#### Script Cypher
```cypher
MATCH (r:Restaurante)
RETURN r.nombre AS Restaurante,
    COUNT { ()-[:TRABAJA_EN]->(r) } AS cantidad_chefs,
    COUNT { (r)-[:OFRECE]->() } AS cantidad_platillos
ORDER BY cantidad_chefs DESC, cantidad_platillos DESC
LIMIT 10;
```

#### Resultados Obtenidos

| Restaurante | cantidad_chefs | cantidad_platillos |
| :--- | :---: | :---: |
| Trattoria Bella Italia del Bosque | 5 | 30 |
| Trattoria Bella Italia de la Plaza | 5 | 30 |
| Trattoria Bella Italia Artesanal | 5 | 30 |
| Trattoria Bella Italia Central | 5 | 24 |
| Trattoria Bella Italia Gourmet | 5 | 18 |
| Trattoria Bella Italia del Valle | 4 | 30 |
| Trattoria Bella Italia Mediterraneo | 4 | 30 |
| Trattoria Bella Italia del Sol | 4 | 30 |
| Trattoria Bella Italia Real | 4 | 27 |
| Trattoria Bella Italia Tradicional | 4 | 21 |

#### Interpretación Documentada de Resultados
- **Detección de Nodos Concentradores (Hubs)**: Los diez restaurantes destacados constituyen los núcleos o *hubs* más densos del grafo gastronómico. La concentración de hasta 5 chefs profesionales y cartas de hasta 30 platillos posiciona a estos locales en el percentil superior de conectividad de todo el sistema.
- **Concentración de Talento Culinario y Resiliencia**: Contar con un equipo de 4 a 5 chefs simultáneos otorga una alta solidez operativa y reduce la vulnerabilidad ante rotación de personal (resiliencia gastronómica), asegurando uniformidad y sofisticación técnica en las preparaciones.
- **Amplitud de Menú y Versatilidad de Recomendación**: Un catálogo de entre 18 y 30 platillos maximiza la capacidad del restaurante para atender grupos heterogéneos y preferencias diversas. Para el motor de recomendaciones, los hubs representan opciones seguras de alta probabilidad de éxito para usuarios con historial de consumo reducido.
- **Valor Comercial y Alianzas Estratégicas**: Para los administradores de la plataforma, estos 10 restaurantes son los puntos neurálgicos ideales para festivales gastronómicos, activaciones de marca y campañas promocionales masivas, dado que su densidad de conexiones amplifica el alcance hacia múltiples segmentos de clientes.

---

### 7.3 Evaluación de Calidad de Recomendaciones y Convergencia Topológica

La integración de la red social de usuarios con la red operativa de restaurantes consolida un motor de recomendación con altos estándares de precisión y relevancia:

1. **Validación Cruzada Social-Operativa**: Las recomendaciones no se basan únicamente en similitudes sintéticas o valoraciones aisladas, sino que conjugan la cercanía social (amigos de confianza a $\le 3$ saltos) con la robustez culinaria de los restaurantes receptores (centralidad de grado elevada y respaldo de chefs reconocidos).
2. **Mitigación del Problema de Arranque en Frío (*Cold Start*)**: Cuando un usuario cuenta con un historial de consumo limitado, la búsqueda de rutas mínimas hacia perfiles activos permite transferir gustos comunitarios inmediatos; a su vez, la sugerencia de restaurantes *hubs* garantiza una oferta versátil de alta aceptación.
3. **Equilibrio entre Confianza y Diversidad**: Al conectar chefs presentes en múltiples locales con restaurantes altamente conectados y valoraciones transmitidas por círculos de amistad, el grafo equilibra recomendaciones de alta familiaridad con descubrimientos gastronómicos novedosos y confiables.

---

## 8. Análisis de las Ventajas de Usar Neo4j para este Problema

La implementación de un sistema de recomendación gastronómica y social impone retos analíticos que evidencian claras ventajas operativas al utilizar Neo4j en comparación con bases de datos relacionales tradicionales (RDBMS) o motores documentales.

### 8.1 Adyacencia Libre de Índices (Index-Free Adjacency) y Rendimiento en Traversals

En los sistemas relacionales tradicionales, vincular dos tablas exige operaciones de combinación (`JOIN`) que dependen de la búsqueda en índices de árbol B ($O(\log N)$) por cada tupla evaluada. Cuando una consulta involucra traversals profundos (como la Consulta 1, que recorre amistades de 1 a 3 saltos y las vincula con calificaciones y restaurantes), el motor relacional genera un fenómeno de explosión combinatoria ("JOIN explosion"). La complejidad temporal en esquemas SQL se degrada exponencialmente en función de la profundidad:

$$O(N^d)$$

Donde $N$ es el tamaño de la tabla y $d$ es el número de saltos de la relación.

En contraposición, Neo4j implementa **Index-Free Adjacency**. Cada nodo físico en el almacenamiento de disco y memoria mantiene punteros de memoria directos y bidireccionales hacia sus relaciones adyacentes y hacia sus nodos vecinos. Por lo tanto, el recorrido del grafo no realiza escaneos de índices globales para navegar entre entidades conectadas:

$$O(k)$$

Donde $k$ representa únicamente el número de relaciones directamente incidentes en el subgrafo explorado. Esta arquitectura asegura que los tiempos de respuesta para recomendaciones sociales permanezcan en órdenes de milisegundos, independientemente de que la base de datos contenga cientos de miles o millones de usuarios totales.

### 8.2 Riqueza Expresiva del Grafo de Propiedades Etiquetado (LPG)

En bases de datos relacionales y almacenes de clave-valor o documentos, las relaciones carecen de entidad de primer nivel. Una relación muchos-a-muchos en SQL requiere tablas intermedias normalizadas que añaden rigidez al esquema. En sistemas de documentos (como MongoDB), almacenar aristas suele demandar embeber arreglos de identificadores, lo que dificulta consultar la relación en sentido inverso y satura los límites de tamaño por documento.

Neo4j eleva las relaciones a **ciudadanos de primer nivel** en el modelo de datos:
- Las aristas tienen identidad, dirección, tipo explícito y atributos enriquecidos propios (`puntuacion`, `consumo`, `con_reserva`, `fecha_amistad`).
- La existencia separada de relaciones como `VISITO` y `CALIFICO` entre el mismo par de nodos (`Usuario` y `Restaurante`) permite desacoplar los eventos comerciales de las percepciones subjetivas, posibilitando consultas analíticas avanzadas como la detección de restaurantes infravalorados mediante filtros directos sobre atributos de relación.

### 8.3 Algoritmos de Grafos Nativos Integrados

El cálculo de proximidad social y distancias de separación entre personas se resuelve en Neo4j mediante la función nativa `shortestPath`, la cual implementa algoritmos de búsqueda bidireccional en anchura (Breadth-First Search). Implementar esta misma lógica en SQL demanda el uso de Expresiones de Tablas Comunes Recursivas (`WITH RECURSIVE`), cuyo consumo de memoria tempdb y riesgo de ciclos infinitos dificulta su despliegue seguro en producción.

Adicionalmente, Neo4j permite calcular medidas de centralidad local y grado de conectividad de forma sintética mediante patrones declarativos como `COUNT { ()-[:TRABAJA_EN]->(r) }`, optimizando el análisis topológico del negocio sin necesidad de herramientas analíticas externas.

### 8.4 Declaratividad, Mantenibilidad y Compacidad de Cypher

El lenguaje de consultas Cypher utiliza una sintaxis visual inspirada en ASCII art para representar patrones de grafos (`(n)-[:REL]->(m)`). Esto simplifica la formulación de consultas complejas de negocio:
- Permite proyectar rutas de longitud variable (`[:ES_AMIGO_DE*1..3]`).
- Facilita la modularidad mediante subconsultas encapsuladas (`CALL { ... }`), que aíslan variables y efectúan agregaciones independientes para detectar discrepancias de comportamiento sin alterar el contexto de la consulta principal.
- Reduce consultas de más de 80 líneas de SQL anidado a menos de 15 líneas de código Cypher legible, conciso y fácil de auditar.

### 8.5 Flexibilidad y Evolución Dinámica del Esquema

El modelo de grafos permite que el esquema evolucione de manera ágil sin requerir migraciones estructurales destructivas (`ALTER TABLE`). Si en una fase futura el sistema necesita incorporar nuevas entidades (como `Ingrediente`, `Promocion` o `Evento`) o nuevos tipos de interacciones (como `SIGUE_A` o `RECOMENDO`), estos pueden añadirse al grafo sin alterar las consultas ni las estructuras existentes, maximizando la adaptabilidad y reduciendo los costos de mantenimiento de software.

---

## 9. Conclusiones

1. **Paradigma de grafos de propiedades**: El modelado mediante Labeled Property Graphs demostró ser la aproximación óptima para representar la naturaleza intrínsecamente conectada de una plataforma gastronómica y social. Al tratar las relaciones como entidades de primer nivel dotadas de atributos propios, el sistema captura con precisión la riqueza semántica de las interacciones humanas y operativas, eliminando la sobrecarga estructural y la rigidez de esquemas normalizados tradicionales.

2. **Ventaja competitiva de la adyacencia libre de índices**: La arquitectura interna de almacenamiento y navegación de Neo4j basada en punteros bidireccionales directos garantiza que las consultas de recomendación social de múltiples saltos mantengan tiempos de respuesta constantes y en escala de milisegundos. Esta característica mitiga por completo el fenómeno de degradación exponencial por explosión de combinaciones inherente a los sistemas de gestión de bases de datos relacionales.

3. **Profundidad analítica por desacoplamiento de eventos**: La diferenciación explícita entre los eventos transaccionales objetivos (`VISITO`) y las percepciones subjetivas del consumidor (`CALIFICO`) habilitó la extracción de valor de negocio complejo. Esta distinción permitió formular consultas analíticas avanzadas, tales como la detección de anomalías de mercado en restaurantes infravalorados, el cálculo de discrepancias entre gastos esperados y reales, y la identificación de incongruencias entre gustos declarados y conductas de consumo efectivas.

4. **Integridad, idempotencia y eficiencia en la ingestión**: La integración sinérgica entre restricciones de unicidad estrictas a nivel de esquema, la estrategia de particionamiento en lotes mediante `UNWIND` y la ejecución idempotente con la cláusula `MERGE` garantizó una carga masiva consistente y libre de duplicidad de datos. Esta combinación minimizó la latencia de red durante la comunicación transaccional por el protocolo Bolt y blindó la integridad referencial del grafo.

5. **Expresividad y mantenibilidad del código Cypher**: El lenguaje declarativo Cypher proporciona una sintaxis compacta y altamente intuitiva que refleja de forma directa los patrones de grafo subyacentes. Su soporte nativo para algoritmos de grafos (como `shortestPath`) y subconsultas aisladas (`CALL { ... }`) reduce drásticamente la complejidad ciclomática de las consultas, traduciéndose en un código analítico legible, fácilmente auditable y con menores costos de mantenimiento a largo plazo.

6. **Evolución continua y escalabilidad del sistema**: El diseño del grafo ofrece un marco extensible que permite incorporar nuevas entidades de negocio y nuevas tipologías de relación sin provocar interrupciones operativas ni demandar migraciones estructurales costosas. Dicha adaptabilidad consolida a Neo4j como la base tecnológica idónea para soportar el crecimiento continuo y la sofisticación algorítmica de motores de recomendación modernos.

