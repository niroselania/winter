# App Winter Garden

App para cargar cuotas mensuales de Winter Garden y calcular aumentos del año.

Los datos se guardan en el servidor, dentro del volumen Docker `winter-data`. Por
eso se conservan al recrear o actualizar el contenedor y se ven desde cualquier
equipo que abra la misma URL de la app. También se conserva una copia local como
respaldo si el servidor no está disponible.

## Usar local con Docker

```bash
docker compose up -d --build
```

Abrir:

```text
http://localhost:8088
```

Para verla desde otros dispositivos, desplegar este mismo stack en un servidor
con una URL pública (o acceder a la IP de ese servidor dentro de la red). Todos
los dispositivos deben abrir esa misma URL.

> Importante: si la URL queda expuesta a Internet, protegela con contraseña en
> tu proxy/reverse proxy o con acceso privado (VPN). El stack comparte los datos
> entre quienes puedan abrir la URL.

## Portainer

1. Crear un stack nuevo.
2. Pegar el contenido de `docker-compose.yml`.
3. Si Portainer construye desde Git, usar el repositorio de esta carpeta.
4. Publicar el puerto `8088`.

Para cambiar el puerto externo, editar:

```yaml
ports:
  - "8088:80"
```
