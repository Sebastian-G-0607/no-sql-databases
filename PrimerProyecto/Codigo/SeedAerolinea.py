import sys
import os
import random
import time
import uuid
import datetime
from decimal import Decimal
from collections import defaultdict
from dataclasses import dataclass
from typing import List, Dict, Tuple, Set

from tqdm import tqdm
from faker import Faker
from cassandra.cluster import Cluster, ExecutionProfile, EXEC_PROFILE_DEFAULT
from cassandra.policies import DCAwareRoundRobinPolicy, RetryPolicy
from cassandra.concurrent import execute_concurrent_with_args

class EstadoVuelo:
    PROGRAMADO = "programado"
    RETRASADO = "retrasado"
    CANCELADO = "cancelado"
    COMPLETADO = "completado"
    ALL = [PROGRAMADO, RETRASADO, CANCELADO, COMPLETADO]

class ClaseVuelo:
    ECONOMICA = "económica"
    EJECUTIVA = "ejecutiva"
    PRIMERA_CLASE = "primera clase"
    ALL = [ECONOMICA, EJECUTIVA, PRIMERA_CLASE]

class EstadoAsiento:
    DISPONIBLE = "disponible"
    OCUPADO = "ocupado"
    BLOQUEADO = "bloqueado"
    ALL = [DISPONIBLE, OCUPADO, BLOQUEADO]

class EstadoReserva:
    PENDIENTE = "pendiente"
    CONFIRMADA = "confirmada"
    CANCELADA = "cancelada"
    ALL = [PENDIENTE, CONFIRMADA, CANCELADA]

class EstadoPago:
    PENDIENTE = "pendiente"
    PAGADO = "pagado"
    REEMBOLSADO = "reembolsado"
    ALL = [PENDIENTE, PAGADO, REEMBOLSADO]

AEROLINEAS = [
    {"id": 1, "nombre": "Avianca"},
    {"id": 2, "nombre": "LATAM Airlines"},
    {"id": 3, "nombre": "Copa Airlines"},
    {"id": 4, "nombre": "Iberia"},
    {"id": 5, "nombre": "American Airlines"},
    {"id": 6, "nombre": "United Airlines"},
    {"id": 7, "nombre": "Delta Air Lines"},
    {"id": 8, "nombre": "Aeroméxico"},
    {"id": 9, "nombre": "Air France"},
    {"id": 10, "nombre": "Lufthansa"},
    {"id": 11, "nombre": "TAG Airlines"},
    {"id": 12, "nombre": "Volaris"}
]

@dataclass
class ModeloConfig:
    id: int
    modelo: str
    descripcion: str
    asientos_primera: int
    asientos_ejecutiva: int
    asientos_economica: int

    @property
    def capacidad_max(self) -> int:
        return self.asientos_primera + self.asientos_ejecutiva + self.asientos_economica

MODELOS_AERONAVE: List[ModeloConfig] = [
    ModeloConfig(1, "Boeing 737-800", "Avión de fuselaje estrecho para rutas de mediano alcance", 10, 20, 130),
    ModeloConfig(2, "Airbus A320neo", "Avión eficiente para vuelos regionales y domésticos", 8, 24, 120),
    ModeloConfig(3, "Boeing 787-9 Dreamliner", "Avión de largo alcance con tecnología de punta", 20, 50, 210),
    ModeloConfig(4, "Airbus A350-900", "Aeronave de fuselaje ancho para rutas intercontinentales", 16, 54, 230),
    ModeloConfig(5, "Embraer E190", "Avión comercial bimotor para rutas regionales cortas", 0, 16, 84),
    ModeloConfig(6, "Boeing 777-300ER", "Avión de gran capacidad y autonomía transoceánica", 20, 60, 270),
    ModeloConfig(7, "Airbus A321LR", "Variante de largo alcance con configuración mixta", 8, 32, 160),
    ModeloConfig(8, "Bombardier CRJ900", "Jet regional de alta eficiencia", 0, 12, 64)
]

AEROPUERTOS = [
    {"id": 1, "nombre": "Aeropuerto Internacional La Aurora", "ubicacion": "Ciudad de Guatemala, Guatemala"},
    {"id": 2, "nombre": "Aeropuerto Mundo Maya", "ubicacion": "Flores, Petén, Guatemala"},
    {"id": 3, "nombre": "Aeropuerto Internacional de El Salvador", "ubicacion": "San Salvador, El Salvador"},
    {"id": 4, "nombre": "Aeropuerto Internacional Benito Juárez", "ubicacion": "Ciudad de México, México"},
    {"id": 5, "nombre": "Aeropuerto Internacional de Cancún", "ubicacion": "Cancún, México"},
    {"id": 6, "nombre": "Miami International Airport", "ubicacion": "Miami, Florida, EE. UU."},
    {"id": 7, "nombre": "John F. Kennedy International Airport", "ubicacion": "Nueva York, EE. UU."},
    {"id": 8, "nombre": "Aeropuerto Internacional de Tocumen", "ubicacion": "Ciudad de Panamá, Panamá"},
    {"id": 9, "nombre": "Aeropuerto Internacional El Dorado", "ubicacion": "Bogotá, Colombia"},
    {"id": 10, "nombre": "Aeropuerto Adolfo Suárez Madrid-Barajas", "ubicacion": "Madrid, España"},
    {"id": 11, "nombre": "Aeropuerto Internacional Jorge Chávez", "ubicacion": "Lima, Perú"},
    {"id": 12, "nombre": "Aeropuerto Internacional Juan Santamaría", "ubicacion": "San José, Costa Rica"}
]

METODOS_PAGO = [
    {"id": 1, "nombre": "Tarjeta de Crédito Visa"},
    {"id": 2, "nombre": "Tarjeta de Crédito Mastercard"},
    {"id": 3, "nombre": "Tarjeta de Débito"},
    {"id": 4, "nombre": "Transferencia Bancaria"},
    {"id": 5, "nombre": "PayPal"},
    {"id": 6, "nombre": "Efectivo en Ventanilla"}
]

@dataclass
class Pasajero:
    id: int
    uuid: uuid.UUID
    nombre: str
    email: str
    pasaporte: str
    dpi: str
    telefono: str
    nacionalidad: str

@dataclass
class Aeronave:
    id: int
    modelo: ModeloConfig
    aerolinea_id: int
    matricula: str

@dataclass
class Vuelo:
    id: int
    uuid: uuid.UUID
    numero_vuelo: int
    aeronave: Aeronave
    aeropuerto_origen: str
    aeropuerto_destino: str
    fecha_salida: datetime.datetime
    fecha_llegada: datetime.datetime
    estado_vuelo: str
    periodo: str

def generar_pasajeros(total: int = 35000, seed: int = 42) -> List[Pasajero]:
    print(f"\n[1/5] Generando {total:,} pasajeros...")
    fake_es = Faker(['es_MX', 'es_ES'])
    Faker.seed(seed)
    random.seed(seed)
    
    pasajeros = []
    nacionalidades = ["Guatemalteca", "Mexicana", "Salvadoreña", "Costarricense", 
                      "Colombiana", "Española", "Estadounidense", "Panameña", "Peruana"]
    
    for i in range(1, total + 1):
        nombre = fake_es.name()
        email = f"{nombre.lower().replace(' ', '.')}.{i}@example.com"
        pasaporte = f"PAS{random.randint(10000000, 99999999)}"
        dpi = f"{random.randint(1000, 9999)} {random.randint(10000, 99999)} {random.randint(100, 999)}"
        telefono = f"+502 {random.randint(2000, 7999)}-{random.randint(1000, 9999)}"
        nacionalidad = random.choice(nacionalidades)
        
        pasajeros.append(Pasajero(
            id=i,
            uuid=uuid.uuid4(),
            nombre=nombre,
            email=email,
            pasaporte=pasaporte,
            dpi=dpi,
            telefono=telefono,
            nacionalidad=nacionalidad
        ))
        
    print(f" -> {len(pasajeros):,} pasajeros generados exitosamente.")
    return pasajeros

def generar_flota_aeronaves(cantidad: int = 60) -> List[Aeronave]:
    aeronaves = []
    prefijos = ["TG-", "XA-", "N", "HP-", "HK-", "EC-"]
    for i in range(1, cantidad + 1):
        modelo = random.choice(MODELOS_AERONAVE)
        aerolinea = random.choice(AEROLINEAS)
        matricula = f"{random.choice(prefijos)}{random.randint(100, 999)}{chr(random.randint(65, 90))}"
        aeronaves.append(Aeronave(
            id=i,
            modelo=modelo,
            aerolinea_id=aerolinea["id"],
            matricula=matricula
        ))
    return aeronaves

def generar_fecha_aleatoria(start_date: datetime.date, end_date: datetime.date) -> datetime.datetime:
    time_between_dates = end_date - start_date
    days_between_dates = time_between_dates.days
    random_number_of_days = random.randrange(days_between_dates)
    random_date = start_date + datetime.timedelta(days=random_number_of_days)
    random_time = datetime.time(
        hour=random.randint(0, 23),
        minute=random.randint(0, 59),
        second=random.randint(0, 59)
    )
    return datetime.datetime.combine(random_date, random_time)

def generar_vuelos(cantidad: int, aeronaves: List[Aeronave]) -> List[Vuelo]:
    print(f"\n[2/5] Generando {cantidad:,} vuelos (2018 - agosto 2026)...")
    start_date = datetime.date(2018, 1, 1)
    end_date = datetime.date(2026, 8, 31)
    
    estados_vuelo = [EstadoVuelo.COMPLETADO, EstadoVuelo.PROGRAMADO, EstadoVuelo.RETRASADO, EstadoVuelo.CANCELADO]
    pesos_estados = [0.82, 0.10, 0.05, 0.03]
    
    vuelos = []
    for i in range(1, cantidad + 1):
        origen, destino = random.sample(AEROPUERTOS, 2)
        salida = generar_fecha_aleatoria(start_date, end_date)
        duracion = datetime.timedelta(hours=random.randint(1, 11), minutes=random.randint(15, 55))
        llegada = salida + duracion
        estado = random.choices(estados_vuelo, weights=pesos_estados)[0]
        periodo = salida.strftime("%Y-%m")
        
        vuelos.append(Vuelo(
            id=i,
            uuid=uuid.uuid4(),
            numero_vuelo=random.randint(101, 9999),
            aeronave=random.choice(aeronaves),
            aeropuerto_origen=origen["nombre"],
            aeropuerto_destino=destino["nombre"],
            fecha_salida=salida,
            fecha_llegada=llegada,
            estado_vuelo=estado,
            periodo=periodo
        ))
    print(f" -> {len(vuelos):,} vuelos generados exitosamente.")
    return vuelos

def simular_reservas_y_preparar_tablas(
    pasajeros: List[Pasajero],
    vuelos: List[Vuelo],
    min_reservas: int = 100000
) -> Tuple[List[tuple], List[tuple], List[tuple], List[tuple], List[tuple]]:
    print(f"\n[3/5] Simulando reservas (mínimo {min_reservas:,}) con 100% de cobertura y límite de 20 vuelos...")
    
    vuelos_por_pasajero: Dict[int, int] = defaultdict(int)
    
    pasajeros_sin_vuelo = list(range(len(pasajeros)))
    random.shuffle(pasajeros_sin_vuelo)
    
    pasajeros_elegibles = list(range(len(pasajeros)))
    pos_en_elegibles = {idx: pos for pos, idx in enumerate(pasajeros_elegibles)}
    
    data_asientos_por_clase = []
    data_historial_pasajero = []
    data_manifiesto_vuelo = []
    data_porcentaje_ocupacion = []
    data_top_vuelos = []
    
    total_reservas_creadas = 0
    numero_reserva_seq = 1000000
    
    rango_precios = {
        ClaseVuelo.ECONOMICA: (90.0, 380.0),
        ClaseVuelo.EJECUTIVA: (450.0, 1200.0),
        ClaseVuelo.PRIMERA_CLASE: (1500.0, 3500.0)
    }
    
    pbar = tqdm(total=len(vuelos), desc="Procesando vuelos y reservas")
    for vuelo in vuelos:
        modelo = vuelo.aeronave.modelo
        capacidad = modelo.capacidad_max
        
        tasa_ocupacion = random.uniform(0.40, 0.85)
        num_reservas_vuelo = int(capacidad * tasa_ocupacion)
        
        num_reservas_vuelo = min(num_reservas_vuelo, len(pasajeros_elegibles))
        if num_reservas_vuelo <= 0:
            pbar.update(1)
            continue
            
        asientos_seleccionados = set(random.sample(range(1, capacidad + 1), num_reservas_vuelo))
        
        c_primera = modelo.asientos_primera
        c_ejecutiva = modelo.asientos_ejecutiva
        
        ocupados_por_clase = {ClaseVuelo.ECONOMICA: 0, ClaseVuelo.EJECUTIVA: 0, ClaseVuelo.PRIMERA_CLASE: 0}
        capacidad_por_clase = {
            ClaseVuelo.PRIMERA_CLASE: modelo.asientos_primera,
            ClaseVuelo.EJECUTIVA: modelo.asientos_ejecutiva,
            ClaseVuelo.ECONOMICA: modelo.asientos_economica
        }
        
        total_ingresos_vuelo = Decimal("0.00")
        pasajeros_en_este_vuelo = set()
        
        for no_asiento in asientos_seleccionados:
            if no_asiento <= c_primera:
                clase = ClaseVuelo.PRIMERA_CLASE
            elif no_asiento <= c_primera + c_ejecutiva:
                clase = ClaseVuelo.EJECUTIVA
            else:
                clase = ClaseVuelo.ECONOMICA
                
            pasajero = None
            pasajero_idx = None
            
            while pasajeros_sin_vuelo:
                candidato_idx = pasajeros_sin_vuelo[-1]
                candidato = pasajeros[candidato_idx]
                if candidato.id not in pasajeros_en_este_vuelo:
                    pasajeros_sin_vuelo.pop()
                    pasajero_idx = candidato_idx
                    pasajero = candidato
                    break
                else:
                    break
                    
            if pasajero is None and pasajeros_elegibles:
                intentos = 0
                while intentos < 40:
                    idx_pos = random.randrange(len(pasajeros_elegibles))
                    candidato_idx = pasajeros_elegibles[idx_pos]
                    candidato = pasajeros[candidato_idx]
                    if candidato.id not in pasajeros_en_este_vuelo:
                        pasajero_idx = candidato_idx
                        pasajero = candidato
                        break
                    intentos += 1
                    
                if pasajero is None:
                    for candidato_idx in pasajeros_elegibles:
                        candidato = pasajeros[candidato_idx]
                        if candidato.id not in pasajeros_en_este_vuelo:
                            pasajero_idx = candidato_idx
                            pasajero = candidato
                            break
                            
            if pasajero is None:
                continue
                
            pasajeros_en_este_vuelo.add(pasajero.id)
            ocupados_por_clase[clase] += 1
            
            vuelos_por_pasajero[pasajero.id] += 1
            if vuelos_por_pasajero[pasajero.id] >= 20 and pasajero_idx in pos_en_elegibles:
                cur_pos = pos_en_elegibles[pasajero_idx]
                ultimo_idx = pasajeros_elegibles[-1]
                pasajeros_elegibles[cur_pos] = ultimo_idx
                pos_en_elegibles[ultimo_idx] = cur_pos
                pasajeros_elegibles.pop()
                del pos_en_elegibles[pasajero_idx]
                    
            numero_reserva_seq += 1
            reserva_id = uuid.uuid4()
            dias_antes = random.randint(1, 45)
            fecha_reserva = (vuelo.fecha_salida - datetime.timedelta(days=dias_antes)).date()
            
            if vuelo.estado_vuelo == EstadoVuelo.CANCELADO:
                estado_reserva = EstadoReserva.CANCELADA
                estado_pago = random.choice([EstadoPago.REEMBOLSADO, EstadoPago.PENDIENTE])
            else:
                estado_reserva = random.choices(
                    [EstadoReserva.CONFIRMADA, EstadoReserva.PENDIENTE, EstadoReserva.CANCELADA],
                    weights=[0.92, 0.05, 0.03]
                )[0]
                if estado_reserva == EstadoReserva.CONFIRMADA:
                    estado_pago = random.choices([EstadoPago.PAGADO, EstadoPago.PENDIENTE], weights=[0.95, 0.05])[0]
                elif estado_reserva == EstadoReserva.CANCELADA:
                    estado_pago = EstadoPago.REEMBOLSADO
                else:
                    estado_pago = EstadoPago.PENDIENTE
                    
            min_p, max_p = rango_precios[clase]
            monto = Decimal(f"{random.uniform(min_p, max_p):.2f}")
            if estado_pago == EstadoPago.PAGADO:
                total_ingresos_vuelo += monto
                
            fecha_limite = fecha_reserva + datetime.timedelta(days=10)
            segundos_ttl = int((fecha_limite - datetime.date.today()).total_seconds())
            ttl_fila = segundos_ttl if segundos_ttl > 0 else 864000

            data_historial_pasajero.append((
                pasajero.uuid,
                pasajero.nombre,
                fecha_reserva,
                vuelo.uuid,
                vuelo.numero_vuelo,
                reserva_id,
                numero_reserva_seq,
                vuelo.aeropuerto_origen,
                vuelo.aeropuerto_destino,
                no_asiento,
                clase,
                estado_reserva,
                estado_pago,
                monto,
                ttl_fila
            ))
            
            data_manifiesto_vuelo.append((
                vuelo.uuid,
                vuelo.numero_vuelo,
                no_asiento,
                clase,
                pasajero.uuid,
                pasajero.nombre,
                reserva_id,
                numero_reserva_seq,
                estado_reserva,
                estado_pago
            ))
            
            total_reservas_creadas += 1
            
        for c in ClaseVuelo.ALL:
            cap = capacidad_por_clase[c]
            if cap > 0:
                ocupados = ocupados_por_clase[c]
                disponibles = cap - ocupados
                data_asientos_por_clase.append((
                    disponibles,
                    ocupados,
                    vuelo.uuid,
                    vuelo.numero_vuelo,
                    c
                ))
                
        total_ocupados_vuelo = sum(ocupados_por_clase.values())
        pct = Decimal(f"{(total_ocupados_vuelo / capacidad) * 100:.2f}")
        data_porcentaje_ocupacion.append((
            vuelo.aeropuerto_origen,
            vuelo.aeropuerto_destino,
            vuelo.periodo,
            vuelo.fecha_salida.date(),
            vuelo.uuid,
            vuelo.numero_vuelo,
            pct
        ))
        
        data_top_vuelos.append((
            vuelo.periodo,
            total_ingresos_vuelo,
            vuelo.uuid,
            vuelo.numero_vuelo,
            vuelo.fecha_salida.date()
        ))
        
        pbar.update(1)
    pbar.close()
    
    min_vuelos_real = min(vuelos_por_pasajero[p.id] for p in pasajeros)
    max_vuelos_real = max(vuelos_por_pasajero[p.id] for p in pasajeros)
    pasajeros_con_vuelos = sum(1 for p in pasajeros if vuelos_por_pasajero[p.id] >= 1)
    
    print(f"\n -> Total de reservas/asientos generados: {total_reservas_creadas:,}")
    print(f" -> Pasajeros con al menos un vuelo: {pasajeros_con_vuelos:,} de {len(pasajeros):,} ({pasajeros_con_vuelos/len(pasajeros)*100:.2f}%)")
    print(f" -> Mínimo de vuelos asignados a un solo pasajero: {min_vuelos_real} (Límite estricto: >= 1)")
    print(f" -> Máximo de vuelos asignados a un solo pasajero: {max_vuelos_real} (Límite estricto: <= 20)")
    
    assert min_vuelos_real >= 1, f"Error: Hay pasajeros sin vuelos asignados (mínimo={min_vuelos_real})"
    assert max_vuelos_real <= 20, f"Error: Pasajero excedió 20 vuelos ({max_vuelos_real})"
    assert total_reservas_creadas >= min_reservas, f"Error: No se alcanzó el mínimo de reservas ({total_reservas_creadas} < {min_reservas})"
    
    return (
        data_asientos_por_clase,
        data_historial_pasajero,
        data_manifiesto_vuelo,
        data_porcentaje_ocupacion,
        data_top_vuelos
    )

def conectar_cassandra(hosts: List[str] = None, port: int = 9042) -> Tuple[Cluster, any]:
    if hosts is None:
        hosts = ['127.0.0.1']
    print(f"\n[4/5] Conectando a Cassandra ({hosts}:{port})...")
    cluster = Cluster(
        hosts,
        port=port,
        connect_timeout=20,
        control_connection_timeout=20
    )
    session = cluster.connect('aerolinea_db')
    session.default_timeout = 30
    print(" -> Conexión establecida con Keyspace 'aerolinea_db'.")
    return cluster, session

def cargar_en_bloques(session, prepared_stmt, dataset: List[tuple], nombre_tabla: str, chunk_size: int = 5000, concurrency: int = 80):
    total = len(dataset)
    print(f"\n Insertando en '{nombre_tabla}' ({total:,} registros)...")
    
    start_time = time.time()
    with tqdm(total=total, desc=f" {nombre_tabla}") as pbar:
        for i in range(0, total, chunk_size):
            chunk = dataset[i : i + chunk_size]
            results = execute_concurrent_with_args(
                session,
                prepared_stmt,
                chunk,
                concurrency=concurrency,
                raise_on_first_error=False
            )
            fallos = 0
            for success, result in results:
                if not success:
                    fallos += 1
            if fallos > 0:
                print(f"  [ALERTA] {fallos} errores detectados en el bloque actual de {nombre_tabla}")
            pbar.update(len(chunk))
            
    elapsed = time.time() - start_time
    rate = total / elapsed if elapsed > 0 else 0
    print(f" -> '{nombre_tabla}' completado en {elapsed:.2f}s ({rate:.0f} filas/seg)")

def ejecutar_seeding():
    print("=" * 75)
    print(" INICIO DEL PROCESO DE SEEDING - CASSANDRA AIRLINE CLUSTER")
    print("=" * 75)
    
    total_start = time.time()
    
    pasajeros = generar_pasajeros(total=35000, seed=12345)
    flota = generar_flota_aeronaves(cantidad=60)
    vuelos = generar_vuelos(cantidad=2500, aeronaves=flota)
    
    (
        data_asientos,
        data_historial,
        data_manifiesto,
        data_ocupacion,
        data_top
    ) = simular_reservas_y_preparar_tablas(pasajeros, vuelos, min_reservas=100000)
    
    total_filas = (
        len(data_asientos) +
        len(data_historial) +
        len(data_manifiesto) +
        len(data_ocupacion) +
        len(data_top)
    )
    print(f"\nResumen de registros a insertar en Cassandra:")
    print(f" - aerolinea_db.asientos_por_clase:   {len(data_asientos):,} filas")
    print(f" - aerolinea_db.historial_pasajero:   {len(data_historial):,} filas")
    print(f" - aerolinea_db.manifiesto_vuelo:     {len(data_manifiesto):,} filas")
    print(f" - aerolinea_db.porcentaje_ocupacion: {len(data_ocupacion):,} filas")
    print(f" - aerolinea_db.top_vuelos:           {len(data_top):,} filas")
    print(f" TOTAL REGISTROS CASSANDRA:          {total_filas:,} filas")
    
    cluster, session = conectar_cassandra()
    
    print("\n[5/5] Preparando sentencias CQL e iniciando ingesta concurrente...")
    
    stmt_asientos = session.prepare("""
        UPDATE aerolinea_db.asientos_por_clase 
        SET asientos_disponibles = asientos_disponibles + ?,
            asientos_ocupados = asientos_ocupados + ?
        WHERE vuelo_id = ? AND numero_vuelo = ? AND clase = ?
    """)
    
    stmt_historial = session.prepare("""
        INSERT INTO aerolinea_db.historial_pasajero (
            pasajero_id, nombre_pasajero, fecha, vuelo_id, numero_vuelo,
            reserva_id, numero_reserva, aeropuerto_origen, aeropuerto_destino,
            no_asiento, clase, estado_reserva, estado_pago, monto
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        USING TTL ?
    """)
    
    stmt_manifiesto = session.prepare("""
        INSERT INTO aerolinea_db.manifiesto_vuelo (
            vuelo_id, numero_vuelo, no_asiento, clase, pasajero_id, nombre_pasajero,
            reserva_id, numero_reserva, estado_reserva, estado_pago
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """)
    
    stmt_ocupacion = session.prepare("""
        INSERT INTO aerolinea_db.porcentaje_ocupacion (
            aeropuerto_origen, aeropuerto_destino, periodo, fecha, vuelo_id, numero_vuelo, porcentaje_ocupacion
        ) VALUES (?, ?, ?, ?, ?, ?, ?)
    """)
    
    stmt_top = session.prepare("""
        INSERT INTO aerolinea_db.top_vuelos (
            periodo, total_ingresos, vuelo_id, numero_vuelo, fecha
        ) VALUES (?, ?, ?, ?, ?)
    """)
    
    cargar_en_bloques(session, stmt_asientos, data_asientos, "asientos_por_clase", chunk_size=3000, concurrency=50)
    cargar_en_bloques(session, stmt_historial, data_historial, "historial_pasajero", chunk_size=5000, concurrency=100)
    cargar_en_bloques(session, stmt_manifiesto, data_manifiesto, "manifiesto_vuelo", chunk_size=5000, concurrency=100)
    cargar_en_bloques(session, stmt_ocupacion, data_ocupacion, "porcentaje_ocupacion", chunk_size=3000, concurrency=50)
    cargar_en_bloques(session, stmt_top, data_top, "top_vuelos", chunk_size=3000, concurrency=50)
    
    cluster.shutdown()
    
    total_elapsed = time.time() - total_start
    print("\n" + "=" * 75)
    print(f" SEEDING COMPLETADO CON ÉXITO en {total_elapsed:.2f} segundos!")
    print(f" Total de registros generados e insertados: {total_filas:,}")
    print("=" * 75)

if __name__ == "__main__":
    ejecutar_seeding()
