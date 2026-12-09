from .cart import Cart
from .models import Category


def cart_summary(request):
    """Inject live cart counts and categories into every template."""
    cart = Cart(request)
    summary = cart.get_summary()
    return {
        'cart_item_count': summary['item_count'],
        'cart_subtotal': summary['subtotal'],
        'nav_categories': Category.objects.all(),
    }
