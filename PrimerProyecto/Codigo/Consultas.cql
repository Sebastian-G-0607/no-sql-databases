-- === CONSULTA 1: DISPONIBILIDAD DE ASIENTOS POR CLASE ===
SELECT
    vuelo_id,
    clase,
    asientos_disponibles,
    asientos_ocupados
FROM asientos_por_clase
WHERE vuelo_id = c332d729-3a8b-45bd-a715-f6824a886030;

-- === CONSULTA 2: HISTORIAL CRONOLOGICO DE UN PASAJERO ===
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

-- === CONSULTA 3: MANIFIESTO DE VUELO ORDENADO Y ENRIQUECIDO ===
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

-- === CONSULTA 4: PORCENTAJE DE OCUPACIÓN POR RUTA Y RANGO DE FECHAS ===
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

-- === CONSULTA 5: TOP N VUELOS POR INGRESOS GENERADOS ===
SELECT
    periodo,
    total_ingresos,
    vuelo_id,
    fecha
FROM top_vuelos
WHERE periodo = '2020-01';