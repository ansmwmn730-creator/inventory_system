from django.contrib import admin

# Register your models here.
from .models import Supplier


@admin.register(Supplier)
class SupplierAdmin(admin.ModelAdmin):

    list_display = ('name', 'contact_person', 'phone', 'email')

    search_fields = ('name', 'phone', 'email')