# Panel QR — aplicación

Panel QR es una aplicación web Flask con PostgreSQL. Los administradores
gestionan paneles, usuarios, permisos y documentación; técnicos y
administradores autorizados consultan las fichas desde una computadora o un
teléfono. Los QR enlazan a la ficha del panel, sin dejar públicos los
documentos.

Esta guía cubre desarrollo, prueba de cámara desde la red local y despliegues
de producción en un servidor local o en la nube. Para preparar PostgreSQL,
consulta [../BD/README.md](../BD/README.md).

## Requisitos

- Python 3.10 o posterior.
- PostgreSQL 13 o posterior.
- Un navegador moderno. El escáner usa una biblioteca local incluida, no un
  servicio CDN. La cámara requiere HTTPS, permisos de cámara y una conexión de
  red hacia el servidor.
- Para producción Linux: un servidor WSGI, como Gunicorn, y un proxy HTTPS,
  como Nginx.

## Preparar otra computadora para desarrollo

### 1. Obtener el código

```sh
git clone https://github.com/Bojtronic/Panel-QR.git
cd Panel-QR
```

Al trabajar en un repositorio privado, usa el método de acceso aprobado por la
organización. No compartas archivos locales `.env`, certificados privados o
documentos cargados.

### 2. Crear la base de desarrollo

Instala e inicia PostgreSQL. Para una base vacía, sigue la guía de
[../BD/README.md](../BD/README.md) para crear `panel_qr`, las tablas, las
relaciones, los datos de demostración y el rol PostgreSQL `panelqr`.

No ejecutes los scripts iniciales sobre una base existente con información.
El script `04_configure_app_role.sql` debe ejecutarse con permisos de
administración; reemplaza su contraseña de ejemplo y usa esa misma contraseña
en la URL de conexión de la aplicación.

### 3. Instalar el entorno Python

**Linux/macOS**, desde la raíz del repositorio:

```sh
cd APP
python3 -m venv .venv
. .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
cp .env.example .env
```

**Windows PowerShell**, desde la raíz:

```powershell
cd APP
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Edita `APP/.env` y configura al menos:

```dotenv
DATABASE_URL=postgresql://panelqr:CONTRASENA_CODIFICADA@127.0.0.1:5432/panel_qr
SECRET_KEY=REEMPLAZAR_POR_UN_SECRETO_ALEATORIO_LARGO
UPLOAD_FOLDER=storage
SESSION_COOKIE_SECURE=false
PROXY_FIX_X_FOR=0
PROXY_FIX_X_PROTO=0
PROXY_FIX_X_HOST=0
PROXY_FIX_X_PORT=0
```

La contraseña de PostgreSQL debe coincidir con la asignada al rol `panelqr`.
Codifica los caracteres reservados de la contraseña según las reglas de URL.
Genera un `SECRET_KEY` distinto y privado para cada instalación; por ejemplo,
en Linux/macOS, `python -c 'import secrets; print(secrets.token_hex(32))'`.
No uses literalmente el marcador de ejemplo ni compartas el archivo `.env`.
Las variables definidas por el sistema operativo prevalecen sobre las del
archivo `.env`.

`UPLOAD_FOLDER` debe ser un directorio escribible por el proceso de la
aplicación. Se crea si no existe; no lo coloques en una ruta pública servida
directamente por Nginx.

### 4. Iniciar y probar en desarrollo

Desde `APP` con el entorno virtual activado:

```sh
flask --app run.py run --debug
```

Abre `http://127.0.0.1:5000` en esa misma computadora. El servidor `flask run`
es exclusivamente para desarrollo: no lo expongas a otros usuarios ni a
Internet.

Para correr las pruebas unitarias:

```sh
python -m unittest discover -s tests -v
```

Las pruebas de integración requieren una base PostgreSQL **aislada**,
inicializada con el esquema y los datos esperados. Configura
`TEST_DATABASE_URL` para esa base antes de ejecutar la misma orden. No uses una
base con datos reales como base de pruebas.

## Funciones QR y documentos

- La cámara muestra una vista previa y un marco para centrar el código. Los
  navegadores deben conceder permiso de cámara.
- También se puede elegir un archivo PNG, JPEG o WebP para leer su QR.
- La ficha de cada panel permite descargar el QR como PNG o abrir una página
  A4 preparada para imprimir con el nombre y código del panel.
- Los QR contienen una URL de la instalación que los generó. Genera e imprime
  los QR desde la dirección definitiva de producción; no imprimas los QR de
  desarrollo para luego utilizarlos en otro dominio.
- Se pueden subir documentos PDF, PNG y JPEG de hasta 20 MB. Las fotografías
  de condición física usan el tipo documental **Estado físico del panel**.
  Las versiones subidas se guardan en `UPLOAD_FOLDER`; se autorizan mediante
  la aplicación y no deben publicarse como archivos estáticos.

El lector QR se sirve localmente desde `panelqr/static/vendor/qr-scanner/` y
su licencia está junto al paquete. La política CSP permite los recursos
`blob:` requeridos por el lector de imágenes y por el worker.

## Probar HTTPS y cámara en una red local

Para una prueba de desarrollo desde el celular, la laptop y el teléfono deben
estar en una red que permita comunicación entre dispositivos. Los navegadores
no consideran segura una dirección HTTP con IP local; `localhost` solo es
seguro en el dispositivo donde se está ejecutando el navegador.

En Linux, instala `mkcert` y crea el certificado de desarrollo **como el mismo
usuario normal que ejecuta Flask**, nunca con `sudo`:

```sh
sudo apt update
sudo apt install mkcert
cd APP
mkcert -install
mkdir -p instance/certs
mkcert -cert-file instance/certs/panelqr.pem \
  -key-file instance/certs/panelqr-key.pem \
  IP_DE_LA_LAPTOP localhost 127.0.0.1
```

Sustituye `IP_DE_LA_LAPTOP` por la IP vigente de la laptop (`hostname -I` o
`ip -br address`). Configura `SESSION_COOKIE_SECURE=true` en `APP/.env` y
arranca, desde `APP`:

```sh
.venv/bin/flask --app run.py run \
  --host=0.0.0.0 --port=5000 \
  --cert=instance/certs/panelqr.pem \
  --key=instance/certs/panelqr-key.pem
```

Abre `https://IP_DE_LA_LAPTOP:5000` desde el celular. La CA raíz de mkcert
debe instalarse y marcarse como confiable en el celular; instalar el
certificado del servidor por sí solo no hace confiable la CA. Exporta
únicamente el certificado raíz público:

```sh
CAROOT="$(mkcert -CAROOT)"
openssl x509 -in "$CAROOT/rootCA.pem" -outform DER \
  -out "$HOME/Downloads/panelqr-rootCA.cer"
```

Transfiere `panelqr-rootCA.cer` de forma segura al teléfono. En Android,
instálalo desde **Ajustes → Seguridad → Cifrado y credenciales → Instalar un
certificado → Certificado de CA**. En iPhone, instala el perfil y activa su
confianza completa en **Ajustes → General → Información → Ajustes de confianza
de certificados**. Los nombres de los menús varían por versión; sigue la guía
vigente del fabricante. **Nunca transfieras `rootCA-key.pem` ni
`panelqr-key.pem`**: contienen claves privadas. Mkcert es para desarrollo y
redes controladas, no para un servicio público. Si cambia la IP, vuelve a
generar el certificado y usa la IP nueva.

Si el teléfono no alcanza el servidor, comprueba que no esté en una red de
invitados, desactiva VPN/datos móviles durante la prueba y revisa que el
router no tenga aislamiento de clientes (AP/client isolation). Si no llegan
paquetes al servidor, prueba una Wi-Fi sin aislamiento o un punto de acceso
local. El firewall del servidor debe permitir el puerto que se haya publicado
(5000 en esta prueba).

## Producción en una red local

Una computadora de desarrollo no debería ser el servidor permanente. Para un
despliegue pequeño en la organización, utiliza un servidor Linux dedicado o
administrado, PostgreSQL, una dirección estable (reserva DHCP o DNS interno),
un servidor WSGI y un proxy que aplique HTTPS. No publiques directamente el
puerto de Gunicorn.

### HTTPS y acceso desde teléfonos

- Usa un nombre DNS estable, por ejemplo `panelqr.intranet.example.org`, y un
  certificado válido para ese nombre. Un certificado interno requiere que la
  CA corporativa esté confiada por **todos** los celulares; coordina su
  instalación con TI. Una CA pública puede servir si el dominio es verificable
  y el servicio es accesible para completar la validación.
- Mantén HTTPS dentro de la red. Abre en el firewall solo HTTPS (normalmente
  TCP 443) desde las redes de usuarios; limita SSH y PostgreSQL a los equipos
  administrativos y de aplicación.
- El nombre y puerto del QR deben ser alcanzables por el celular en la red
  donde se va a escanear. Evita imprimir direcciones `localhost`, IP
  temporales o enlaces de staging.
- La red Wi-Fi debe permitir que los celulares lleguen al servidor. Que ambos
  dispositivos tengan Internet no garantiza que la red permita tráfico local.

### Ejemplo Linux con Nginx y Gunicorn

Instala Gunicorn en el entorno de la aplicación:

```sh
cd APP
. .venv/bin/activate
python -m pip install gunicorn
```

Crea un archivo de entorno protegido para el servicio (por ejemplo,
`/etc/panelqr/panelqr.env`) con `DATABASE_URL`, `SECRET_KEY`,
`UPLOAD_FOLDER=/var/lib/panelqr/uploads` y:

```dotenv
SESSION_COOKIE_SECURE=true
PROXY_FIX_X_FOR=1
PROXY_FIX_X_PROTO=1
PROXY_FIX_X_HOST=1
PROXY_FIX_X_PORT=1
```

Configura `UPLOAD_FOLDER` con un directorio persistente y da permiso de
escritura solo a la cuenta del servicio. Protege el archivo de entorno
(propietario root y permisos `600`); no lo guardes en el repositorio. Usa un
`DATABASE_URL` suministrado desde el almacén de secretos del sistema siempre
que sea posible.

Ejemplo de unidad systemd (ajusta rutas, usuario y grupo a la instalación):

```ini
[Unit]
Description=Panel QR
After=network.target

[Service]
User=panelqr
Group=panelqr
WorkingDirectory=/opt/panelqr/APP
EnvironmentFile=/etc/panelqr/panelqr.env
ExecStart=/opt/panelqr/APP/.venv/bin/gunicorn --workers 2 --bind 127.0.0.1:8000 run:app
Restart=on-failure
RestartSec=5

[Install]
WantedBy=multi-user.target
```

Configura Nginx con un certificado de confianza y un único proxy confiable
hacia `127.0.0.1:8000`. Ejemplo mínimo; reemplaza el nombre DNS y las rutas de
certificados por los de la organización:

```nginx
server {
    listen 80;
    server_name panelqr.intranet.example.org;
    return 301 https://$host$request_uri;
}

server {
    listen 443 ssl;
    server_name panelqr.intranet.example.org;
    ssl_certificate /etc/ssl/certs/panelqr-fullchain.pem;
    ssl_certificate_key /etc/ssl/private/panelqr-key.pem;

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Forwarded-Host $host;
        proxy_set_header X-Forwarded-For $remote_addr;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_set_header X-Forwarded-Port $server_port;
    }
}
```

Valida la configuración (`nginx -t`) antes de recargar Nginx. Configura el
servidor predeterminado para rechazar nombres de host desconocidos y limita el
tráfico del puerto 8000 a loopback. Así no se generan QR con enlaces HTTP ni se
aceptan sesiones por una conexión sin cifrar.

Establece los `PROXY_FIX_*` en el número real de proxies confiables que
establecen esos encabezados (el ejemplo es un Nginx directo antes de Gunicorn).
No confíes en encabezados reenviados si el cliente puede conectarse directamente
a Gunicorn o si el proxy no los sobrescribe: un valor incorrecto puede crear
enlaces QR con host/esquema falsos y afectar la identificación de clientes.
Para más de un proxy, revisa el orden de la cadena y configura cada contador
con el número correcto. Después de cambiar configuración, reinicia el servicio.

En producción, no uses `flask run`, `--debug`, certificados mkcert ni el
servidor accesible en `0.0.0.0:5000` de la sección de prueba.

## Producción en nube

La nube debe ofrecer el mismo nivel de controles; “estar alojado” no vuelve
seguro el sistema por sí solo:

1. Despliega la aplicación detrás del ingreso HTTPS del proveedor. El comando
   de inicio debe usar un WSGI, por ejemplo:
   `gunicorn --bind 0.0.0.0:${PORT:-8000} --workers 2 run:app`.
   Adapta el puerto y comando al proveedor. No uses el servidor de desarrollo.
2. Usa PostgreSQL administrado o privado, no una base abierta a Internet.
   Permite conexiones solo desde la aplicación, usa una cuenta de aplicación
   distinta del superusuario y exige TLS (`sslmode=require` en el DSN cuando
   el proveedor lo admita).
3. Configura como secretos del servicio `DATABASE_URL` y un `SECRET_KEY`
   aleatorio, distinto por ambiente. Configura `SESSION_COOKIE_SECURE=true`.
   Los encabezados reenviados solo se deben confiar si el ingreso del proveedor
   los establece y bloquea el acceso directo al proceso. Ajusta `PROXY_FIX_*`
   al número comprobado de proxies; si no puedes verificarlo, no actives esa
   confianza y consulta al proveedor.
4. Asigna un volumen persistente para `UPLOAD_FOLDER`. El disco efímero puede
   desaparecer en un reinicio o redeploy. Si hay varias réplicas, todas deben
   ver el mismo almacenamiento persistente; una alternativa futura es adaptar
   el repositorio de documentos a almacenamiento de objetos privado.
5. Restringe acceso administrativo, define backups y pruebas de restauración,
   aplica actualizaciones de seguridad y revisa registros y alertas. No montes
   los uploads como sitio estático público.

El dominio HTTPS de producción debe abrirse desde los celulares, tanto por
Wi-Fi como por red móvil si se requiere. El certificado debe ser confiable sin
advertencias. Los QR deben generarse nuevamente desde el dominio definitivo
antes de imprimirse para etiquetar equipos. La aplicación exige inicio de
sesión también en el celular; no desactives la autorización para facilitar el
escaneo.

## Inicialización de una instalación real

Los scripts `BD/01` a `BD/03` son de inicialización, no migraciones. El seed
crea usuarios, paneles y documentos de demostración con credenciales conocidas
(ver [../BD/README.md](../BD/README.md)). Después del primer inicio de sesión:

1. Cambia la contraseña del administrador desde **Usuarios → Editar usuario**.
2. Desactiva o elimina las cuentas de técnico de demostración y crea cuentas
   individuales para cada persona, con contraseñas de al menos 12 caracteres.
3. Revisa los paneles, grupos, permisos y documentos de ejemplo y reemplázalos
   por los datos autorizados de la organización.
4. Regenera y coloca los QR desde la dirección HTTPS permanente.
5. Comprueba el acceso de un técnico de prueba desde un celular y confirma que
   no pueda abrir paneles ni documentos no asignados.

No uses las cuentas compartidas de demostración con información real. No
ejecutes scripts de inicialización sobre una base de producción existente;
prepara una migración respaldada y revisada para cada cambio de esquema.

## Copias de seguridad y operación

La base de datos y los documentos son dos piezas de una misma copia. Respáldalos
ambos, almacena las copias fuera del servidor y cifra/limita su acceso:

```sh
pg_dump --format=custom --no-owner --file=panel_qr.dump "$DATABASE_URL"
```

Haz una copia consistente de `UPLOAD_FOLDER` con la herramienta aprobada por
la organización, conserva permisos y valida el proceso restaurando en un
ambiente aislado. Define frecuencia y retención según el impacto operacional.
El endpoint `/health` confirma que Flask responde, pero no verifica la
conexión a PostgreSQL ni la disponibilidad del almacenamiento.

## Configuración y seguridad

- `DATABASE_URL`: URL PostgreSQL del rol de aplicación.
- `SECRET_KEY`: clave estable, aleatoria y secreta; cambiarla invalida sesiones
  existentes.
- `UPLOAD_FOLDER`: ruta persistente para archivos subidos.
- `SESSION_COOKIE_SECURE`: debe ser `true` cuando el sitio usa HTTPS.
- `PROXY_FIX_X_FOR`, `PROXY_FIX_X_PROTO`, `PROXY_FIX_X_HOST`,
  `PROXY_FIX_X_PORT`: cantidad de proxies de confianza que establecen cada
  encabezado reenviado; por defecto están desactivados (`0`).
- El límite por solicitud es 20 MB; solo se aceptan PDF, PNG y JPEG al subir
  documentos.
- La app usa cookies `HttpOnly` y `SameSite=Lax`, tokens CSRF, cabeceras CSP y
  controles de autorización en el servidor.
- La aplicación inicial no implementa almacenamiento de objetos, alta
  disponibilidad ni un proceso formal de migraciones. Evalúa estos requisitos
  antes de adoptar escala multiinstancia o datos de alta criticidad.

Antes de una puesta en producción, verifica que `APP/.env`, las claves TLS, las
copias de seguridad y los documentos no estén incluidos en el repositorio ni
sean accesibles desde Internet.
