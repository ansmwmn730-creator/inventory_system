from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.db.models import Sum, F, DecimalField

from products.models import Product
from sales.models import Sale


@login_required
def dashboard(request):

    total_products = Product.objects.count()

    total_sales = Sale.objects.count()

    total_revenue = Sale.objects.aggregate(
        total=Sum(
            F('items__quantity') * F('items__unit_price'),
            output_field=DecimalField(
                max_digits=15,
                decimal_places=2
            )
        )
    )['total'] or 0

    low_stock = Product.objects.filter(
        is_active=True,
        stock_quantity__lte=F('low_stock_threshold')
    ).count()

    recent_sales = Sale.objects.select_related(
        'customer'
    ).prefetch_related(
        'items'
    ).order_by('-sale_date')[:5]

    context = {
        'total_products': total_products,
        'total_sales': total_sales,
        'total_revenue': total_revenue,
        'low_stock': low_stock,
        'recent_sales': recent_sales,
    }

    return render(request, 'dashboard/index.html', context)