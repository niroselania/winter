# App Winter Garden

App para cargar cuotas mensuales de Winter Garden y calcular aumentos del año.

## Bot de Telegram (versión 2.2)

Reenviás al bot el mensaje del colegio y carga solo los precios en el año, mes y
nivel que corresponden. El mes y el año los toma del renglón «CUOTAS DICIEMBRE
2026» (o el mes que diga), y cada renglón «Nivel $importe» va a su nivel.

### Configuración (una sola vez)

1. En Telegram, hablale a **@BotFather**, mandá `/newbot`, elegí un nombre y
   copiá el **token** que te da.
2. En Portainer (o en un archivo `.env` junto al `docker-compose.yml`) cargá:
   - `TELEGRAM_BOT_TOKEN` = el token.
3. Desplegá el stack, abrí tu bot en Telegram y mandale `/start`: te responde con
   tu **id de chat**.
4. Cargá ese número en `TELEGRAM_ALLOWED_CHAT_IDS` (varios, separados por coma) y
   volvé a desplegar. Por seguridad, el bot no carga nada de chats que no estén
   en esa lista.

No hace falta abrir puertos ni tener dominio: el bot consulta a Telegram desde
el servidor.

### Uso

- Reenviá o pegá el mensaje del colegio. El bot responde qué niveles actualizó,
  con el aumento contra el mes anterior, y cuáles ignoró porque no se siguen en
  ese año (en 2027 sólo se siguen *Jardín 3 y 4* y *EP 1 y 2*).
- `/estado` muestra las últimas cuotas del año actual; `/estado 2026` las de otro año.
- `/deshacer` revierte el último mensaje cargado.
- Enero y febrero se rechazan (la app registra de marzo a diciembre).
- La app abierta en el navegador se actualiza sola cada 20 segundos. Si justo
  estabas editando, tus cambios se combinan con los del bot sin pisarse.

## Separación por año (versión 2.1)

- Selector de año en el encabezado: **2026** (datos de la planilla original) y
  **2027** en blanco, de marzo a diciembre, sólo con *Jardín 3 y 4* y *EP 1 y 2*.
- El botón **+** crea el año siguiente en blanco cuando haga falta.
- El aumento del primer mes de cada año se compara con el último importe del año
  anterior (por ejemplo, marzo 2027 vs. diciembre 2026). El acumulado se cuenta
  dentro de cada año.
- "Restaurar base" afecta sólo al año que estás viendo (2026 vuelve a la planilla
  original; los demás quedan en blanco).
- El CSV exporta todos los años con una columna "Año".
- Los datos guardados antes de este cambio se toman como 2026 automáticamente.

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
