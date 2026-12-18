from django.test import TestCase
from django.urls import reverse
from django.contrib.auth import get_user_model
from django.db import models

from .models import Customer
from .forms import CustomerForm


User = get_user_model()


class CustomerModelTests(TestCase):

    def setUp(self):

        self.customer = Customer.objects.create(
            name='Ahmed Ali',
            phone='777123456',
            email='ahmed@example.com',
            address='Sana\'a',
            notes='Regular customer'
        )

    def test_customer_creation(self):

        self.assertEqual(self.customer.name, 'Ahmed Ali')

    def test_customer_str(self):

        self.assertEqual(
            str(self.customer),
            'Ahmed Ali'
        )

    def test_customer_ordering(self):

        Customer.objects.create(name='Ali')
        Customer.objects.create(name='Zaid')

        customers = Customer.objects.all()

        self.assertEqual(
            list(customers.values_list('name', flat=True)),
            ['Ahmed Ali', 'Ali', 'Zaid']
        )

    def test_updated_at_field_exists(self):

        self.assertTrue(
            hasattr(self.customer, 'updated_at')
        )


class CustomerFormTests(TestCase):

    def test_valid_customer_form(self):

        form = CustomerForm(data={
            'name': 'Mohammed',
            'phone': '777123456',
            'email': 'mohammed@example.com',
            'address': 'Taiz',
            'notes': 'New customer',
        })

        self.assertTrue(form.is_valid())

    def test_empty_name(self):

        form = CustomerForm(data={
            'name': '   ',
            'phone': '',
            'email': '',
            'address': '',
            'notes': '',
        })

        self.assertFalse(form.is_valid())
        self.assertIn('name', form.errors)

    def test_invalid_email(self):

        form = CustomerForm(data={
            'name': 'Ahmed',
            'phone': '',
            'email': 'invalid-email',
            'address': '',
            'notes': '',
        })

        self.assertFalse(form.is_valid())
        self.assertIn('email', form.errors)

    def test_phone_spaces_removed(self):

        form = CustomerForm(data={
            'name': 'Ahmed',
            'phone': ' 777123456 ',
            'email': '',
            'address': '',
            'notes': '',
        })

        self.assertTrue(form.is_valid())

        self.assertEqual(
            form.cleaned_data['phone'],
            '777123456'
        )


class CustomerViewTests(TestCase):

    def setUp(self):

        self.admin = User.objects.create_user(
            username='admin',
            password='testpass123',
            role='admin'
        )

        self.manager = User.objects.create_user(
            username='manager',
            password='testpass123',
            role='manager'
        )

        self.employee = User.objects.create_user(
            username='employee',
            password='testpass123',
            role='employee'
        )

        self.customer = Customer.objects.create(
            name='Ahmed Ali',
            phone='777123456',
            email='ahmed@example.com'
        )

    def test_customer_list(self):

        self.client.force_login(self.admin)

        response = self.client.get(
            reverse('customer_list')
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Ahmed Ali')

    def test_customer_create(self):

        self.client.force_login(self.admin)

        response = self.client.post(
            reverse('customer_create'),
            {
                'name': 'Mohammed',
                'phone': '777999999',
                'email': 'mohammed@example.com',
                'address': 'Taiz',
                'notes': '',
            }
        )

        self.assertRedirects(
            response,
            reverse('customer_list')
        )

        self.assertTrue(
            Customer.objects.filter(name='Mohammed').exists()
        )

    def test_customer_update(self):

        self.client.force_login(self.admin)

        response = self.client.post(
            reverse(
                'customer_update',
                args=[self.customer.pk]
            ),
            {
                'name': 'Updated Ahmed',
                'phone': '777111111',
                'email': 'updated@example.com',
                'address': 'Aden',
                'notes': 'Updated',
            }
        )

        self.customer.refresh_from_db()

        self.assertEqual(
            self.customer.name,
            'Updated Ahmed'
        )

    def test_customer_delete(self):

        self.client.force_login(self.admin)

        response = self.client.post(
            reverse(
                'customer_delete',
                args=[self.customer.pk]
            )
        )

        self.assertFalse(
            Customer.objects.filter(
                pk=self.customer.pk
            ).exists()
        )

    def test_customer_search_by_name(self):

        self.client.force_login(self.admin)

        response = self.client.get(
            reverse('customer_list'),
            {'q': 'Ahmed'}
        )

        self.assertContains(response, 'Ahmed Ali')

    def test_customer_search_by_phone(self):

        self.client.force_login(self.admin)

        response = self.client.get(
            reverse('customer_list'),
            {'q': '777123456'}
        )

        self.assertContains(response, 'Ahmed Ali')

    def test_customer_search_by_email(self):

        self.client.force_login(self.admin)

        response = self.client.get(
            reverse('customer_list'),
            {'q': 'ahmed@example.com'}
        )

        self.assertContains(response, 'Ahmed Ali')

    def test_customer_list_requires_login(self):

        response = self.client.get(
            reverse('customer_list')
        )

        self.assertEqual(response.status_code, 302)


class CustomerPermissionTests(TestCase):

    def setUp(self):

        self.admin = User.objects.create_user(
            username='admin2',
            password='testpass123',
            role='admin'
        )

        self.manager = User.objects.create_user(
            username='manager2',
            password='testpass123',
            role='manager'
        )

        self.employee = User.objects.create_user(
            username='employee2',
            password='testpass123',
            role='employee'
        )

        self.customer = Customer.objects.create(
            name='Test Customer'
        )

    def test_employee_can_view_customers(self):

        self.client.force_login(self.employee)

        response = self.client.get(
            reverse('customer_list')
        )

        self.assertEqual(response.status_code, 200)

    def test_employee_cannot_create_customer(self):

        self.client.force_login(self.employee)

        response = self.client.get(
            reverse('customer_create')
        )

        self.assertEqual(response.status_code, 403)

    def test_employee_cannot_update_customer(self):

        self.client.force_login(self.employee)

        response = self.client.get(
            reverse(
                'customer_update',
                args=[self.customer.pk]
            )
        )

        self.assertEqual(response.status_code, 403)

    def test_manager_can_create_customer(self):

        self.client.force_login(self.manager)

        response = self.client.get(
            reverse('customer_create')
        )

        self.assertEqual(response.status_code, 200)

    def test_manager_cannot_delete_customer(self):

        self.client.force_login(self.manager)

        response = self.client.get(
            reverse(
                'customer_delete',
                args=[self.customer.pk]
            )
        )

        self.assertEqual(response.status_code, 403)

    def test_admin_can_delete_customer(self):

        self.client.force_login(self.admin)

        response = self.client.post(
            reverse(
                'customer_delete',
                args=[self.customer.pk]
            )
        )

        self.assertFalse(
            Customer.objects.filter(
                pk=self.customer.pk
            ).exists()
        )

    def test_employee_cannot_delete_customer(self):

        self.client.force_login(self.employee)

        response = self.client.post(
            reverse(
                'customer_delete',
                args=[self.customer.pk]
            )
        )

        self.assertEqual(response.status_code, 403)

        self.assertTrue(
            Customer.objects.filter(
                pk=self.customer.pk
            ).exists()
        )