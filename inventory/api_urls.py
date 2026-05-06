from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .api_views import ProductViewSet, StockTransactionViewSet

router = DefaultRouter()
router.register(r'products', ProductViewSet)
router.register(r'transactions', StockTransactionViewSet)

urlpatterns = [
    path('', include(router.urls)),
]
