# Modelo Conceptual del Negocio

Este modelo conceptual representa las 6 entidades principales del sistema aeronáutico y las relaciones entre ellas. Se enfoca exclusivamente en la interacción de alto nivel entre las entidades de negocio.

## Diagrama Entidad-Relación Conceptual

```mermaid
erDiagram
    Aeronaves ||--o{ Vuelos : "opera"
    Vuelos ||--o{ Asientos : "tiene"
    Vuelos ||--o{ Reservas : "asociado a"
    Asientos ||--o{ Reservas : "asignado a"
    Pasajeros ||--o{ Reservas : "realiza"
    Reservas ||--o{ Pagos : "genera"
```

## Descripción de Entidades Principales

1. **Pasajeros**: Personas que adquieren vuelos y servicios dentro del sistema.
2. **Aeronaves**: Aviones que componen la flota y realizan las operaciones de vuelo.
3. **Vuelos**: Servicios de transporte aéreo programados con itinerario específico.
4. **Asientos**: Espacios físicos asignados a cada vuelo para los pasajeros.
5. **Reservas**: Registros de apartado y emisión de boletos vinculados a un pasajero, vuelo y asiento.
6. **Pagos**: Transacciones económicas generadas para liquidar una reserva.

## Relaciones y Cardinalidades

- **Aeronaves opera Vuelos (`1:N`)**: Una aeronave puede operar múltiples vuelos programados.
- **Vuelos tiene Asientos (`1:N`)**: Cada vuelo cuenta con un conjunto de asientos disponibles.
- **Pasajeros realiza Reservas (`1:N`)**: Un pasajero puede efectuar una o múltiples reservas a lo largo del tiempo.
- **Vuelos asociado a Reservas (`1:N`)**: Un vuelo agrupa múltiples reservas de pasajeros.
- **Asientos asignado a Reservas (`1:N`)**: Un asiento se asigna a una reserva dentro de un vuelo determinado.
- **Reservas genera Pagos (`1:N`)**: Una reserva genera transacciones de pago para su confirmación.
