from django.db import models
from django.utils import timezone

class Product(models.Model):
    CATEGORY_CHOICES = [
        ('lipstick', 'Lipstick'),
        ('foundation', 'Foundation'),
        ('powder', 'Powder'),
        ('skincare', 'Skincare'),
        ('eyeshadow', 'Eyeshadow'),
        ('mascara', 'Mascara'),
        ('other', 'Other'),
    ]

    name = models.CharField(max_length=200)
    brand = models.CharField(max_length=100)
    category = models.CharField(max_length=50, choices=CATEGORY_CHOICES)
    quantity = models.IntegerField(default=0)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    expiration_date = models.DateField()
    date_added = models.DateTimeField(auto_now_add=True)
    image = models.ImageField(upload_to='products/', blank=True, null=True)

    def __str__(self):
        return f"{self.name} ({self.brand})"

    @property
    def is_low_stock(self):
        return self.quantity < 5

    @property
    def is_expired(self):
        return self.expiration_date < timezone.now().date()

class StockTransaction(models.Model):
    TRANSACTION_TYPES = [
        ('restock', 'Restock'),
        ('usage', 'Usage'),
        ('adjustment', 'Adjustment'),
    ]

    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='transactions')
    quantity = models.IntegerField()  # Positive for restock, negative for usage
    transaction_type = models.CharField(max_length=20, choices=TRANSACTION_TYPES)
    timestamp = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.transaction_type} - {self.product.name} ({self.quantity})"


class Order(models.Model):
    customer_name = models.CharField(max_length=200)
    customer_contact = models.CharField(max_length=200)
    total_price = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)
    created_at = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=50, default='Completed')

    def __str__(self):
        return f"Order #{self.id} - {self.customer_name}"

class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey(Product, on_delete=models.SET_NULL, null=True)
    quantity = models.IntegerField()
    price_at_purchase = models.DecimalField(max_digits=10, decimal_places=2)

    def __str__(self):
        return f"{self.quantity}x {self.product.name if self.product else 'Deleted Product'} (Order #{self.order.id})"
