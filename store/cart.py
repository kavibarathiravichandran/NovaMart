from decimal import Decimal

from .models import Product

CART_SESSION_KEY = 'cart'
FREE_SHIPPING_THRESHOLD = Decimal('75.00')
STANDARD_SHIPPING_FEE = Decimal('6.95')


class Cart:
    """Session-backed shopping cart with stock clamping and totals calculation."""

    def __init__(self, request):
        self.session = request.session
        cart = self.session.get(CART_SESSION_KEY)
        if not isinstance(cart, dict):
            cart = {}
            self.session[CART_SESSION_KEY] = cart
        self.cart = cart

    def save(self):
        self.session[CART_SESSION_KEY] = self.cart
        self.session.modified = True

    def add(self, product, quantity=1, override_quantity=False):
        if product.stock <= 0:
            return 0
        key = str(product.id)
        current_qty = int(self.cart.get(key, 0))
        target_qty = int(quantity) if override_quantity else current_qty + int(quantity)
        if target_qty <= 0:
            self.cart.pop(key, None)
            self.save()
            return 0
        clamped_qty = min(target_qty, product.stock)
        self.cart[key] = clamped_qty
        self.save()
        return clamped_qty

    def remove(self, product_id):
        key = str(product_id)
        if key in self.cart:
            del self.cart[key]
            self.save()

    def clear(self):
        self.session[CART_SESSION_KEY] = {}
        self.cart = self.session[CART_SESSION_KEY]
        self.session.modified = True

    def get_summary(self):
        if not self.cart:
            return {
                'items': [],
                'item_count': 0,
                'subtotal': Decimal('0.00'),
                'shipping': Decimal('0.00'),
                'total': Decimal('0.00'),
                'free_shipping_remaining': FREE_SHIPPING_THRESHOLD,
            }

        product_ids = [int(pid) for pid in self.cart.keys() if str(pid).isdigit()]
        products_by_id = {
            p.id: p for p in Product.objects.select_related('category').filter(id__in=product_ids)
        }

        items = []
        subtotal = Decimal('0.00')
        item_count = 0
        changed = False

        for pid_str, raw_qty in list(self.cart.items()):
            if not str(pid_str).isdigit():
                del self.cart[pid_str]
                changed = True
                continue
            pid = int(pid_str)
            product = products_by_id.get(pid)
            if not product or product.stock <= 0:
                del self.cart[pid_str]
                changed = True
                continue

            qty = min(max(int(raw_qty), 1), product.stock)
            if qty != raw_qty:
                self.cart[pid_str] = qty
                changed = True

            line_total = product.price * qty
            subtotal += line_total
            item_count += qty
            items.append({
                'product': product,
                'quantity': qty,
                'line_total': line_total,
            })

        if changed:
            self.save()

        shipping = (
            Decimal('0.00')
            if subtotal == Decimal('0.00') or subtotal >= FREE_SHIPPING_THRESHOLD
            else STANDARD_SHIPPING_FEE
        )
        total = subtotal + shipping
        remaining = max(Decimal('0.00'), FREE_SHIPPING_THRESHOLD - subtotal)

        return {
            'items': items,
            'item_count': item_count,
            'subtotal': subtotal,
            'shipping': shipping,
            'total': total,
            'free_shipping_remaining': remaining,
        }

    def to_json_dict(self):
        summary = self.get_summary()
        return {
            'item_count': summary['item_count'],
            'subtotal': f"{summary['subtotal']:.2f}",
            'shipping': f"{summary['shipping']:.2f}",
            'total': f"{summary['total']:.2f}",
            'free_shipping_remaining': f"{summary['free_shipping_remaining']:.2f}",
            'items': [
                {
                    'product_id': item['product'].id,
                    'name': item['product'].name,
                    'slug': item['product'].slug,
                    'category': item['product'].category.name,
                    'price': f"{item['product'].price:.2f}",
                    'quantity': item['quantity'],
                    'stock': item['product'].stock,
                    'line_total': f"{item['line_total']:.2f}",
                    'image_url': item['product'].display_image_url,
                    'url': item['product'].get_absolute_url(),
                }
                for item in summary['items']
            ],
        }
