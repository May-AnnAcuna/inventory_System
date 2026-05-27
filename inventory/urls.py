from django.urls import path
from django.contrib.auth import views as auth_views
from . import views

urlpatterns = [
    path('login/', auth_views.LoginView.as_view(template_name='inventory/login.html'), name='login'),
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),
    path('', views.ShopView.as_view(), name='shop'),
    path('dashboard/', views.DashboardView.as_view(), name='dashboard'),
    path('cart/', views.cart_view, name='cart'),
    path('cart/add/<int:pk>/', views.add_to_cart, name='add_to_cart'),
    path('cart/remove/<str:product_id>/', views.remove_from_cart, name='remove_from_cart'),
    path('checkout/', views.checkout_view, name='checkout'),
    path('orders/', views.OrderListView.as_view(), name='admin_orders'),
    path('orders/delete/<int:pk>/', views.delete_order, name='delete_order'),
    path('products/', views.ProductListView.as_view(), name='product_list'),
    path('products/low-stock/', views.LowStockListView.as_view(), name='low_stock_list'),
    path('products/add/', views.ProductCreateView.as_view(), name='product_add'),
    path('products/edit/<int:pk>/', views.ProductUpdateView.as_view(), name='product_edit'),
    path('products/delete/<int:pk>/', views.ProductDeleteView.as_view(), name='product_delete'),
    path('products/export/', views.export_csv, name='product_export'),
]
