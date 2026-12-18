from django import forms
from django.forms import inlineformset_factory, BaseInlineFormSet
from .models import Sale, SaleItem
from products.models import Product


class SaleForm(forms.ModelForm):

    class Meta:
        model = Sale

        fields = [
            'customer',
            'notes',
        ]

        widgets = {
            'customer': forms.Select(attrs={
                'class': 'form-control'
            }),

            'notes': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Additional notes'
            }),
        }


class SaleItemForm(forms.ModelForm):

    class Meta:
        model = SaleItem

        fields = [
            'product',
            'quantity',
        ]

        widgets = {
            'product': forms.Select(attrs={
                'class': 'form-control product-select'
            }),

            'quantity': forms.NumberInput(attrs={
                'class': 'form-control quantity-input',
                'min': 1
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields['product'].queryset = Product.objects.filter(
            is_active=True,
            stock_quantity__gt=0
        )

    def clean_quantity(self):
        quantity = self.cleaned_data.get('quantity')

        if quantity is not None and quantity <= 0:
            raise forms.ValidationError(
                'Quantity must be greater than zero.'
            )

        return quantity


class BaseSaleItemFormSet(BaseInlineFormSet):

    def clean(self):
        super().clean()

        if any(self.errors):
            return

        quantities = {}

        for form in self.forms:

            if not form.cleaned_data:
                continue

            if form.cleaned_data.get('DELETE'):
                continue

            product = form.cleaned_data.get('product')
            quantity = form.cleaned_data.get('quantity')

            if not product or not quantity:
                continue

            quantities[product.pk] = (
                quantities.get(product.pk, 0) + quantity
            )

        products = Product.objects.filter(
            pk__in=quantities.keys()
        )

        for product in products:

            requested_quantity = quantities[product.pk]

            if requested_quantity > product.stock_quantity:

                raise forms.ValidationError(
                    f'Insufficient stock for {product.name}. '
                    f'Available: {product.stock_quantity}, '
                    f'Requested: {requested_quantity}.'
                )


SaleItemFormSet = inlineformset_factory(
    Sale,
    SaleItem,
    form=SaleItemForm,
    formset=BaseSaleItemFormSet,
    extra=1,
    can_delete=True
)

class SaleCancellationForm(forms.Form):

    reason = forms.CharField(
        label='Cancellation Reason',
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 3,
            'placeholder': 'Enter cancellation reason'
        })
    )

    def clean_reason(self):
        reason = self.cleaned_data['reason'].strip()

        if not reason:
            raise forms.ValidationError(
                'Cancellation reason is required.'
            )

        return reason