from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import Q, F
from django.utils import timezone

from .models import Sale, SaleItem
from .forms import (
    SaleForm,
    SaleItemFormSet,
    SaleCancellationForm
)

from products.models import Product
from inventory.models import StockMovement
from accounts.decorators import role_required


class InsufficientStockError(Exception):
    pass


@login_required
@role_required('admin', 'manager', 'employee')
def sale_list(request):

    query = request.GET.get('q', '').strip()

    sales = Sale.objects.select_related(
        'customer',
        'created_by',
        'cancelled_by'
    ).prefetch_related(
        'items'
    ).order_by('-sale_date')

    if query:

        sales = sales.filter(
            Q(invoice_number__icontains=query) |
            Q(customer__name__icontains=query)
        )

    return render(
        request,
        'sales/sale_list.html',
        {
            'sales': sales,
            'query': query,
        }
    )


@login_required
@role_required('admin', 'manager', 'employee')
def sale_create(request):

    if request.method == 'POST':

        form = SaleForm(request.POST)
        formset = SaleItemFormSet(request.POST)

        if form.is_valid() and formset.is_valid():

            sale_items = []

            for item_form in formset.forms:

                if not item_form.cleaned_data:
                    continue

                if item_form.cleaned_data.get('DELETE'):
                    continue

                product = item_form.cleaned_data.get('product')
                quantity = item_form.cleaned_data.get('quantity')

                if product and quantity:

                    sale_items.append({
                        'product_id': product.pk,
                        'quantity': quantity,
                    })

            if not sale_items:

                messages.error(
                    request,
                    'Please add at least one product.'
                )

            else:

                try:

                    with transaction.atomic():

                        quantities = {}

                        for item in sale_items:

                            product_id = item['product_id']

                            quantities[product_id] = (
                                quantities.get(product_id, 0)
                                + item['quantity']
                            )

                        locked_products = Product.objects.select_for_update().filter(
                            pk__in=quantities.keys()
                        ).order_by('pk')

                        products = {
                            product.pk: product
                            for product in locked_products
                        }

                        for product_id, quantity in quantities.items():

                            product = products.get(product_id)

                            if not product or not product.is_active:

                                raise InsufficientStockError(
                                    'One of the selected products is unavailable.'
                                )

                            if quantity > product.stock_quantity:

                                raise InsufficientStockError(
                                    f'Insufficient stock for {product.name}. '
                                    f'Available: {product.stock_quantity}, '
                                    f'Requested: {quantity}.'
                                )

                        sale = form.save(commit=False)
                        sale.created_by = request.user
                        sale.status = 'completed'
                        sale.save()

                        movements = []

                        for item in sale_items:

                            product = products[item['product_id']]

                            sale_item = SaleItem.objects.create(
                                sale=sale,
                                product=product,
                                quantity=item['quantity'],
                                unit_price=product.selling_price,
                                cost_price=product.purchase_price
                            )

                            movements.append(
                                StockMovement(
                                    product=product,
                                    sale_item=sale_item,
                                    movement_type='out',
                                    quantity=item['quantity'],
                                    note=f'Sales invoice: {sale.invoice_number}',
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

                    messages.success(
                        request,
                        'Sales invoice created successfully.'
                    )

                    return redirect(
                        'sale_detail',
                        pk=sale.pk
                    )

                except InsufficientStockError as error:

                    messages.error(request, str(error))

    else:

        form = SaleForm()
        formset = SaleItemFormSet()

    return render(
        request,
        'sales/sale_form.html',
        {
            'form': form,
            'formset': formset,
        }
    )


@login_required
@role_required('admin', 'manager', 'employee')
def sale_detail(request, pk):

    sale = get_object_or_404(
        Sale.objects.select_related(
            'customer',
            'created_by',
            'cancelled_by'
        ).prefetch_related(
            'items__product'
        ),
        pk=pk
    )

    return render(
        request,
        'sales/sale_detail.html',
        {
            'sale': sale,
        }
    )


@login_required
@role_required('admin')
def sale_cancel(request, pk):

    sale = get_object_or_404(
        Sale,
        pk=pk
    )

    if sale.status == 'cancelled':

        messages.warning(
            request,
            'This invoice has already been cancelled.'
        )

        return redirect('sale_detail', pk=sale.pk)

    if request.method == 'POST':

        form = SaleCancellationForm(request.POST)

        if form.is_valid():

            try:

                with transaction.atomic():

                    sale = Sale.objects.select_for_update().get(
                        pk=pk
                    )

                    if sale.status == 'cancelled':

                        raise InsufficientStockError(
                            'This invoice has already been cancelled.'
                        )

                    if sale.status != 'completed':

                        raise InsufficientStockError(
                            'This invoice cannot be cancelled.'
                        )

                    items = list(
                        sale.items.all()
                    )

                    if not items:

                        raise InsufficientStockError(
                            'This invoice has no products.'
                        )

                    product_ids = sorted({
                        item.product_id for item in items
                    })

                    locked_products = Product.objects.select_for_update().filter(
                        pk__in=product_ids
                    ).order_by('pk')

                    products = {
                        product.pk: product
                        for product in locked_products
                    }

                    for item in items:

                        if item.product_id not in products:

                            raise InsufficientStockError(
                                'A product in this invoice no longer exists.'
                            )

                    movements = []

                    for item in items:

                        movements.append(
                            StockMovement(
                                product_id=item.product_id,
                                sale_item=item,
                                movement_type='in',
                                quantity=item.quantity,
                                note=f'Sale cancellation: {sale.invoice_number}',
                                created_by=request.user
                            )
                        )

                    for item in items:

                        Product.objects.filter(
                            pk=item.product_id
                        ).update(
                            stock_quantity=F('stock_quantity') + item.quantity
                        )

                    StockMovement.objects.bulk_create(movements)

                    sale.status = 'cancelled'
                    sale.cancelled_at = timezone.now()
                    sale.cancelled_by = request.user
                    sale.cancellation_reason = form.cleaned_data['reason']

                    sale.save(
                        update_fields=[
                            'status',
                            'cancelled_at',
                            'cancelled_by',
                            'cancellation_reason'
                        ]
                    )

                messages.success(
                    request,
                    'Invoice cancelled and stock restored successfully.'
                )

                return redirect(
                    'sale_detail',
                    pk=sale.pk
                )

            except InsufficientStockError as error:

                messages.error(request, str(error))

    else:

        form = SaleCancellationForm()

    return render(
        request,
        'sales/sale_cancel.html',
        {
            'sale': sale,
            'form': form,
        }
    )