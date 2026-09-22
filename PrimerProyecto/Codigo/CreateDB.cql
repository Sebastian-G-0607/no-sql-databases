DROP KEYSPACE IF EXISTS aerolinea_db;

CREATE KEYSPACE IF NOT EXISTS aerolinea_db
WITH replication = {
    'class': 'NetworkTopologyStrategy',
    'replication_factor': 3
};
USE aerolinea_db;

CREATE TABLE IF NOT EXISTS asientos_por_clase (
    vuelo_id uuid,
    numero_vuelo varint,
    clase text,
    asientos_disponibles counter,
    asientos_ocupados counter,
    PRIMARY KEY ((vuelo_id), numero_vuelo, clase)
);

CREATE TABLE IF NOT EXISTS historial_pasajero (
    pasajero_id uuid,
    nombre_pasajero text,
    fecha date,
    vuelo_id uuid,
    numero_vuelo varint,
    reserva_id uuid,
    numero_reserva varint,
    aeropuerto_origen text,
    aeropuerto_destino text,
    no_asiento smallint,
    clase text,
    estado_reserva text,
    estado_pago text,
    monto decimal,
    PRIMARY KEY ((pasajero_id), fecha, reserva_id)
) WITH CLUSTERING ORDER BY (fecha DESC, reserva_id ASC);

CREATE TABLE IF NOT EXISTS manifiesto_vuelo (
    vuelo_id uuid,
    numero_vuelo varint,
    no_asiento smallint,
    clase text,
    pasajero_id uuid,
    nombre_pasajero text,
    reserva_id uuid,
    numero_reserva varint,
    estado_reserva text,
    estado_pago text,
    PRIMARY KEY ((vuelo_id), no_asiento)
) WITH CLUSTERING ORDER BY (no_asiento ASC);

CREATE TABLE IF NOT EXISTS porcentaje_ocupacion (
    aeropuerto_origen text,
    aeropuerto_destino text,
    periodo text,
    fecha date,
    vuelo_id uuid,
    numero_vuelo varint,
    porcentaje_ocupacion decimal,
    PRIMARY KEY ((aeropuerto_origen, aeropuerto_destino, periodo), fecha, vuelo_id)
) WITH CLUSTERING ORDER BY (fecha DESC, vuelo_id ASC);

CREATE TABLE IF NOT EXISTS top_vuelos (
    periodo text,
    total_ingresos decimal,
    vuelo_id uuid,
    numero_vuelo int,
    fecha date,
    PRIMARY KEY ((periodo), total_ingresos, vuelo_id)
) WITH CLUSTERING ORDER BY (total_ingresos DESC, vuelo_id ASC);