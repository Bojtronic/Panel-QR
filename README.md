# Panel QR

Panel QR es una aplicación web para que personal autorizado consulte la
información y documentación de paneles eléctricos desde una computadora, una
tableta o un celular. Un administrador puede mantener los paneles, usuarios,
permisos y documentos desde la misma aplicación.

## Funciones

- Buscar paneles por código, nombre o ubicación y abrir su ficha.
- Escanear un QR con la cámara o leerlo desde un archivo de imagen.
- Descargar el QR de un panel como PNG o preparar una hoja A4 para imprimir.
- Consultar documentos vigentes y el historial de versiones.
- Administrar cuentas, roles y acceso por grupos o paneles.
- Registrar eventos relevantes para auditoría.

Se requiere iniciar sesión. La aplicación autoriza en el servidor el acceso a
los paneles y documentos; los archivos cargados no se publican como archivos
estáticos.

## Inicio rápido y guías

1. Prepara PostgreSQL y el rol de conexión siguiendo
   [BD/README.md](./BD/README.md).
2. Instala y ejecuta la aplicación para desarrollo, o despliega una instancia
   de producción, siguiendo [APP/README.md](./APP/README.md).

La guía de aplicación cubre desarrollo en Windows/Linux, HTTPS de prueba en una
red local, despliegue Linux con servidor WSGI y proxy TLS, despliegue en nube,
acceso desde celulares, almacenamiento persistente, copias de seguridad y
operación.

## Modos de uso

- **Desarrollo:** servidor Flask local, datos de prueba y acceso desde la
  computadora de desarrollo. No es un modo de producción.
- **Producción en red local:** servidor estable dentro de la organización,
  PostgreSQL, HTTPS con certificado confiable por los celulares y reglas de red
  que permitan llegar desde la Wi-Fi corporativa.
- **Producción en nube:** aplicación y PostgreSQL protegidos, HTTPS con un
  dominio público y certificados de confianza, y almacenamiento persistente
  para documentos. Los celulares deben poder alcanzar el dominio desde la red
  desde la que consultan.

En todos los modos, la cámara del celular requiere un contexto HTTPS confiable.
`localhost` solo es seguro en el mismo dispositivo donde se abre el navegador.

## Seguridad antes de usar datos reales

Los scripts de inicialización crean cuentas y datos de demostración, incluida
una contraseña compartida conocida. Cambia la contraseña del administrador,
desactiva o elimina las cuentas de prueba y reemplaza la clave secreta antes de
habilitar el acceso a usuarios reales. No publiques `APP/.env`, certificados
privados, copias de la base ni documentos. Limita la conectividad de PostgreSQL
y usa HTTPS en producción.

## Estructura

- [APP/](./APP): aplicación web, pruebas e instrucciones de instalación y
  despliegue.
- [BD/](./BD): scripts PostgreSQL, datos de demostración y guía de preparación
  y respaldo de la base.
- [Recursos/](./Recursos): material de planeamiento y mockups.
