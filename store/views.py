import json
from decimal import Decimal

from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_GET, require_POST

from .cart import Cart
from .forms import CheckoutForm, RegisterForm, StyledAuthenticationForm
from .models import Category, Order, OrderItem, Product


def _parse_payload(request):
    """Extract parameters from JSON body or form-encoded POST data."""
    if request.content_type and 'application/json' in request.content_type:
        try:
            data = json.loads(request.body.decode('utf-8') or '{}')
            return data if isinstance(data, dict) else {}
        except (ValueError, UnicodeDecodeError):
            return {}
    return request.POST


def home(request):
    """Product catalog view with search, category filter, and sorting."""
    query = request.GET.get('q', '').strip()
    category_slug = request.GET.get('category', '').strip()
    sort = request.GET.get('sort', 'featured').strip()

    products = Product.objects.select_related('category').all()
    active_category = None

    if category_slug:
        active_category = get_object_or_404(Category, slug=category_slug)
        products = products.filter(category=active_category)

    if query:
        products = products.filter(
            Q(name__icontains=query)
            | Q(short_description__icontains=query)
            | Q(description__icontains=query)
            | Q(category__name__icontains=query)
        )

    sort_map = {
        'featured': ('-is_featured', '-created_at'),
        'price_asc': ('price', 'name'),
        'price_desc': ('-price', 'name'),
        'newest': ('-created_at', 'name'),
    }
    order_fields = sort_map.get(sort, sort_map['featured'])
    products = products.order_by(*order_fields)

    featured_products = Product.objects.select_related('category').filter(is_featured=True)[:4]

    return render(
        request,
        'store/home.html',
        {
            'products': products,
            'featured_products': featured_products,
            'categories': Category.objects.all(),
            'active_category': active_category,
            'query': query,
            'sort': sort if sort in sort_map else 'featured',
        },
    )


def product_detail(request, slug):
    """Single product details page with related items."""
    product = get_object_or_404(Product.objects.select_related('category'), slug=slug)
    related_products = (
        Product.objects.select_related('category')
        .filter(category=product.category)
        .exclude(id=product.id)[:4]
    )
    return render(
        request,
        'store/product_detail.html',
        {
            'product': product,
            'related_products': related_products,
        },
    )


def cart_detail(request):
    """Full shopping cart page."""
    cart = Cart(request)
    summary = cart.get_summary()
    return render(
        request,
        'store/cart.html',
        {
            'cart_summary': summary,
        },
    )


@require_GET
def api_cart_state(request):
    """Return current session cart state as JSON."""
    cart = Cart(request)
    return JsonResponse({'ok': True, 'cart': cart.to_json_dict()})


@require_POST
def api_cart_add(request):
    """Add or increment a product in the session cart."""
    payload = _parse_payload(request)
    product_id = payload.get('product_id')
    try:
        quantity = int(payload.get('quantity', 1))
    except (TypeError, ValueError):
        quantity = 1

    if not product_id:
        return JsonResponse({'ok': False, 'error': 'Missing product_id.'}, status=400)

    product = get_object_or_404(Product, id=product_id)
    if product.stock <= 0:
        return JsonResponse({'ok': False, 'error': 'This item is currently out of stock.'}, status=400)

    override = bool(payload.get('override', False))
    cart = Cart(request)
    final_qty = cart.add(product, quantity=max(quantity, 1), override_quantity=override)

    # Support non-JS progressive form fallback
    if not (request.content_type and 'application/json' in request.content_type) and request.headers.get('X-Requested-With') != 'XMLHttpRequest':
        messages.success(request, f'Added "{product.name}" to your cart.')
        return redirect(request.META.get('HTTP_REFERER') or 'store:cart_detail')

    return JsonResponse({
        'ok': True,
        'message': f'Added {product.name} to cart.',
        'quantity': final_qty,
        'cart': cart.to_json_dict(),
    })


@require_POST
def api_cart_update(request):
    """Set exact quantity for a product in the cart (or remove when <= 0)."""
    payload = _parse_payload(request)
    product_id = payload.get('product_id')
    try:
        quantity = int(payload.get('quantity', 1))
    except (TypeError, ValueError):
        return JsonResponse({'ok': False, 'error': 'Invalid quantity.'}, status=400)

    if not product_id:
        return JsonResponse({'ok': False, 'error': 'Missing product_id.'}, status=400)

    product = get_object_or_404(Product, id=product_id)
    cart = Cart(request)
    if quantity <= 0:
        cart.remove(product.id)
        msg = f'Removed {product.name} from cart.'
    else:
        clamped = cart.add(product, quantity=quantity, override_quantity=True)
        msg = f'Updated {product.name} quantity to {clamped}.'

    if not (request.content_type and 'application/json' in request.content_type) and request.headers.get('X-Requested-With') != 'XMLHttpRequest':
        messages.info(request, msg)
        return redirect('store:cart_detail')

    return JsonResponse({'ok': True, 'message': msg, 'cart': cart.to_json_dict()})


@require_POST
def api_cart_remove(request):
    """Remove a product from the cart."""
    payload = _parse_payload(request)
    product_id = payload.get('product_id')
    if not product_id:
        return JsonResponse({'ok': False, 'error': 'Missing product_id.'}, status=400)

    cart = Cart(request)
    cart.remove(product_id)

    if not (request.content_type and 'application/json' in request.content_type) and request.headers.get('X-Requested-With') != 'XMLHttpRequest':
        messages.info(request, 'Item removed from cart.')
        return redirect('store:cart_detail')

    return JsonResponse({'ok': True, 'message': 'Item removed from cart.', 'cart': cart.to_json_dict()})


@login_required
def checkout(request):
    """Order processing view: validates shipping details, checks stock, and creates Order."""
    cart = Cart(request)
    summary = cart.get_summary()

    if not summary['items']:
        messages.info(request, 'Your cart is empty. Add items before checking out.')
        return redirect('store:home')

    initial = {
        'full_name': request.user.get_full_name().strip() or request.user.username,
        'email': request.user.email,
    }

    if request.method == 'POST':
        form = CheckoutForm(request.POST)
        if form.is_valid():
            try:
                with transaction.atomic():
                    cart_items = summary['items']
                    product_ids = [item['product'].id for item in cart_items]
                    locked_products = {
                        p.id: p
                        for p in Product.objects.select_for_update().filter(id__in=product_ids)
                    }

                    subtotal = Decimal('0.00')
                    validated_lines = []
                    for item in cart_items:
                        pid = item['product'].id
                        product = locked_products.get(pid)
                        qty = item['quantity']
                        if not product or product.stock < qty:
                            available = product.stock if product else 0
                            raise ValueError(
                                f'Insufficient stock for "{item["product"].name}" (available: {available}).'
                            )
                        line_total = product.price * qty
                        subtotal += line_total
                        validated_lines.append((product, qty))

                    shipping = (
                        Decimal('0.00')
                        if subtotal >= Decimal('75.00')
                        else Decimal('6.95')
                    )
                    total = subtotal + shipping

                    order = form.save(commit=False)
                    order.user = request.user
                    order.subtotal_amount = subtotal
                    order.shipping_amount = shipping
                    order.total_amount = total
                    order.status = Order.STATUS_PROCESSING
                    order.save()

                    for product, qty in validated_lines:
                        OrderItem.objects.create(
                            order=order,
                            product=product,
                            product_name=product.name,
                            unit_price=product.price,
                            quantity=qty,
                        )
                        product.stock -= qty
                        product.save(update_fields=['stock'])

                cart.clear()
                messages.success(
                    request,
                    f'Order {order.order_number} confirmed! Thank you for shopping with us.',
                )
                return redirect('store:order_detail', order_number=order.order_number)
            except ValueError as exc:
                messages.error(request, str(exc))
    else:
        form = CheckoutForm(initial=initial)

    return render(
        request,
        'store/checkout.html',
        {
            'form': form,
            'cart_summary': summary,
        },
    )


@login_required
def order_list(request):
    """Display order history for the authenticated user."""
    orders = request.user.orders.prefetch_related('items').all()
    return render(request, 'store/orders.html', {'orders': orders})


@login_required
def order_detail(request, order_number):
    """Display confirmation and line items for a single user-owned order."""
    order = get_object_or_404(
        Order.objects.prefetch_related('items__product'),
        order_number=order_number,
        user=request.user,
    )
    return render(request, 'store/order_detail.html', {'order': order})


def register_view(request):
    """Register a new customer account and sign them in."""
    if request.user.is_authenticated:
        return redirect('store:home')

    next_url = request.GET.get('next') or request.POST.get('next') or ''
    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, f'Welcome to NovaMart, {user.first_name or user.username}!')
            if next_url and url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()}):
                return redirect(next_url)
            return redirect('store:home')
    else:
        form = RegisterForm()

    return render(request, 'store/register.html', {'form': form, 'next': next_url})


def login_view(request):
    """Authenticate an existing customer."""
    if request.user.is_authenticated:
        return redirect('store:home')

    next_url = request.GET.get('next') or request.POST.get('next') or ''
    if request.method == 'POST':
        form = StyledAuthenticationForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            messages.success(request, f'Signed in as {user.username}.')
            if next_url and url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()}):
                return redirect(next_url)
            return redirect('store:home')
    else:
        form = StyledAuthenticationForm(request)

    return render(request, 'store/login.html', {'form': form, 'next': next_url})


@require_POST
def logout_view(request):
    """Sign out the current customer."""
    logout(request)
    messages.info(request, 'You have been signed out.')
    return redirect('store:home')
