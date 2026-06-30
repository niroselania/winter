# App Winter Garden

App estatica para cargar cuotas mensuales de Winter Garden y calcular aumentos del ano.

## Usar local con Docker

```bash
docker compose up -d --build
```

Abrir:

```text
http://localhost:8088
```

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
