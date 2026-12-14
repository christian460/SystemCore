from datetime import date
import re
from django.core import mail
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from rest_framework import status
from rest_framework.exceptions import ValidationError
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from apps.accounts.models import Usuario
from apps.analytics.models import EventoWeb
from apps.audit.models import AuditLog
from apps.catalog.models import CategoriaProducto, CategoriaServicio, Producto, Servicio
from apps.clients.models import Cliente
from apps.common.security import sanitize_csv_cell, validate_uploaded_file
from apps.employees.models import Area, Empleado
from apps.inquiries.models import SolicitudInformacion
from apps.sectors.models import SectorEmpresarial
from apps.systems.models import SistemaEmpresarial


class IntranetSecurityAndModulesTestCase(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.superadmin = Usuario.objects.create_user(
            username='superadmin',
            email='superadmin@systemcore.pe',
            password='PasswordSeguro123!',
            rol=Usuario.Rol.SUPERADMIN,
            is_staff=True,
        )
        self.admin = Usuario.objects.create_user(
            username='admin1',
            email='admin@systemcore.pe',
            password='PasswordSeguro123!',
            rol=Usuario.Rol.ADMIN,
        )
        self.gerencia = Usuario.objects.create_user(
            username='gerencia1',
            email='gerencia@systemcore.pe',
            password='PasswordSeguro123!',
            rol=Usuario.Rol.GERENCIA,
        )
        self.gestor = Usuario.objects.create_user(
            username='gestor1',
            email='gestor@systemcore.pe',
            password='PasswordSeguro123!',
            rol=Usuario.Rol.GESTOR,
        )
        self.empleado = Usuario.objects.create_user(
            username='emp1',
            email='empleado@systemcore.pe',
            password='PasswordSeguro123!',
            rol=Usuario.Rol.EMPLEADO,
        )
        self.cliente_user = Usuario.objects.create_user(
            username='cli1',
            email='cliente@externo.pe',
            password='PasswordSeguro123!',
            rol=Usuario.Rol.CLIENTE,
        )

        self.area = Area.objects.create(codigo='TEC', nombre='Tecnología')
        self.emp_ficha = Empleado.objects.create(
            codigo_empleado='EMP-001',
            nombres='Ana',
            apellidos='Torres',
            area=self.area,
            cargo='Ingeniera de Software',
            fecha_ingreso=date(2025, 1, 15),
            documento_identidad='71234567',
            telefono_personal='999888777',
        )
        self.cat_prod = CategoriaProducto.objects.create(nombre='Software', slug='software')
        self.cat_serv = CategoriaServicio.objects.create(nombre='Consultoría', slug='consultoria')

    def test_cliente_no_puede_acceder_a_endpoints_internos_intranet(self):
        self.client.force_authenticate(user=self.cliente_user)
        rutas = [
            '/api/dashboard/',
            '/api/employees/empleados/',
            '/api/catalog/productos/',
            '/api/clients/clientes/',
            '/api/sectors/sectores/',
            '/api/integrations/moodle/',
            '/api/audit/logs/',
        ]
        for ruta in rutas:
            res = self.client.get(ruta)
            self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN, f'Falló en {ruta}')

    def test_proteccion_contra_elevacion_de_privilegios(self):
        self.client.force_authenticate(user=self.admin)
        res_create = self.client.post(
            '/api/auth/usuarios/',
            {
                'username': 'intruso',
                'email': 'intruso@systemcore.pe',
                'password': 'PasswordSeguro123!',
                'rol': Usuario.Rol.SUPERADMIN,
            },
            format='json',
        )
        self.assertEqual(res_create.status_code, status.HTTP_403_FORBIDDEN)

        res_edit = self.client.put(
            f'/api/auth/usuarios/{self.superadmin.pk}/',
            {'first_name': 'Hackeado'},
            format='json',
        )
        self.assertEqual(res_edit.status_code, status.HTTP_403_FORBIDDEN)

    def test_datos_personales_empleado_restringidos_y_auditados(self):
        url = f'/api/employees/empleados/{self.emp_ficha.pk}/datos-personales/'

        self.client.force_authenticate(user=self.gestor)
        res_gestor = self.client.get(url)
        self.assertEqual(res_gestor.status_code, status.HTTP_403_FORBIDDEN)

        self.client.force_authenticate(user=self.admin)
        res_admin = self.client.get(url)
        self.assertEqual(res_admin.status_code, status.HTTP_200_OK)
        self.assertEqual(res_admin.data['documento_identidad'], '71234567')
        self.assertTrue(
            AuditLog.objects.filter(
                accion='READ_RESTRICTED',
                recurso='empleado_datos_personales',
                recurso_id=str(self.emp_ficha.pk),
            ).exists()
        )

    def test_productos_servicios_clientes_crud_e_historial(self):
        self.client.force_authenticate(user=self.gestor)
        res_p = self.client.post(
            '/api/catalog/productos/',
            {
                'sku': 'PRD-100',
                'nombre': 'Plataforma ERP',
                'categoria': self.cat_prod.pk,
                'sector_slug': 'tecnologia',
                'precio': '1500.00',
                'estado': 'activo',
            },
            format='json',
        )
        self.assertEqual(res_p.status_code, status.HTTP_201_CREATED)
        prod_id = res_p.data['id']

        res_p_upd = self.client.put(
            f'/api/catalog/productos/{prod_id}/',
            {
                'sku': 'PRD-100',
                'nombre': 'Plataforma ERP v2',
                'categoria': self.cat_prod.pk,
                'precio': '1800.00',
                'estado': 'activo',
            },
            format='json',
        )
        self.assertEqual(res_p_upd.status_code, status.HTTP_200_OK)
        res_hist = self.client.get(f'/api/catalog/productos/{prod_id}/historial/')
        self.assertEqual(res_hist.data['count'], 2)

        res_c = self.client.post(
            '/api/clients/clientes/',
            {
                'codigo': 'CLI-01',
                'razon_social': 'Empresa Demo SAC',
                'ruc_dni': '20601234567',
                'correo_contacto': 'contacto@demo.pe',
                'sector_principal': 'tecnologia',
            },
            format='json',
        )
        self.assertEqual(res_c.status_code, status.HTTP_201_CREATED)
        cli_id = res_c.data['id']

        res_ch = self.client.post(
            f'/api/clients/clientes/{cli_id}/historial/',
            {'tipo_evento': 'cotizacion', 'resumen': 'Cotización inicial enviada'},
            format='json',
        )
        self.assertEqual(res_ch.status_code, status.HTTP_201_CREATED)

    def test_sectores_seeded_y_moodle_sin_fugas(self):
        self.assertEqual(SectorEmpresarial.objects.count(), 3)
        self.client.force_authenticate(user=self.empleado)
        res_sec = self.client.get('/api/sectors/sectores/')
        self.assertEqual(res_sec.status_code, status.HTTP_200_OK)
        self.assertEqual(res_sec.data['count'], 3)

        res_moodle = self.client.get('/api/integrations/moodle/')
        self.assertEqual(res_moodle.status_code, status.HTTP_200_OK)
        self.assertIn('configurado', res_moodle.data)

    def test_auditoria_inmutable_y_exportacion_segura(self):
        log = AuditLog.objects.create(
            usuario=self.admin,
            actor_email=self.admin.email,
            accion='TEST',
            recurso='sistema',
        )
        with self.assertRaises(PermissionError):
            log.accion = 'MODIFICADO'
            log.save()
        with self.assertRaises(PermissionError):
            log.delete()

        self.assertEqual(sanitize_csv_cell('=CMD()'), "'=CMD()")
        self.client.force_authenticate(user=self.admin)
        res_exp = self.client.get('/api/audit/logs/export/')
        self.assertEqual(res_exp.status_code, status.HTTP_200_OK)
        self.assertEqual(res_exp['X-Content-Type-Options'], 'nosniff')

    def test_validacion_archivos_y_bloqueo_fuerza_bruta(self):
        from django.core.cache import cache
        cache.clear()

        bad_file = SimpleUploadedFile('malware.exe', b'MZ\x90\x00', content_type='application/octet-stream')
        with self.assertRaises(ValidationError):
            validate_uploaded_file(bad_file)

        spoof_png = SimpleUploadedFile('falso.png', b'NOT_A_PNG_FILE', content_type='image/png')
        with self.assertRaises(ValidationError):
            validate_uploaded_file(spoof_png, images_only=True)

        for _ in range(5):
            self.client.post(
                '/api/auth/login/',
                {'email': self.empleado.email, 'password': 'WrongPassword!'},
                format='json',
            )
        res_locked = self.client.post(
            '/api/auth/login/',
            {'email': self.empleado.email, 'password': 'PasswordSeguro123!'},
            format='json',
        )
        self.assertEqual(res_locked.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_solicitudes_publicas_confidencialidad_y_seguimiento(self):
        from django.core.cache import cache
        cache.clear()

        res_pub = self.client.post(
            '/api/inquiries/public/',
            {
                'nombre_solicitante': 'Carlos Pérez',
                'correo_solicitante': 'carlos@empresa.pe',
                'asunto': 'Cotización limpieza',
                'mensaje': 'Requerimos servicio mensual.',
                'tipo_solicitud': 'cotizacion',
            },
            format='json',
        )
        self.assertEqual(res_pub.status_code, status.HTTP_201_CREATED)
        sol_id = res_pub.data['id']

        # Empleado sin autorización y cliente no deben ver solicitantes
        self.client.force_authenticate(user=self.empleado)
        self.assertEqual(self.client.get('/api/inquiries/solicitudes/').status_code, status.HTTP_403_FORBIDDEN)

        self.client.force_authenticate(user=self.gestor)
        res_list = self.client.get('/api/inquiries/solicitudes/')
        self.assertEqual(res_list.status_code, status.HTTP_200_OK)
        self.assertEqual(res_list.data['count'], 1)

        res_upd = self.client.patch(
            f'/api/inquiries/solicitudes/{sol_id}/',
            {'estado': 'en_atencion', 'observaciones': 'Contactado por teléfono.'},
            format='json',
        )
        self.assertEqual(res_upd.status_code, status.HTTP_200_OK)
        self.assertEqual(res_upd.data['estado'], 'en_atencion')

    def test_sistemas_empresariales_rbac_y_validacion_url(self):
        sis_ger = SistemaEmpresarial.objects.create(
            codigo='SIS-CONT',
            nombre='Sistema Contable',
            url='https://contable.systemcore.pe',
            categoria='contable',
            roles_autorizados=['superadmin', 'admin', 'gerencia'],
        )
        sis_emp = SistemaEmpresarial.objects.create(
            codigo='SIS-OP',
            nombre='Mesa Operativa',
            url='https://operaciones.systemcore.pe',
            categoria='operativo',
            roles_autorizados=['empleado', 'gestor'],
        )

        # Empleado solo ve sis_emp y recibe 403 al intentar acceder a sis_ger
        self.client.force_authenticate(user=self.empleado)
        res_list = self.client.get('/api/systems/sistemas/')
        self.assertEqual(res_list.status_code, status.HTTP_200_OK)
        self.assertEqual([s['codigo'] for s in res_list.data['results']], ['SIS-OP'])
        self.assertEqual(
            self.client.post(f'/api/systems/sistemas/{sis_ger.pk}/acceder/').status_code,
            status.HTTP_403_FORBIDDEN,
        )
        self.assertEqual(
            self.client.post(f'/api/systems/sistemas/{sis_emp.pk}/acceder/').status_code,
            status.HTTP_200_OK,
        )

        # Rechazar esquema XSS javascript:
        self.client.force_authenticate(user=self.gerencia)
        res_xss = self.client.post(
            '/api/systems/sistemas/',
            {'codigo': 'XSS', 'nombre': 'XSS', 'url': 'javascript:alert(1)'},
            format='json',
        )
        self.assertEqual(res_xss.status_code, status.HTTP_400_BAD_REQUEST)

    def test_catalogo_publico_y_analitica_anonima(self):
        from django.core.cache import cache
        cache.clear()

        Producto.objects.create(
            sku='PUB-1',
            nombre='Producto Publicado',
            categoria=self.cat_prod,
            sector_slug='tecnologia',
            precio='250.00',
            estado='activo',
            publicado=True,
        )
        Producto.objects.create(
            sku='PRIV-1',
            nombre='Producto Borrador',
            categoria=self.cat_prod,
            sector_slug='tecnologia',
            precio='500.00',
            estado='borrador',
            publicado=False,
        )

        res_pub = self.client.get('/api/catalog/public/productos/?sector=tecnologia')
        self.assertEqual(res_pub.status_code, status.HTTP_200_OK)
        self.assertEqual([p['sku'] for p in res_pub.data['results']], ['PUB-1'])

        res_track = self.client.post(
            '/api/analytics/track/',
            {'tipo_evento': 'pageview', 'ruta': '/', 'detalle': 'Inicio'},
            format='json',
        )
        self.assertEqual(res_track.status_code, status.HTTP_201_CREATED)
        ev = EventoWeb.objects.first()
        self.assertEqual(len(ev.visitor_hash), 64)

        self.client.force_authenticate(user=self.empleado)
        self.assertEqual(self.client.get('/api/analytics/resumen/').status_code, status.HTTP_403_FORBIDDEN)

        self.client.force_authenticate(user=self.gerencia)
        res_ana = self.client.get('/api/analytics/resumen/')
        self.assertEqual(res_ana.status_code, status.HTTP_200_OK)
        self.assertEqual(res_ana.data['metricas_reales']['total_visitas'], 1)

    def test_restablecimiento_password_rbac_tokens_y_sesiones(self):
        from django.core.cache import cache
        cache.clear()
        mail.outbox.clear()

        # 1. Gestor y cliente no pueden restablecer contraseñas de terceros
        for actor in (self.gestor, self.cliente_user, self.gerencia):
            self.client.force_authenticate(user=actor)
            res = self.client.post(f'/api/auth/usuarios/{self.empleado.pk}/restablecer-password/')
            self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)

        # 2. Admin no puede restablecer cuentas administrativas (superadmin, admin, gerencia)
        self.client.force_authenticate(user=self.admin)
        for protegido in (self.superadmin, self.gerencia):
            res_prot = self.client.post(f'/api/auth/usuarios/{protegido.pk}/restablecer-password/')
            self.assertEqual(res_prot.status_code, status.HTTP_403_FORBIDDEN)

        # 3. Admin puede restablecer contraseña de empleado (enlace por correo, sin exponer token)
        old_refresh = RefreshToken.for_user(self.empleado)
        res_req = self.client.post(f'/api/auth/usuarios/{self.empleado.pk}/restablecer-password/')
        self.assertEqual(res_req.status_code, status.HTTP_200_OK)
        self.assertNotIn('token=', str(res_req.data))
        self.assertEqual(len(mail.outbox), 1)

        body = mail.outbox[0].body
        match = re.search(r'uid=([^&\s]+)&token=([^\s]+)', body)
        self.assertIsNotNone(match)
        uid, token = match.group(1), match.group(2)

        # Auditoría sin secretos ni enlaces
        req_log = AuditLog.objects.filter(accion='PASSWORD_RESET_REQUEST', recurso_id=str(self.empleado.pk)).first()
        self.assertIsNotNone(req_log)
        self.assertNotIn(token, str(req_log.detalle))

        # 4. Token expirado es rechazado
        with override_settings(PASSWORD_RESET_TIMEOUT=-1):
            self.client.force_authenticate(user=None)
            res_exp = self.client.post(
                '/api/auth/password-reset/confirm/',
                {
                    'uid': uid,
                    'token': token,
                    'password_nuevo': 'NuevaClaveSegura99!',
                    'password_confirmar': 'NuevaClaveSegura99!',
                },
                format='json',
            )
            self.assertEqual(res_exp.status_code, status.HTTP_400_BAD_REQUEST)

        # 5. Confirmación válida cambia contraseña, revoca sesión previa, notifica y audita
        self.client.force_authenticate(user=None)
        res_conf = self.client.post(
            '/api/auth/password-reset/confirm/',
            {
                'uid': uid,
                'token': token,
                'password_nuevo': 'NuevaClaveSegura99!',
                'password_confirmar': 'NuevaClaveSegura99!',
            },
            format='json',
        )
        self.assertEqual(res_conf.status_code, status.HTTP_200_OK)
        self.assertEqual(len(mail.outbox), 2)

        # Token de un solo uso: reutilizarlo debe fallar
        res_reuse = self.client.post(
            '/api/auth/password-reset/confirm/',
            {
                'uid': uid,
                'token': token,
                'password_nuevo': 'OtraClaveSegura88!',
                'password_confirmar': 'OtraClaveSegura88!',
            },
            format='json',
        )
        self.assertEqual(res_reuse.status_code, status.HTTP_400_BAD_REQUEST)

        # Token de sesión previo queda invalidado
        res_refresh = self.client.post(
            '/api/auth/token/refresh/',
            {'refresh': str(old_refresh)},
            format='json',
        )
        self.assertEqual(res_refresh.status_code, status.HTTP_401_UNAUTHORIZED)

        # Login con nueva contraseña funciona y la contraseña no está en texto plano
        self.empleado.refresh_from_db()
        self.assertTrue(self.empleado.password.startswith('pbkdf2_'))
        res_login = self.client.post(
            '/api/auth/login/',
            {'email': self.empleado.email, 'password': 'NuevaClaveSegura99!'},
            format='json',
        )
        self.assertEqual(res_login.status_code, status.HTTP_200_OK)

        # 6. Superusuario puede iniciar restablecimiento para admin
        self.client.force_authenticate(user=self.superadmin)
        res_sup = self.client.post(f'/api/auth/usuarios/{self.admin.pk}/restablecer-password/')
        self.assertEqual(res_sup.status_code, status.HTTP_200_OK)

    def test_autogestion_olvide_contrasena_enumeracion_throttling_y_roles(self):
        from django.core.cache import cache
        cache.clear()
        mail.outbox.clear()
        self.client.force_authenticate(user=None)

        # 1. Correo no registrado vs correo registrado -> misma respuesta genérica (anti-enumeración)
        res_unknown = self.client.post(
            '/api/auth/password-reset/request/',
            {'email': 'noexiste@systemcore.pe'},
            format='json',
        )
        self.assertEqual(res_unknown.status_code, status.HTTP_200_OK)
        self.assertEqual(len(mail.outbox), 0)

        res_known = self.client.post(
            '/api/auth/password-reset/request/',
            {'email': self.gestor.email},
            format='json',
        )
        self.assertEqual(res_known.status_code, status.HTTP_200_OK)
        self.assertEqual(res_unknown.data, res_known.data)
        self.assertEqual(len(mail.outbox), 1)

        match = re.search(r'uid=([^&\s]+)&token=([^\s]+)', mail.outbox[0].body)
        self.assertIsNotNone(match)
        uid, token = match.group(1), match.group(2)

        # 2. Contraseña débil rechazada por validadores de Django
        res_weak = self.client.post(
            '/api/auth/password-reset/confirm/',
            {
                'uid': uid,
                'token': token,
                'password_nuevo': '12345678',
                'password_confirmar': '12345678',
            },
            format='json',
        )
        self.assertEqual(res_weak.status_code, status.HTTP_400_BAD_REQUEST)

        # 3. Token inválido rechazado
        res_bad_tok = self.client.post(
            '/api/auth/password-reset/confirm/',
            {
                'uid': uid,
                'token': 'token-invalido-123',
                'password_nuevo': 'ClaveFuerteSystem2026!',
                'password_confirmar': 'ClaveFuerteSystem2026!',
            },
            format='json',
        )
        self.assertEqual(res_bad_tok.status_code, status.HTTP_400_BAD_REQUEST)

        # 4. Compatibilidad con distintos roles (gerencia, gestor, empleado, cliente)
        for usr in (self.gerencia, self.empleado, self.cliente_user):
            res_role = self.client.post(
                '/api/auth/password-reset/request/',
                {'email': usr.email},
                format='json',
            )
            self.assertEqual(res_role.status_code, status.HTTP_200_OK)

        # 5. Límite de solicitudes (5/minute -> la 6ta debe retornar 429 Too Many Requests)
        res_limit = self.client.post(
            '/api/auth/password-reset/request/',
            {'email': 'otro@systemcore.pe'},
            format='json',
        )
        self.assertEqual(res_limit.status_code, status.HTTP_429_TOO_MANY_REQUESTS)
