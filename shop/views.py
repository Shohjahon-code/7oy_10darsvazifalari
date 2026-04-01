from django.shortcuts import render, get_object_or_404, redirect
from .models import Category, Product, Order, OrderProduct, ShippingAddress

from django.http import JsonResponse, HttpResponse
from django.contrib.auth.decorators import login_required
from django.conf import settings
from django.urls import reverse_lazy
import stripe

stripe.api_key = settings.STRIPE_SECRET_KEY


def index(request):
    categories = Category.objects.all()
    products = Product.objects.filter(is_available=True).select_related('category')
    return render(request, 'shop/index.html', {
        'categories': categories,
        'products': products,
    })


def product_by_category(request, category_slug):
    categories = Category.objects.all()
    category = get_object_or_404(Category, slug=category_slug)
    products = Product.objects.filter(category=category)
    context = {
        'categories': categories,
        'products': products
    }
    return render(request, 'shop/index.html', context)


def product_detail(request, slug):
    product = get_object_or_404(Product, slug=slug)
    context = {
        'product': product
    }
    return render(request, 'shop/detail.html', context)


@login_required(login_url='login')
def add_to_cart(request, product_slug, current_value):
    if request.headers.get('x-requested-with') != 'XMLHttpRequest':
        return JsonResponse({'error': 'invalid request'}, status=400)

    product = get_object_or_404(Product, slug=product_slug)

    order, _ = Order.objects.get_or_create(
        user=request.user,
        is_default=True
    )

    order_product, _ = OrderProduct.objects.get_or_create(
        order=order,
        product=product
    )

    if current_value == 'add':
        order_product.quantity += 1
        order_product.save()
    else:
        if order_product.quantity > 1:
            order_product.quantity -= 1
            order_product.save()
        else:
            order_product.delete()

    return JsonResponse({'success': True})


@login_required(login_url='login')
def cart(request):
    order, created = Order.objects.get_or_create(user=request.user, is_completed=False)
    if created:
        return HttpResponse('Savat bosh')

    order_products = order.orderproduct_set.all()

    context = {
        'products': order_products,
    }

    return render(request, 'shop/cart.html', context)


@login_required(login_url='login')
def checkout(request):
    order, _ = Order.objects.get_or_create(user=request.user, is_completed=False)
    order_products = order.orderproduct_set.all()

    line_items = []

    for op in order_products:
        line_items.append({
            'price_data': {
                'currency': 'usd',
                'product_data': {
                    'name': op.product.name,
                },
                'unit_amount': int(op.product.price * 100),
            },
            'quantity': op.quantity,
        })

    session = stripe.checkout.Session.create(
        payment_method_types=['card'],
        line_items=line_items,
        mode='payment',
        success_url=reverse_lazy('success'),
        cancel_url=reverse_lazy('cansel'),
    )

    return redirect(session.url)


def success(request):
    return HttpResponse('Tolov oshirildi')


def cansel(request):
    return HttpResponse('Tolov oshirilmadi!')