from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django import forms
from django.db import transaction
from django.db.models import F
from django.utils import timezone

from .models import Purchase
from .forms import PurchaseForm, PurchaseItemFormSet

from products.models import Product
from inventory.models import StockMovement

from accounts.decorators import role_required


class PurchaseCancellationForm(forms.Form):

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


class PurchaseStockError(Exception):
    pass


@login_required
@role_required('admin', 'manager', 'employee')
def purchase_create(request):

    if request.method == 'POST':

        form = PurchaseForm(request.POST)
        formset = PurchaseItemFormSet(request.POST)

        if form.is_valid() and formset.is_valid():

            has_items = any(
                item.cleaned_data.get('product')
                and not item.cleaned_data.get('DELETE', False)
                for item in formset.forms
            )

            if not has_items:

                messages.error(
                    request,
                    'Please add at least one product.'
                )

            else:

                with transaction.atomic():

                    purchase = form.save(commit=False)
                    purchase.created_by = request.user
                    purchase.status = 'draft'
                    purchase.save()

                    formset.instance = purchase
                    formset.save()

                messages.success(
                    request,
                    'Purchase invoice created successfully.'
                )

                return redirect('purchase_list')

    else:

        form = PurchaseForm()
        formset = PurchaseItemFormSet()

    return render(
        request,
        'purchases/purchases_form.html',
        {
            'form': form,
            'formset': formset,
        }
    )


@login_required
@role_required('admin', 'manager', 'employee')
def purchase_list(request):

    purchases = Purchase.objects.select_related(
        'supplier',
        'created_by',
        'cancelled_by'
    ).prefetch_related(
        'items'
    )

    return render(
        request,
        'purchases/purchases_list.html',
        {
            'purchases': purchases,
        }
    )


@login_required
@role_required('admin', 'manager', 'employee')
def purchase_receive(request, pk):

    if request.method != 'POST':
        return redirect('purchase_list')

    try:

        with transaction.atomic():

            purchase = Purchase.objects.select_for_update().get(
                pk=pk
            )

            if purchase.status != 'draft':

                raise PurchaseStockError(
                    'Only draft invoices can be received.'
                )

            items = list(
                purchase.items.select_related('product').all()
            )

            if not items:

                raise PurchaseStockError(
                    'Cannot receive an invoice without products.'
                )

            quantities = {}

            for item in items:

                quantities[item.product_id] = (
                    quantities.get(item.product_id, 0)
                    + item.quantity
                )

            products = Product.objects.select_for_update().filter(
                pk__in=quantities.keys()
            ).order_by('pk')

            products = {
                product.pk: product
                for product in products
            }

            movements = []

            for item in items:

                product = products.get(item.product_id)

                if not product:
                    raise PurchaseStockError(
                        'A product in this invoice no longer exists.'
                    )

                movements.append(
                    StockMovement(
                        product=product,
                        purchase_item=item,
                        movement_type='in',
                        quantity=item.quantity,
                        note=f'Purchase received: {purchase.invoice_number}',
                        created_by=request.user
                    )
                )

            for product_id, quantity in quantities.items():

                Product.objects.filter(
                    pk=product_id
                ).update(
                    stock_quantity=F('stock_quantity') + quantity
                )

            StockMovement.objects.bulk_create(movements)

            purchase.status = 'received'
            purchase.received_at = timezone.now()

            purchase.save(
                update_fields=[
                    'status',
                    'received_at'
                ]
            )

        messages.success(
            request,
            'Purchase received and stock updated successfully.'
        )

    except PurchaseStockError as error:

        messages.error(request, str(error))

    return redirect('purchase_list')


@login_required
@role_required('admin')
def purchase_cancel(request, pk):

    purchase = get_object_or_404(
        Purchase,
        pk=pk
    )

    if purchase.status == 'cancelled':

        messages.warning(
            request,
            'This purchase has already been cancelled.'
        )

        return redirect('purchase_list')

    if request.method == 'POST':

        form = PurchaseCancellationForm(request.POST)

        if form.is_valid():

            try:

                with transaction.atomic():

                    purchase = Purchase.objects.select_for_update().get(
                        pk=pk
                    )

                    if purchase.status == 'cancelled':

                        raise PurchaseStockError(
                            'This invoice has already been cancelled.'
                        )

                    if purchase.status == 'received':

                        items = list(
                            purchase.items.all()
                        )

                        quantities = {}

                        for item in items:

                            quantities[item.product_id] = (
                                quantities.get(item.product_id, 0)
                                + item.quantity
                            )

                        products = Product.objects.select_for_update().filter(
                            pk__in=quantities.keys()
                        ).order_by('pk')

                        products = {
                            product.pk: product
                            for product in products
                        }

                        for product_id, quantity in quantities.items():

                            product = products.get(product_id)

                            if not product:
                                raise PurchaseStockError(
                                    'A product in this invoice no longer exists.'
                                )

                            if product.stock_quantity < quantity:

                                raise PurchaseStockError(
                                    f'Cannot cancel this invoice. '
                                    f'Insufficient stock for {product.name}. '
                                    f'Available: {product.stock_quantity}, '
                                    f'Required: {quantity}.'
                                )

                        movements = []

                        for item in items:

                            movements.append(
                                StockMovement(
                                    product_id=item.product_id,
                                    purchase_item=item,
                                    movement_type='out',
                                    quantity=item.quantity,
                                    note=f'Purchase cancellation: {purchase.invoice_number}',
                                    created_by=request.user
                                )
                            )

                        for product_id, quantity in quantities.items():

                            Product.objects.filter(
                                pk=product_id
                            ).update(
                                stock_quantity=F('stock_quantity') - quantity
                            )

                        StockMovement.objects.bulk_create(movements)

                    purchase.status = 'cancelled'
                    purchase.cancelled_at = timezone.now()
                    purchase.cancelled_by = request.user
                    purchase.cancellation_reason = form.cleaned_data['reason']

                    purchase.save(
                        update_fields=[
                            'status',
                            'cancelled_at',
                            'cancelled_by',
                            'cancellation_reason'
                        ]
                    )

                messages.success(
                    request,
                    'Purchase invoice cancelled successfully.'
                )

                return redirect('purchase_list')

            except PurchaseStockError as error:

                messages.error(request, str(error))

    else:

        form = PurchaseCancellationForm()

    return render(
        request,
        'purchases/purchase_cancel.html',
        {
            'purchase': purchase,
            'form': form,
        }
    )