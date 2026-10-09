# DIAGRAMA DEL MODELO DE NEGOCIO

```mermaid
%%{init: {'flowchart': {'nodeSpacing': 80, 'rankSpacing': 120, 'curve': 'basis'}}}%%
flowchart LR
    %% Definición de Nodos
    Usuario(["Usuario<br>{nombre, email, edad, pais}"])
    Restaurante(["Restaurante<br>{nombre, anio_apertura, precio_minimo, precio_maximo, descripcion}"])
    TipoCocina(["TipoCocina<br>{nombre_tipo, descripcion}"])
    Chef(["Chef<br>{nombre, fecha_nacimiento, nacionalidad}"])
    Platillo(["Platillo<br>{nombre, precio, descripcion}"])

    %% Relaciones de Usuario
    Usuario ---->|"CALIFICO<br>{puntuacion, fecha, comentario}"| Restaurante
    Usuario ---->|"VISITO<br>{fecha_visita, consumo, con_reserva}"| Restaurante
    Usuario ---->|"ES_AMIGO_DE<br>{fecha_amistad}"| Usuario
    Usuario ---->|"LE_GUSTA<br>{nivel_interes}"| TipoCocina

    %% Relaciones de Restaurante
    Restaurante ---->|"PERTENECE_A"| TipoCocina
    Restaurante ---->|"OFRECE<br>{precio, disponible}"| Platillo

    %% Relaciones de Chef
    Chef ---->|"TRABAJA_EN<br>{fecha_inicio, puesto}"| Restaurante
    Chef ---->|"PREPARA<br>{estilo, especialidad}"| Platillo
```