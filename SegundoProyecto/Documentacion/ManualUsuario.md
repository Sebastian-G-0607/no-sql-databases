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

![Interfaz de inicio y autenticación en Neo4j Browser](img/01_conexion_neo4j_browser.png)
*Figura 1: Interfaz de inicio de sesión y consola interactiva de Neo4j Browser lista para ejecutar consultas.*

---

## 4. Carga y Poblado de Datos

El sistema dispone de dos mecanismos complementarios para poblar la base de datos con la información requerida: una metodología automatizada a través del script en Python y una alternativa basada en exportación a archivos planos con posterior importación mediante comandos LOAD CSV.

### 4.1 Preparación del Entorno de Python

Para interactuar mediante el script automatizado, instale la librería oficial del controlador de Neo4j ejecutando:

```bash
pip install neo4j
```

### 4.2 Creación de Restricciones e Índices

Antes de ingresar cualquier registro, es fundamental aplicar las restricciones de unicidad para evitar duplicados en correos, nombres de restaurantes o platillos. Puede ejecutar las siguientes instrucciones desde Neo4j Browser:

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

El script genera de manera coherente más de 500 usuarios, 200 restaurantes, 100 chefs, 60 platillos, 18 estilos de cocina y miles de relaciones de amistad, visitas y calificaciones.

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

![Verificación de carga masiva y conteo de entidades en Neo4j Browser](img/02_verificacion_carga_nodos.png)
*Figura 2: Verificación de la carga masiva mediante consulta de conteo en Neo4j Browser.*

---

## 5. Ejecución de Consultas y Ejemplos Prácticos

Todas las consultas del sistema se encuentran organizadas en el archivo. A continuación se describe cómo ejecutar cada una de ellas y qué información retornan.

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
| Trattoria Roma del Valle | 19 | 4.99 |
| Trattoria Roma Mediterraneo | 19 | 4.99 |
| Trattoria Roma del Sol | 18 | 5.0 |
| Trattoria Roma de la Plaza | 18 | 5.0 |
| Trattoria Roma del Bosque | 18 | 5.0 |

![Resultado de la Consulta 1 en Neo4j Browser](img/03_consulta1_recomendacion_social.png)
*Figura 3: Ejecución y visualización tabular de resultados de la Consulta 1 (Recomendación Social de Restaurantes).*

#### Valor para el Usuario y Negocio
- **Para el Comensal**: Permite descubrir opciones gastronómicas respaldadas directamente por la experiencia positiva de su círculo de confianza (amigos directos e indirectos), reduciendo la incertidumbre y evitando depender de reseñas anónimas que frecuentemente están sesgadas o patrocinadas.
- **Para la Plataforma**: Genera recomendaciones con una tasa de conversión y retención sustancialmente superior, ya que los usuarios tienen mayor propensión a acudir y consumir en lugares recomendados por personas conocidas.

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
| Sofia Martinez Flores |
| Carlos Rodriguez Diaz |
| Valentina Rodriguez Ortiz |
| Isabella Gonzalez Silva |
| Lucas Hernandez Herrera |

#### Valor para el Usuario y Negocio
- **Para el Comensal**: Ofrece una guía de autor para entusiastas de la buena cocina (foodies) que buscan seguir a profesionales culinarios consolidados, permitiéndoles disfrutar de sus especialidades en diferentes establecimientos de la ciudad.
- **Para la Plataforma y Restaurantes**: Ayuda a identificar el talento humano más cotizado de la escena culinaria, facilitando la creación de rutas gastronómicas temáticas, eventos especiales de degustación y alianzas comerciales con restaurantes que exhiben estas creaciones de autor.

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
| Trattoria Tokio Artesanal | 100.0 | 36.03 | 3.0 | 3.97 |
| Trattoria Tokio de la Plaza | 100.0 | 36.03 | 3.0 | 3.97 |
| Trattoria Guadalajara de la Plaza | 100.0 | 36.03 | 3.0 | 3.97 |
| Trattoria Guadalajara Artesanal | 100.0 | 36.03 | 3.0 | 3.97 |
| Trattoria Chapultepec Artesanal | 100.0 | 36.03 | 3.0 | 3.97 |

#### Valor para el Usuario y Negocio
- **Para el Comensal**: Protege al usuario al evidenciar establecimientos que tienen un gran volumen de reservas pero cuyas valoraciones reales son bajas. Esto evita que el usuario reserve llevado únicamente por la popularidad o la apariencia externa del local, ahorrándole malas experiencias de servicio o comida.
- **Para los Propietarios y Administradores**: Funciona como una alarma operativa temprana. Un local con 100% de reservas pero 3.0 de calificación promedio tiene demanda cautiva pero fallas en cocina o atención. Detectar esto permite auditar y capacitar al personal antes de que el boca a boca negativo deteriore la reputación del restaurante.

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

#### Ejemplo de Resultado Obtenido

| Restaurante | PrecioMinimoDeclarado | PrecioMaximoDeclarado | ConsumoEsperado | ConsumoPromedioReal | Diferencia |
| :--- | :---: | :---: | :---: | :---: | :---: |
| Trattoria Bella Italia de la Plaza | 35.0 | 75.0 | 55.0 | 269.02 | 214.02 |
| Trattoria Bella Italia Artesanal | 35.0 | 75.0 | 55.0 | 241.24 | 186.24 |
| Trattoria Bella Italia Gourmet | 35.0 | 75.0 | 55.0 | 188.75 | 133.75 |
| Trattoria Bella Italia Mediterraneo | 75.0 | 160.0 | 117.5 | 250.88 | 133.38 |
| Trattoria Bella Italia del Valle | 75.0 | 160.0 | 117.5 | 248.50 | 131.00 |

#### Valor para el Usuario y Negocio
- **Para el Comensal**: Brinda transparencia financiera real. Permite al cliente saber de antemano cuánto gastará en promedio en un restaurante, evitando la sorpresa de acudir a un local anunciado con precios desde 35.0 cuando el consumo efectivo promedio asciende a más de 240.0.
- **Para la Plataforma**: Mejora la credibilidad y confianza en las fichas de los restaurantes, permitiendo sugerir a los restaurantes actualizar sus rangos oficiales para que los comensales acudan con expectativas de presupuesto alineadas a la realidad.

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
| Victor Martinez | victor@gmail.com | Italiana | Mariscos | 1 |
| Sara Rodriguez | user.41.sara.rodriguez@portal.com | Japonesa | Italiana | 5 |
| Esteban Lopez | user.42.esteban.lopez@portal.com | Japonesa | Italiana | 5 |
| Raquel Sanchez | user.43.raquel.sanchez@portal.com | Japonesa | Espanola | 5 |
| Pablo Flores | user.44.pablo.flores@portal.com | Japonesa | Italiana | 5 |

#### Valor para el Usuario y Negocio
- **Para el Comensal**: Garantiza recomendaciones dinámicas e inteligentes que se adaptan a su estilo de vida real. Aunque un usuario declare que le fascina la cocina japonesa, si en su día a día almuerza en trattorias italianas o marisquerías por conveniencia o rapidez, la aplicación no lo saturará con opciones irrelevantes para su rutina.
- **Para la Plataforma y Mercadeo**: Permite segmentar promociones personalizadas según el momento de consumo: ofertas de cocina italiana para sus comidas habituales de lunes a viernes y sugerencias exclusivas de comida japonesa para ocasiones especiales de fin de semana.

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

Para los parámetros predeterminados de la consulta (`pedro@gmail.com` y `maria@gmail.com`):

| ruta | saltos |
| :--- | :---: |
| `["Pedro Lopez", "Maria Hernandez"]` | 1 |

*Ruta ilustrativa a 3 saltos entre usuarios distantes (`victor@gmail.com` y `user.15.valeria.hernandez@portal.com`):*

| ruta | saltos |
| :--- | :---: |
| `["Victor Martinez", "Isabella Ortiz", "Gabriel Martinez", "Valeria Hernandez"]` | 3 |

![Visualización del camino más corto en Neo4j Browser](img/04_consulta6_camino_corto.png)
*Figura 4: Visualización del camino más corto (shortest path) entre usuarios en el visor interactivo de grafos de Neo4j Browser.*

#### Valor para el Usuario y Negocio
- **Para el Comensal**: Permite descubrir conexiones en común con otros usuarios de la comunidad, facilitando la coordinación de salidas grupales con amigos de amigos y permitiendo solicitar referencias directas a conocidos antes de visitar un establecimiento.
- **Para la Plataforma**: Habilita funciones sociales avanzadas como invitaciones a cenas grupales, sistemas de recompensas por recomendaciones boca a boca y dinamización de comunidades gastronómicas locales.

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

![Visualización de restaurantes altamente conectados en Neo4j Browser](img/05_consulta7_restaurantes_conectados.png)
*Figura 5: Resultados y conexiones de los restaurantes con mayor concurrencia operativa en Neo4j Browser.*

#### Valor para el Usuario y Negocio
- **Para el Comensal**: Identifica los centros neurálgicos de mayor variedad y respaldo profesional de la ciudad, siendo opciones seguras para ocasiones que requieren complacer gustos heterogéneos (reuniones familiares, eventos corporativos o comensales con restricciones dietarias).
- **Para la Plataforma**: Señala a los aliados comerciales de mayor solidez operativa y menor riesgo, ideales para promociones de alto impacto, festivales gastronómicos y activaciones comerciales exclusivas.

---

## 6. Interpretación de Resultados de Negocio y Valor para el Usuario

El análisis de grafos permite extraer conclusiones estratégicas que no son evidentes mediante reportes tradicionales. A continuación se detalla cómo interpretar los hallazgos derivados de las consultas implementadas desde la perspectiva del valor para el usuario y el impacto comercial.

### 6.1 Recomendaciones Basadas en Afinidad Social (Consulta 1)
En los sistemas de recomendación convencionales, las sugerencias suelen basarse únicamente en similitudes matemáticas de perfiles generales. El enfoque de grafos incorpora la variable de confianza social: un usuario muestra mayor predisposición a acudir a un local si varias personas de su círculo cercano coinciden en calificarlo con la máxima puntuación. La métrica de calificaciones de amigos funciona como un indicador de consenso comunitario, permitiendo priorizar aquellos locales donde convergen múltiples conexiones de confianza antes de considerar locales con valoraciones anónimas aisladas.

### 6.2 Detección de Referentes Culinarios Móviles (Consulta 2)
La identificación de chefs con presencia en múltiples restaurantes revela qué profesionales poseen un estilo culinario cotizado y replicable en el mercado. Un chef cuyos platillos son adoptados por tres o más locales exitosos demuestra tener una marca personal consolidada. Para los amantes de la gastronomía, esto funciona como un mapa de autor para seguir a sus creadores favoritos; para los operadores de la plataforma, estos profesionales representan activos estratégicos para eventos especiales, promociones exclusivas o alianzas comerciales de alto impacto.

### 6.3 Oportunidad Comercial en Locales Infravalorados (Consulta 3)
El reporte de restaurantes infravalorados expone una situación común pero crítica en la industria gastronómica: establecimientos con una excelente captación comercial que logran un alto volumen de reservaciones previas (100% en los casos detectados) pero dejan insatisfechos a los clientes al momento del servicio, reflejado en calificaciones por debajo del promedio. Para el comensal, previene malas experiencias advertidas a tiempo; para los dueños de los negocios, constituye una alarma temprana para corregir deficiencias en tiempos de espera o calidad de cocina antes de perder a su clientela habitual.

### 6.4 Transparencia Financiera en Expectativas de Consumo (Consulta 4)
El contraste entre el rango tarifario declarado y el consumo real promedio protege el bolsillo del comensal. Saber que un restaurante publicita tarifas base desde 35.0 pero donde el ticket promedio real alcanza 269.02 evita sorpresas desagradables al pedir la cuenta. Para la plataforma, esta auditoría promueve la honestidad en la información presentada, incentivando a los restaurantes a publicar rangos realistas que construyan relaciones comerciales de confianza a largo plazo.

### 6.5 Análisis de Preferencias Reales frente a Declaradas (Consulta 5)
El contraste entre el tipo de cocina preferido de un usuario y sus visitas reales evidencia la diferencia habitual entre aspiración y hábito de consumo. Un comensal puede registrar un alto interés por la gastronomía japonesa debido a su prestigio o gusto personal, pero sus hábitos diarios de almuerzo laboral lo conducen recurrentemente a trattorias italianas o marisquerías. Reconocer esta discrepancia evita enviar publicidad repetitiva que el usuario ignora y permite diseñar promociones dinámicas según la ocasión: opciones prácticas para el mediodía y experiencias exclusivas para el fin de semana.

### 6.6 Conectividad Social y Rutas de Contacto (Consulta 6 - Análisis de Redes)
El cálculo de grados de separación y rutas mínimas fundamenta el principio de los mundos pequeños dentro de la comunidad de comensales. Identificar que dos usuarios están distanciados por una conexión directa o por dos o tres contactos intermediarios facilita la creación de grupos de cena, programas de beneficios por recomendación boca a boca y sistemas de reservas compartidas, fortaleciendo el sentido de pertenencia y la fidelidad del usuario con la plataforma.

### 6.7 Identificación y Valor Estratégico de Restaurantes Altamente Conectados (Consulta 7 - Análisis de Redes)
Los restaurantes que concentran una alta densidad de chefs (hasta 5 profesionales) y una extensa oferta de platillos (hasta 30 especialidades) actúan como núcleos o centros neurálgicos dentro del sistema gastronómico. Para el usuario indeciso o grupos con gustos diversos, representan destinos de alta versatilidad y bajo riesgo de insatisfacción. Para la gestión de la plataforma, constituyen los socios comerciales más sólidos para canalizar recomendaciones masivas, activaciones de marca y festivales gastronómicos.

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
Asegúrese de que sus sentencias utilicen `MERGE` en lugar de `CREATE` para garantizar la idempotencia de la operación. Si desea reiniciar la base de datos a un estado limpio antes de recargar los registros, ejecute el script con el parámetro `--clear`.

---

### 7.5 Consultas que Retornan Cero Resultados

#### Síntoma
Una consulta específica como la recomendación social o la ruta entre usuarios retorna un conjunto de datos vacío.

#### Causa Habitual
El usuario consultado no cuenta con amigos en el grafo social o el correo electrónico proporcionado tiene algún error tipográfico.

#### Solución
Verifique previamente la existencia del usuario mediante la sentencia `MATCH (u:Usuario {email: 'correo'}) RETURN u`. Si el usuario existe pero no cuenta con conexiones de amistad, la consulta no podrá recorrer saltos hacia otros nodos, por lo que se recomienda validar con usuarios que tengan una red activa como `victor@gmail.com`.
