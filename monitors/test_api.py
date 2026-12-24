from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase
from .models import Monitor

class MonitorAPITests(APITestCase):
    def setUp(self):
        User = get_user_model()
        self.user = User.objects.create_user(username='api-owner', password='test-password')
        other = User.objects.create_user(username='api-other', password='test-password')
        self.own = Monitor.objects.create(owner=self.user,name='Own',url='https://example.com')
        self.other = Monitor.objects.create(owner=other,name='Other',url='https://example.org')
    def test_anonymous(self):
        self.assertEqual(self.client.get('/api/monitors/').status_code,403)
    def test_isolation(self):
        self.client.force_authenticate(self.user)
        self.assertEqual(self.client.get('/api/monitors/').data['count'],1)
        url=f'/api/monitors/{self.other.pk}/'
        self.assertEqual(self.client.get(url).status_code,404)
        self.assertEqual(self.client.patch(url,{'name':'Changed'}).status_code,404)
        self.assertEqual(self.client.delete(url).status_code,404)
        self.assertEqual(self.client.get(url+'checks/').status_code,404)
    def test_crud(self):
        self.client.force_authenticate(self.user)
        r=self.client.post('/api/monitors/',{'name':'New','url':'https://example.com'},format='json')
        self.assertEqual(r.status_code,201)
        m=Monitor.objects.get(pk=r.data['id'])
        self.assertEqual(m.owner,self.user)
        url=f'/api/monitors/{m.pk}/'
        self.assertEqual(self.client.patch(url,{'interval':0},format='json').status_code,400)
        self.assertEqual(self.client.patch(url,{'name':'Updated'},format='json').status_code,200)
        self.assertEqual(self.client.delete(url).status_code,204)
