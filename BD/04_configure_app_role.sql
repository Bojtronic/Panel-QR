-- Ejecutar como administrador PostgreSQL conectado a panel_qr.
-- Reemplaza CAMBIAR_PASSWORD por la misma contraseña que usarás en APP/.env.
-- El rol existe a nivel de servidor y no se elimina al borrar la base de datos.
DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_roles WHERE rolname = 'panelqr'
    ) THEN
        EXECUTE 'CREATE ROLE panelqr LOGIN';
    END IF;
END;
$$;

ALTER ROLE panelqr WITH LOGIN PASSWORD 'CAMBIAR_PASSWORD';
GRANT CONNECT ON DATABASE panel_qr TO panelqr;
GRANT USAGE ON SCHEMA public TO panelqr;
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO panelqr;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO panelqr;
