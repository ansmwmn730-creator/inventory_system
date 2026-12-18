from django import forms
from .models import StockMovement


class StockMovementForm(forms.ModelForm):

    class Meta:
        model = StockMovement
        fields = ['product', 'movement_type', 'quantity', 'note']

        widgets = {
            'note': forms.Textarea(attrs={'rows': 3}),
        }

    def clean_quantity(self):
        quantity = self.cleaned_data['quantity']

        if quantity <= 0:
            raise forms.ValidationError(
                'Quantity must be greater than zero.'
            )

        return quantity