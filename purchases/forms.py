from django import forms
from django.forms import inlineformset_factory

from .models import Purchase, PurchaseItem


class PurchaseForm(forms.ModelForm):

    class Meta:
        model = Purchase
        fields = ['supplier', 'invoice_number', 'notes']

        widgets = {
            'notes': forms.Textarea(attrs={'rows': 3}),
        }


class PurchaseItemForm(forms.ModelForm):

    class Meta:
        model = PurchaseItem
        fields = ['product', 'quantity', 'unit_cost']

    def clean_quantity(self):
        quantity = self.cleaned_data['quantity']

        if quantity <= 0:
            raise forms.ValidationError(
                'Quantity must be greater than zero.'
            )

        return quantity

    def clean_unit_cost(self):
        unit_cost = self.cleaned_data['unit_cost']

        if unit_cost < 0:
            raise forms.ValidationError(
                'Unit cost cannot be negative.'
            )

        return unit_cost


PurchaseItemFormSet = inlineformset_factory(
    Purchase,
    PurchaseItem,
    form=PurchaseItemForm,
    extra=1,
    can_delete=True
)