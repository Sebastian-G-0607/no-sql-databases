# MODELO ENTIDAD-RELACIÓN DEL NEGOCIO

```mermaid
erDiagram
    pasajero ||--o{ reserva : "realiza"
    vuelo ||--o{ reserva : "asociado a"
    asiento ||--o{ reserva : "asignado a"
    estado_reserva ||--o{ reserva : "define estado de"

    reserva ||--o{ pago : "genera"

    metodo_pago ||--o{ pago : "usado en"
    estado_pago ||--o{ pago : "determina estado de"

    vuelo ||--o{ asiento : "tiene"
    clase_vuelo ||--o{ asiento : "define clase de"
    estado_asiento ||--o{ asiento : "define estado de"

    aeronave ||--o{ vuelo : "opera"
    aeropuerto ||--o{ vuelo : "es origen"
    aeropuerto ||--o{ vuelo : "es destino"
    estado_vuelo ||--o{ vuelo : "define estado de"

    modelos_aeronave ||--o{ aeronave : "clasifica"
    aerolinea ||--o{ aeronave : "pertenece a"

    pasajero {
        int id PK
        string nombre
        string email
        string pasaporte
        string dpi
        string telefono
        string nacionalidad
    }

    reserva {
        int reserva_id PK
        int pasajero_id PK,FK
        int vuelo_id PK,FK
        int asiento_id PK,FK
        date fecha
        int estado_reserva_id FK
    }

    estado_reserva {
        int id PK
        string descripcion
    }

    pago {
        int pago_id PK
        int pasajero_id PK,FK
        int vuelo_id PK,FK
        int asiento_id PK,FK
        decimal monto
        int metodo_pago_id FK
        date fecha
        int estado_pago_id FK
    }

    metodo_pago {
        int id PK
        string nombre
    }

    estado_pago {
        int id PK
        string descripcion
    }

    asiento {
        int id PK
        int vuelo_id FK
        string numero_asiento
        int clase_vuelo_id FK
        int estado_asiento_id FK
    }

    clase_vuelo {
        int id PK
        string nombre
    }

    estado_asiento {
        int id PK
        string descripcion
    }

    vuelo {
        int id PK
        int aeronave_id FK
        int aeropuerto_origen_id FK
        int aeropuerto_destino_id FK
        datetime fecha_salida
        datetime fecha_llegada
        int estado_vuelo_id FK
    }

    aeronave {
        int id PK
        int modelo_id FK
        int aerolinea_id FK
        string numero_matricula
        int capacidad_max
    }

    modelos_aeronave {
        int id PK
        string modelo
        string descripcion
    }

    aerolinea {
        int id PK
        string nombre
    }

    aeropuerto {
        int id PK
        string nombre
        string ubicacion
    }

    estado_vuelo {
        int id PK
        string descripcion
    }
```