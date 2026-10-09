import argparse
import os
import sys
import random
import csv
from pathlib import Path
from neo4j import GraphDatabase

COCINAS = [
    {
        "nombre": "Italiana",
        "nombre_tipo": "Italiana",
        "descripcion": "Pastas frescas, pizzas artesanales a la lena y risottos tradicionales."
    },
    {
        "nombre": "Mexicana",
        "nombre_tipo": "Mexicana",
        "descripcion": "Especialidades mexicanas con maiz criollo, chiles y recetas de tradicion."
    },
    {
        "nombre": "Japonesa",
        "nombre_tipo": "Japonesa",
        "descripcion": "Sushi fresco, ramen artesanal y cortes de alta precision de pescado."
    },
    {
        "nombre": "China",
        "nombre_tipo": "China",
        "descripcion": "Salteados al wok, dim sum al vapor y combinaciones agridulces orientales."
    },
    {
        "nombre": "Francesa",
        "nombre_tipo": "Francesa",
        "descripcion": "Alta cocina francesa, salsas complejas y tecnicas clasicas de reposteria."
    },
    {
        "nombre": "Espanola",
        "nombre_tipo": "Espanola",
        "descripcion": "Tapas ibericas, paellas a la lena y mariscos frescos del mediterraneo."
    },
    {
        "nombre": "Argentina",
        "nombre_tipo": "Argentina",
        "descripcion": "Cortes finos a las brasas, empanadas caseras y tradicion de asado."
    },
    {
        "nombre": "Peruana",
        "nombre_tipo": "Peruana",
        "descripcion": "Ceviches clasicos, tiraditos y platillos criollos de tradicion andina."
    },
    {
        "nombre": "Tailandesa",
        "nombre_tipo": "Tailandesa",
        "descripcion": "Currys aromaticos, fideos salteados y notas equilibradas de limon y jengibre."
    },
    {
        "nombre": "India",
        "nombre_tipo": "India",
        "descripcion": "Especias milenarias, coccion tandoori y currys tradicionales con pan naan."
    },
    {
        "nombre": "Mediterranea",
        "nombre_tipo": "Mediterranea",
        "descripcion": "Aceite de oliva virgen, vegetales de estacion y pescados a la plancha."
    },
    {
        "nombre": "Estadounidense",
        "nombre_tipo": "Estadounidense",
        "descripcion": "Hamburguesas ahumadas, costillas barbecue y cocina urbana reconfortante."
    },
    {
        "nombre": "Guatemalteca",
        "nombre_tipo": "Guatemalteca",
        "descripcion": "Recados mayas tradicionales, pepian, kakik y tortillas de comal."
    },
    {
        "nombre": "Libanesa",
        "nombre_tipo": "Libanesa",
        "descripcion": "Hummus artesanal, falafel crujiente, shawarma y ensaladas con tahini."
    },
    {
        "nombre": "Vegetariana",
        "nombre_tipo": "Vegetariana",
        "descripcion": "Platillos innovadores a base de plantas y vegetales organicos seleccionados."
    },
    {
        "nombre": "Mariscos",
        "nombre_tipo": "Mariscos",
        "descripcion": "Especialidades marinas preparadas a las brasas, al vapor y al ajillo."
    },
    {
        "nombre": "Parrillada",
        "nombre_tipo": "Parrillada",
        "descripcion": "Asados y embutidos de calidad preparados al fuego directo de carbon."
    },
    {
        "nombre": "Fusion",
        "nombre_tipo": "Fusion",
        "descripcion": "Integracion creativa y experimental de tecnicas culinarias del mundo."
    }
]

PLATILLOS = [
    {"nombre": "Pizza Margherita", "precio": 85.0, "descripcion": "Salsa de tomate San Marzano, mozzarella fresca y albahaca."},
    {"nombre": "Spaghetti Carbonara", "precio": 95.0, "descripcion": "Pasta larga con guanciale crujiente, yema de huevo y pecorino."},
    {"nombre": "Lasagna Bolognese", "precio": 110.0, "descripcion": "Capas de pasta fresca horneadas con salsa de carne y bechamel."},
    {"nombre": "Risotto de Hongos Porcini", "precio": 125.0, "descripcion": "Arroz arborio cocido lentamente con setas y queso parmesano."},
    {"nombre": "Ravioles de Ricotta y Espinaca", "precio": 105.0, "descripcion": "Pasta rellena banada en mantequilla de salvia y nueces."},
    {"nombre": "Ossobuco a la Milanesa", "precio": 145.0, "descripcion": "Jarrete de ternera estofado servido con gremolata aromatica."},
    {"nombre": "Tacos al Pastor con Pina", "precio": 65.0, "descripcion": "Tres tacos de cerdo marinado al achiote con pina asada."},
    {"nombre": "Enchiladas Suizas Gratinadas", "precio": 78.0, "descripcion": "Tortillas rellenas de pollo con salsa verde cremosa y queso."},
    {"nombre": "Mole Poblano con Pollo", "precio": 95.0, "descripcion": "Pieza de pollo banada en mole complejo de chiles y cacao."},
    {"nombre": "Chiles en Nogada Tradicionales", "precio": 130.0, "descripcion": "Chile poblano relleno de picadillo con salsa de nuez de Castilla."},
    {"nombre": "Cochinita Pibil Yucateca", "precio": 88.0, "descripcion": "Carne de cerdo horneada en hoja de platano con cebolla morada."},
    {"nombre": "Sushi Roll Dragon Especial", "precio": 92.0, "descripcion": "Rollo de camaron tempura cubierto de aguacate y anguila."},
    {"nombre": "Ramen Tonkotsu Tradicional", "precio": 85.0, "descripcion": "Caldo concentrado de cerdo, fideos artesanales y huevo ajitsuke."},
    {"nombre": "Sashimi Mixto Premium", "precio": 140.0, "descripcion": "Cortes selectos de salmon, atun rojo y pesca blanca del dia."},
    {"nombre": "Gyozas de Cerdo al Vapor", "precio": 60.0, "descripcion": "Empanaditas japonesas doradas al sarten rellenas de carne y col."},
    {"nombre": "Tempura de Mariscos y Vegetales", "precio": 115.0, "descripcion": "Rebozado ligero y crujiente servido con salsa tentsuyu."},
    {"nombre": "Pato Laqueado Pekin", "precio": 185.0, "descripcion": "Piel crocante servida con crepas finas, cebollin y salsa hoisin."},
    {"nombre": "Pollo Kung Pao con Mani", "precio": 82.0, "descripcion": "Salteado picante de pollo con chiles secos, cacahuates y verduras."},
    {"nombre": "Arroz Frito Yangzhou", "precio": 65.0, "descripcion": "Arroz al wok con cerdo asado, camarones, huevo y vegetales."},
    {"nombre": "Dim Sum de Camaron al Vapor", "precio": 75.0, "descripcion": "Canastas al vapor rellenas de camarones frescos y jengibre."},
    {"nombre": "Cerdo Agridulce con Pimientos", "precio": 85.0, "descripcion": "Bocados de cerdo fritos salteados en salsa de pina y pimientos."},
    {"nombre": "Boeuf Bourguignon Tradicional", "precio": 160.0, "descripcion": "Estofado frances de res al vino tinto con zanahorias y champinones."},
    {"nombre": "Ratatouille Campestre", "precio": 85.0, "descripcion": "Guiso provenzal de berenjena, calabacin, pimiento y tomate."},
    {"nombre": "Souffle de Queso Gruyere", "precio": 95.0, "descripcion": "Esponjosa preparacion horneada con queso suizo madurado."},
    {"nombre": "Confit de Pato con Papas Salteadas", "precio": 175.0, "descripcion": "Muslo de pato cocinado lentamente en su propia grasa."},
    {"nombre": "Crepas Suzette Flameadas", "precio": 70.0, "descripcion": "Crepas francesas banadas en salsa de mantequilla, naranja y licor."},
    {"nombre": "Paella Marinera Valenciana", "precio": 195.0, "descripcion": "Arroz con azafran, calamares, mejillones y camarones gigantes."},
    {"nombre": "Pulpo a la Gallega con Pimenton", "precio": 165.0, "descripcion": "Medallones de pulpo tierno sobre base de patatas hervidas."},
    {"nombre": "Tortilla Espanola con Cebolla", "precio": 60.0, "descripcion": "Clasica tortilla de patatas pochadas y huevos de corral."},
    {"nombre": "Croquetas de Jamon Iberico", "precio": 70.0, "descripcion": "Frituras cremosas con tropezones de jamon curado de bellota."},
    {"nombre": "Gambas al Ajillo Caseras", "precio": 110.0, "descripcion": "Camarones salteados en aceite de oliva con ajo laminado y guindilla."},
    {"nombre": "Bife de Chorizo a las Brasas", "precio": 190.0, "descripcion": "Corte de lomo ancho argentino servido con chimichurri de la casa."},
    {"nombre": "Asado de Tira Angus", "precio": 210.0, "descripcion": "Costillas de res asadas a fuego lento a la cruz."},
    {"nombre": "Empanadas Criollas de Carne Cortada", "precio": 45.0, "descripcion": "Relleno jugoso de carne cortada a cuchillo con cebolla y especias."},
    {"nombre": "Provoleta Asada con Oregano", "precio": 65.0, "descripcion": "Queso provolone fundido en cazuela de hierro fundido."},
    {"nombre": "Ojo de Bife Madurado", "precio": 225.0, "descripcion": "Corte premium con 30 dias de maduracion en seco."},
    {"nombre": "Ceviche Clasico de Corvina", "precio": 120.0, "descripcion": "Pescado fresco curado en zumo de limon con cebolla roja y aji limo."},
    {"nombre": "Lomo Saltado al Wok con Papas", "precio": 135.0, "descripcion": "Tiras de lomo salteadas con cebolla morada, tomate y salsa de soya."},
    {"nombre": "Causa Limena de Cangrejo", "precio": 85.0, "descripcion": "Masa de papa amarilla prensada con aji amarillo y pulpa de cangrejo."},
    {"nombre": "Aji de Gallina Tradicional", "precio": 95.0, "descripcion": "Pechuga deshilachada en crema espesa de aji amarillo y nueces."},
    {"nombre": "Tiradito de Salmon al Maracuya", "precio": 130.0, "descripcion": "Laminas finas de salmon con reduccion citrica de maracuya."},
    {"nombre": "Pad Thai Tradicional de Langostinos", "precio": 105.0, "descripcion": "Fideos de arroz salteados con tamarindo, brotes de soya y mani."},
    {"nombre": "Sopa Tom Yum Goong Especiada", "precio": 90.0, "descripcion": "Caldo agripicante con camarones, zacate de limon y galanga."},
    {"nombre": "Curry Verde con Pollo", "precio": 110.0, "descripcion": "Pollo guisado en leche de coco, pasta de curry verde y bambu."},
    {"nombre": "Pollo Tikka Masala Aromatico", "precio": 115.0, "descripcion": "Trozos de pollo marinados al horno en salsa de tomate y crema especiada."},
    {"nombre": "Biryani de Cordero con Especias", "precio": 145.0, "descripcion": "Arroz basmati aromatizado con azafran y cordero cocinado al vapor."},
    {"nombre": "Samosas de Vegetales al Curry", "precio": 55.0, "descripcion": "Triangulos crujientes rellenos de papa especiada y guisantes."},
    {"nombre": "Shawarma Mixto en Pan Pita", "precio": 70.0, "descripcion": "Carne asada al asador vertical con salsa tahini y encurtidos."},
    {"nombre": "Falafel Crujiente con Hummus", "precio": 60.0, "descripcion": "Croquetas de garbanzo y hierbas servidas sobre pure de garbanzo."},
    {"nombre": "Moussaka Griega de Berenjena", "precio": 125.0, "descripcion": "Capas de berenjena asada, carne picada especiada y salsa bechamel."},
    {"nombre": "Hamburguesa Angus Doble Queso", "precio": 95.0, "descripcion": "Doble torta de res angus con queso cheddar fundido y tocino."},
    {"nombre": "Costillas de Cerdo Ahumadas BBQ", "precio": 150.0, "descripcion": "Costillas tiernas cocidas a fuego lento banadas en salsa ahumada."},
    {"nombre": "Macarrones con Tres Quesos Horneados", "precio": 75.0, "descripcion": "Pasta corta en salsa cremosa de cheddar, fontina y gouda."},
    {"nombre": "Pepian Negro de Pollo Criollo", "precio": 85.0, "descripcion": "Recado ancestral guatemalteco elaborado con semillas tostadas."},
    {"nombre": "Kakik de Pavo Cobanero", "precio": 110.0, "descripcion": "Caldo colorado ceremonial con pavo y chile sambo de las Verapaces."},
    {"nombre": "Subanik Ancestral de Tres Carnes", "precio": 120.0, "descripcion": "Estofado kaqchikel de res, cerdo y pollo cocido en hoja de mashan."},
    {"nombre": "Jocon Verde de Pollo con Miltomate", "precio": 90.0, "descripcion": "Guiso verde elaborado con miltomate, culantro y chile dulce."},
    {"nombre": "Salmon Austral a la Parrilla", "precio": 175.0, "descripcion": "Filete de salmon sellado al carbon servido con esparragos tiernos."},
    {"nombre": "Langosta Entera a la Mantequilla", "precio": 280.0, "descripcion": "Cola de langosta caribena gratinada con ajo y mantequilla clarificada."},
    {"nombre": "Tiramisu Artesanal al Cafe", "precio": 55.0, "descripcion": "Capas de bizcocho soletilla empapadas en espresso con mascarpone."}
]

FIRST_NAMES = [
    "Alejandro", "Sofia", "Carlos", "Valentina", "Mateo", "Isabella", "Lucas", "Camila", "Daniel", "Mariana",
    "Diego", "Lucia", "Fernando", "Gabriel", "Valeria", "Javier", "Andrea", "Sebastian", "Paula", "Andres",
    "Natalia", "Emilio", "Daniela", "Manuel", "Victoria", "Leonardo", "Julieta", "Rodrigo", "Elena", "Gonzalo",
    "Claudia", "Marco", "Carmen", "Felipe", "Patricia", "Hugo", "Laura", "Ricardo", "Diana", "Roberto",
    "Sara", "Esteban", "Raquel", "Pablo", "Cristina", "Alvaro", "Irene", "Mario", "Alicia", "Hector"
]

LAST_NAMES = [
    "Martinez", "Rodriguez", "Gonzalez", "Hernandez", "Lopez", "Garcia", "Perez", "Sanchez", "Ramirez", "Torres",
    "Flores", "Rivera", "Gomez", "Diaz", "Reyes", "Morales", "Ortiz", "Gutierrez", "Castro", "Vargas",
    "Romero", "Mendoza", "Silva", "Medina", "Rojas", "Herrera", "Cruz", "Salazar", "Guzman", "Paredes",
    "Navarro", "Delgado", "Pena", "Cordero", "Aguilar", "Escobar", "Mendez", "Castillo", "Cabrera", "Fuentes"
]

PAISES = [
    "Guatemala", "Mexico", "Colombia", "Espana", "Argentina", "Peru", "Chile", "Costa Rica", "El Salvador", "Estados Unidos"
]

def generate_chefs(count=110):
    chefs = []
    used_names = set()
    nationalities = ["Guatemala", "Mexico", "Italia", "Espana", "Francia", "Argentina", "Peru", "Japon", "China", "Colombia"]
    for i in range(count):
        fn = FIRST_NAMES[i % len(FIRST_NAMES)]
        ln1 = LAST_NAMES[(i // 2) % len(LAST_NAMES)]
        ln2 = LAST_NAMES[(i * 3 + 7) % len(LAST_NAMES)]
        name = f"{fn} {ln1} {ln2}"
        if name in used_names:
            name = f"{fn} {ln1} {ln2} {i + 1}"
        used_names.add(name)
        year = 1965 + (i % 32)
        month = 1 + (i % 12)
        day = 1 + (i % 28)
        chefs.append({
            "nombre": name,
            "fecha_nacimiento": f"{year:04d}-{month:02d}-{day:02d}",
            "nacionalidad": nationalities[i % len(nationalities)]
        })
    return chefs

def generate_restaurants(count=210):
    prefixes = [
        "Trattoria", "Ristorante", "Osteria", "Taqueria", "El Rincon", "La Hacienda", "Bistro", "Brasserie",
        "El Meson", "Taberna", "Parrilla", "Cevicheria", "Casa", "Cocina", "Sabores de", "El Huerto",
        "Asador", "Cantina", "Terraza", "Bodega", "Comedor", "La Cabana", "Palacio", "Jardin", "Marisqueria"
    ]
    roots = [
        "Bella Italia", "Roma", "Napoli", "San Angel", "Chapultepec", "Guadalajara", "Tokio", "Kioto",
        "Pekin", "Shanghai", "Paris", "Provence", "Sevilla", "Madrid", "Buenos Aires", "La Pampa",
        "Lima", "Cusco", "Bangkok", "Antigua", "Jocotenango", "San Lucas", "Atitlan", "Quetzal",
        "Don Rodrigo", "Santa Clara", "Los Volcanes", "Mar del Plata", "El Pescador", "La Candelaria"
    ]
    suffixes = [
        "Gourmet", "Tradicional", "Central", "Real", "Artesanal", "del Valle", "del Bosque", "del Sol",
        "de la Plaza", "Mediterraneo", "Imperial", "Urbano", "de la Montana", "del Rio", "de la Costa"
    ]
    restaurants = []
    used_names = set()
    price_ranges = [(35.0, 75.0), (75.0, 160.0), (160.0, 320.0), (320.0, 650.0)]
    idx = 0
    for p in prefixes:
        for r in roots:
            for s in suffixes:
                if len(restaurants) >= count:
                    break
                name = f"{p} {r} {s}"
                if name not in used_names:
                    used_names.add(name)
                    year = 1985 + (idx % 38)
                    p_min, p_max = price_ranges[idx % 4]
                    desc = f"Experiencia gastronomica en {name}, destacando recetas selectas y un ambiente calido."
                    restaurants.append({
                        "nombre": name,
                        "anio_apertura": year,
                        "precio_minimo": p_min,
                        "precio_maximo": p_max,
                        "descripcion": desc
                    })
                    idx += 1
            if len(restaurants) >= count:
                break
        if len(restaurants) >= count:
            break
    return restaurants

def generate_users(count=520):
    users = [
        {"nombre": "Victor Martinez", "email": "victor@gmail.com", "edad": 28, "pais": "Guatemala"},
        {"nombre": "Pedro Lopez", "email": "pedro@gmail.com", "edad": 25, "pais": "Guatemala"},
        {"nombre": "Maria Hernandez", "email": "maria@gmail.com", "edad": 30, "pais": "Guatemala"}
    ]
    for i in range(len(users), count):
        fn = FIRST_NAMES[i % len(FIRST_NAMES)]
        ln = LAST_NAMES[(i * 3 + 1) % len(LAST_NAMES)]
        name = f"{fn} {ln}"
        email = f"user.{i + 1}.{fn.lower()}.{ln.lower()}@portal.com"
        age = 18 + (i % 55)
        country = PAISES[i % len(PAISES)]
        users.append({
            "nombre": name,
            "email": email,
            "edad": age,
            "pais": country
        })
    return users

def generate_relationships(users, restaurants, chefs, dishes, cuisines):
    rel_pertenece_a = []
    for i, resto in enumerate(restaurants):
        c1 = cuisines[i % len(cuisines)]["nombre"]
        rel_pertenece_a.append({"restaurante": resto["nombre"], "tipo_cocina": c1})
        if i % 2 == 0:
            c2 = cuisines[(i + 5) % len(cuisines)]["nombre"]
            if c2 != c1:
                rel_pertenece_a.append({"restaurante": resto["nombre"], "tipo_cocina": c2})

    rel_prepara = []
    styles = ["Tradicional", "Fusion", "De Autor", "Gourmet", "Contemporaneo", "Artesanal"]
    for i, chef in enumerate(chefs):
        num_dishes = 3 if i >= 12 else 4
        for j in range(num_dishes):
            d_idx = (i * 2 + j) % len(dishes)
            dish_name = dishes[d_idx]["nombre"]
            rel_prepara.append({
                "chef": chef["nombre"],
                "platillo": dish_name,
                "estilo": styles[(i + j) % len(styles)],
                "especialidad": True if j == 0 else False
            })

    rel_ofrece = []
    ofrece_pairs = set()
    for i, chef in enumerate(chefs[:12]):
        chef_dishes = [(i * 2 + j) % len(dishes) for j in range(4)]
        for d_idx in chef_dishes:
            dish_name = dishes[d_idx]["nombre"]
            dish_price = dishes[d_idx]["precio"]
            for target_r_idx in range(i, i + 5):
                r_name = restaurants[target_r_idx % len(restaurants)]["nombre"]
                pair = (r_name, dish_name)
                if pair not in ofrece_pairs:
                    ofrece_pairs.add(pair)
                    rel_ofrece.append({
                        "restaurante": r_name,
                        "platillo": dish_name,
                        "precio": dish_price,
                        "disponible": True
                    })

    for i, resto in enumerate(restaurants):
        dish_count = 18 if i < 10 else 9
        for j in range(dish_count):
            d_idx = (i * 3 + j) % len(dishes)
            dish_name = dishes[d_idx]["nombre"]
            dish_price = dishes[d_idx]["precio"]
            pair = (resto["nombre"], dish_name)
            if pair not in ofrece_pairs:
                ofrece_pairs.add(pair)
                rel_ofrece.append({
                    "restaurante": resto["nombre"],
                    "platillo": dish_name,
                    "precio": dish_price,
                    "disponible": True if (i + j) % 10 != 0 else False
                })

    rel_trabaja_en = []
    positions = ["Chef Ejecutivo", "Chef de Cuisine", "Sous Chef", "Chef Pastelero", "Chef de Partie"]
    trabaja_pairs = set()
    for i in range(12):
        chef = chefs[i]
        resto = restaurants[i]
        pair = (chef["nombre"], resto["nombre"])
        trabaja_pairs.add(pair)
        rel_trabaja_en.append({
            "chef": chef["nombre"],
            "restaurante": resto["nombre"],
            "fecha_inicio": f"201{5 + (i % 6)}-0{1 + (i % 9)}-15",
            "puesto": "Chef Ejecutivo"
        })

    for i in range(10):
        resto = restaurants[i]
        for c_offset in range(1, 4):
            c_idx = (12 + i * 3 + c_offset) % len(chefs)
            chef = chefs[c_idx]
            pair = (chef["nombre"], resto["nombre"])
            if pair not in trabaja_pairs:
                trabaja_pairs.add(pair)
                rel_trabaja_en.append({
                    "chef": chef["nombre"],
                    "restaurante": resto["nombre"],
                    "fecha_inicio": f"201{6 + (c_offset % 5)}-0{1 + (c_offset % 8)}-10",
                    "puesto": positions[c_offset % len(positions)]
                })

    for i in range(12, len(chefs)):
        chef = chefs[i]
        resto = restaurants[(i * 2) % len(restaurants)]
        pair = (chef["nombre"], resto["nombre"])
        if pair not in trabaja_pairs:
            trabaja_pairs.add(pair)
            rel_trabaja_en.append({
                "chef": chef["nombre"],
                "restaurante": resto["nombre"],
                "fecha_inicio": f"201{7 + (i % 5)}-0{1 + (i % 8)}-01",
                "puesto": positions[i % len(positions)]
            })

    rel_amigos = []
    amigos_pairs = set()

    def add_friendship(u1_idx, u2_idx, date_str):
        if u1_idx == u2_idx:
            return
        pair = tuple(sorted([u1_idx, u2_idx]))
        if pair not in amigos_pairs:
            amigos_pairs.add(pair)
            rel_amigos.append({
                "usuario1": users[pair[0]]["email"],
                "usuario2": users[pair[1]]["email"],
                "fecha_amistad": date_str
            })

    for f1 in [3, 4, 5, 6, 7]:
        add_friendship(0, f1, "2022-01-15")

    for f1, f2_list in [(3, [8, 9]), (4, [10, 11]), (5, [12, 13])]:
        for f2 in f2_list:
            add_friendship(f1, f2, "2022-03-20")

    for f2, f3_list in [(8, [14, 15]), (9, [16, 17]), (10, [18, 19, 20])]:
        for f3 in f3_list:
            add_friendship(f2, f3, "2022-06-10")

    add_friendship(1, 30, "2021-05-10")
    add_friendship(30, 31, "2021-08-15")
    add_friendship(31, 2, "2022-02-20")

    num_users = len(users)
    for i in range(num_users):
        add_friendship(i, (i + 1) % num_users, f"202{1 + (i % 3)}-0{1 + (i % 9)}-12")
        add_friendship(i, (i + 2) % num_users, f"202{1 + (i % 3)}-0{1 + (i % 9)}-18")
        if i % 3 == 0:
            add_friendship(i, (i + 17) % num_users, f"202{2 + (i % 2)}-0{1 + (i % 8)}-22")

    rel_le_gusta = []
    le_gusta_pairs = set()

    for u_idx in range(40, 90):
        user = users[u_idx]
        fav_c = "Japonesa"
        pair = (user["email"], fav_c)
        le_gusta_pairs.add(pair)
        rel_le_gusta.append({"usuario": user["email"], "tipo_cocina": fav_c, "nivel_interes": 5})
        for other_c in ["Francesa", "Tailandesa"]:
            pair = (user["email"], other_c)
            le_gusta_pairs.add(pair)
            rel_le_gusta.append({"usuario": user["email"], "tipo_cocina": other_c, "nivel_interes": 2})

    for u_idx in range(len(users)):
        if 40 <= u_idx < 90:
            continue
        user = users[u_idx]
        fav_c = cuisines[u_idx % len(cuisines)]["nombre"]
        pair = (user["email"], fav_c)
        if pair not in le_gusta_pairs:
            le_gusta_pairs.add(pair)
            rel_le_gusta.append({"usuario": user["email"], "tipo_cocina": fav_c, "nivel_interes": 5})
        sec_c = cuisines[(u_idx + 4) % len(cuisines)]["nombre"]
        pair = (user["email"], sec_c)
        if pair not in le_gusta_pairs:
            le_gusta_pairs.add(pair)
            rel_le_gusta.append({"usuario": user["email"], "tipo_cocina": sec_c, "nivel_interes": 3})

    rel_visito = []
    rel_califico = []

    for i in range(12):
        resto = restaurants[i]
        for rater_idx in range(50, 70):
            user = users[rater_idx]
            rel_califico.append({
                "usuario": user["email"],
                "restaurante": resto["nombre"],
                "puntuacion": 4 if (rater_idx + i) % 3 != 0 else 5,
                "fecha": f"2023-0{1 + (rater_idx % 8)}-15",
                "comentario": "Comida insuperable y excelente atencion del chef."
            })
            rel_visito.append({
                "usuario": user["email"],
                "restaurante": resto["nombre"],
                "fecha_visita": f"2023-0{1 + (rater_idx % 8)}-14",
                "consumo": 250.0 + (rater_idx % 10) * 15.0,
                "con_reserva": True if rater_idx % 2 == 0 else False
            })

    rec_restos = [restaurants[idx]["nombre"] for idx in range(20, 28)]
    friend_users = [users[idx]["email"] for idx in range(3, 21)]
    for f_email in friend_users:
        for r_name in rec_restos[:5]:
            rel_califico.append({
                "usuario": f_email,
                "restaurante": r_name,
                "puntuacion": 5,
                "fecha": "2023-05-18",
                "comentario": "Altamente recomendado por calidad y servicio."
            })

    rel_visito.append({
        "usuario": users[0]["email"],
        "restaurante": restaurants[50]["nombre"],
        "fecha_visita": "2023-02-10",
        "consumo": 120.0,
        "con_reserva": False
    })
    rel_visito.append({
        "usuario": users[0]["email"],
        "restaurante": restaurants[51]["nombre"],
        "fecha_visita": "2023-03-12",
        "consumo": 140.0,
        "con_reserva": True
    })

    infra_restos = [restaurants[idx]["nombre"] for idx in range(30, 45)]
    for idx, r_name in enumerate(infra_restos):
        for u_i in range(100, 115):
            user = users[u_i]
            rel_visito.append({
                "usuario": user["email"],
                "restaurante": r_name,
                "fecha_visita": f"2023-0{1 + (u_i % 7)}-10",
                "consumo": 90.0 + (u_i % 5) * 10.0,
                "con_reserva": True if u_i % 10 != 0 else False
            })
        for u_i in range(115, 125):
            user = users[u_i]
            rel_califico.append({
                "usuario": user["email"],
                "restaurante": r_name,
                "puntuacion": 2 if u_i % 2 == 0 else 3,
                "fecha": f"2023-0{1 + (u_i % 7)}-11",
                "comentario": "Servicio deficiente y tiempos de espera largos."
            })

    italiana_restos = [r["nombre"] for r in restaurants if any(p["restaurante"] == r["nombre"] and p["tipo_cocina"] == "Italiana" for p in rel_pertenece_a)]
    for u_idx in range(40, 90):
        user = users[u_idx]
        for k in range(5):
            target_resto = italiana_restos[(u_idx + k) % len(italiana_restos)]
            rel_visito.append({
                "usuario": user["email"],
                "restaurante": target_resto,
                "fecha_visita": f"2023-0{1 + (k % 8)}-20",
                "consumo": 150.0 + k * 10,
                "con_reserva": False
            })

    comments_by_score = {
        5: ["Exquisito en todo sentido, sabor inolvidable.", "Maravillosa atencion y presentacion impecable."],
        4: ["Muy buena comida y ambiente acogedor.", "Recomendable para visitar con familia."],
        3: ["Aceptable, aunque esperaba mayor variedad.", "Buena comida pero atencion mejorable."],
        2: ["Precios muy altos para las porciones servidas.", "El servicio tardo demasiado tiempo."],
        1: ["Mala experiencia general, no volveria.", "Platos frios y pesima atencion."]
    }

    for u_idx in range(130, len(users)):
        user = users[u_idx]
        num_visits = 4 + (u_idx % 4)
        for v in range(num_visits):
            r_idx = (u_idx * 5 + v * 7) % len(restaurants)
            resto = restaurants[r_idx]
            is_reserva = True if (u_idx + v) % 3 == 0 else False
            consumo_base = (resto["precio_minimo"] + resto["precio_maximo"]) / 2.0
            consumo_variacion = ((u_idx * 3 + v) % 40) - 20 + ((r_idx % 7) - 3) * 15.0
            consumo_final = round(max(resto["precio_minimo"] * 0.5, consumo_base + consumo_variacion), 2)
            rel_visito.append({
                "usuario": user["email"],
                "restaurante": resto["nombre"],
                "fecha_visita": f"2023-0{1 + (v % 9)}-14",
                "consumo": consumo_final,
                "con_reserva": is_reserva
            })
            if v % 2 == 0:
                score = 3 + ((u_idx + v) % 3)
                rel_califico.append({
                    "usuario": user["email"],
                    "restaurante": resto["nombre"],
                    "puntuacion": score,
                    "fecha": f"2023-0{1 + (v % 9)}-15",
                    "comentario": comments_by_score[score][(u_idx + v) % len(comments_by_score[score])]
                })

    return {
        "PERTENECE_A": rel_pertenece_a,
        "PREPARA": rel_prepara,
        "OFRECE": rel_ofrece,
        "TRABAJA_EN": rel_trabaja_en,
        "ES_AMIGO_DE": rel_amigos,
        "LE_GUSTA": rel_le_gusta,
        "VISITO": rel_visito,
        "CALIFICO": rel_califico
    }

def create_constraints(session):
    queries = [
        "CREATE CONSTRAINT unique_user_email IF NOT EXISTS FOR (u:Usuario) REQUIRE u.email IS UNIQUE;",
        "CREATE CONSTRAINT unique_restaurant_name IF NOT EXISTS FOR (r:Restaurante) REQUIRE r.nombre IS UNIQUE;",
        "CREATE CONSTRAINT unique_type_name IF NOT EXISTS FOR (t:TipoCocina) REQUIRE t.nombre IS UNIQUE;",
        "CREATE CONSTRAINT unique_chef_name IF NOT EXISTS FOR (c:Chef) REQUIRE c.nombre IS UNIQUE;",
        "CREATE CONSTRAINT unique_dish_name IF NOT EXISTS FOR (p:Platillo) REQUIRE p.nombre IS UNIQUE;",
        "CREATE INDEX tipo_cocina_nombre_tipo IF NOT EXISTS FOR (t:TipoCocina) ON (t.nombre_tipo);"
    ]
    for q in queries:
        session.run(q)

def clear_database(session):
    session.run("MATCH (n) DETACH DELETE n;")

def batch_unwind(session, cypher_query, items, batch_size=500):
    for i in range(0, len(items), batch_size):
        batch = items[i:i + batch_size]
        session.run(cypher_query, batch=batch)

def export_to_csv(data_dict, output_dir):
    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)
    for name, items in data_dict.items():
        if not items:
            continue
        file_path = out_path / f"{name}.csv"
        keys = items[0].keys()
        with open(file_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=keys)
            writer.writeheader()
            writer.writerows(items)

def load_data_to_neo4j(uri, user, password, database, clear=False, export_dir=None):
    random.seed(42)
    cuisines = COCINAS
    dishes = PLATILLOS
    chefs = generate_chefs(110)
    restaurants = generate_restaurants(210)
    users = generate_users(520)
    relationships = generate_relationships(users, restaurants, chefs, dishes, cuisines)

    if export_dir:
        all_data = {
            "TipoCocina": cuisines,
            "Platillo": dishes,
            "Chef": chefs,
            "Restaurante": restaurants,
            "Usuario": users,
            **relationships
        }
        export_to_csv(all_data, export_dir)
        print(f"[INFO] Datos exportados a archivos CSV en: {export_dir}")

    driver = GraphDatabase.driver(uri, auth=(user, password))
    with driver.session(database=database) as session:
        if clear:
            print("[INFO] Limpiando base de datos existente...")
            clear_database(session)

        print("[INFO] Creando constraints e indices...")
        create_constraints(session)

        print("[INFO] Insertando nodos de TipoCocina...")
        q_cuisines = """
        UNWIND $batch AS row
        MERGE (t:TipoCocina {nombre: row.nombre})
        SET t.nombre_tipo = row.nombre_tipo,
            t.descripcion = row.descripcion;
        """
        batch_unwind(session, q_cuisines, cuisines)

        print("[INFO] Insertando nodos de Platillo...")
        q_dishes = """
        UNWIND $batch AS row
        MERGE (p:Platillo {nombre: row.nombre})
        SET p.precio = toFloat(row.precio),
            p.descripcion = row.descripcion;
        """
        batch_unwind(session, q_dishes, dishes)

        print("[INFO] Insertando nodos de Chef...")
        q_chefs = """
        UNWIND $batch AS row
        MERGE (c:Chef {nombre: row.nombre})
        SET c.fecha_nacimiento = row.fecha_nacimiento,
            c.nacionalidad = row.nacionalidad;
        """
        batch_unwind(session, q_chefs, chefs)

        print("[INFO] Insertando nodos de Restaurante...")
        q_restaurants = """
        UNWIND $batch AS row
        MERGE (r:Restaurante {nombre: row.nombre})
        SET r.anio_apertura = toInteger(row.anio_apertura),
            r.precio_minimo = toFloat(row.precio_minimo),
            r.precio_maximo = toFloat(row.precio_maximo),
            r.descripcion = row.descripcion
        REMOVE r.rango_precios;
        """
        batch_unwind(session, q_restaurants, restaurants)

        print("[INFO] Insertando nodos de Usuario...")
        q_users = """
        UNWIND $batch AS row
        MERGE (u:Usuario {email: row.email})
        SET u.nombre = row.nombre,
            u.edad = toInteger(row.edad),
            u.pais = row.pais;
        """
        batch_unwind(session, q_users, users)

        print("[INFO] Insertando relaciones PERTENECE_A...")
        q_pertenece = """
        UNWIND $batch AS row
        MATCH (r:Restaurante {nombre: row.restaurante})
        MATCH (t:TipoCocina {nombre: row.tipo_cocina})
        MERGE (r)-[:PERTENECE_A]->(t);
        """
        batch_unwind(session, q_pertenece, relationships["PERTENECE_A"])

        print("[INFO] Insertando relaciones PREPARA...")
        q_prepara = """
        UNWIND $batch AS row
        MATCH (c:Chef {nombre: row.chef})
        MATCH (p:Platillo {nombre: row.platillo})
        MERGE (c)-[rel:PREPARA]->(p)
        SET rel.estilo = row.estilo,
            rel.especialidad = row.especialidad;
        """
        batch_unwind(session, q_prepara, relationships["PREPARA"])

        print("[INFO] Insertando relaciones OFRECE...")
        q_ofrece = """
        UNWIND $batch AS row
        MATCH (r:Restaurante {nombre: row.restaurante})
        MATCH (p:Platillo {nombre: row.platillo})
        MERGE (r)-[rel:OFRECE]->(p)
        SET rel.precio = toFloat(row.precio),
            rel.disponible = toBoolean(row.disponible);
        """
        batch_unwind(session, q_ofrece, relationships["OFRECE"])

        print("[INFO] Insertando relaciones TRABAJA_EN...")
        q_trabaja = """
        UNWIND $batch AS row
        MATCH (c:Chef {nombre: row.chef})
        MATCH (r:Restaurante {nombre: row.restaurante})
        MERGE (c)-[rel:TRABAJA_EN]->(r)
        SET rel.fecha_inicio = row.fecha_inicio,
            rel.puesto = row.puesto;
        """
        batch_unwind(session, q_trabaja, relationships["TRABAJA_EN"])

        print("[INFO] Insertando relaciones ES_AMIGO_DE...")
        q_amigos = """
        UNWIND $batch AS row
        MATCH (u1:Usuario {email: row.usuario1})
        MATCH (u2:Usuario {email: row.usuario2})
        MERGE (u1)-[rel:ES_AMIGO_DE]->(u2)
        SET rel.fecha_amistad = row.fecha_amistad;
        """
        batch_unwind(session, q_amigos, relationships["ES_AMIGO_DE"])

        print("[INFO] Insertando relaciones LE_GUSTA...")
        q_gusta = """
        UNWIND $batch AS row
        MATCH (u:Usuario {email: row.usuario})
        MATCH (t:TipoCocina {nombre: row.tipo_cocina})
        MERGE (u)-[rel:LE_GUSTA]->(t)
        SET rel.nivel_interes = toInteger(row.nivel_interes);
        """
        batch_unwind(session, q_gusta, relationships["LE_GUSTA"])

        print("[INFO] Insertando relaciones VISITO...")
        q_visito = """
        UNWIND $batch AS row
        MATCH (u:Usuario {email: row.usuario})
        MATCH (r:Restaurante {nombre: row.restaurante})
        CREATE (u)-[rel:VISITO {
            fecha_visita: row.fecha_visita,
            consumo: toFloat(row.consumo),
            con_reserva: toBoolean(row.con_reserva)
        }]->(r);
        """
        batch_unwind(session, q_visito, relationships["VISITO"])

        print("[INFO] Insertando relaciones CALIFICO...")
        q_califico = """
        UNWIND $batch AS row
        MATCH (u:Usuario {email: row.usuario})
        MATCH (r:Restaurante {nombre: row.restaurante})
        MERGE (u)-[rel:CALIFICO]->(r)
        SET rel.puntuacion = toInteger(row.puntuacion),
            rel.fecha = row.fecha,
            rel.comentario = row.comentario;
        """
        batch_unwind(session, q_califico, relationships["CALIFICO"])

    driver.close()
    print("[SUCCESS] Carga de datos completada exitosamente.")
    print(f"Resumen de datos cargados:")
    print(f"- Usuarios: {len(users)}")
    print(f"- Restaurantes: {len(restaurants)}")
    print(f"- Chefs: {len(chefs)}")
    print(f"- Platillos: {len(dishes)}")
    print(f"- Tipos de Cocina: {len(cuisines)}")
    print(f"- Relaciones PERTENECE_A: {len(relationships['PERTENECE_A'])}")
    print(f"- Relaciones PREPARA: {len(relationships['PREPARA'])}")
    print(f"- Relaciones OFRECE: {len(relationships['OFRECE'])}")
    print(f"- Relaciones TRABAJA_EN: {len(relationships['TRABAJA_EN'])}")
    print(f"- Relaciones ES_AMIGO_DE: {len(relationships['ES_AMIGO_DE'])}")
    print(f"- Relaciones LE_GUSTA: {len(relationships['LE_GUSTA'])}")
    print(f"- Relaciones VISITO: {len(relationships['VISITO'])}")
    print(f"- Relaciones CALIFICO: {len(relationships['CALIFICO'])}")

def main():
    parser = argparse.ArgumentParser(description="Script de carga masiva de datos en Neo4j")
    parser.add_argument("--uri", default=os.environ.get("NEO4J_URI", "bolt://localhost:7687"))
    parser.add_argument("--user", default=os.environ.get("NEO4J_USER", "neo4j"))
    parser.add_argument("--password", default=os.environ.get("NEO4J_PASSWORD", "password"))
    parser.add_argument("--database", default=os.environ.get("NEO4J_DATABASE", "neo4j"))
    parser.add_argument("--clear", action="store_true")
    parser.add_argument("--export-dir", default=None)
    args = parser.parse_args()

    try:
        load_data_to_neo4j(
            uri=args.uri,
            user=args.user,
            password=args.password,
            database=args.database,
            clear=args.clear,
            export_dir=args.export_dir
        )
    except Exception as e:
        print(f"[ERROR] Ocurrio un error al ejecutar la carga: {e}", file=sys.stderr)
        sys.exit(1)

if __name__ == "__main__":
    main()
