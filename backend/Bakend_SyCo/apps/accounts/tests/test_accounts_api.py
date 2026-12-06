from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from apps.accounts.models import Usuario


class AccountsAPITests(APITestCase):
    def setUp(self):
        self.admin = Usuario.objects.create_user(
            username='admin_user',
            email='admin@systemcore.local',
            password='PasswordFuerte123!',
            first_name='Admin',
            last_name='SyCo',
            rol=Usuario.Rol.ADMIN,
            email_verificado=True,
        )
        self.cliente = Usuario.objects.create_user(
            username='cliente_user',
            email='cliente@systemcore.local',
            password='PasswordFuerte123!',
            first_name='Cliente',
            last_name='Uno',
            rol=Usuario.Rol.CLIENTE,
            email_verificado=True,
        )

    def _login(self, email: str, password: str):
        return self.client.post(
            reverse('accounts:login'),
            {'email': email, 'password': password},
            format='json',
        )

    def test_login_devuelve_tokens_y_perfil_completo_consistente(self):
        resp = self._login('cliente@systemcore.local', 'PasswordFuerte123!')
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertIn('access', resp.data)
        self.assertIn('refresh', resp.data)
        self.assertEqual(resp.data['usuario']['email'], 'cliente@systemcore.local')
        self.assertEqual(resp.data['usuario']['rol'], Usuario.Rol.CLIENTE)
        self.assertIn('email_verificado', resp.data['usuario'])

        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {resp.data['access']}")
        perfil = self.client.get(reverse('accounts:perfil-usuario'))
        self.assertEqual(perfil.status_code, status.HTTP_200_OK)
        self.assertEqual(set(resp.data['usuario'].keys()), set(perfil.data.keys()))

    def test_admin_por_rol_puede_listar_usuarios_paginados(self):
        resp = self._login('admin@systemcore.local', 'PasswordFuerte123!')
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {resp.data['access']}")

        lista = self.client.get(reverse('accounts:usuario-list'))
        self.assertEqual(lista.status_code, status.HTTP_200_OK)
        self.assertIn('results', lista.data)
        self.assertIn('count', lista.data)
        self.assertEqual(lista.data['count'], 2)

    def test_cliente_no_puede_listar_usuarios(self):
        resp = self._login('cliente@systemcore.local', 'PasswordFuerte123!')
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {resp.data['access']}")

        lista = self.client.get(reverse('accounts:usuario-list'))
        self.assertEqual(lista.status_code, status.HTTP_403_FORBIDDEN)

    def test_soft_delete_bloquea_login_y_endpoints(self):
        resp_admin = self._login('admin@systemcore.local', 'PasswordFuerte123!')
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {resp_admin.data['access']}")

        delete_resp = self.client.delete(
            reverse('accounts:usuario-detail', kwargs={'pk': self.cliente.pk})
        )
        self.assertEqual(delete_resp.status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(delete_resp.content, b'')

        self.cliente.refresh_from_db()
        self.assertFalse(self.cliente.is_active)
        self.assertFalse(self.cliente.esta_activo)

        self.client.credentials()
        login_inactivo = self._login('cliente@systemcore.local', 'PasswordFuerte123!')
        self.assertEqual(login_inactivo.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_cambiar_email_en_perfil_resetea_email_verificado(self):
        resp = self._login('cliente@systemcore.local', 'PasswordFuerte123!')
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {resp.data['access']}")

        update = self.client.put(
            reverse('accounts:perfil-usuario'),
            {'email': 'nuevo@systemcore.local', 'rol': Usuario.Rol.ADMIN},
            format='json',
        )
        self.assertEqual(update.status_code, status.HTTP_200_OK)
        self.assertEqual(update.data['email'], 'nuevo@systemcore.local')
        self.assertFalse(update.data['email_verificado'])
        self.assertEqual(update.data['rol'], Usuario.Rol.CLIENTE)

    def test_cambiar_password_revoca_refresh_tokens_previos(self):
        resp = self._login('cliente@systemcore.local', 'PasswordFuerte123!')
        refresh_previo = resp.data['refresh']
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {resp.data['access']}")

        cambio = self.client.post(
            reverse('accounts:cambiar-password'),
            {
                'password_actual': 'PasswordFuerte123!',
                'password_nuevo': 'OtraClaveSegura456!',
                'password_confirmar': 'OtraClaveSegura456!',
            },
            format='json',
        )
        self.assertEqual(cambio.status_code, status.HTTP_200_OK)

        refresh_resp = self.client.post(
            reverse('accounts:token-refresh'),
            {'refresh': refresh_previo},
            format='json',
        )
        self.assertEqual(refresh_resp.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_admin_puede_cambiar_rol_de_usuario(self):
        resp_admin = self._login('admin@systemcore.local', 'PasswordFuerte123!')
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {resp_admin.data['access']}")

        put_resp = self.client.put(
            reverse('accounts:usuario-detail', kwargs={'pk': self.cliente.pk}),
            {'rol': Usuario.Rol.GESTOR},
            format='json',
        )
        self.assertEqual(put_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(put_resp.data['rol'], Usuario.Rol.GESTOR)

    def test_logout_sin_refresh_devuelve_400(self):
        resp = self._login('cliente@systemcore.local', 'PasswordFuerte123!')
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {resp.data['access']}")

        logout_resp = self.client.post(reverse('accounts:logout'), {}, format='json')
        self.assertEqual(logout_resp.status_code, status.HTTP_400_BAD_REQUEST)

