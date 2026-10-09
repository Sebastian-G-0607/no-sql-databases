// === 1 RECOMENDACIONES DE RESTARUANTES ===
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

// === 2 CHEFS DE ALTO IMPACTO ===
// obtener primero, los chefs en restaurantes con puntaje promedio mayor a 4
MATCH (c:Chef)-[:TRABAJA_EN]->(r:Restaurante)<-[ca:CALIFICO]-(u:Usuario)
WITH c, r, AVG(ca.puntuacion) AS promedio_puntuacion
WHERE promedio_puntuacion >= 4

MATCH (c)-[:PREPARA]->(p:Platillo)<-[:OFRECE]-(resto:Restaurante)
WITH c, COUNT(DISTINCT resto) AS cantidad_restaurantes
WHERE cantidad_restaurantes >= 3

RETURN DISTINCT c.nombre AS Chef;

// === 3 RESTARUANTES INFRAVALORADOS
// tasa con reserva de la plataforma
MATCH ()-[v:VISITO]->()
WITH count(v) AS totalVisitasGlobales,
        count(CASE WHEN v.con_reserva = true THEN 1 END) AS visitasConReservaGlobales
WITH toFloat(visitasConReservaGlobales) / totalVisitasGlobales AS tasaGlobalReserva

// calificacion promedio de la plataforma
MATCH ()-[c:CALIFICO]->()
WITH tasaGlobalReserva, avg(c.puntuacion) AS califPromedioGlobal

// obtener las métricas por cada restaurante individual
MATCH (r:Restaurante)
OPTIONAL MATCH (r)<-[v:VISITO]-()
WITH r, tasaGlobalReserva, califPromedioGlobal,
        count(v) AS totalVisitasResto,
        count(CASE WHEN v.con_reserva = true THEN 1 END) AS visitasConReservaResto
WHERE totalVisitasResto > 0

// obtener calificaciones de ese mismo restaurante
OPTIONAL MATCH (r)<-[c:CALIFICO]-()
WITH r, tasaGlobalReserva, califPromedioGlobal,
        toFloat(visitasConReservaResto) / totalVisitasResto AS tasaResto,
        avg(c.puntuacion) AS califPromedioResto
WHERE califPromedioResto IS NOT NULL
// filtrar infravalorados
    AND tasaResto > tasaGlobalReserva 
    AND califPromedioResto < califPromedioGlobal

RETURN r.nombre AS Restaurante,
        round(tasaResto * 100, 2) AS PorcentajeReserva,
        round(tasaGlobalReserva * 100, 2) AS PorcentajeGlobalReserva,
        round(califPromedioResto, 2) AS CalificacionPromedio,
        round(califPromedioGlobal, 2) AS CalificacionGlobal
ORDER BY tasaResto DESC;

// === 4 RANGO DE PRECIOS ===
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

// === 5 DISCREPANCIAS EN USUARIOS ===
// iterar sobre los usuarios
MATCH (u:Usuario)

// obtener el tipo de cocina favorito
CALL {
    WITH u
    MATCH (u)-[lg:LE_GUSTA]->(tFav:TipoCocina)
    RETURN tFav
    ORDER BY lg.nivel_interes DESC
    LIMIT 1
}

// obtener el tipo de cocina que realmente más visita en frecuencia
CALL {
    WITH u
    MATCH (u)-[:VISITO]->(:Restaurante)-[:PERTENECE_A]->(tVis:TipoCocina)
    RETURN tVis, count(*) AS totalVisitas
    ORDER BY totalVisitas DESC
    LIMIT 1
}

// filtrar solo donde haya discrepancia
WITH u, tFav, tVis, totalVisitas
WHERE tFav <> tVis

// proyectar resultados
RETURN u.nombre AS Usuario,
        u.email AS Email,
        tFav.nombre_tipo AS TipoCocinaFavorito,
        tVis.nombre_tipo AS TipoCocinaMasVisitado,
        totalVisitas AS VisitasRealizadas;

// === REDES: RUTAS MÁS CORTAS ENTRE USUARIOS
MATCH (origen:Usuario {email: 'pedro@gmail.com'}), (destino:Usuario {email: 'maria@gmail.com'})
OPTIONAL MATCH p = shortestPath((origen)-[:ES_AMIGO_DE*]-(destino))
RETURN coalesce([n IN nodes(p) | n.nombre], ['SIN RUTA']) AS ruta,
        coalesce(length(p), -1) AS saltos;

// === REDES: RESTAURANTES ALTAMENTE CONECTADOS: MÁS CHEFS Y PLATILLOS DESTACADOS
MATCH (r:Restaurante)
RETURN r.nombre AS Restaurante,
    COUNT { ()-[:TRABAJA_EN]->(r) } AS cantidad_chefs,
    COUNT { (r)-[:OFRECE]->() } AS cantidad_platillos
ORDER BY cantidad_chefs DESC, cantidad_platillos DESC
LIMIT 10;