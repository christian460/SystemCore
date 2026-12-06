from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase


class CommonHealthTests(APITestCase):
    def test_health_endpoint_publico(self):
        resp = self.client.get(reverse('common:health-check'))
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(resp.data['status'], 'ok')
        self.assertEqual(resp.data['database'], 'ok')
