# Despliegue en producción (imv.ortack.com, Raspberry Pi)

Servidor: Raspberry Pi con Raspberry Pi OS (Debian), Python 3.9, MariaDB/MySQL y Apache 2.4.
Proyecto en `/home/pmota/WEB/IMV_T`, Daphne en `127.0.0.1:8002`.
Rama: `claude/protocolo-summa`.

Ficheros de ejemplo listos para copiar:

| Fichero | Para qué |
|---|---|
| `deploy/apache/imv.ortack.com.conf` | VirtualHost de Apache |
| `deploy/systemd/daphne_imv.service` | Servicio de Daphne |
| `deploy/demo_mysql.sql` | Datos base de la demo |
| `deploy/demo_victimas_mysql.sql` | 40 víctimas de ejemplo |

> En los comandos, `-u root -p imv_t` son el usuario y la base de datos del `config.py` de producción, y
> `192.168.1.250` la IP de la Pi. Cámbialos si no son esos.

---

## 0. Qué cambia respecto a lo que hay ahora

- **La portada `/`**: pasa a ser la app React (PWA), que sirve Apache desde `ortack_imv/dist`. Django solo
  atiende `/api/`, `/admin/`, `/ws/` y las páginas antiguas `/tarjetas/`, `/login/`, `/logout/` e `/i18n/`.
  La antigua portada de Django (el mapa en `/`) ya no se ve; el resto de páginas antiguas siguen en `/tarjetas/...`.
- **El WebSocket estaba mal**: `ProxyPass "/ws/" "ws://127.0.0.1:8002/"` quita el prefijo. `/ws/eventos/1/`
  llegaba a Django como `/eventos/1/` y no coincide con `api/routing.py` (`ws/eventos/<id>/`). La nueva
  configuración usa `ws://127.0.0.1:8002/ws/`. La app se conecta a `wss://imv.ortack.com/ws/eventos/<id>/?token=…`.
- **El certificado**: el VirtualHost actual usa el de **drp.ortack.com**. Si no incluye imv.ortack.com, el
  navegador da error y no funcionan cámara, voz, GPS ni la instalación como app (ver paso 6).
- **Antes, el `DocumentRoot` era la carpeta del proyecto** (donde está `config.py` con la clave de la base de
  datos). Ahora es solo `ortack_imv/dist`.
- **La base de datos**: las migraciones `0002` a `0012` de `tarjetas` añaden tablas y columnas. No borran datos
  (paso 3).

## 1. Copias de seguridad (en la Pi)

```bash
cd /home/pmota/WEB/IMV_T
mkdir -p ~/backup_imv_$(date +%F)
B=~/backup_imv_$(date +%F)
mysqldump -u root -p --single-transaction --routines imv_t > $B/imv_t.sql      # base de datos
git rev-parse HEAD > $B/commit_anterior.txt                                    # version del codigo
cp IMV_T/config.py $B/
sudo cp /etc/apache2/sites-available/imv.ortack.com.conf $B/imv.ortack.com.conf.bak
sudo cp /etc/systemd/system/daphne_imv.service $B/ 2>/dev/null
mv tarjetas/migrations $B/migrations_antiguas      # no estan en git: la rama trae las suyas
ls -la $B
```

Comprueba que `imv_t.sql` no está vacío (`tail -1 $B/imv_t.sql` debe decir `-- Dump completed`).

## 2. Código nuevo (en la Pi)

```bash
cd /home/pmota/WEB/IMV_T
git status                      # si hay ficheros del repo modificados: git stash
git fetch origin claude/protocolo-summa
git checkout claude/protocolo-summa
git pull --ff-only origin claude/protocolo-summa
ls tarjetas/migrations          # 0001_initial.py ... 0012_pacientes_por_ambulancia.py
mkdir -p logs                   # sin esta carpeta Django no arranca (el LOGGING escribe en ./logs)
```

Dependencias del sistema para compilar `mysqlclient` en ARM (una vez):

```bash
sudo apt update
sudo apt install -y build-essential python3-dev python3-venv pkg-config default-libmysqlclient-dev
```

Entorno de Python 3.9:

```bash
source IMV_T_env/bin/activate
python --version                # 3.9.x
pip install --upgrade pip
pip install -r requirements.txt mysqlclient==2.2.7
```

Todas las versiones de `requirements.txt` admiten Python 3.9:

| Paquete | Versión |
|---|---|
| Django | 4.2 |
| djangorestframework | 3.15 |
| channels | 4.2 |
| daphne | 4.1 |
| channels_redis | 4.2 |
| django-cors-headers | ≥ 4.4 |
| Pillow | ≥ 9.5 (pip elige la última que admite 3.9) |

En Raspberry Pi OS, pip usa **piwheels**, con paquetes ya compilados para ARM de cryptography, Pillow, twisted y
msgpack. Si alguno se compila, tarda unos minutos. `mysqlclient` se compila con los paquetes de `apt` de arriba.
El código no usa sintaxis posterior a Python 3.9 (comprobado).

## 3. Configuración y base de datos

### `IMV_T/config.py`

El `config.py` actual arranca tal cual. `settings.py` lee `DATABASE` en singular, como el tuyo, siempre que
exista la carpeta `logs`. Cambios recomendados:

```python
DEBUG = False   # en produccion; Apache sirve /static y /media
SECRET_KEY = 'pon-aqui-una-clave-larga-y-aleatoria'   # python -c "import secrets; print(secrets.token_urlsafe(50))"
SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')   # Apache termina el HTTPS

DATABASE = {
    'ENGINE': 'django.db.backends.mysql',
    'NAME': 'imv_t', 'USER': 'root', 'PASSWORD': '...', 'HOST': 'localhost', 'PORT': '3307',
    'OPTIONS': {'charset': 'utf8mb4'},          # las tablas ya son utf8mb4
}
```

Y en `LOGGING`, para no llenar la tarjeta SD: hoy son `maxBytes` 500 MB × `backupCount` 10, es decir, hasta 5,5 GB.

```python
            'backupCount': 5,
            'maxBytes': 5242880,   # 5 MB
```

Sobre el resto del fichero:

- **CORS**: no hace falta, porque la app llama a `/api` en el mismo dominio. Se puede dejar como está.
- **`CSRF_TRUSTED_ORIGINS` y `ALLOWED_HOSTS`**: ya incluyen imv.ortack.com. El WebSocket comprueba el origen
  contra `ALLOWED_HOSTS`.
- **`CHANNEL_LAYERS`**: sin definir, se usa la capa en memoria. Vale con un solo proceso de Daphne y no hace
  falta Redis.

### Migraciones

La base de datos de producción solo tiene aplicada `tarjetas 0001_initial`, la del 22/01/2025. El `0001_initial`
de la rama corresponde a ese mismo esquema, así que `migrate` aplicará de `0002` a `0012`. Cada una añade
columnas, tablas (perfil de usuario, ambulancias), funciones (roles) o convierte datos (MORADO → AZUL y estados).
Ninguna borra tablas ni filas.

Antes, comprueba que es así:

```bash
mysql -u root -p imv_t -e "SELECT app, name FROM django_migrations WHERE app='tarjetas';"
```

- Si **solo** sale `0001_initial`, sigue.
- Si salen otras (`0002_psa`, …), **no migres** y mándame la salida: son las migraciones antiguas que se
  quitaron y habría que ajustar el historial.

```bash
python manage.py migrate --plan       # lista lo que va a hacer
python manage.py migrate
python manage.py collectstatic --noinput   # copia los estaticos de admin y DRF a /home/pmota/WEB/IMV_T/static
python manage.py check --deploy | head -30
```

Compatibilidad con MariaDB 10.5 o MySQL 8:

- Los campos JSON (actuaciones, datos del historial) necesitan MariaDB 10.2.7 o posterior.
- Las restricciones únicas (número de tarjeta por evento, indicativo por evento) caben en índices utf8mb4.
- Django 4.2 necesita MariaDB 10.4 o posterior: `mysql --version`.
- El evento antiguo "Prueba SUMMA" quedará **activo** (la columna nueva `activo` vale 1 por defecto). Si cargas
  la demo, la app usa el evento activo más reciente, que será el de la demo. Para que no aparezca, desactívalo
  en *Administración → Eventos*.

## 4. Frontend: compilarlo en el PC y copiarlo a la Pi

`dist` no se guarda en git. Es mejor compilarlo en el PC: en la Pi haría falta instalar Node y la compilación
necesita bastante memoria.

En el PC (PowerShell), dentro del repositorio:

```powershell
cd C:\REPOSITORIO\IMV_T\ortack_imv
npm ci
npm run build
scp -r dist pmota@192.168.1.250:/home/pmota/WEB/IMV_T/ortack_imv/dist_nuevo
```

En la Pi, cambio de golpe (la versión anterior queda en `dist_anterior`):

```bash
cd /home/pmota/WEB/IMV_T/ortack_imv
rm -rf dist_anterior; [ -d dist ] && mv dist dist_anterior; mv dist_nuevo dist
```

Si prefieres compilar en la Pi: instala Node 20 (`curl -fsSL https://deb.nodesource.com/setup_20.x | sudo bash -`,
luego `sudo apt install nodejs`) y ejecuta `npm ci && npm run build` en `ortack_imv`. Con 1 GB de RAM puede
fallar; en ese caso, usa `NODE_OPTIONS=--max-old-space-size=768`.

## 5. Servicio de Daphne

```bash
cd /home/pmota/WEB/IMV_T
sudo cp deploy/systemd/daphne_imv.service /etc/systemd/system/daphne_imv.service
sudo systemctl daemon-reload
sudo systemctl enable daphne_imv
sudo systemctl restart daphne_imv
systemctl status daphne_imv --no-pager
curl -s -o /dev/null -w "%{http_code}\n" http://127.0.0.1:8002/api/me/   # 401 o 403 = Django responde
```

Detalles del servicio:

- Es el mismo servicio de siempre (`daphne_imv`, puerto 8002), pero arranca `daphne` directamente desde el venv.
  Ya no usa `daphne_imv_start.sh` ni `IMV_T/index2.py`.
- Corre como `pmota`, no como root, y se reinicia solo (`Restart=always`).
- Los registros van a journald: `journalctl -u daphne_imv -f`.
- `pmota` debe poder escribir en `logs/` y `media/`.

## 6. Certificado HTTPS

Comprueba si el certificado actual cubre imv.ortack.com:

```bash
sudo openssl x509 -in /etc/letsencrypt/live/drp.ortack.com/fullchain.pem -noout -ext subjectAltName
```

Si no aparece `DNS:imv.ortack.com`, emite uno propio. Necesita que imv.ortack.com apunte a tu IP y que el puerto
80 llegue a la Pi:

```bash
sudo certbot certonly --apache -d imv.ortack.com
```

Queda en `/etc/letsencrypt/live/imv.ortack.com/`, que es la ruta que usa `deploy/apache/imv.ortack.com.conf`.
Hay otra opción: ampliar el de drp con `sudo certbot certonly --apache --cert-name drp.ortack.com -d drp.ortack.com -d imv.ortack.com --expand`
(y en el `.conf`, poner las rutas de `drp.ortack.com`). La renovación es automática: `sudo certbot renew --dry-run`.

Si delante de la Pi hay otro proxy inverso que ya hace el HTTPS, debe dejar pasar el WebSocket con las cabeceras
`Upgrade` y `Connection` y enviar `X-Forwarded-Proto: https`.

## 7. Apache

```bash
sudo a2enmod proxy proxy_http proxy_wstunnel rewrite headers ssl deflate
sudo cp /home/pmota/WEB/IMV_T/deploy/apache/imv.ortack.com.conf /etc/apache2/sites-available/imv.ortack.com.conf
sudo apachectl configtest          # debe decir "Syntax OK"
sudo systemctl reload apache2
```

Qué hace la nueva configuración:

- **La app React**: `/` sirve `ortack_imv/dist`. Las rutas de la app (`/alta`, `/buscar`, `/tarjeta/5`…)
  vuelven a `index.html` con `FallbackResource`. `/api`, `/ws` y `/admin` no pasan por ahí porque van por proxy.
- **Caché**: `index.html`, `sw.js`, `registerSW.js` y el manifiesto van con `Cache-Control: no-cache`, para que
  los móviles cojan cada versión nueva. Los ficheros de `assets/` se guardan un año: su nombre cambia en cada
  compilación.
- **Rutas de Django**: `/static/` y `/media/` se sirven directamente. `/api/`, `/admin/`, `/tarjetas/`,
  `/login/`, `/logout/` e `/i18n/` van a Daphne. `/ws/` va a Daphne como WebSocket, conservando el prefijo `/ws/`.
- **Para Django**: se envía `X-Forwarded-Proto: https`, y hay compresión gzip.
- **Puerto 80**: solo redirige a HTTPS.

Con mpm_event, cada móvil conectado mantiene un WebSocket abierto. La configuración por defecto de Apache
(150 conexiones) sobra para una demo de 10 a 30 dispositivos.

## 8. Comprobaciones

1. Abre `https://imv.ortack.com`: debe salir el inicio de sesión de la app, con el candado del navegador sin avisos.
2. `https://imv.ortack.com/admin/` debe mostrar el admin de Django con estilos (si salen sin estilos, falta `collectstatic`).
3. Entra con un usuario. En la cabecera debe salir "Tiempo real" y no "Reconectando…".
4. Recarga la página en `/buscar`: debe cargar, no dar 404.
5. Si algo falla, mira estos registros:
   - `journalctl -u daphne_imv -n 50`
   - `sudo tail -50 /var/log/apache2/imv_error.log`
   - `tail logs/DJANGO_debug.log`

## 9. Volver atrás

```bash
B=~/backup_imv_AAAA-MM-DD            # la carpeta del paso 1
cd /home/pmota/WEB/IMV_T
sudo systemctl stop daphne_imv
mysql -u root -p imv_t < $B/imv_t.sql
git checkout $(cat $B/commit_anterior.txt)
rm -rf tarjetas/migrations && cp -r $B/migrations_antiguas tarjetas/migrations
sudo cp $B/imv.ortack.com.conf.bak /etc/apache2/sites-available/imv.ortack.com.conf
sudo cp $B/daphne_imv.service /etc/systemd/system/ && sudo systemctl daemon-reload
sudo systemctl start daphne_imv && sudo systemctl reload apache2
```

---

## Demo en producción

Hay dos formas de cargar los datos. Usa **solo una**.

**A. Con los scripts SQL**, después de `migrate`:

```bash
cd /home/pmota/WEB/IMV_T
mysql -u root -p --default-character-set=utf8mb4 imv_t < deploy/demo_mysql.sql
mysql -u root -p --default-character-set=utf8mb4 imv_t < deploy/demo_victimas_mysql.sql   # opcional
```

- **`demo_mysql.sql`** crea:
  - el evento activo *Simulacro Atocha* (`SIM-ATO`);
  - el PSA 1, con 20 camas;
  - 5 hospitales con GPS, camas y camas UVI;
  - 8 patologías;
  - 6 ambulancias en la noria (3 SVA de 1 plaza y 3 SVB de 2);
  - los usuarios, todos con la clave `demo1234`:

    | Usuario | Función |
    |---|---|
    | `demo` | Superusuario, Jefe del Dispositivo |
    | `triage` | Mando de triage |
    | `registro` | Registro y filiación |
    | `asistencial` | Mando asistencial, con el PSA 1 |
    | `entrada_psa` | Entrada al PSA |
    | `evacuacion` | Responsable de evacuación |
    | `ccu` | CCU |
    | `noria` | Responsable de noria |

- **`demo_victimas_mysql.sql`** crea 40 víctimas en todas las fases, con su historial, y 8 ambulancias que ya
  las llevan. Incluye:
  - una víctima con traslado solicitado, para el CCU;
  - otra con hospital asignado que espera ambulancia;
  - la SVB 36, con 1 de 2 plazas ocupadas hacia el mismo hospital, para ver el aviso de plazas libres al
    confirmar su salida.
- **Cómo funcionan los scripts**:
  - Se pueden ejecutar varias veces: cada fila solo se inserta si no existe. No borran ni cambian datos.
    Hay una excepción: un hospital con el mismo nombre que ya exista sin GPS recibe las coordenadas y camas de
    la demo.
  - No usan ids fijos: buscan evento, PSA, hospital, función y usuario por su código o nombre.
  - Las horas son relativas al momento de ejecutarlos.
  - Se han probado en SQLite sobre una base recién migrada, dos veces seguidas: mismo número de filas, y el
    inicio de sesión y la API funcionan. La versión MySQL solo cambia las horas (`UTC_TIMESTAMP(6) - INTERVAL n
    SECOND`) y la cabecera `SET NAMES utf8mb4`. No se han podido probar en un MariaDB real.

**B. Con los comandos de Django**:

```bash
python manage.py cargar_demo --clave 'otra-clave-segura'
python manage.py simular_imv --victimas 40
python manage.py cargar_demo --clave 'otra-clave-segura'   # otra vez: ambulancias de las victimas
```

`simular_imv --reset` borra todas las tarjetas del evento y su historial. Ahora exige además
`--confirmar-borrado`. **Nunca en un evento real.**

`cargar_demo --clave` solo pone la clave a los usuarios que **crea**: si ya existían (por ejemplo, porque cargaste
antes el SQL, con `demo1234`), conservan la suya. Para poner una clave a todos los usuarios de demo y activarlos:

```bash
python manage.py shell -c "from django.contrib.auth.models import User; us = User.objects.filter(username__in=['demo','triage','registro','asistencial','entrada_psa','evacuacion','ccu','noria']); [(u.set_password('NUEVA-CLAVE'), setattr(u, 'is_active', True), u.save()) for u in us]; print(us.count(), 'usuarios activos con la nueva clave')"
```

## Limpieza tras la demo

**Solo cuando haya terminado la demo**: los comandos de abajo dejan los usuarios de demo sin poder entrar.

- **Claves**: `demo1234` es pública en esta guía. Al acabar, cambia las claves o desactiva los usuarios:

  ```bash
  python manage.py changepassword demo
  python manage.py shell -c "from django.contrib.auth.models import User; print(User.objects.filter(username__in=['demo','triage','registro','asistencial','entrada_psa','evacuacion','ccu','noria']).update(is_active=False))"
  ```

- **Evento**: en *Administración → Eventos*, concluye *Simulacro Atocha* (deja de estar activo). Las tarjetas se
  quedan como registro. Para empezar de cero, `python manage.py simular_imv --victimas 0 --reset --confirmar-borrado`
  vacía solo ese evento.

## Regenerar los scripts SQL (si cambia el modelo)

En el PC, sobre una base de trabajo vacía (nunca la de la demo ni la real):

```bash
python manage.py migrate --settings=<ajustes con una SQLite nueva>
python manage.py cargar_demo --settings=...
python manage.py simular_imv --victimas 40 --settings=...
python manage.py cargar_demo --settings=...     # otra vez: ambulancias de las victimas y casos para CCU/evacuacion
python manage.py generar_sql_demo --dialecto mysql --settings=...
```
