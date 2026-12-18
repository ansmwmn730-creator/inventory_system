from django.shortcuts import render

# Create your views here.
from django.shortcuts import render, redirect
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.shortcuts import get_object_or_404

from .models import StockMovement
from .forms import StockMovementForm
from products.models import Product

@login_required
def movement_list(request):
    movements = StockMovement.objects.select_related(
        'product', 'created_by'
    )

    return render(request, 'inventory/movement_list.html', {
        'movements': movements
    })


@login_required
def movement_create(request):

    if request.method == 'POST':
        form = StockMovementForm(request.POST)

        if form.is_valid():
            with transaction.atomic():

                product = get_object_or_404(
                    Product.objects.select_for_update(),
                    pk=form.cleaned_data['product'].pk
                )

                quantity = form.cleaned_data['quantity']
                movement_type = form.cleaned_data['movement_type']

                if movement_type == 'out':
                    if quantity > product.stock_quantity:
                        form.add_error(
                            'quantity',
                            'Not enough stock available.'
                        )
                    else:
                        product.stock_quantity -= quantity

                else:
                    product.stock_quantity += quantity

                if not form.errors:
                    product.save(update_fields=['stock_quantity'])

                    movement = form.save(commit=False)
                    movement.created_by = request.user
                    movement.save()

                    messages.success(
                        request,
                        'Stock movement recorded successfully.'
                    )

                    return redirect('movement_list')

    else:
        form = StockMovementForm()

    return render(request, 'inventory/movement_form.html', {
        'form': form
    })
    
@login_required
def stock_overview(request):
    products = Product.objects.select_related('category').all()

    return render(request, 'inventory/stock_overview.html', {
        'products': products
    })