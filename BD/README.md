# Base de datos Panel QR

La base de datos almacena los datos de usuarios, roles, permisos, paneles,
grupos, documentos, historial de versiones y auditoría. Los archivos se guardan
fuera de la base y se relacionan desde `documento_version`.

El motor elegido es **PostgreSQL**. Puedes crear y cargar la base de dos formas:

- **PgAdmin 4**, recomendado para el flujo habitual en Windows.
- **`psql`**, una alternativa desde terminal, útil en Linux y en automatización.

Los scripts de inicialización son para una base vacía. No los ejecutes sobre una
base que ya contenga información: no son migraciones y recrear datos no está
contemplado.

## Qué hace cada script

1. `00_create_database.sql`: crea la base `panel_qr`. Se ejecuta únicamente con
   `psql`, porque contiene la creación de la base.
2. `01_create_tables.sql`: crea las tablas y columnas en la base
   `panel_qr`.
3. `02_foreign_keys.sql`: añade claves foráneas e índices.
4. `03_seed_data.sql`: inserta los roles, permisos, cuentas, paneles y
   documentos de demostración.
5. `04_configure_app_role.sql`: crea o actualiza el rol de conexión de la
   aplicación y concede permisos sobre la base.
6. `panelQR_BD.sql`: archivo maestro para `psql`; crea la base, las tablas,
   relaciones y los datos de demostración. La configuración del rol se ejecuta
   aparte para no guardar una contraseña en el archivo maestro.

## Opción A: PgAdmin 4 en Windows

### 1. Instalar y registrar PostgreSQL

Instala PostgreSQL para Windows, que incluye PgAdmin 4, o instala PgAdmin 4
para conectarte a un servidor PostgreSQL existente. Abre PgAdmin y registra o
selecciona el servidor utilizando el host, puerto y credenciales configurados
durante la instalación (el puerto por defecto es `5432`).

### 2. Crear la base con la interfaz gráfica

1. En el árbol del servidor, pulsa con el botón derecho **Databases**.
2. Selecciona **Create → Database…**.
3. Escribe `panel_qr` como nombre y elige el propietario indicado por quien
   administra PostgreSQL. Pulsa **Save**.
4. Abre `panel_qr` en el árbol, selecciónala y abre **Tools → Query Tool**.
5. Ejecuta los scripts **en este orden**:
   - `01_create_tables.sql`
   - `02_foreign_keys.sql`
   - `03_seed_data.sql`
   - `04_configure_app_role.sql`

En cada paso, puedes abrir el archivo desde Query Tool o copiar su contenido y
ejecutarlo con **Execute/Refresh (F5)**. Verifica que Query Tool esté conectado
a la base `panel_qr` antes de ejecutar. Ejecuta `04_configure_app_role.sql`
con una cuenta administradora de PostgreSQL y, antes de ejecutarlo, reemplaza
`CAMBIAR_PASSWORD` por la contraseña que configurarás en `APP/.env`. El rol
`panelqr` es del servidor PostgreSQL, no de la base; borrar y volver a crear
`panel_qr` no borra ese rol. Este script también actualiza su contraseña y se
puede volver a ejecutar tras recrear la base.

El tipo **Estado físico del panel** para fotografías queda incluido en
`03_seed_data.sql` para bases nuevas. En una base existente que todavía no lo
tenga, ejecuta una vez en Query Tool conectado a `panel_qr`:

```sql
INSERT INTO tipo_documento (nombre, descripcion)
VALUES (
    'Estado físico del panel',
    'Fotografías del estado físico y condiciones visibles del panel'
)
ON CONFLICT (nombre) DO NOTHING;
```

> No ejecutes `00_create_database.sql` desde Query Tool: la base ya se creó
> desde la interfaz. El archivo maestro `panelQR_BD.sql` sí está pensado para
> `psql` y usa instrucciones propias de ese cliente, como `\connect` y `\ir`.

### 3. Verificar los datos

En el árbol de PgAdmin, expande **Schemas → public → Tables** y refresca la
lista. Para comprobar los registros, abre Query Tool conectado a `panel_qr` y
ejecuta, por ejemplo:

```sql
SELECT codigo_qr, nombre, estado FROM panel ORDER BY codigo_qr;
SELECT email, activo FROM usuario ORDER BY email;
```

## Opción B: Linux con `psql`

Instala PostgreSQL y el cliente `psql` desde los paquetes de tu distribución y
asegúrate de que el servicio esté en ejecución. Desde la raíz del proyecto:

```sh
psql -U postgres -d postgres -f BD/panelQR_BD.sql
```

El usuario indicado con `-U` debe tener permiso para crear bases. El archivo
maestro crea `panel_qr`, se conecta a ella y luego ejecuta los scripts de
tablas, llaves foráneas y datos iniciales. Según la configuración local,
`psql` podría solicitar una contraseña o requerir conexión por socket.

También se pueden ejecutar por separado desde la raíz, conservando el orden:

```sh
psql -U postgres -d postgres -f BD/00_create_database.sql
psql -U postgres -d panel_qr -f BD/01_create_tables.sql
psql -U postgres -d panel_qr -f BD/02_foreign_keys.sql
psql -U postgres -d panel_qr -f BD/03_seed_data.sql
```

Después, configura la contraseña de `panelqr` y sus permisos ejecutando
`BD/04_configure_app_role.sql` desde PgAdmin, o adapta el marcador de contraseña
y ejecuta el archivo desde la raíz del proyecto:

```sh
psql -U postgres -d panel_qr -f BD/04_configure_app_role.sql
```

## Cuenta de aplicación

La aplicación debe conectarse con un usuario PostgreSQL de propósito
específico, no con la cuenta superadministradora. Después de crear las tablas,
ejecuta `04_configure_app_role.sql` en Query Tool conectado a `panel_qr` como
administrador. Edita antes la contraseña de ejemplo del archivo. El script
crea el rol si falta, actualiza su contraseña y concede los permisos
necesarios; también se puede volver a ejecutar si el rol ya existe.

La contraseña usada para iniciar sesión en PgAdmin autentica tu conexión
administrativa al servidor y no configura la contraseña de `panelqr`. La
aplicación necesita la contraseña definida para ese rol. Pon exactamente la
misma en `DATABASE_URL` dentro de `APP/.env`, por ejemplo:

```text
DATABASE_URL=postgresql://panelqr:CAMBIAR_PASSWORD@127.0.0.1:5432/panel_qr
```

Consulta [APP/README.md](../APP/README.md) para arrancar la aplicación.

## Datos de demostración

Cada tabla recibe al menos dos registros para que sea posible probar el flujo.
Las cuentas son:

- `admin@panelqr.local`
- `tecnico1@panelqr.local`
- `tecnico2@panelqr.local`

Las tres usan `PanelQR2026!`. Cámbialas antes de usar información real.

## Preparar PostgreSQL para un despliegue

En producción, aloja PostgreSQL en un servidor administrado o en una red
privada. No expongas el puerto `5432` a Internet. Permite conexiones solo
desde el servidor de Panel QR y desde equipos administrativos autorizados;
configura TLS para conexiones remotas si el servicio de base de datos lo
ofrece.

Usa el rol `panelqr` para la aplicación y conserva una cuenta administradora
separada para mantenimiento. Guarda la URL de conexión en el almacén de
secretos del servicio o en un archivo de entorno protegido, no en Git ni en
comandos compartidos. Si la contraseña contiene caracteres reservados para
URL, codifícalos correctamente en `DATABASE_URL`.

Los scripts `01_create_tables.sql`, `02_foreign_keys.sql` y `03_seed_data.sql`
inicializan una base vacía; no son migraciones y no deben repetirse en una base
con información. El archivo maestro `panelQR_BD.sql` **no** ejecuta
`04_configure_app_role.sql`; ese paso se realiza aparte con una cuenta
administradora.

El seed incorpora cuentas de demostración con una contraseña pública de
prueba, además de paneles y documentos de ejemplo. Tras inicializar una
instalación real, cambia la contraseña de la cuenta administradora y elimina o
desactiva las cuentas de prueba; crea credenciales individuales para los
usuarios finales.

### Copias de seguridad

La base de datos no contiene los archivos subidos. Respalda la base y el
directorio `UPLOAD_FOLDER` por separado y conserva ambas copias bajo la misma
política de retención. Por ejemplo, con `DATABASE_URL` configurada en el
entorno:

```sh
pg_dump --format=custom --no-owner --file=panel_qr.dump "$DATABASE_URL"
```

Restringe y cifra las copias, almacénalas fuera del servidor y prueba
periódicamente restaurarlas en una base y un directorio aislados. Una copia de
la base sin sus archivos (o viceversa) puede dejar documentos inaccesibles.
La guía de operación y restauración está en [../APP/README.md](../APP/README.md).

## Normalización

El modelo está diseñado hasta tercera forma normal:

- **1FN:** cada columna almacena un valor por fila; las asignaciones múltiples
  se representan como filas separadas.
- **2FN:** las tablas de relación (`usuario_rol`, `rol_permiso`, `usuario_panel`
  y `usuario_grupo_panel`) usan claves primarias compuestas; sus atributos
  dependen de la clave completa. Las demás tablas usan una clave primaria
  simple.
- **3FN:** nombres de roles, permisos, grupos, tipos documentales y
  repositorios viven en sus catálogos. Las entidades guardan sus claves, no
  copias de esas descripciones. Cada versión se separa de su documento y la
  auditoría se registra como eventos independientes.

Las claves foráneas preservan la integridad referencial y el índice parcial
`uq_documento_version_actual` evita asignar más de una versión vigente a un
documento.
