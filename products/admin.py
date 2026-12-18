from django.contrib import admin

# Register your models here.
from .models import Category, Product


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'created_at')
    search_fields = ('name',)


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = (
        'name',
        'sku',
        'category',
        'purchase_price',
        'selling_price',
        'stock_quantity',
        'is_active',
    )

    list_filter = ('category', 'is_active')

    search_fields = ('name', 'sku')

    list_editable = ('selling_price', 'is_active')