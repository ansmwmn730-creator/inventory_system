from decimal import Decimal

from django.core.management.base import BaseCommand, CommandError
from django.contrib.auth import get_user_model
from django.db import transaction
from django.utils import timezone

from products.models import Category, Product
from suppliers.models import Supplier
from customers.models import Customer
from purchases.models import Purchase, PurchaseItem
from sales.models import Sale, SaleItem
from inventory.models import StockMovement


class Command(BaseCommand):

    help = 'Load demo data for Inventory Management System'

    @transaction.atomic
    def handle(self, *args, **options):

        # Prevent duplicate demo data
        if Purchase.objects.filter(
            invoice_number='DEMO-PUR-001'
        ).exists():

            self.stdout.write(
                self.style.WARNING(
                    'Demo data already exists.'
                )
            )

            return

        User = get_user_model()

        user = User.objects.filter(
            is_superuser=True
        ).first()

        if user is None and hasattr(User, 'role'):

            user = User.objects.filter(
                role='admin'
            ).first()

        if user is None:

            raise CommandError(
                'Create an admin user or superuser first.'
            )

        self.stdout.write('Creating demo data...')

        # ---------------------------------
        # Categories
        # ---------------------------------

        categories_data = [
            {
                'name': 'Electronics',
                'description': 'Electronic devices and accessories',
            },
            {
                'name': 'Accessories',
                'description': 'Computer and mobile accessories',
            },
            {
                'name': 'Office Supplies',
                'description': 'Office equipment and supplies',
            },
        ]

        categories = {}

        for data in categories_data:

            category, created = Category.objects.get_or_create(
                name=data['name'],
                defaults={
                    'description': data['description']
                }
            )

            categories[data['name']] = category

        # ---------------------------------
        # Suppliers
        # ---------------------------------

        suppliers_data = [
            {
                'name': 'Tech World',
                'contact_person': 'Ahmed Ali',
                'phone': '770100001',
                'email': 'tech@example.com',
                'address': 'Main Street',
            },
            {
                'name': 'Digital Store',
                'contact_person': 'Mohammed Saleh',
                'phone': '770100002',
                'email': 'digital@example.com',
                'address': 'Commercial District',
            },
            {
                'name': 'Office Center',
                'contact_person': 'Omar Hassan',
                'phone': '770100003',
                'email': 'office@example.com',
                'address': 'City Center',
            },
        ]

        suppliers = []

        for data in suppliers_data:

            supplier, created = Supplier.objects.get_or_create(
                name=data['name'],
                defaults=data
            )

            suppliers.append(supplier)

        # ---------------------------------
        # Customers
        # ---------------------------------

        customers_data = [
            'Ali Ahmed',
            'Mohammed Abdullah',
            'Omar Hassan',
            'Khaled Saleh',
            'Yousef Ibrahim',
        ]

        customers = []

        for name in customers_data:

            customer, created = Customer.objects.get_or_create(
                name=name
            )

            customers.append(customer)

        # ---------------------------------
        # Products
        # ---------------------------------

        products_data = [

            {
                'name': 'Laptop Dell',
                'sku': 'DEMO-001',
                'category': 'Electronics',
                'purchase_price': Decimal('450.00'),
                'selling_price': Decimal('550.00'),
                'low_stock_threshold': 5,
            },

            {
                'name': 'Samsung Monitor',
                'sku': 'DEMO-002',
                'category': 'Electronics',
                'purchase_price': Decimal('120.00'),
                'selling_price': Decimal('160.00'),
                'low_stock_threshold': 5,
            },

            {
                'name': 'Wireless Mouse',
                'sku': 'DEMO-003',
                'category': 'Accessories',
                'purchase_price': Decimal('10.00'),
                'selling_price': Decimal('18.00'),
                'low_stock_threshold': 10,
            },

            {
                'name': 'Mechanical Keyboard',
                'sku': 'DEMO-004',
                'category': 'Accessories',
                'purchase_price': Decimal('25.00'),
                'selling_price': Decimal('40.00'),
                'low_stock_threshold': 5,
            },

            {
                'name': 'Office Printer',
                'sku': 'DEMO-005',
                'category': 'Office Supplies',
                'purchase_price': Decimal('180.00'),
                'selling_price': Decimal('230.00'),
                'low_stock_threshold': 3,
            },

        ]

        products = {}

        for data in products_data:

            product, created = Product.objects.get_or_create(

                sku=data['sku'],

                defaults={
                    'name': data['name'],
                    'category': categories[data['category']],
                    'purchase_price': data['purchase_price'],
                    'selling_price': data['selling_price'],
                    'stock_quantity': 0,
                    'low_stock_threshold': data['low_stock_threshold'],
                    'is_active': True,
                }

            )

            products[data['sku']] = product

        # ---------------------------------
        # Purchases
        # ---------------------------------

        purchases_data = [

            {
                'invoice': 'DEMO-PUR-001',
                'supplier': suppliers[0],
                'items': [
                    ('DEMO-001', 8),
                    ('DEMO-002', 10),
                ],
            },

            {
                'invoice': 'DEMO-PUR-002',
                'supplier': suppliers[1],
                'items': [
                    ('DEMO-003', 30),
                    ('DEMO-004', 15),
                ],
            },

            {
                'invoice': 'DEMO-PUR-003',
                'supplier': suppliers[2],
                'items': [
                    ('DEMO-005', 6),
                ],
            },

        ]

        for data in purchases_data:

            purchase = Purchase.objects.create(

                supplier=data['supplier'],

                created_by=user,

                invoice_number=data['invoice'],

                status='received',

                notes='Demo purchase transaction',

                received_at=timezone.now(),

            )

            for sku, quantity in data['items']:

                product = products[sku]

                item = PurchaseItem.objects.create(

                    purchase=purchase,

                    product=product,

                    quantity=quantity,

                    unit_cost=product.purchase_price,

                )

                # Increase stock
                product.stock_quantity += quantity

                product.save(
                    update_fields=['stock_quantity']
                )

                # Record stock movement
                StockMovement.objects.create(

                    product=product,

                    purchase_item=item,

                    movement_type='in',

                    quantity=quantity,

                    note='Demo purchase stock received',

                    created_by=user,

                )

        # ---------------------------------
        # Completed Sales
        # ---------------------------------

        sales_data = [

            {
                'invoice': 'DEMO-SAL-001',
                'customer': customers[0],
                'items': [
                    ('DEMO-001', 1),
                    ('DEMO-003', 2),
                ],
            },

            {
                'invoice': 'DEMO-SAL-002',
                'customer': customers[1],
                'items': [
                    ('DEMO-002', 2),
                    ('DEMO-004', 1),
                ],
            },

            {
                'invoice': 'DEMO-SAL-003',
                'customer': customers[2],
                'items': [
                    ('DEMO-003', 5),
                ],
            },

            {
                'invoice': 'DEMO-SAL-004',
                'customer': customers[3],
                'items': [
                    ('DEMO-005', 1),
                    ('DEMO-004', 2),
                ],
            },

        ]

        for data in sales_data:

            sale = Sale.objects.create(

                customer=data['customer'],

                created_by=user,

                invoice_number=data['invoice'],

                status='completed',

                notes='Demo sales transaction',

            )

            for sku, quantity in data['items']:

                product = products[sku]

                if product.stock_quantity < quantity:

                    raise CommandError(
                        f'Insufficient stock for {product.name}'
                    )

                item = SaleItem.objects.create(

                    sale=sale,

                    product=product,

                    quantity=quantity,

                    unit_price=product.selling_price,

                    cost_price=product.purchase_price,

                )

                # Decrease stock
                product.stock_quantity -= quantity

                product.save(
                    update_fields=['stock_quantity']
                )

                # Record stock movement
                StockMovement.objects.create(

                    product=product,

                    sale_item=item,

                    movement_type='out',

                    quantity=quantity,

                    note='Demo sale stock deduction',

                    created_by=user,

                )

        # ---------------------------------
        # Cancelled Sale
        # ---------------------------------

        cancelled_sale = Sale.objects.create(

            customer=customers[4],

            created_by=user,

            invoice_number='DEMO-SAL-005',

            status='cancelled',

            notes='Demo cancelled sale',

            cancellation_reason='Customer cancelled the order',

            cancelled_at=timezone.now(),

            cancelled_by=user,

        )

        # ---------------------------------
        # Success Message
        # ---------------------------------

        self.stdout.write(
            self.style.SUCCESS(
                'Demo data created successfully!'
            )
        )

        self.stdout.write(
            'Categories: 3'
        )

        self.stdout.write(
            'Suppliers: 3'
        )

        self.stdout.write(
            'Customers: 5'
        )

        self.stdout.write(
            'Products: 5'
        )

        self.stdout.write(
            'Purchases: 3'
        )

        self.stdout.write(
            'Sales: 5 (4 completed, 1 cancelled)'
        )

        self.stdout.write(
            'Inventory movements created successfully.'
        )