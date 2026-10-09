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

El script [cargar_datos.py](file:///home/sebastian_g/Documents/SEGUNDO_SEMESTRE_2026/Bases2/Lab/Proyectos/Proyectos/BD2_2S26_Proyectos_202300694/SegundoProyecto/Src/cargar_datos.py) constituye el mecanismo automatizado para la generación sintética coherente y la carga transaccional de todo el ecosistema de datos en la base de datos de grafos.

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

## 6. Documentación de Consultas Implementadas

Las consultas desarrolladas en [Queries.cypher](file:///home/sebastian_g/Documents/SEGUNDO_SEMESTRE_2026/Bases2/Lab/Proyectos/Proyectos/BD2_2S26_Proyectos_202300694/SegundoProyecto/Src/Queries.cypher) resuelven los requerimientos analíticos del negocio y explotan las fortalezas algorítmicas de Neo4j.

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

#### Ejemplo de Resultados

| Restaurante | CalificacionesDeAmigos | PromedioCalificacion |
| :--- | :---: | :---: |
| Trattoria San Angel Gourmet | 18 | 5.0 |
| Trattoria Chapultepec Tradicional | 18 | 5.0 |
| Trattoria Guadalajara Central | 18 | 5.0 |
| Trattoria Tokio Real | 18 | 5.0 |
| Trattoria Kioto Artesanal | 18 | 5.0 |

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

#### Ejemplo de Resultados

| Chef |
| :--- |
| Alejandro Martinez Gomez |
| Sofia Rodriguez Diaz |
| Carlos Gonzalez Reyes |
| Valentina Hernandez Morales |
| Mateo Lopez Ortiz |
| Isabella Garcia Gutierrez |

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

#### Ejemplo de Resultados

| Restaurante | PorcentajeReserva | PorcentajeGlobalReserva | CalificacionPromedio | CalificacionGlobal |
| :--- | :---: | :---: | :---: | :---: |
| Ristorante Roma Real | 93.33 | 34.82 | 2.50 | 3.86 |
| Ristorante Napoli Artesanal | 93.33 | 34.82 | 2.50 | 3.86 |
| Ristorante San Angel del Valle | 93.33 | 34.82 | 2.50 | 3.86 |
| Ristorante Chapultepec del Bosque | 93.33 | 34.82 | 2.50 | 3.86 |
| Ristorante Guadalajara del Sol | 93.33 | 34.82 | 2.50 | 3.86 |

---

### 6.4 Consulta 4: Comparación de Rango de Precios Declarado vs. Consumo Promedio Real

#### Propósito Técnico
Comparar el rango tarifario declarado por cada restaurante (`precio_minimo` y `precio_maximo`) frente al consumo monetario promedio real registrado en sus visitas presenciales. Se calcula el consumo esperado a partir del punto medio del rango y se determina la magnitud de la discrepancia mediante el valor absoluto de la diferencia, identificando los establecimientos con mayor brecha entre la expectativa de costo y el gasto real de los comensales.

#### Script Cypher
```cypher
MATCH (r:Restaurante)<-[v:VISITO]-()
WITH r,
     avg(v.consumo) AS consumo_promedio_real,
     (r.precio_minimo + r.precio_maximo) / 2.0 AS consumo_esperado
WITH r,
     consumo_promedio_real,
     consumo_esperado,
     abs(consumo_promedio_real - consumo_esperado) AS diferencia
RETURN r.nombre AS Restaurante,
       r.precio_minimo AS PrecioMinimoDeclarado,
       r.precio_maximo AS PrecioMaximoDeclarado,
       round(consumo_esperado, 2) AS ConsumoEsperado,
       round(consumo_promedio_real, 2) AS ConsumoPromedioReal,
       round(diferencia, 2) AS Diferencia
ORDER BY diferencia DESC;
```

#### Ejemplo de Resultados

| Restaurante | PrecioMinimoDeclarado | PrecioMaximoDeclarado | ConsumoEsperado | ConsumoPromedioReal | Diferencia |
| :--- | :---: | :---: | :---: | :---: | :---: |
| Trattoria San Angel Gourmet | 320.0 | 650.0 | 485.0 | 545.20 | 60.20 |
| Bistro Chapultepec Central | 160.0 | 320.0 | 240.0 | 185.40 | 54.60 |
| Osteria del Sol Imperial | 75.0 | 160.0 | 117.5 | 168.30 | 50.80 |
| Cantina Guadalajara Tradicional | 35.0 | 75.0 | 55.0 | 98.40 | 43.40 |
| Taqueria Monterrey de la Costa | 35.0 | 75.0 | 55.0 | 95.10 | 40.10 |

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

#### Ejemplo de Resultados

| Usuario | Email | TipoCocinaFavorito | TipoCocinaMasVisitado | VisitasRealizadas |
| :--- | :--- | :--- | :--- | :---: |
| Sara Martinez Salazar | user.41.sara.salazar@portal.com | Japonesa | Italiana | 5 |
| Esteban Rodriguez Guzman | user.42.esteban.guzman@portal.com | Japonesa | Italiana | 5 |
| Raquel Gonzalez Paredes | user.43.raquel.paredes@portal.com | Japonesa | Italiana | 5 |
| Pablo Hernandez Navarro | user.44.pablo.navarro@portal.com | Japonesa | Italiana | 5 |
| Cristina Lopez Delgado | user.45.cristina.delgado@portal.com | Japonesa | Italiana | 5 |

---

### 6.6 Consulta 6: Análisis de Redes - Rutas Más Cortas Entre Usuarios

#### Propósito Técnico
Aplicar el algoritmo de camino mínimo de Dijkstra/BFS nativo (`shortestPath`) sobre la red de conexiones sociales `ES_AMIGO_DE` para calcular los grados de separación existentes entre dos usuarios específicos, retornando la secuencia ordenada de contactos que conectan a ambos extremos.

#### Parámetros
- `origen`: `email` del usuario remitente (`pedro@gmail.com`).
- `destino`: `email` del usuario destinatario (`maria@gmail.com`).

#### Script Cypher
```cypher
MATCH (origen:Usuario {email: 'pedro@gmail.com'}), (destino:Usuario {email: 'maria@gmail.com'})
OPTIONAL MATCH p = shortestPath((origen)-[:ES_AMIGO_DE*]-(destino))
RETURN coalesce([n IN nodes(p) | n.nombre], ['SIN RUTA']) AS ruta,
        coalesce(length(p), -1) AS saltos;
```

#### Ejemplo de Resultados

| ruta | saltos |
| :--- | :---: |
| `["Pedro Lopez", "Claudia Martinez Salazar", "Marco Rodriguez Guzman", "Maria Hernandez"]` | 3 |

---

### 6.7 Consulta 7: Análisis de Redes - Restaurantes Altamente Conectados

#### Propósito Técnico
Medir la centralidad de grado entrante y saliente de los nodos `Restaurante` dentro del grafo comercial, cuantificando la concentración de talento culinario (`TRABAJA_EN`) y la diversidad de catálogo gastronómico (`OFRECE`). Permite descubrir los núcleos gastronómicos más influyentes del sistema.

#### Script Cypher
```cypher
MATCH (r:Restaurante)
RETURN r.nombre AS Restaurante,
    COUNT { ()-[:TRABAJA_EN]->(r) } AS cantidad_chefs,
    COUNT { (r)-[:OFRECE]->() } AS cantidad_platillos
ORDER BY cantidad_chefs DESC, cantidad_platillos DESC
LIMIT 10;
```

#### Ejemplo de Resultados

| Restaurante | cantidad_chefs | cantidad_platillos |
| :--- | :---: | :---: |
| Trattoria Bella Italia Gourmet | 4 | 18 |
| Trattoria Roma Tradicional | 4 | 18 |
| Trattoria Napoli Central | 4 | 18 |
| Trattoria San Angel Real | 4 | 18 |
| Trattoria Chapultepec Artesanal | 4 | 18 |
| Trattoria Guadalajara del Valle | 4 | 18 |
| Trattoria Tokio del Bosque | 4 | 18 |
| Trattoria Kioto del Sol | 4 | 18 |
| Trattoria Pekin de la Plaza | 4 | 18 |
| Trattoria Shanghai Mediterraneo | 4 | 18 |

---

## 7. Análisis de las Ventajas de Usar Neo4j para este Problema

La implementación de un sistema de recomendación gastronómica y social impone retos analíticos que evidencian claras ventajas operativas al utilizar Neo4j en comparación con bases de datos relacionales tradicionales (RDBMS) o motores documentales.

### 7.1 Adyacencia Libre de Índices (Index-Free Adjacency) y Rendimiento en Traversals

En los sistemas relacionales tradicionales, vincular dos tablas exige operaciones de combinación (`JOIN`) que dependen de la búsqueda en índices de árbol B ($O(\log N)$) por cada tupla evaluada. Cuando una consulta involucra traversals profundos (como la Consulta 1, que recorre amistades de 1 a 3 saltos y las vincula con calificaciones y restaurantes), el motor relacional genera un fenómeno de explosión combinatoria ("JOIN explosion"). La complejidad temporal en esquemas SQL se degrada exponencialmente en función de la profundidad:

$$O(N^d)$$

Donde $N$ es el tamaño de la tabla y $d$ es el número de saltos de la relación.

En contraposición, Neo4j implementa **Index-Free Adjacency**. Cada nodo físico en el almacenamiento de disco y memoria mantiene punteros de memoria directos y bidireccionales hacia sus relaciones adyacentes y hacia sus nodos vecinos. Por lo tanto, el recorrido del grafo no realiza escaneos de índices globales para navegar entre entidades conectadas:

$$O(k)$$

Donde $k$ representa únicamente el número de relaciones directamente incidentes en el subgrafo explorado. Esta arquitectura asegura que los tiempos de respuesta para recomendaciones sociales permanezcan en órdenes de milisegundos, independientemente de que la base de datos contenga cientos de miles o millones de usuarios totales.

### 7.2 Riqueza Expresiva del Grafo de Propiedades Etiquetado (LPG)

En bases de datos relacionales y almacenes de clave-valor o documentos, las relaciones carecen de entidad de primer nivel. Una relación muchos-a-muchos en SQL requiere tablas intermedias normalizadas que añaden rigidez al esquema. En sistemas de documentos (como MongoDB), almacenar aristas suele demandar embeber arreglos de identificadores, lo que dificulta consultar la relación en sentido inverso y satura los límites de tamaño por documento.

Neo4j eleva las relaciones a **ciudadanos de primer nivel** en el modelo de datos:
- Las aristas tienen identidad, dirección, tipo explícito y atributos enriquecidos propios (`puntuacion`, `consumo`, `con_reserva`, `fecha_amistad`).
- La existencia separada de relaciones como `VISITO` y `CALIFICO` entre el mismo par de nodos (`Usuario` y `Restaurante`) permite desacoplar los eventos comerciales de las percepciones subjetivas, posibilitando consultas analíticas avanzadas como la detección de restaurantes infravalorados mediante filtros directos sobre atributos de relación.

### 7.3 Algoritmos de Grafos Nativos Integrados

El cálculo de proximidad social y distancias de separación entre personas se resuelve en Neo4j mediante la función nativa `shortestPath`, la cual implementa algoritmos de búsqueda bidireccional en anchura (Breadth-First Search). Implementar esta misma lógica en SQL demanda el uso de Expresiones de Tablas Comunes Recursivas (`WITH RECURSIVE`), cuyo consumo de memoria tempdb y riesgo de ciclos infinitos dificulta su despliegue seguro en producción.

Adicionalmente, Neo4j permite calcular medidas de centralidad local y grado de conectividad de forma sintética mediante patrones declarativos como `COUNT { ()-[:TRABAJA_EN]->(r) }`, optimizando el análisis topológico del negocio sin necesidad de herramientas analíticas externas.

### 7.4 Declaratividad, Mantenibilidad y Compacidad de Cypher

El lenguaje de consultas Cypher utiliza una sintaxis visual inspirada en ASCII art para representar patrones de grafos (`(n)-[:REL]->(m)`). Esto simplifica la formulación de consultas complejas de negocio:
- Permite proyectar rutas de longitud variable (`[:ES_AMIGO_DE*1..3]`).
- Facilita la modularidad mediante subconsultas encapsuladas (`CALL { ... }`), que aíslan variables y efectúan agregaciones independientes para detectar discrepancias de comportamiento sin alterar el contexto de la consulta principal.
- Reduce consultas de más de 80 líneas de SQL anidado a menos de 15 líneas de código Cypher legible, conciso y fácil de auditar.

### 7.5 Flexibilidad y Evolución Dinámica del Esquema

El modelo de grafos permite que el esquema evolucione de manera ágil sin requerir migraciones estructurales destructivas (`ALTER TABLE`). Si en una fase futura el sistema necesita incorporar nuevas entidades (como `Ingrediente`, `Promocion` o `Evento`) o nuevos tipos de interacciones (como `SIGUE_A` o `RECOMENDO`), estos pueden añadirse al grafo sin alterar las consultas ni las estructuras existentes, maximizando la adaptabilidad y reduciendo los costos de mantenimiento de software.
