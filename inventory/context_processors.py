from .models import Product

def inventory_context(request):
    """
    Makes low stock count and cart item count available globally for the navbar badges.
    """
    context = {}
    
    # Low stock count (only for authenticated staff)
    if request.user.is_authenticated:
        context['navbar_low_stock_count'] = Product.objects.filter(quantity__lt=5).count()
    else:
        context['navbar_low_stock_count'] = 0

    # Cart item count (for everyone)
    cart = request.session.get('cart', {})
    context['cart_item_count'] = sum(cart.values())

    return context
