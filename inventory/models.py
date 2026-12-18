from django.db import models
from django.conf import settings
from products.models import Product


class StockMovement(models.Model):

    MOVEMENT_TYPES = [
        ('in', 'Stock In'),
        ('out', 'Stock Out'),
    ]

    product = models.ForeignKey(
        Product,
        on_delete=models.PROTECT,
        related_name='stock_movements'
    )

    purchase_item = models.ForeignKey(
        'purchases.PurchaseItem',
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='stock_movements'
    )

    sale_item = models.ForeignKey(
        'sales.SaleItem',
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='stock_movements'
    )

    movement_type = models.CharField(
        max_length=10,
        choices=MOVEMENT_TYPES
    )

    quantity = models.PositiveIntegerField()

    note = models.TextField(blank=True)

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT
    )

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return (
            f'{self.product.name} - '
            f'{self.movement_type} - '
            f'{self.quantity}'
        )

    class Meta:

        ordering = ['-created_at']

        constraints = [

            models.UniqueConstraint(
                fields=['sale_item', 'movement_type'],
                condition=models.Q(sale_item__isnull=False),
                name='unique_sale_item_movement_type'
            ),

            models.UniqueConstraint(
                fields=['purchase_item', 'movement_type'],
                condition=models.Q(purchase_item__isnull=False),
                name='unique_purchase_item_movement_type'
            ),
        ]