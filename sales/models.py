from django.db import models
from django.conf import settings
from products.models import Product
from customers.models import Customer
import uuid


class Sale(models.Model):

    STATUS_CHOICES = [
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
    ]

    customer = models.ForeignKey(
        Customer,
        on_delete=models.PROTECT,
        related_name='sales'
    )

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='sales'
    )

    invoice_number = models.CharField(
        max_length=50,
        unique=True,
        blank=True
    )

    sale_date = models.DateTimeField(auto_now_add=True)

    notes = models.TextField(blank=True)

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='completed'
    )

    cancelled_at = models.DateTimeField(
        null=True,
        blank=True
    )

    cancelled_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='cancelled_sales'
    )

    cancellation_reason = models.TextField(
        blank=True
    )

    def save(self, *args, **kwargs):
        if not self.invoice_number:
            self.invoice_number = f"INV-{uuid.uuid4().hex[:10].upper()}"

        super().save(*args, **kwargs)

    @property
    def total_amount(self):
        from decimal import Decimal

        return sum(
            (item.total_price for item in self.items.all()),
            start=Decimal('0.00')
        )

    def __str__(self):
        return self.invoice_number


class SaleItem(models.Model):

    sale = models.ForeignKey(
        Sale,
        on_delete=models.CASCADE,
        related_name='items'
    )

    product = models.ForeignKey(
        Product,
        on_delete=models.PROTECT,
        related_name='sale_items'
    )

    quantity = models.PositiveIntegerField()

    unit_price = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )

    cost_price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True
    )

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(quantity__gt=0),
                name='sale_item_quantity_positive'
            ),
            models.CheckConstraint(
                condition=models.Q(unit_price__gte=0),
                name='sale_item_price_non_negative'
            ),
            models.CheckConstraint(
                condition=models.Q(cost_price__gte=0),
                name='sale_item_cost_non_negative'
            ),
        ]

    @property
    def total_price(self):
        return self.quantity * self.unit_price

    @property
    def total_cost(self):
        if self.cost_price is None:
            return None

        return self.quantity * self.cost_price

    def __str__(self):
        return f'{self.product.name} - {self.quantity}'