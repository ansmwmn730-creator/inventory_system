from django.test import TestCase
from django.urls import reverse
from django.contrib.auth import get_user_model

from suppliers.models import Supplier
from products.models import Product, Category
from .models import Purchase, PurchaseItem

User = get_user_model()


class PurchaseTests(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            password='testpass123'
        )

        self.supplier = Supplier.objects.create(
            name='Test Supplier'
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

    def test_purchase_list(self):
        response = self.client.get(reverse('purchase_list'))

        self.assertEqual(response.status_code, 200)

    def test_purchase_create_page(self):
        response = self.client.get(reverse('purchase_create'))

        self.assertEqual(response.status_code, 200)

    def test_purchase_list_requires_login(self):
        self.client.logout()

        response = self.client.get(reverse('purchase_list'))

        self.assertEqual(response.status_code, 302)

    def test_purchase_create_requires_login(self):
        self.client.logout()

        response = self.client.get(reverse('purchase_create'))

        self.assertEqual(response.status_code, 302)

    def test_purchase_create(self):
        response = self.client.post(
            reverse('purchase_create'),
            {
                'supplier': self.supplier.pk,
                'invoice_number': 'INV001',
                'notes': 'Test purchase',

                'items-TOTAL_FORMS': '1',
                'items-INITIAL_FORMS': '0',
                'items-MIN_NUM_FORMS': '0',
                'items-MAX_NUM_FORMS': '1000',

                'items-0-product': self.product.pk,
                'items-0-quantity': '5',
                'items-0-unit_cost': '500',
                'items-0-DELETE': '',
            }
        )

        self.assertRedirects(
            response,
            reverse('purchase_list')
        )

        self.assertTrue(
            Purchase.objects.filter(
                invoice_number='INV001'
            ).exists()
        )

        self.assertEqual(
            PurchaseItem.objects.count(),
            1
        )

    def test_purchase_total_amount(self):
        purchase = Purchase.objects.create(
            supplier=self.supplier,
            created_by=self.user,
            invoice_number='INV002'
        )

        PurchaseItem.objects.create(
            purchase=purchase,
            product=self.product,
            quantity=3,
            unit_cost=100
        )

        self.assertEqual(purchase.total_amount, 300)