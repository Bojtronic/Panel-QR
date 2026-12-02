import unittest

from flask import g, render_template, url_for

from panelqr import create_app
from panelqr.security import hash_password, verify_password


class PasswordHashTests(unittest.TestCase):
    def test_hash_verifies_the_original_password(self):
        stored_hash = hash_password("UnaClaveLarga-123")

        self.assertTrue(verify_password("UnaClaveLarga-123", stored_hash))
        self.assertFalse(verify_password("otra-clave", stored_hash))

    def test_malformed_hash_is_rejected(self):
        self.assertFalse(verify_password("password", "not-a-valid-hash"))


class ApplicationTests(unittest.TestCase):
    def setUp(self):
        self.app = create_app(
            {
                "TESTING": True,
                "SECRET_KEY": "test-key",
                "WTF_CSRF_ENABLED": False,
                "UPLOAD_FOLDER": "/tmp/panelqr-test-storage",
            }
        )
        self.client = self.app.test_client()

    def test_health_endpoint_does_not_require_a_database(self):
        response = self.client.get("/health")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json, {"status": "ok"})
        self.assertEqual(response.headers["X-Content-Type-Options"], "nosniff")
        self.assertIn("img-src 'self' data: blob:", response.headers["Content-Security-Policy"])

    def test_proxy_fix_generates_external_https_urls_from_configured_headers(self):
        app = create_app(
            {
                "TESTING": True,
                "SECRET_KEY": "proxy-test-key",
                "UPLOAD_FOLDER": "/tmp/panelqr-proxy-test-storage",
                "PROXY_FIX_X_PROTO": 1,
                "PROXY_FIX_X_HOST": 1,
            }
        )

        @app.get("/test-external-url")
        def external_url():
            return url_for("external_url", _external=True)

        response = app.test_client().get(
            "/test-external-url",
            headers={
                "X-Forwarded-Proto": "https",
                "X-Forwarded-Host": "panels.example.test",
            },
        )

        self.assertEqual(
            response.get_data(as_text=True),
            "https://panels.example.test/test-external-url",
        )

    def test_login_page_is_rendered(self):
        response = self.client.get("/login")

        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Iniciar sesi", response.data)
        self.assertIn(b'name="csrf_token"', response.data)
        self.assertIn(b'rel="icon" type="image/png"', response.data)
        self.assertIn(b"/static/images/logo.png", response.data)

    def test_login_post_requires_csrf_token(self):
        app = create_app(
            {
                "TESTING": True,
                "SECRET_KEY": "csrf-test-key",
                "UPLOAD_FOLDER": "/tmp/panelqr-csrf-test-storage",
            }
        )
        client = app.test_client()

        self.assertEqual(client.get("/login").status_code, 200)
        self.assertEqual(client.post("/login", data={"email": "x", "password": "y"}).status_code, 400)

    def test_permissions_page_context_does_not_shadow_navigation_permissions(self):
        with self.app.test_request_context("/admin/permissions"):
            g.user = {
                "nombre": "Admin",
                "email": "admin@example.test",
                "roles": ["ADMIN"],
                "permissions": {"permiso.gestionar"},
            }
            response = render_template(
                "admin/permissions.html",
                roles=[{"id_rol": 1, "nombre": "ADMIN"}],
                permissions=[
                    {
                        "id_permiso": 1,
                        "codigo": "auditoria.ver",
                        "descripcion": "Consultar auditoría",
                    }
                ],
                selected={},
            )

        self.assertIn("Permisos por rol", response)
        self.assertIn("Cerrar sesión", response)
        self.assertIn("admin@example.test", response)
        self.assertIn('class="account-email" title="admin@example.test"', response)
        self.assertIn("<span>Rol</span>", response)
        self.assertIn('class="logout-button"', response)
        self.assertIn("Dashboard", response)
        self.assertIn('<th scope="row"><code>auditoria.ver</code>', response)
        self.assertLess(response.index('class="brand"'), response.index('class="side-account"'))
        self.assertLess(response.index('class="side-account"'), response.index('class="nav-items"'))
        self.assertIn('images/logo.png', response)

    def test_dashboard_template_uses_unambiguous_name_and_shared_account(self):
        with self.app.test_request_context("/dashboard"):
            g.user = {
                "nombre": "Admin",
                "email": "admin@example.test",
                "roles": ["ADMIN"],
                "permissions": {"auditoria.ver"},
            }
            response = render_template(
                "dashboard/index.html",
                stats={
                    "paneles": 3,
                    "mantenimiento": 1,
                    "usuarios_activos": 2,
                    "denegados": 0,
                },
                activity=[],
            )

        self.assertIn("<h1>Dashboard</h1>", response)
        self.assertIn("Cerrar sesión", response)

    def test_panel_list_loads_local_qr_reader_for_camera_and_image(self):
        with self.app.test_request_context("/panels"):
            g.user = {
                "nombre": "Técnico",
                "email": "tecnico@example.test",
                "roles": ["TECNICO"],
                "permissions": {"panel.ver"},
            }
            response = render_template(
                "panels/list.html",
                query="",
                panels=[],
                can_manage=False,
                groups=[],
            )

        self.assertIn("vendor/qr-scanner/qr-scanner.legacy.min.js", response)
        self.assertIn("static/js/scanner.js", response)
        self.assertIn('id="start-scan"', response)
        self.assertIn('id="qr-image"', response)
        self.assertIn('id="scanner-preview"', response)
        self.assertIn('class="scanner-guide"', response)
        self.assertIn('accept="image/png,image/jpeg,image/webp"', response)

    def test_print_qr_page_contains_panel_label_and_print_assets(self):
        with self.app.test_request_context("/panel/P-001/qr/print"):
            g.user = {
                "nombre": "Técnico",
                "email": "tecnico@example.test",
                "roles": ["TECNICO"],
                "permissions": {"panel.ver"},
            }
            response = render_template(
                "panels/qr_print.html",
                panel={"codigo_qr": "P-001", "nombre": "Panel principal"},
            )

        self.assertIn("Panel principal", response)
        self.assertIn("P-001", response)
        self.assertIn("css/qr-print.css", response)
        self.assertIn("js/qr-print.js", response)
        self.assertIn("Imprimir esta página", response)


if __name__ == "__main__":
    unittest.main()
