# Panel QR

Aplicación monolítica en Flask para consultar paneles eléctricos por código,
administrar usuarios y permisos, conservar versiones documentales y auditar
acciones. La interfaz usa plantillas HTML de Flask y un único CSS compartido.
El escáner usa `BarcodeDetector` cuando el navegador lo soporta; la búsqueda
manual siempre está disponible.

## Estructura

- `panelqr/`: fábrica de aplicación, vistas, servicios de acceso, conexión SQL,
  plantillas y recursos estáticos.
- `storage/demo/`: archivos de muestra referenciados por los datos iniciales.
- `storage/uploads/`: destino de archivos nuevos. No debe servirse como carpeta
  estática; se entregan por una ruta que comprueba sesión y autorización.
- `tests/`: pruebas unitarias y pruebas de la interfaz HTTP.
- `../BD/`: creación de la base, restricciones foráneas y datos iniciales.

Las responsabilidades están separadas dentro de un solo proceso web. Se puede
agregar una capa de servicio o un blueprint por módulo sin cambiar el esquema
de despliegue. Las consultas SQL son parametrizadas y el acceso a documentos
se valida en el servidor.

## Requisitos

- Python 3.10 o posterior.
- PostgreSQL 13 o posterior.
- Para escanear desde otro dispositivo, HTTPS en la red local; los navegadores
  solo permiten cámara en un contexto seguro. Consulta “HTTPS local para usar
  la cámara desde un móvil”.

## Instalación local

Desde la raíz del repositorio, crea la base y sus datos de ejemplo. Para
Windows con PgAdmin 4, sigue la guía de [BD/README.md](../BD/README.md):
crea `panel_qr` desde la interfaz y ejecuta los scripts de estructura,
relaciones y datos en orden. Para Linux:

```sh
psql -U postgres -d postgres -f BD/panelQR_BD.sql
```

El usuario que ejecute el script debe poder crear bases de datos. El archivo
maestro crea `panel_qr`, se conecta y ejecuta en orden `01_create_tables.sql`,
`02_foreign_keys.sql` y `03_seed_data.sql`.

Configura un rol de aplicación con permisos sobre la base y el esquema
`public`. No uses el usuario superadministrador de PostgreSQL para ejecutar la
aplicación. Después de crear las tablas, las relaciones y los datos de
demostración, ejecuta [BD/04_configure_app_role.sql](../BD/04_configure_app_role.sql)
con una cuenta administradora de PostgreSQL. Reemplaza primero
`CAMBIAR_PASSWORD` por la contraseña que usarás en `APP/.env`. El script crea
el rol si no existe, actualiza su contraseña si ya existe y concede permisos.

La contraseña del servidor con la que PgAdmin se conecta y la contraseña de
`panelqr` son independientes. Crear o borrar la base `panel_qr` tampoco crea
ni elimina el rol `panelqr`.

### Instalar y arrancar en Windows (PowerShell)

Abre PowerShell en la carpeta del proyecto y ejecuta:

```powershell
cd APP
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
$env:DATABASE_URL = "postgresql://panelqr:CAMBIAR_PASSWORD@localhost/panel_qr"
$env:SECRET_KEY = (python -c "import secrets; print(secrets.token_hex(32))")
$env:UPLOAD_FOLDER = "$PWD\storage"
flask --app run.py run --debug
```

Si PowerShell bloquea la activación del entorno virtual, permite scripts para
el usuario actual con `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` y
vuelve a activar el entorno.

### Instalar y arrancar en Linux

Desde la raíz del repositorio:

```sh
cd APP
python -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
export DATABASE_URL='postgresql://panelqr:CAMBIAR_PASSWORD@localhost/panel_qr'
export SECRET_KEY="$(python -c 'import secrets; print(secrets.token_hex(32))')"
export UPLOAD_FOLDER="$PWD/storage"
flask --app run.py run --debug
```

En ambos sistemas, abre `http://127.0.0.1:5000`. El comando anterior inicia el
servidor de desarrollo; no lo uses como servidor de producción.

### HTTPS local para usar la cámara desde un móvil (Linux)

Para consultar la aplicación desde un teléfono, conecta ambos dispositivos a
la misma red Wi-Fi. HTTP puede servir para probar el sitio, pero la mayoría de
navegadores móviles bloquea la cámara en una dirección HTTP con IP local.
`localhost` solo se considera seguro en el dispositivo donde se ejecuta el
navegador; por eso no habilita la cámara del teléfono cuando se abre la IP de
la laptop.

Los siguientes pasos crean una autoridad certificadora local con `mkcert`,
generan un certificado para la IP de la laptop y permiten que el teléfono
confíe en HTTPS. Este procedimiento es para desarrollo/pruebas en una red
privada, no para publicar el servidor en Internet.

1. Instala `mkcert` en la laptop:

   ```sh
   sudo apt update
   sudo apt install mkcert
   ```

2. Desde `APP`, inicializa la autoridad local y crea el certificado. Sustituye
   `192.168.1.25` por la IP actual de la laptop en la red Wi-Fi (puedes
   consultarla con `hostname -I`). Ejecuta estos comandos como tu usuario
   normal, no con `sudo`:

   ```sh
   cd APP
   mkcert -install
   mkdir -p instance/certs
   mkcert -cert-file instance/certs/panelqr.pem \
     -key-file instance/certs/panelqr-key.pem \
     192.168.1.25 localhost 127.0.0.1
   ```

   Se crean `instance/certs/panelqr.pem` y
   `instance/certs/panelqr-key.pem`. No compartas la clave privada
   `panelqr-key.pem`.

3. Exporta únicamente el certificado raíz público para instalarlo en el
   teléfono:

   ```sh
   CAROOT="$(mkcert -CAROOT)"
   openssl x509 -in "$CAROOT/rootCA.pem" -outform DER \
     -out "$HOME/Downloads/panelqr-rootCA.cer"
   ```

   Transfiere `~/Downloads/panelqr-rootCA.cer` al teléfono, por ejemplo por
   cable USB. Instala el archivo como **certificado de CA**. En Android suele
   estar en **Ajustes → Seguridad y privacidad → Más ajustes de seguridad →
   Cifrado y credenciales → Instalar un certificado → Certificado de CA**.
   En iPhone, abre el certificado y acepta el perfil en Ajustes; después ve a
   **General → Información → Ajustes de confianza de certificados** y activa
   la confianza completa para esa CA. Los nombres de los menús pueden variar
   según el sistema operativo. Instala certificados de desarrollo solo en
   dispositivos de confianza.

   **Nunca transfieras `rootCA-key.pem`**: quien tenga esa clave podría emitir
   certificados que el teléfono consideraría confiables.

4. En `APP/.env`, configura `SESSION_COOKIE_SECURE=true` para HTTPS. Inicia el
   servidor desde `APP` con el certificado:

   ```sh
   .venv/bin/flask --app run.py run \
     --host=0.0.0.0 --port=5000 \
     --cert=instance/certs/panelqr.pem \
     --key=instance/certs/panelqr-key.pem
   ```

5. En el navegador del teléfono, conectado a la misma Wi-Fi, abre
   `https://192.168.1.25:5000`, usando la IP incluida en el certificado. Inicia
   sesión y abre **Paneles → Escanear con cámara**. Si la IP de la laptop
   cambia, genera de nuevo el certificado con la nueva IP. Si vuelves a usar
   HTTP, cambia `SESSION_COOKIE_SECURE=false` y reinicia Flask.

El escáner usa `BarcodeDetector`; si el navegador no lo implementa, prueba
Chrome actualizado o usa la búsqueda manual.

Los QR generados por la aplicación contienen una URL de panel. Al escanearlos
desde la página Paneles se abre directamente la ficha correspondiente. También
se aceptan QR que contengan solo el código del panel.

El tipo **Estado físico del panel** está disponible para cargar fotografías
PNG o JPEG. En una base nueva se crea desde `03_seed_data.sql`; para una base
existente que todavía no lo tenga, ejecuta una vez en Query Tool conectado a
`panel_qr`:

```sql
INSERT INTO tipo_documento (nombre, descripcion)
VALUES (
    'Estado físico del panel',
    'Fotografías del estado físico y condiciones visibles del panel'
)
ON CONFLICT (nombre) DO NOTHING;
```

Como alternativa a exportar variables, puedes guardarlas en `APP/.env` (una
por línea, sin `export`) y ejecutar la aplicación desde `APP`. La aplicación
carga ese archivo automáticamente; las variables ya definidas en el entorno
tienen prioridad. `DATABASE_URL` debe usar la contraseña del rol PostgreSQL
`panelqr`, no necesariamente la contraseña que PgAdmin usa para conectarse al
servidor. Si la contraseña contiene caracteres reservados para URLs,
codifícalos o usa una contraseña local que no los contenga.

### Cuentas de demostración

Las tres cuentas creadas por el script SQL usan la contraseña
`PanelQR2026!`:

- `admin@panelqr.local` — administrador.
- `tecnico1@panelqr.local` — acceso al grupo Edificio principal.
- `tecnico2@panelqr.local` — acceso al grupo Taller.

Cambia estas contraseñas y la clave de sesión antes de cualquier uso real.

## Pruebas

```sh
cd APP
python -m unittest discover -s tests -v
```

Las pruebas unitarias no requieren una base PostgreSQL. Las pruebas de extremo
a extremo con persistencia deben ejecutarse contra una base aislada que haya
recibido los tres scripts SQL:

```sh
TEST_DATABASE_URL='postgresql://panelqr:CAMBIAR_PASSWORD@localhost/panel_qr_test' \
  python -m unittest discover -s tests -v
```

## Seguridad y alcance

- Las contraseñas se guardan como PBKDF2-HMAC-SHA256 con 600 000 iteraciones.
- Las solicitudes que modifican datos requieren token CSRF.
- La sesión usa cookies HttpOnly y SameSite=Lax; configura una clave secreta
  estable y `SESSION_COOKIE_SECURE=true` detrás de HTTPS.
- La autorización se comprueba en el backend para paneles y cada versión de
  documento. El directorio de archivos no es público.
- Se limitan los archivos a PDF, PNG y JPEG y a 20 MB.
- Un navegador no puede impedir capturas de pantalla. El control de acceso y la
  auditoría reducen exposición, pero no sustituyen políticas organizacionales.
- El repositorio local es una implementación inicial; `repositorio` permite
  integrar almacenamiento externo en una fase posterior.

Los archivos de muestra se sirven desde la carpeta empaquetada aunque
`UPLOAD_FOLDER` apunte a otra ubicación. Los archivos reales subidos por la
aplicación reciben un SHA-256 calculado al almacenarse.
