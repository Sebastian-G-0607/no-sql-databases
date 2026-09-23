-- === CONSULTA 1: DISPONIBILIDAD DE ASIENTOS POR CLASE ===
SELECT
    vuelo_id,
    numero_vuelo,
    clase,
    asientos_disponibles,
    asientos_ocupados
FROM asientos_por_clase
WHERE vuelo_id = 112f8271-8801-420b-b1c6-6be32fb3c206;

-- === CONSULTA 2: HISTORIAL CRONOLOGICO DE UN PASAJERO ===
SELECT
    pasajero_id,
    nombre_pasajero,
    fecha,
    vuelo_id,
    numero_vuelo,
    reserva_id,
    numero_reserva,
    aeropuerto_origen,
    aeropuerto_destino,
    no_asiento,
    clase,
    estado_reserva,
    TTL(estado_reserva),
    estado_pago,
    monto
FROM historial_pasajero
WHERE pasajero_id = 2e7c69cb-f58a-41d5-b8db-0417903197ff
    AND fecha >= '2018-01-01' 
    AND fecha <= '2025-12-31';

-- === CONSULTA 3: MANIFIESTO DE VUELO ORDENADO Y ENRIQUECIDO ===
SELECT
    vuelo_id,
    numero_vuelo,
    no_asiento,
    clase,
    pasajero_id,
    nombre_pasajero,
    reserva_id,
    numero_reserva,
    estado_reserva,
    estado_pago
FROM manifiesto_vuelo
WHERE vuelo_id = 112f8271-8801-420b-b1c6-6be32fb3c206;

-- === CONSULTA 4: PORCENTAJE DE OCUPACIÓN POR RUTA Y RANGO DE FECHAS ===
SELECT
    aeropuerto_origen,
    aeropuerto_destino,
    periodo,
    fecha,
    vuelo_id,
    numero_vuelo,
    porcentaje_ocupacion
FROM porcentaje_ocupacion
WHERE aeropuerto_origen = 'John F. Kennedy International Airport'
    AND aeropuerto_destino = 'Aeropuerto Internacional de Cancún'
    AND periodo = '2023-08';

-- === CONSULTA 5: TOP N VUELOS POR INGRESOS GENERADOS ===
SELECT
    periodo,
    total_ingresos,
    vuelo_id,
    numero_vuelo,
    fecha
FROM top_vuelos
WHERE periodo = '2020-01'
LIMIT 10;