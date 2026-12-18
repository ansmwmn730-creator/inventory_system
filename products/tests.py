from django.test import TestCase
from django.urls import reverse
from django.contrib.auth import get_user_model
from django.db.models import ProtectedError

from .models import Product, Category
from .forms import ProductForm


User = get_user_model()


class ProductTests(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            password='testpass123',
            role='admin',
        )

        self.category = Category.objects.create(
            name='Electronics'
        )

        self.product = Product.objects.create(
            name='Laptop',
            sku='LAP001',
            category=self.category,
            purchase_price=500,
            selling_price=700,
            stock_quantity=10,
            low_stock_threshold=5
        )

        self.client.login(
            username='testuser',
            password='testpass123'
        )

    def test_product_list(self):
        response = self.client.get(reverse('product_list'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Laptop')

    def test_product_create_page(self):
        response = self.client.get(reverse('product_create'))

        self.assertEqual(response.status_code, 200)

    def test_product_update(self):
        response = self.client.post(
            reverse('product_update', args=[self.product.pk]),
            {
                'name': 'Updated Laptop',
                'sku': 'LAP001',
                'category': self.category.pk,
                'description': '',
                'purchase_price': 500,
                'selling_price': 800,
                'stock_quantity': 15,
                'low_stock_threshold': 5,
                'is_active': True,
            }
        )

        self.product.refresh_from_db()

        self.assertEqual(self.product.name, 'Updated Laptop')
        self.assertEqual(self.product.selling_price, 800)

    def test_product_delete(self):
        response = self.client.post(
            reverse('product_delete', args=[self.product.pk])
        )

        self.assertFalse(
            Product.objects.filter(pk=self.product.pk).exists()
        )

    def test_product_search(self):
        response = self.client.get(
            reverse('product_list'),
            {'q': 'Laptop'}
        )

        self.assertContains(response, 'Laptop')

    def test_product_list_requires_login(self):
        self.client.logout()

        response = self.client.get(reverse('product_list'))

        self.assertEqual(response.status_code, 302)

    def test_duplicate_sku(self):
        form = ProductForm(data={
            'name': 'Another Laptop',
            'sku': 'LAP001',
            'category': self.category.pk,
            'description': '',
            'purchase_price': 400,
            'selling_price': 600,
            'stock_quantity': 5,
            'low_stock_threshold': 2,
            'is_active': True,
        })

        self.assertFalse(form.is_valid())
        self.assertIn('sku', form.errors)

    def test_empty_product_list(self):
        Product.objects.all().delete()

        response = self.client.get(reverse('product_list'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'No products found.')
        
    def test_employee_cannot_create_product(self):

        employee = User.objects.create_user(
        username='employee1',
        password='testpass123',
        role='employee'
    )

        self.client.force_login(employee)

        response = self.client.get(
            reverse('product_create')
    )

        self.assertEqual(response.status_code, 403)


    def test_manager_cannot_delete_product(self):

        manager = User.objects.create_user(
        username='manager1',
        password='testpass123',
        role='manager'
    )

        self.client.force_login(manager)

        response = self.client.get(
            reverse('product_delete', args=[self.product.pk])
    )

        self.assertEqual(response.status_code, 403)


class CategoryTests(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username='categoryuser',
            password='testpass123',
            role='admin',
        )

        self.client.login(
            username='categoryuser',
            password='testpass123'
        )

    def test_category_list(self):
        Category.objects.create(name='Electronics')

        response = self.client.get(reverse('category_list'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Electronics')

    def test_category_create(self):
        response = self.client.post(
            reverse('category_create'),
            {
                'name': 'Furniture',
                'description': 'Home furniture',
            }
        )

        self.assertTrue(
            Category.objects.filter(name='Furniture').exists()
        )

    def test_category_list_requires_login(self):
        self.client.logout()

        response = self.client.get(reverse('category_list'))

        self.assertEqual(response.status_code, 302)

    def test_category_protected_from_deletion(self):
        category = Category.objects.create(name='Protected')

        Product.objects.create(
            name='Test Product',
            sku='PROT001',
            category=category,
            purchase_price=10,
            selling_price=20,
            stock_quantity=5,
        )

        with self.assertRaises(ProtectedError):
            category.delete()

    def test_category_delete(self):
        category = Category.objects.create(name='Temporary')

        response = self.client.post(
            reverse('category_delete', args=[category.pk])
        )

        self.assertFalse(
            Category.objects.filter(pk=category.pk).exists()
        )