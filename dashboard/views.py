from datetime import date, datetime, time

from django.conf import settings
from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.db.models import Sum, F, DecimalField, Count
from django.db.models.functions import TruncMonth
from django.utils import timezone

from products.models import Product
from sales.models import Sale


@login_required
def dashboard(request):

    # Dashboard Statistics
    total_products = Product.objects.count()

    total_sales = Sale.objects.filter(
        status='completed'
    ).count()

    total_revenue = Sale.objects.filter(
        status='completed'
    ).aggregate(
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

    # Last 6 Calendar Months
    today = timezone.localdate()
    current_month = date(today.year, today.month, 1)

    months = []

    for offset in range(5, -1, -1):
        month_index = current_month.month - 1 - offset
        year = current_month.year + month_index // 12
        month_number = month_index % 12 + 1

        months.append(
            date(year, month_number, 1)
        )

    first_month = months[0]

    # First day of the next month
    next_month_index = current_month.month
    next_year = current_month.year + next_month_index // 12
    next_month_number = next_month_index % 12 + 1

    end_month = date(
        next_year,
        next_month_number,
        1
    )

    start_datetime = datetime.combine(
        first_month,
        time.min
    )

    end_datetime = datetime.combine(
        end_month,
        time.min
    )

    if settings.USE_TZ:
        start_datetime = timezone.make_aware(start_datetime)
        end_datetime = timezone.make_aware(end_datetime)

    # Monthly Sales Data
    monthly_sales = Sale.objects.filter(
        status='completed',
        sale_date__gte=start_datetime,
        sale_date__lt=end_datetime
    ).annotate(
        month=TruncMonth('sale_date')
    ).values(
        'month'
    ).annotate(
        revenue=Sum(
            F('items__quantity') * F('items__unit_price'),
            output_field=DecimalField(
                max_digits=15,
                decimal_places=2
            )
        ),
        sales_count=Count(
            'pk',
            distinct=True
        )
    ).order_by('month')

    monthly_data = {
        item['month'].date(): item
        for item in monthly_sales
    }

    chart_labels = []
    revenue_data = []
    sales_data = []

    for month in months:
        item = monthly_data.get(month)

        chart_labels.append(
            month.strftime('%b %Y')
        )

        revenue_data.append(
            float(item['revenue'] or 0) if item else 0
        )

        sales_data.append(
            int(item['sales_count'] or 0) if item else 0
        )

    # Recent Sales with Invoice Total
    recent_sales = Sale.objects.select_related(
        'customer'
    ).prefetch_related(
        'items'
    ).annotate(
        invoice_total=Sum(
            F('items__quantity') * F('items__unit_price'),
            output_field=DecimalField(
                max_digits=15,
                decimal_places=2
            )
        )
    ).order_by('-sale_date')[:5]

    context = {
        'total_products': total_products,
        'total_sales': total_sales,
        'total_revenue': total_revenue,
        'low_stock': low_stock,
        'recent_sales': recent_sales,
        'chart_labels': chart_labels,
        'revenue_data': revenue_data,
        'sales_data': sales_data,
    }

    return render(
        request,
        'dashboard/index.html',
        context
    )