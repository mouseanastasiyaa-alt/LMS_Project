from unittest.mock import patch
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from rest_framework.test import APITestCase
from rest_framework import status

from lms.models import Course
from users.models import Payment

User = get_user_model()


class PaymentTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email='pay_user@test.com', password='pass12345'
        )
        self.course = Course.objects.create(
            title='Курс для оплаты', description='desc', owner=self.user
        )
        self.client.force_authenticate(user=self.user)

    @patch('users.views.create_stripe_product')
    @patch('users.views.create_stripe_price')
    @patch('users.views.create_stripe_checkout_session')
    def test_create_payment(self, mock_session, mock_price, mock_product):
        mock_product.return_value = {'product_id': 'prod_test'}
        mock_price.return_value = {'price_id': 'price_test'}
        mock_session.return_value = {
            'session_id': 'cs_test_123',
            'url': 'https://checkout.stripe.com/test',
        }

        data = {
            'course_id': self.course.id,
            'amount': '1000.00',
            'payment_method': 'transfer',
        }
        response = self.client.post('/api/payments/create/', data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['stripe_product_id'], 'prod_test')
        self.assertEqual(response.data['stripe_price_id'], 'price_test')
        self.assertEqual(response.data['stripe_session_id'], 'cs_test_123')
        self.assertEqual(response.data['status'], 'pending')
        self.assertTrue(Payment.objects.filter(user=self.user).exists())

    def test_create_payment_unauthenticated(self):
        self.client.force_authenticate(user=None)
        data = {'course_id': self.course.id, 'amount': '1000.00'}
        response = self.client.post('/api/payments/create/', data, format='json')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    @patch('users.views.create_stripe_product')
    @patch('users.views.create_stripe_price')
    @patch('users.views.create_stripe_checkout_session')
    def test_create_payment_stripe_error(self, mock_session, mock_price, mock_product):
        mock_product.return_value = {'product_id': 'prod_test'}
        mock_price.return_value = {'price_id': 'price_test'}
        mock_session.side_effect = Exception('Stripe error')

        data = {
            'course_id': self.course.id,
            'amount': '1000.00',
        }
        response = self.client.post('/api/payments/create/', data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    @patch('users.views.retrieve_stripe_session')
    def test_payment_status(self, mock_retrieve):
        payment = Payment.objects.create(
            user=self.user,
            paid_course=self.course,
            amount='1000.00',
            payment_method=Payment.TRANSFER,
            stripe_session_id='cs_test_123',
            status='pending',
        )
        mock_retrieve.return_value = {
            'session_id': 'cs_test_123',
            'status': 'paid',
        }
        response = self.client.get(f'/api/payments/{payment.id}/status/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        payment.refresh_from_db()
        self.assertEqual(payment.status, 'paid')

    def test_payment_status_foreign_payment(self):
        other = User.objects.create_user(
            email='other_pay@test.com', password='pass12345'
        )
        payment = Payment.objects.create(
            user=other,
            paid_course=self.course,
            amount='1000.00',
            payment_method=Payment.TRANSFER,
            stripe_session_id='cs_test_other',
        )
        response = self.client.get(f'/api/payments/{payment.id}/status/')
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)