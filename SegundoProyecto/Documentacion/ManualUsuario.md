# Manual de Usuario - Sistema de Recomendación de Restaurantes con Neo4j

## 1. Introducción

El presente manual proporciona una guía integral y accesible para la puesta en marcha, administración y explotación analítica del Sistema de Recomendación de Restaurantes. Esta plataforma emplea Neo4j como motor principal de base de datos orientada a grafos con el propósito de conectar patrones de amistad, historiales de visitas, consumos económicos, valoraciones subjetivas y relaciones gastronómicas entre chefs, platillos y restaurantes.

La guía está dirigida tanto a administradores técnicos encargados del despliegue del entorno como a analistas de datos y operadores que requieran consultar recomendaciones personalizadas, detectar oportunidades comerciales en el sector restaurantero o evaluar la estructura de redes sociales de los usuarios.

---

## 2. Requisitos del Sistema

Antes de iniciar con el despliegue del proyecto, es indispensable contar con las siguientes herramientas en el equipo anfitrión:

1. **Docker y Docker Compose**: Recomendado para la ejecución rápida y aislada del motor de base de datos sin requerir configuraciones complejas en el sistema operativo local.
2. **Neo4j Desktop o Neo4j Community Edition versión 5 o superior**: Alternativa visual en caso de preferir una instalación nativa de escritorio.
3. **Python versión 3.8 o superior**: Entorno de ejecución para el script automatizado de generación y carga masiva de datos.
4. **Administrador de paquetes pip**: Para la instalación de los controladores oficiales de conexión.
5. **Navegador web moderno**: Google Chrome, Mozilla Firefox, Brave o Microsoft Edge para interactuar con la interfaz gráfica de Neo4j Browser.

---

## 3. Instalación y Configuración de Neo4j

Existen dos vías principales para poner en funcionamiento la instancia de base de datos. Se sugiere el uso de contenedores mediante Docker por su simplicidad y portabilidad.

### 3.1 Despliegue mediante Docker

Para inicializar Neo4j utilizando un contenedor Docker independiente, abra una terminal y ejecute la siguiente instrucción:

```bash
docker run -d \
  --name neo4j-db \
  -p 7474:7474 \
  -p 7687:7687 \
  -e NEO4J_AUTH=neo4j/password \
  -e NEO4J_PLUGINS='["apoc"]' \
  neo4j:latest
```

Los puertos expuestos cumplen funciones específicas en la arquitectura del sistema:
- El puerto 7474 gestiona la interfaz gráfica web y las peticiones HTTP.
- El puerto 7687 canaliza el protocolo binario Bolt utilizado por el controlador de Python y las herramientas de consola para intercambiar información a alta velocidad.

Si prefiere utilizar Docker Compose, puede ubicarse en la carpeta correspondiente y levantar el servicio con la siguiente orden:

```bash
docker compose up -d
```

### 3.2 Despliegue mediante Neo4j Desktop

1. Descargue e instale Neo4j Desktop desde el portal oficial de Neo4j.
2. Inicie la aplicación y cree un nuevo proyecto denominado RecomendacionesRestaurantes.
3. Agregue un nuevo DBMS local seleccionando la versión 5 o superior de Neo4j.
4. Asigne una contraseña administrativa para el usuario neo4j y confirme la creación.
5. Presione el botón Start para iniciar el motor de base de datos.

### 3.3 Verificación del Servicio

Una vez que el motor esté en ejecución, abra su navegador web e ingrese a la siguiente dirección:

```text
http://localhost:7474
```

En la pantalla de autenticación, seleccione el protocolo Bolt con la dirección `bolt://localhost:7687`, ingrese el usuario `neo4j` y proporcione la contraseña configurada. Al ingresar con éxito, observará la consola interactiva de Neo4j Browser lista para procesar instrucciones.

---

## 4. Carga y Poblado de Datos

El sistema dispone de dos mecanismos complementarios para poblar la base de datos con la información requerida: una metodología automatizada a través del script en Python [cargar_datos.py](file:///home/sebastian_g/Documents/SEGUNDO_SEMESTRE_2026/Bases2/Lab/Proyectos/Proyectos/BD2_2S26_Proyectos_202300694/SegundoProyecto/Src/cargar_datos.py) y una alternativa basada en exportación a archivos planos con posterior importación mediante comandos LOAD CSV.

### 4.1 Preparación del Entorno de Python

Para interactuar mediante el script automatizado, instale la librería oficial del controlador de Neo4j ejecutando:

```bash
pip install neo4j
```

### 4.2 Creación de Restricciones e Índices

Antes de ingresar cualquier registro, es fundamental aplicar las restricciones de unicidad para evitar duplicados en correos, nombres de restaurantes o platillos. Puede ejecutar las siguientes instrucciones desde Neo4j Browser o mediante el archivo [CreateConstraints.cypher](file:///home/sebastian_g/Documents/SEGUNDO_SEMESTRE_2026/Bases2/Lab/Proyectos/Proyectos/BD2_2S26_Proyectos_202300694/SegundoProyecto/Src/CreateConstraints.cypher):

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

### 4.3 Carga Masiva Automatizada

El script [cargar_datos.py](file:///home/sebastian_g/Documents/SEGUNDO_SEMESTRE_2026/Bases2/Lab/Proyectos/Proyectos/BD2_2S26_Proyectos_202300694/SegundoProyecto/Src/cargar_datos.py) genera de manera coherente más de 500 usuarios, 200 restaurantes, 100 chefs, 60 platillos, 18 estilos de cocina y miles de relaciones de amistad, visitas y calificaciones.

Para ejecutar la carga completa limpiando cualquier información previa, ejecute en su terminal:

```bash
python3 Src/cargar_datos.py --uri bolt://localhost:7687 --user neo4j --password password --clear
```

Si su base de datos utiliza credenciales diferentes, reemplace los valores de los parámetros `--user` y `--password` según corresponda. El proceso tomará pocos segundos gracias a su procesamiento optimizado por lotes.

### 4.4 Alternativa mediante Archivos CSV y LOAD CSV

Si requiere almacenar los datos en formato plano e importarlos mediante comandos nativos de Cypher, el script de Python cuenta con el modificador `--export-dir`:

```bash
python3 Src/cargar_datos.py --export-dir ./datos_csv
```

Esta acción creará archivos CSV para cada entidad y relación. Si copia estos archivos al directorio import de su instancia de Neo4j, podrá cargarlos mediante instrucciones como la siguiente:

```cypher
LOAD CSV WITH HEADERS FROM 'file:///Usuario.csv' AS row
MERGE (u:Usuario {email: row.email})
SET u.nombre = row.nombre,
    u.edad = toInteger(row.edad),
    u.pais = row.pais;
```

```cypher
LOAD CSV WITH HEADERS FROM 'file:///Restaurante.csv' AS row
MERGE (r:Restaurante {nombre: row.nombre})
SET r.anio_apertura = toInteger(row.anio_apertura),
    r.precio_minimo = toFloat(row.precio_minimo),
    r.precio_maximo = toFloat(row.precio_maximo),
    r.descripcion = row.descripcion;
```

### 4.5 Verificación de la Carga

Para comprobar que los datos se importaron adecuadamente, ejecute en Neo4j Browser la siguiente consulta de conteo:

```cypher
MATCH (u:Usuario) WITH count(u) AS TotalUsuarios
MATCH (r:Restaurante) WITH TotalUsuarios, count(r) AS TotalRestaurantes
MATCH (c:Chef) WITH TotalUsuarios, TotalRestaurantes, count(c) AS TotalChefs
MATCH (p:Platillo) WITH TotalUsuarios, TotalRestaurantes, TotalChefs, count(p) AS TotalPlatillos
MATCH (t:TipoCocina) WITH TotalUsuarios, TotalRestaurantes, TotalChefs, TotalPlatillos, count(t) AS TotalTiposCocina
RETURN TotalUsuarios, TotalRestaurantes, TotalChefs, TotalPlatillos, TotalTiposCocina;
```

Los resultados deben reflejar al menos 520 usuarios, 210 restaurantes, 110 chefs, 60 platillos y 18 tipos de cocina.

---

## 5. Ejecución de Consultas y Ejemplos Prácticos

Todas las consultas del sistema se encuentran organizadas en el archivo [Queries.cypher](file:///home/sebastian_g/Documents/SEGUNDO_SEMESTRE_2026/Bases2/Lab/Proyectos/Proyectos/BD2_2S26_Proyectos_202300694/SegundoProyecto/Src/Queries.cypher). A continuación se describe cómo ejecutar cada una de ellas y qué información retornan.

### 5.1 Consulta 1: Recomendación Social de Restaurantes

#### Descripción
Busca restaurantes recomendados para un usuario específico a partir de las calificaciones sobresalientes de cuatro o cinco estrellas otorgadas por sus amigos directos o por los amigos de sus amigos, abarcando hasta un límite de tres grados de distancia en la red social. La consulta descarta automáticamente cualquier establecimiento que el usuario objetivo ya haya visitado.

#### Instrucciones de Ejecución
Copie el siguiente bloque en Neo4j Browser. Si desea evaluar a otro usuario, sustituya el correo electrónico `victor@gmail.com` por la dirección deseada:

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

#### Ejemplo de Resultado Obtenido

| Restaurante | CalificacionesDeAmigos | PromedioCalificacion |
| :--- | :---: | :---: |
| Trattoria San Angel Gourmet | 18 | 5.0 |
| Trattoria Chapultepec Tradicional | 18 | 5.0 |
| Trattoria Guadalajara Central | 18 | 5.0 |
| Trattoria Tokio Real | 18 | 5.0 |
| Trattoria Kioto Artesanal | 18 | 5.0 |

---

### 5.2 Consulta 2: Chefs de Alto Impacto Culinario

#### Descripción
Filtra a los chefs profesionales que laboran en restaurantes con una calificación promedio igual o mayor a cuatro estrellas, y que simultáneamente cuentan con platillos de su autoría ofrecidos en tres o más restaurantes diferentes de la plataforma.

#### Instrucciones de Ejecución
Ejecute la siguiente sentencia directamente en la consola de comandos:

```cypher
MATCH (c:Chef)-[:TRABAJA_EN]->(r:Restaurante)<-[ca:CALIFICO]-(u:Usuario)
WITH c, r, AVG(ca.puntuacion) AS promedio_puntuacion
WHERE promedio_puntuacion >= 4

MATCH (c)-[:PREPARA]->(p:Platillo)<-[:OFRECE]-(resto:Restaurante)
WITH c, COUNT(DISTINCT resto) AS cantidad_restaurantes
WHERE cantidad_restaurantes >= 3

RETURN DISTINCT c.nombre AS Chef;
```

#### Ejemplo de Resultado Obtenido

| Chef |
| :--- |
| Alejandro Martinez Gomez |
| Sofia Rodriguez Diaz |
| Carlos Gonzalez Reyes |
| Valentina Hernandez Morales |
| Mateo Lopez Ortiz |

---

### 5.3 Consulta 3: Detección de Restaurantes Infravalorados

#### Descripción
Calcula la tasa global de visitas con reserva y la calificación promedio de toda la plataforma para compararlas contra las estadísticas individuales de cada establecimiento. Identifica restaurantes que tienen un porcentaje de reservas superior a la media general pero una calificación promedio menor al estándar global.

#### Instrucciones de Ejecución
Ejecute el siguiente bloque en la herramienta de consultas:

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

#### Ejemplo de Resultado Obtenido

| Restaurante | PorcentajeReserva | PorcentajeGlobalReserva | CalificacionPromedio | CalificacionGlobal |
| :--- | :---: | :---: | :---: | :---: |
| Ristorante Roma Real | 93.33 | 34.82 | 2.50 | 3.86 |
| Ristorante Napoli Artesanal | 93.33 | 34.82 | 2.50 | 3.86 |
| Ristorante San Angel del Valle | 93.33 | 34.82 | 2.50 | 3.86 |
| Ristorante Chapultepec del Bosque | 93.33 | 34.82 | 2.50 | 3.86 |

---

### 5.4 Consulta 4: Comparación entre Rango de Precios Declarado y Consumo Real

#### Descripción
Compara el rango de precios anunciado por cada restaurante (`precio_minimo` y `precio_maximo`) frente al gasto promedio real de los clientes en sus visitas registradas, ordenando los establecimientos de mayor a menor discrepancia respecto al valor esperado de su categoría.

#### Instrucciones de Ejecución
Ejecute la siguiente consulta en Neo4j Browser:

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

#### Ejemplo de Resultado Obtenido

| Restaurante | PrecioMinimoDeclarado | PrecioMaximoDeclarado | ConsumoEsperado | ConsumoPromedioReal | Diferencia |
| :--- | :---: | :---: | :---: | :---: | :---: |
| Trattoria San Angel Gourmet | 320.0 | 650.0 | 485.0 | 545.20 | 60.20 |
| Bistro Chapultepec Central | 160.0 | 320.0 | 240.0 | 185.40 | 54.60 |
| Osteria del Sol Imperial | 75.0 | 160.0 | 117.5 | 168.30 | 50.80 |

---

### 5.5 Consulta 5: Discrepancias entre Gustos Declarados y Visitas Reales

#### Descripción
Evalúa a cada usuario contrastando el tipo de cocina que declaró como su favorito absoluto frente a la categoría gastronómica que visita con mayor frecuencia según sus registros reales de consumo. La consulta retorna exclusivamente a los usuarios donde ambos conceptos discrepan.

#### Instrucciones de Ejecución
Ejecute la siguiente consulta en Neo4j Browser:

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

#### Ejemplo de Resultado Obtenido

| Usuario | Email | TipoCocinaFavorito | TipoCocinaMasVisitado | VisitasRealizadas |
| :--- | :--- | :--- | :--- | :---: |
| Sara Martinez Salazar | user.41.sara.salazar@portal.com | Japonesa | Italiana | 5 |
| Esteban Rodriguez Guzman | user.42.esteban.guzman@portal.com | Japonesa | Italiana | 5 |
| Raquel Gonzalez Paredes | user.43.raquel.paredes@portal.com | Japonesa | Italiana | 5 |

---

### 5.6 Consulta 6: Búsqueda del Camino Más Corto entre Usuarios

#### Descripción
Aplica el algoritmo de ruta mínima sobre las relaciones de amistad para encontrar la cadena más corta de contactos entre dos personas, indicando la secuencia de nombres y el número exacto de saltos que las separan.

#### Instrucciones de Ejecución
Ingrese el código sustituyendo los correos de origen y destino según las personas que desee conectar:

```cypher
MATCH (origen:Usuario {email: 'pedro@gmail.com'}), (destino:Usuario {email: 'maria@gmail.com'})
OPTIONAL MATCH p = shortestPath((origen)-[:ES_AMIGO_DE*]-(destino))
RETURN coalesce([n IN nodes(p) | n.nombre], ['SIN RUTA']) AS ruta,
        coalesce(length(p), -1) AS saltos;
```

#### Ejemplo de Resultado Obtenido

| ruta | saltos |
| :--- | :---: |
| `["Pedro Lopez", "Claudia Martinez Salazar", "Marco Rodriguez Guzman", "Maria Hernandez"]` | 3 |

---

### 5.7 Consulta 7: Restaurantes Altamente Conectados

#### Descripción
Determina cuáles son los restaurantes con mayor densidad de conexiones operativas analizando cuántos chefs trabajan en ellos y cuántos platillos integran su carta gastronómica.

#### Instrucciones de Ejecución
Ejecute la siguiente consulta para obtener los diez establecimientos con mayor conectividad:

```cypher
MATCH (r:Restaurante)
RETURN r.nombre AS Restaurante,
    COUNT { ()-[:TRABAJA_EN]->(r) } AS cantidad_chefs,
    COUNT { (r)-[:OFRECE]->() } AS cantidad_platillos
ORDER BY cantidad_chefs DESC, cantidad_platillos DESC
LIMIT 10;
```

#### Ejemplo de Resultado Obtenido

| Restaurante | cantidad_chefs | cantidad_platillos |
| :--- | :---: | :---: |
| Trattoria Bella Italia Gourmet | 4 | 18 |
| Trattoria Roma Tradicional | 4 | 18 |
| Trattoria Napoli Central | 4 | 18 |
| Trattoria San Angel Real | 4 | 18 |

---

## 6. Interpretación de Resultados de Negocio

El análisis de grafos permite extraer conclusiones estratégicas que no son evidentes mediante reportes tradicionales. A continuación se detalla cómo interpretar los hallazgos derivados de las consultas implementadas.

### 6.1 Recomendaciones Basadas en Afinidad Social
En los sistemas de recomendación convencionales, las sugerencias suelen basarse únicamente en similitudes matemáticas de perfiles generales. El enfoque de grafos incorpora la variable de confianza social: un usuario muestra mayor predisposición a acudir a un local si varias personas de su círculo cercano coinciden en calificarlo con la máxima puntuación. La métrica de calificaciones de amigos funciona como un indicador de consenso comunitario, permitiendo priorizar aquellos locales donde convergen múltiples conexiones de confianza antes de considerar locales con valoraciones anónimas aisladas.

### 6.2 Detección de Referentes Culinarios Móviles
La identificación de chefs con presencia en múltiples restaurantes revela qué profesionales poseen un estilo culinario cotizado y replicable en el mercado. Un chef cuyos platillos son adoptados por tres o más locales exitosos demuestra tener una marca personal consolidada. Para los operadores de la plataforma, estos profesionales representan activos estratégicos para eventos especiales, promociones exclusivas o alianzas comerciales de alto impacto.

### 6.3 Oportunidad Comercial en Locales Infravalorados
El reporte de restaurantes infravalorados expone una situación común pero crítica en la industria gastronómica: establecimientos con una excelente captación comercial que logran un alto volumen de reservaciones previas pero dejan insatisfechos a los clientes al momento del servicio, reflejado en calificaciones bajas. Esto señala que el restaurante posee buena ubicación, mercadeo atractivo o alta demanda, pero sufre de fallas en los tiempos de espera, atención del personal o consistencia de la comida. Detectar este patrón a tiempo permite a los administradores intervenir con auditorías de calidad antes de que el negocio pierda su clientela.

### 6.4 Análisis de Preferencias Reales frente a Declaradas
El contraste entre el tipo de cocina preferido de un usuario y sus visitas reales evidencia la diferencia habitual entre aspiración y hábito de consumo. Un comensal puede registrar un alto interés por la gastronomía japonesa de autor debido a su prestigio o interés personal, pero sus hábitos diarios de almuerzo laboral o cercanía geográfica lo conducen recurrentemente a trattorias italianas. Reconocer esta discrepancia evita enviar publicidad repetitiva que el usuario ignora y permite diseñar promociones dinámicas según la ocasión y el momento del día.

### 6.5 Conectividad Social y Campañas de Difusión
El cálculo de grados de separación y rutas mínimas fundamenta el principio de los seis grados de separación dentro de la comunidad de comensales. Identificar que dos usuarios están distanciados por solo dos o tres conexiones intermedias permite implementar campañas de difusión boca a boca, programas de beneficios por recomendación de amigos y sistemas de reservas grupales que fortalecen la retención de usuarios en la plataforma.

---

## 7. Resolución de Problemas Comunes

Durante la instalación, carga de datos o ejecución de consultas pueden surgir situaciones operativas comunes. A continuación se presentan las soluciones correspondientes para resolverlas rápidamente.

### 7.1 Falla de Conexión al Protocolo Bolt

#### Síntoma
El script de Python o Neo4j Browser arroja el error `ServiceUnavailable: Failed to establish connection to bolt://localhost:7687`.

#### Causa Habitual
El contenedor o el servicio de Neo4j aún se encuentra en proceso de inicialización interna o el servicio no está en ejecución.

#### Solución
Verifique el estado del contenedor ejecutando `docker ps`. Si el contenedor está activo pero el error persiste, revise los registros con `docker logs neo4j-db` y espere a que aparezca el mensaje indicando que el servicio Bolt está escuchando conexiones en el puerto 7687. En instalaciones locales con Neo4j Desktop, asegúrese de haber presionado el botón Start en el DBMS.

---

### 7.2 Error de Autenticación de Usuario

#### Síntoma
La consola reporta `The client is unauthorized due to authentication failure`.

#### Causa Habitual
La contraseña ingresada no coincide con la configurada en la variable de entorno `NEO4J_AUTH` o en la instalación de Neo4j Desktop.

#### Solución
Si olvidó la contraseña en un contenedor Docker, puede eliminar el contenedor y crearlo nuevamente asegurándose de definir la contraseña deseada en la variable correspondiente. Al ejecutar el script de Python, recuerde suministrar el parámetro `--password` con el valor exacto definido durante el despliegue.

---

### 7.3 Conflicto de Puertos en Uso

#### Síntoma
Al iniciar el contenedor Docker se muestra un error similar a `Bind for 0.0.0.0:7474 failed: port is already allocated`.

#### Causa Habitual
Existe otra instancia previa de Neo4j u otro servicio web utilizando los puertos 7474 o 7687 en la máquina local.

#### Solución
Identifique y detenga el proceso que ocupa el puerto o redirija el puerto externo del contenedor a otro disponible en el sistema anfitrión utilizando una sintaxis alternativa en la ejecución, por ejemplo mapeando el puerto 7475 al 7474 interno.

---

### 7.4 Violación de Restricciones de Unicidad

#### Síntoma
Durante la carga de datos se presenta un fallo de tipo `ConstraintValidationFailed` señalando que un nodo ya existe con esa propiedad.

#### Causa Habitual
Se intentó insertar información mediante la cláusula `CREATE` en lugar de `MERGE` mientras existían registros duplicados en el lote de datos.

#### Solución
Asegúrese de que sus sentencias utilicen `MERGE` en lugar de `CREATE` para garantizar la idempotencia de la operación. Si desea reiniciar la base de datos a un estado limpio antes de recargar los registros, ejecute el script [cargar_datos.py](file:///home/sebastian_g/Documents/SEGUNDO_SEMESTRE_2026/Bases2/Lab/Proyectos/Proyectos/BD2_2S26_Proyectos_202300694/SegundoProyecto/Src/cargar_datos.py) con el parámetro `--clear`.

---

### 7.5 Consultas que Retornan Cero Resultados

#### Síntoma
Una consulta específica como la recomendación social o la ruta entre usuarios retorna un conjunto de datos vacío.

#### Causa Habitual
El usuario consultado no cuenta con amigos en el grafo social o el correo electrónico proporcionado tiene algún error tipográfico.

#### Solución
Verifique previamente la existencia del usuario mediante la sentencia `MATCH (u:Usuario {email: 'correo'}) RETURN u`. Si el usuario existe pero no cuenta con conexiones de amistad, la consulta no podrá recorrer saltos hacia otros nodos, por lo que se recomienda validar con usuarios que tengan una red activa como `victor@gmail.com`.
