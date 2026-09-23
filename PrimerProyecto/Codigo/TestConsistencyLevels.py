import sys
import os
import time
import uuid
import datetime
import subprocess
from decimal import Decimal
from statistics import mean, median

try:
    from cassandra import ConsistencyLevel, Unavailable, ReadTimeout, WriteTimeout, OperationTimedOut
    from cassandra.cluster import Cluster, NoHostAvailable
    from cassandra.query import SimpleStatement
except ImportError:
    print("Error: El paquete 'cassandra-driver' no está instalado.")
    sys.exit(1)

GREEN = "\033[92m"
RED = "\033[91m"
YELLOW = "\033[93m"
BLUE = "\033[94m"
CYAN = "\033[96m"
BOLD = "\033[1m"
RESET = "\033[0m"

LEVELS = {
    "ONE": ConsistencyLevel.ONE,
    "QUORUM": ConsistencyLevel.QUORUM,
    "ALL": ConsistencyLevel.ALL
}

DEFAULT_VUELO_ID = uuid.UUID("112f8271-8801-420b-b1c6-6be32fb3c206")

def conectar_cluster(hosts=None, port=9042):
    if hosts is None:
        hosts = ['127.0.0.1']
    cluster = Cluster(
        hosts,
        port=port,
        connect_timeout=5,
        control_connection_timeout=5
    )
    session = cluster.connect('aerolinea_db')
    session.default_timeout = 5
    return cluster, session

def ejecutar_lectura_test(session, consistency_enum, iterations=20, vuelo_id=DEFAULT_VUELO_ID):
    query_str = "SELECT vuelo_id, clase, asientos_disponibles, asientos_ocupados FROM asientos_por_clase WHERE vuelo_id = %s"
    statement = SimpleStatement(query_str, consistency_level=consistency_enum)
    
    latencies = []
    successes = 0
    failures = 0
    error_msg = None

    for _ in range(iterations):
        t0 = time.perf_counter()
        try:
            res = session.execute(statement, (vuelo_id,))
            _ = list(res)
            t1 = time.perf_counter()
            latencies.append((t1 - t0) * 1000.0)
            successes += 1
        except (Unavailable, ReadTimeout, OperationTimedOut, NoHostAvailable) as e:
            failures += 1
            if error_msg is None:
                error_msg = type(e).__name__ + ": " + str(e).split('\n')[0]
        except Exception as e:
            failures += 1
            if error_msg is None:
                error_msg = type(e).__name__

    return {
        "successes": successes,
        "failures": failures,
        "total": iterations,
        "availability_pct": (successes / iterations) * 100.0,
        "avg_ms": mean(latencies) if latencies else None,
        "min_ms": min(latencies) if latencies else None,
        "max_ms": max(latencies) if latencies else None,
        "p95_ms": sorted(latencies)[int(len(latencies) * 0.95)] if latencies else None,
        "error": error_msg
    }

def ejecutar_escritura_test(session, consistency_enum, iterations=20):
    query_str = """
        INSERT INTO historial_pasajero (
            pasajero_id, fecha, reserva_id, nombre_pasajero, numero_reserva,
            numero_vuelo, aeropuerto_origen, aeropuerto_destino, no_asiento,
            clase, estado_reserva, estado_pago, monto
        ) VALUES (
            %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s
        ) USING TTL 60;
    """
    statement = SimpleStatement(query_str, consistency_level=consistency_enum)
    
    latencies = []
    successes = 0
    failures = 0
    error_msg = None
    dummy_pasajero = uuid.uuid4()
    today = datetime.date.today()

    for i in range(iterations):
        reserva_id = uuid.uuid4()
        params = (
            dummy_pasajero, today, reserva_id, "Test Consistency", 999000 + i,
            101, "Aeropuerto Test Origen", "Aeropuerto Test Destino", 1,
            "económica", "confirmada", "pagado", Decimal("150.00")
        )
        t0 = time.perf_counter()
        try:
            session.execute(statement, params)
            t1 = time.perf_counter()
            latencies.append((t1 - t0) * 1000.0)
            successes += 1
        except (Unavailable, WriteTimeout, OperationTimedOut, NoHostAvailable) as e:
            failures += 1
            if error_msg is None:
                error_msg = type(e).__name__ + ": " + str(e).split('\n')[0]
        except Exception as e:
            failures += 1
            if error_msg is None:
                error_msg = type(e).__name__

    return {
        "successes": successes,
        "failures": failures,
        "total": iterations,
        "availability_pct": (successes / iterations) * 100.0,
        "avg_ms": mean(latencies) if latencies else None,
        "min_ms": min(latencies) if latencies else None,
        "max_ms": max(latencies) if latencies else None,
        "p95_ms": sorted(latencies)[int(len(latencies) * 0.95)] if latencies else None,
        "error": error_msg
    }

def obtener_estado_nodos():
    try:
        res = subprocess.run(
            ["docker", "exec", "cassandra-node1", "nodetool", "status"],
            capture_output=True, text=True, check=True
        )
        return [l for l in res.stdout.split('\n') if l.startswith(('UN', 'DN', 'UJ', 'UL'))]
    except Exception:
        try:
            res = subprocess.run(
                ["docker", "ps", "--format", "{{.Names}}: {{.Status}}", "--filter", "name=cassandra-node"],
                capture_output=True, text=True, check=True
            )
            return res.stdout.strip().split('\n')
        except Exception as e:
            return [str(e)]

def correr_suite_escenario(session, escenario_nombre, iterations=25):
    print(f"\n{BOLD}{BLUE}{'='*80}{RESET}")
    print(f"{BOLD}{BLUE} ESCENARIO: {escenario_nombre}{RESET}")
    print(f"{BOLD}{BLUE}{'='*80}{RESET}")
    
    print("\n[+] Verificando topología del clúster...")
    for nodo_info in obtener_estado_nodos():
        print(f"    {nodo_info}")

    resultados = []
    
    for op_tipo in ["LECTURA", "ESCRITURA"]:
        print(f"\n{BOLD}{'--- Pruebas de ' + op_tipo + ' ---':^80}{RESET}")
        for cl_nombre, cl_enum in LEVELS.items():
            print(f"  > Evaluando Consistency Level: {BOLD}{cl_nombre}{RESET} ... ", end="", flush=True)
            if op_tipo == "LECTURA":
                metrics = ejecutar_lectura_test(session, cl_enum, iterations=iterations)
            else:
                metrics = ejecutar_escritura_test(session, cl_enum, iterations=iterations)
                
            metrics["escenario"] = escenario_nombre
            metrics["operacion"] = op_tipo
            metrics["cl"] = cl_nombre
            resultados.append(metrics)
            
            if metrics["availability_pct"] == 100.0:
                status_color = GREEN
                status_str = f"DISPONIBLE (100%) - Latencia Promedio: {metrics['avg_ms']:.2f} ms (P95: {metrics['p95_ms']:.2f} ms)"
            elif metrics["availability_pct"] > 0:
                status_color = YELLOW
                status_str = f"PARCIAL ({metrics['availability_pct']:.1f}%) - Fallas detectadas"
            else:
                status_color = RED
                status_str = f"NO DISPONIBLE (0%) - Error: {metrics['error']}"
                
            print(f"{status_color}{status_str}{RESET}")

    return resultados

def imprimir_tabla_comparativa(todos_los_resultados):
    print(f"\n\n{BOLD}{'='*100}{RESET}")
    print(f"{BOLD}{CYAN}{'TABLA COMPARATIVA GLOBAL DE CONSISTENCY LEVELS Y TOLERANCIA A FALLOS':^100}{RESET}")
    print(f"{BOLD}{'='*100}{RESET}")
    header = f"{'Escenario':<28} | {'Op':<9} | {'CL':<8} | {'Disponibilidad':<14} | {'Lat. Media':<11} | {'P95 (ms)':<9} | {'Diagnóstico / Causa'}"
    print(f"{BOLD}{header}{RESET}")
    print("-" * 100)
    
    for r in todos_los_resultados:
        esc = r["escenario"]
        op = r["operacion"]
        cl = r["cl"]
        disp = f"{r['availability_pct']:.1f}% ({r['successes']}/{r['total']})"
        lat_avg = f"{r['avg_ms']:.2f} ms" if r["avg_ms"] is not None else "N/A"
        lat_p95 = f"{r['p95_ms']:.2f} ms" if r["p95_ms"] is not None else "N/A"
        
        if r["availability_pct"] == 100.0:
            diag = "Éxito total. Quorum alcanzado."
            color = GREEN
        elif r["availability_pct"] > 0:
            diag = f"Intermitente. {r['error'][:30]}..."
            color = YELLOW
        else:
            diag = f"Fallo esperado. {r['error'][:35]}..."
            color = RED
            
        fila = f"{esc:<28} | {op:<9} | {cl:<8} | {disp:<14} | {lat_avg:<11} | {lat_p95:<9} | {diag}"
        print(f"{color}{fila}{RESET}")
    print(f"{'='*100}\n")

def detener_contenedor(nombre):
    print(f"\n{BOLD}{YELLOW}[DETENIENDO CONTENEDOR]{RESET} {nombre}...")
    subprocess.run(["docker", "stop", nombre], check=True)
    print("Esperando propagación en Gossip (6s)...")
    time.sleep(6)

def arrancar_contenedor(nombre):
    print(f"\n{BOLD}{CYAN}[ARRANCANDO CONTENEDOR]{RESET} {nombre}...")
    subprocess.run(["docker", "start", nombre], check=False)

def ejecutar_benchmark_completo():
    print(f"{BOLD}{CYAN}")
    print("*" * 85)
    print(" INICIO DE EVALUACIÓN AUTOMATIZADA DE CONSISTENCY LEVELS (ONE, QUORUM, ALL)")
    print(" Tolerancia a Fallos y Alta Disponibilidad en Clúster de 3 Nodos (RF = 3)")
    print("*" * 85)
    print(f"{RESET}")
    
    cluster, session = conectar_cluster(['127.0.0.1'], 9042)
    todos_los_resultados = []

    try:
        res1 = correr_suite_escenario(session, "1. Clúster Óptimo (3/3 Nodos)", iterations=25)
        todos_los_resultados.extend(res1)

        detener_contenedor("cassandra-node3")
        res2 = correr_suite_escenario(session, "2. Falla 1 Nodo (2/3 Nodos)", iterations=25)
        todos_los_resultados.extend(res2)

        detener_contenedor("cassandra-node2")
        res3 = correr_suite_escenario(session, "3. Falla 2 Nodos (1/3 Nodos)", iterations=25)
        todos_los_resultados.extend(res3)

    finally:
        arrancar_contenedor("cassandra-node2")
        time.sleep(8)
        arrancar_contenedor("cassandra-node3")
        print("\nEsperando convergencia y estado saludable del clúster (20s)...")
        time.sleep(20)
        print("[+] Verificando estado final tras recuperación:")
        for l in obtener_estado_nodos():
            print(f"    {l}")

        cluster.shutdown()

    imprimir_tabla_comparativa(todos_los_resultados)
    return todos_los_resultados

def main():
    import argparse
    parser = argparse.ArgumentParser(description="Test de Consistency Levels y Tolerancia a Fallos en Cassandra")
    parser.add_argument("--auto", action="store_true", help="Ejecutar ciclo completo deteniendo y arrancando contenedores con Docker")
    parser.add_argument("--current", action="store_true", help="Evaluar únicamente el estado actual del clúster sin detener contenedores")
    parser.add_argument("--iterations", type=int, default=25, help="Número de iteraciones por prueba (default: 25)")
    args = parser.parse_args()

    if args.current:
        cluster, session = conectar_cluster(['127.0.0.1'], 9042)
        res = correr_suite_escenario(session, "Estado Actual del Clúster", iterations=args.iterations)
        cluster.shutdown()
        imprimir_tabla_comparativa(res)
    else:
        ejecutar_benchmark_completo()

if __name__ == "__main__":
    main()
