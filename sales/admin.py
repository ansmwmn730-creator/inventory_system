from django.contrib import admin

# Register your models here.
from .models import Sale, SaleItem


class SaleItemInline(admin.TabularInline):

    model = SaleItem
    extra = 0


@admin.register(Sale)
class SaleAdmin(admin.ModelAdmin):

    list_display = (
        'invoice_number',
        'customer',
        'created_by',
        'sale_date',
    )

    search_fields = (
        'invoice_number',
        'customer__name',
    )

    list_filter = (
        'sale_date',
    )

    inlines = [
        SaleItemInline,
    ]

    readonly_fields = (
        'invoice_number',
        'sale_date',
        'created_by',
    )