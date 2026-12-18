from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.db.models import Q, ProtectedError

from .models import Customer
from .forms import CustomerForm

from accounts.decorators import role_required


@role_required('admin', 'manager', 'employee')
def customer_list(request):

    query = request.GET.get('q', '').strip()

    customers = Customer.objects.all()

    if query:
        customers = customers.filter(
            Q(name__icontains=query) |
            Q(phone__icontains=query) |
            Q(email__icontains=query)
        )

    return render(
        request,
        'customers/customer_list.html',
        {
            'customers': customers,
            'query': query,
        }
    )


@role_required('admin', 'manager')
def customer_create(request):

    if request.method == 'POST':

        form = CustomerForm(request.POST)

        if form.is_valid():
            form.save()

            messages.success(
                request,
                'Customer added successfully.'
            )

            return redirect('customer_list')

    else:
        form = CustomerForm()

    return render(
        request,
        'customers/customer_form.html',
        {
            'form': form,
            'title': 'Add Customer',
        }
    )


@role_required('admin', 'manager')
def customer_update(request, pk):

    customer = get_object_or_404(Customer, pk=pk)

    if request.method == 'POST':

        form = CustomerForm(
            request.POST,
            instance=customer
        )

        if form.is_valid():
            form.save()

            messages.success(
                request,
                'Customer updated successfully.'
            )

            return redirect('customer_list')

    else:
        form = CustomerForm(instance=customer)

    return render(
        request,
        'customers/customer_form.html',
        {
            'form': form,
            'title': 'Edit Customer',
        }
    )


@role_required('admin')
def customer_delete(request, pk):

    customer = get_object_or_404(Customer, pk=pk)

    if request.method == 'POST':

        try:
            customer.delete()

            messages.success(
                request,
                'Customer deleted successfully.'
            )

        except ProtectedError:

            messages.error(
                request,
                'Cannot delete customer because they have related records.'
            )

    return redirect('customer_list')