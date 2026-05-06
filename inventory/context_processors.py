from .models import Product

def low_stock_alerts(request):
    """
    Makes low stock count available globally for the navbar badge.
    """
    if request.user.is_authenticated:
        low_stock_count = Product.objects.filter(quantity__lt=5).count()
        return {'navbar_low_stock_count': low_stock_count}
    return {'navbar_low_stock_count': 0}
