from rest_framework import serializers
from .models import Product, StockTransaction

class ProductSerializer(serializers.ModelSerializer):
    category_display = serializers.CharField(source='get_category_display', read_only=True)
    is_low_stock = serializers.BooleanField(read_only=True)
    is_expired = serializers.BooleanField(read_only=True)

    class Meta:
        model = Product
        fields = [
            'id', 'name', 'brand', 'category', 'category_display', 
            'quantity', 'price', 'expiration_date', 'date_added', 
            'image', 'is_low_stock', 'is_expired'
        ]

class StockTransactionSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source='product.name', read_only=True)
    transaction_type_display = serializers.CharField(source='get_transaction_type_display', read_only=True)

    class Meta:
        model = StockTransaction
        fields = [
            'id', 'product', 'product_name', 'quantity', 
            'transaction_type', 'transaction_type_display', 'timestamp'
        ]
