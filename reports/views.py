import json

from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.db.models import Sum, F, DecimalField
from django.db.models.functions import Coalesce
from django.utils.dateparse import parse_date

from products.models import Product
from sales.models import Sale, SaleItem
from purchases.models import Purchase
from inventory.models import StockMovement


@login_required
def report_dashboard(request):

    start_date = parse_date(request.GET.get('start_date', ''))
    end_date = parse_date(request.GET.get('end_date', ''))

    sales = Sale.objects.select_related(
        'customer',
        'created_by'
    ).prefetch_related('items')

    purchases = Purchase.objects.select_related(
        'supplier'
    ).prefetch_related('items')

    movements = StockMovement.objects.select_related(
        'product',
        'created_by'
    )

    # Date Filters

    if start_date:
        sales = sales.filter(sale_date__date__gte=start_date)
        purchases = purchases.filter(created_at__date__gte=start_date)
        movements = movements.filter(created_at__date__gte=start_date)

    if end_date:
        sales = sales.filter(sale_date__date__lte=end_date)
        purchases = purchases.filter(created_at__date__lte=end_date)
        movements = movements.filter(created_at__date__lte=end_date)

    # Sales Status

    completed_sales = sales.filter(status='completed')
    cancelled_sales = sales.filter(status='cancelled')

    # Sales Revenue

    sales_total = completed_sales.aggregate(
        total=Sum(
            F('items__quantity') * F('items__unit_price'),
            output_field=DecimalField(
                max_digits=15,
                decimal_places=2
            )
        )
    )['total'] or 0

    # Cost of Sold Products

    sold_cost = completed_sales.aggregate(
        total=Sum(
            F('items__quantity') * Coalesce(
                F('items__cost_price'),
                F('items__product__purchase_price'),
                output_field=DecimalField(
                    max_digits=10,
                    decimal_places=2
                )
            ),
            output_field=DecimalField(
                max_digits=15,
                decimal_places=2
            )
        )
    )['total'] or 0

    # Estimated Profit

    estimated_profit = sales_total - sold_cost

    # Missing Historical Costs

    missing_cost_items_count = SaleItem.objects.filter(
        sale__in=completed_sales,
        cost_price__isnull=True
    ).count()

    # Received Purchases

    received_purchases = purchases.filter(
        status='received'
    )

    purchases_total = received_purchases.aggregate(
        total=Sum(
            F('items__quantity') * F('items__unit_cost'),
            output_field=DecimalField(
                max_digits=15,
                decimal_places=2
            )
        )
    )['total'] or 0

    # Inventory Movements

    stock_in = movements.filter(
        movement_type='in'
    ).aggregate(
        total=Sum('quantity')
    )['total'] or 0

    stock_out = movements.filter(
        movement_type='out'
    ).aggregate(
        total=Sum('quantity')
    )['total'] or 0

    # Products Statistics

    total_products = Product.objects.count()

    active_products = Product.objects.filter(
        is_active=True
    ).count()

    low_stock_products = Product.objects.filter(
        is_active=True,
        stock_quantity__lte=F('low_stock_threshold')
    ).order_by('stock_quantity')

    low_stock_count = low_stock_products.count()

    # Profit Margin

    if sales_total:
        profit_margin = (
            estimated_profit / sales_total
        ) * 100
    else:
        profit_margin = 0

    # Chart Data

    chart_data = {}

    for sale in completed_sales.order_by('sale_date'):

        date_value = sale.sale_date

        if hasattr(date_value, 'date'):
            date_value = date_value.date()

        label = date_value.strftime('%Y-%m-%d')

        if label not in chart_data:
            chart_data[label] = {
                'sales': 0,
                'purchases': 0,
            }

        chart_data[label]['sales'] += float(
            sale.total_amount
        )

    for purchase in received_purchases.order_by('created_at'):

        date_value = purchase.created_at.date()

        label = date_value.strftime('%Y-%m-%d')

        if label not in chart_data:
            chart_data[label] = {
                'sales': 0,
                'purchases': 0,
            }

        chart_data[label]['purchases'] += float(
            purchase.total_amount
        )

    chart_labels = sorted(chart_data.keys())

    sales_chart = [
        round(chart_data[label]['sales'], 2)
        for label in chart_labels
    ]

    purchases_chart = [
        round(chart_data[label]['purchases'], 2)
        for label in chart_labels
    ]

    # Context

    context = {

        # Sales

        'sales': completed_sales.order_by(
            '-sale_date'
        )[:20],

        'cancelled_sales': cancelled_sales.order_by(
            '-sale_date'
        )[:20],

        'sales_total': sales_total,

        'sales_count': completed_sales.count(),

        'cancelled_sales_count': cancelled_sales.count(),

        # Profit

        'sold_cost': sold_cost,

        'estimated_profit': estimated_profit,

        'profit_margin': profit_margin,

        'missing_cost_items_count': missing_cost_items_count,

        # Purchases

        'purchases': received_purchases.order_by(
            '-created_at'
        )[:20],

        'purchases_total': purchases_total,

        'purchases_count': received_purchases.count(),

        # Inventory

        'movements': movements.order_by(
            '-created_at'
        )[:20],

        'stock_in': stock_in,

        'stock_out': stock_out,

        'total_products': total_products,

        'active_products': active_products,

        'low_stock_products': low_stock_products[:10],

        'low_stock_count': low_stock_count,

        # Charts

        'chart_labels': json.dumps(chart_labels),

        'sales_chart': json.dumps(sales_chart),

        'purchases_chart': json.dumps(purchases_chart),

        # Dates

        'start_date': start_date,

        'end_date': end_date,
    }

    return render(
        request,
        'reports/report_dashboard.html',
        context
    )