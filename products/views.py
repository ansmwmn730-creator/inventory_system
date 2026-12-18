from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.db.models import Q, ProtectedError

from .models import Product, Category
from .forms import ProductForm, CategoryForm

from accounts.decorators import role_required


@role_required('admin', 'manager', 'employee')
def product_list(request):

    query = request.GET.get('q', '')

    products = Product.objects.select_related('category')

    if query:
        products = products.filter(
            Q(name__icontains=query) |
            Q(sku__icontains=query) |
            Q(category__name__icontains=query)
        )

    return render(request, 'products/product_list.html', {
        'products': products,
        'query': query,
    })


@role_required('admin', 'manager')
def product_create(request):

    form = ProductForm(request.POST or None)

    if request.method == 'POST':
        if form.is_valid():
            form.save()

            messages.success(
                request,
                'Product added successfully.'
            )

            return redirect('product_list')

    return render(request, 'products/product_form.html', {
        'form': form,
        'title': 'Add Product',
    })


@role_required('admin', 'manager')
def product_update(request, pk):

    product = get_object_or_404(Product, pk=pk)

    form = ProductForm(
        request.POST or None,
        instance=product
    )

    if request.method == 'POST':
        if form.is_valid():
            form.save()

            messages.success(
                request,
                'Product updated successfully.'
            )

            return redirect('product_list')

    return render(request, 'products/product_form.html', {
        'form': form,
        'title': 'Edit Product',
    })


@role_required('admin')
def product_delete(request, pk):

    product = get_object_or_404(Product, pk=pk)

    if request.method == 'POST':

        try:
            product.delete()

            messages.success(
                request,
                'Product deleted successfully.'
            )

        except ProtectedError:
            messages.error(
                request,
                'Cannot delete this product because it is used in other records.'
            )

        return redirect('product_list')

    return render(request, 'products/product_confirm_delete.html', {
        'product': product,
    })


@role_required('admin', 'manager', 'employee')
def category_list(request):

    categories = Category.objects.all()

    return render(request, 'products/category_list.html', {
        'categories': categories,
    })


@role_required('admin', 'manager')
def category_create(request):

    form = CategoryForm(request.POST or None)

    if request.method == 'POST':

        if form.is_valid():
            form.save()

            messages.success(
                request,
                'Category added successfully.'
            )

            return redirect('category_list')

    return render(request, 'products/category_form.html', {
        'form': form,
    })


@role_required('admin', 'manager')
def category_update(request, pk):

    category = get_object_or_404(Category, pk=pk)

    form = CategoryForm(
        request.POST or None,
        instance=category
    )

    if request.method == 'POST':

        if form.is_valid():
            form.save()

            messages.success(
                request,
                'Category updated successfully.'
            )

            return redirect('category_list')

    return render(request, 'products/category_form.html', {
        'form': form,
    })


@role_required('admin')
def category_delete(request, pk):

    category = get_object_or_404(Category, pk=pk)

    if request.method == 'POST':

        try:
            category.delete()

            messages.success(
                request,
                'Category deleted successfully.'
            )

        except ProtectedError:
            messages.error(
                request,
                'Cannot delete category because it contains products.'
            )

    return redirect('category_list')