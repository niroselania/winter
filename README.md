# App Winter Garden

App para cargar cuotas mensuales de Winter Garden y calcular aumentos del año.

## Novedades de la versión 2 (estilo espacial)

- Interfaz de vidrio esmerilado con tres paneles flotantes en perspectiva
  (navegación, panel principal y panel de objetivo), con efecto parallax suave.
- Selector de **entorno** de fondo: Living, Jardín, Noche y Nieve (se recuerda en
  cada equipo).
- Mosaicos por nivel con meses cargados y último importe; un clic cambia de nivel.
- Vistas: **Resumen** (curva de evolución con modo importe / aumento %, aumento
  acumulado por nivel, últimos movimientos), **Detalle mensual** (tabla editable)
  y **Comparar niveles** (cuota actual, último aumento y promedio por nivel).
- Medidor de **aumento vs. referencia** (inflación o tope anual configurable) con
  el aporte de cada mes.
- Panel de **señales**: niveles con aumentos altos (8 % o más) y avance de carga.
- Correcciones: la proyección a diciembre ahora proyecta sólo los meses que faltan
  después del último cargado; la columna "Diferencia vs." toma el primer mes real
  de cada nivel; el CSV sale con `;` y BOM para abrirse bien en Excel en español.
- Compatible con los datos ya guardados (misma clave y misma API `/api/state`).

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
