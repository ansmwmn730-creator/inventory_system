from django import forms
from .models import Product, Category


class ProductForm(forms.ModelForm):

    class Meta:
        model = Product
        fields = [
            'name',
            'sku',
            'category',
            'description',
            'purchase_price',
            'selling_price',
            'stock_quantity',
            'low_stock_threshold',
            'is_active',
        ]

    def clean_purchase_price(self):
        price = self.cleaned_data['purchase_price']

        if price < 0:
            raise forms.ValidationError(
                "Purchase price cannot be negative."
            )

        return price

    def clean_selling_price(self):
        price = self.cleaned_data['selling_price']

        if price < 0:
            raise forms.ValidationError(
                "Selling price cannot be negative."
            )

        return price

    def clean_stock_quantity(self):
        quantity = self.cleaned_data['stock_quantity']

        if quantity < 0:
            raise forms.ValidationError(
                "Stock quantity cannot be negative."
            )

        return quantity

    def clean_low_stock_threshold(self):
        threshold = self.cleaned_data['low_stock_threshold']

        if threshold < 0:
            raise forms.ValidationError(
                "Low stock threshold cannot be negative."
            )

        return threshold


class CategoryForm(forms.ModelForm):

    class Meta:
        model = Category
        fields = ['name', 'description']

    def clean_name(self):
        name = self.cleaned_data['name'].strip()

        if not name:
            raise forms.ValidationError(
                "Category name cannot be empty."
            )

        return name