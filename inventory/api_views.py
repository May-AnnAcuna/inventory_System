from rest_framework import viewsets, permissions
from .models import Product, StockTransaction
from .serializers import ProductSerializer, StockTransactionSerializer

class ProductViewSet(viewsets.ModelViewSet):
    """
    API endpoint that allows products to be viewed or edited.
    """
    queryset = Product.objects.all().order_by('-date_added')
    serializer_class = ProductSerializer
    permission_classes = [permissions.IsAdminUser]

class StockTransactionViewSet(viewsets.ReadOnlyModelViewSet):
    """
    API endpoint that allows stock transactions to be viewed.
    """
    queryset = StockTransaction.objects.all().order_by('-timestamp')
    serializer_class = StockTransactionSerializer
    permission_classes = [permissions.IsAdminUser]
