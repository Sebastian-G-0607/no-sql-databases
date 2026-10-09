// Email único en la lista de usuarios
CREATE CONSTRAINT unique_user_email IF NOT EXISTS
FOR (u:Usuario) REQUIRE u.email IS UNIQUE;

// Nombre único en la lista de restaurantes
CREATE CONSTRAINT unique_restaurant_name IF NOT EXISTS
FOR (r:Restaurante) REQUIRE r.nombre IS UNIQUE;

// Tipo de cocina única
CREATE CONSTRAINT unique_type_name IF NOT EXISTS
FOR (t:TipoCocina) REQUIRE t.nombre IS UNIQUE;

// Chef único
CREATE CONSTRAINT unique_chef_name IF NOT EXISTS
FOR (c:Chef) REQUIRE c.nombre IS UNIQUE;

// Nombre de platillo único
CREATE CONSTRAINT unique_dish_name IF NOT EXISTS
FOR (p:Platillo) REQUIRE p.nombre IS UNIQUE;