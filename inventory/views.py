import csv
from django.shortcuts import render, redirect, get_object_or_404
from django.http import HttpResponse
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.views.generic import ListView, CreateView, UpdateView, DeleteView, TemplateView
from django.urls import reverse_lazy
from django.db.models import Q, Count, Sum
from django.db.models.functions import TruncMonth
from .models import Product, StockTransaction, Order, OrderItem
from .forms import ProductForm
from django.utils import timezone
from datetime import timedelta
from django.contrib.auth.forms import UserCreationForm
from django.contrib import messages
import json

def admin_check(user):
    return user.is_staff or user.is_superuser

class StaffRequiredMixin(LoginRequiredMixin, UserPassesTestMixin):
    def test_func(self):
        return admin_check(self.request.user)

    def handle_no_permission(self):
        if self.request.user.is_authenticated:
            messages.error(self.request, "Access denied. You do not have staff permissions to view this page.")
            return redirect('login')
        return super().handle_no_permission()

class DashboardView(StaffRequiredMixin, TemplateView):
    template_name = 'inventory/dashboard.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        all_products = Product.objects.all()
        today = timezone.now().date()

        # Basic Stats
        context['total_products'] = all_products.count()
        context['low_stock_count'] = all_products.filter(quantity__lt=5).count()
        context['expired_count'] = all_products.filter(expiration_date__lt=today).count()
        context['category_count'] = Product.objects.values('category').distinct().count()
        context['recent_products'] = all_products.order_by('-date_added')[:5]

        # 1. Monthly Product Additions (Last 6 Months)
        six_months_ago = today - timedelta(days=180)
        monthly_additions = Product.objects.filter(date_added__date__gte=six_months_ago) \
            .annotate(month=TruncMonth('date_added')) \
            .values('month') \
            .annotate(count=Count('id')) \
            .order_by('month')
        
        context['monthly_additions_data'] = {
            'labels': [m['month'].strftime('%b %Y') for m in monthly_additions],
            'data': [m['count'] for m in monthly_additions]
        }
 
        # 2. Category Distribution
        category_dist = Product.objects.values('category').annotate(count=Count('id'))
        category_labels = {dict(Product.CATEGORY_CHOICES).get(k, k): v for k, v in {c['category']: c['count'] for c in category_dist}.items()}
        
        context['category_dist_data'] = {
            'labels': list(category_labels.keys()),
            'data': list(category_labels.values())
        }
 
        # 3. Expiry Timeline (30/60/90 days)
        expiry_30 = all_products.filter(expiration_date__range=[today, today + timedelta(days=30)]).count()
        expiry_60 = all_products.filter(expiration_date__range=[today + timedelta(days=31), today + timedelta(days=60)]).count()
        expiry_90 = all_products.filter(expiration_date__range=[today + timedelta(days=61), today + timedelta(days=90)]).count()
        
        context['expiry_timeline_data'] = {
            'labels': ['Next 30 Days', '31-60 Days', '61-90 Days'],
            'data': [expiry_30, expiry_60, expiry_90]
        }
 
        # 4. Most Used Products (Top 5)
        most_used = StockTransaction.objects.filter(transaction_type='usage') \
            .values('product__name') \
            .annotate(total_usage=Sum('quantity')) \
            .order_by('total_usage')[:5]  # usage is negative, so smallest is most used
        
        context['most_used_data'] = {
            'labels': [item['product__name'] for item in most_used],
            'data': [abs(item['total_usage']) for item in most_used]
        }
 
        # 5. Stock Level Trends (Mock/Derived)
        # Since history is new, we'll derive a simple trend based on date_added
        trend_data = []
        trend_labels = []
        for i in range(7):
            d = today - timedelta(days=6-i)
            count = all_products.filter(date_added__date__lte=d).aggregate(Sum('quantity'))['quantity__sum'] or 0
            trend_labels.append(d.strftime('%b %d'))
            trend_data.append(count)
        
        context['stock_trends_data'] = {
            'labels': trend_labels,
            'data': trend_data
        }

        return context

class ProductListView(StaffRequiredMixin, ListView):
    model = Product
    template_name = 'inventory/product_list.html'
    context_object_name = 'products'
    paginate_by = 10

    def get_queryset(self):
        queryset = super().get_queryset()
        search_query = self.request.GET.get('q')
        category_filter = self.request.GET.get('category')

        if search_query:
            queryset = queryset.filter(
                Q(name__icontains=search_query) | Q(brand__icontains=search_query)
            )
        
        if category_filter:
            queryset = queryset.filter(category=category_filter)
            
        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['categories'] = Product.CATEGORY_CHOICES
        return context

class ProductCreateView(StaffRequiredMixin, CreateView):
    model = Product
    form_class = ProductForm
    template_name = 'inventory/product_form.html'
    success_url = reverse_lazy('product_list')

class ProductUpdateView(StaffRequiredMixin, UpdateView):
    model = Product
    form_class = ProductForm
    template_name = 'inventory/product_form.html'
    success_url = reverse_lazy('product_list')

class ProductDeleteView(StaffRequiredMixin, DeleteView):
    model = Product
    template_name = 'inventory/confirm_delete.html'
    success_url = reverse_lazy('product_list')

    def test_func(self):
        return self.request.user.is_superuser or self.request.user.is_staff

class LowStockListView(ProductListView):
    template_name = 'inventory/low_stock_list.html'

    def get_queryset(self):
        return Product.objects.filter(quantity__lt=5).order_by('quantity')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['is_low_stock_view'] = True
        return context

@user_passes_test(admin_check)
def export_csv(request):
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="inventory_export.csv"'

    writer = csv.writer(response)
    writer.writerow(['Name', 'Brand', 'Category', 'Quantity', 'Price', 'Expiration Date'])

    products = Product.objects.all()
    for product in products:
        writer.writerow([product.name, product.brand, product.get_category_display(), product.quantity, product.price, product.expiration_date])

    return response

class ShopView(ListView):
    model = Product
    template_name = 'inventory/shop.html'
    context_object_name = 'products'

    def get_queryset(self):
        # Only show products with quantity > 0
        return Product.objects.filter(quantity__gt=0).order_by('-date_added')

def get_cart_data(request):
    cart = request.session.get('cart', {})
    cart_items = []
    total_price = 0
    for product_id, quantity in cart.items():
        try:
            product = Product.objects.get(id=product_id)
            total = product.price * quantity
            total_price += total
            cart_items.append({
                'product': product,
                'quantity': quantity,
                'total': total
            })
        except Product.DoesNotExist:
            pass
    return cart_items, total_price

def cart_view(request):
    cart_items, total_price = get_cart_data(request)
    return render(request, 'inventory/cart.html', {'cart_items': cart_items, 'total_price': total_price})

def add_to_cart(request, pk):
    if request.method == 'POST':
        product = get_object_or_404(Product, pk=pk)
        try:
            quantity_to_buy = int(request.POST.get('quantity', 1))
        except ValueError:
            quantity_to_buy = 1

        if quantity_to_buy > 0 and product.quantity >= quantity_to_buy:
            cart = request.session.get('cart', {})
            product_id_str = str(product.id)
            if product_id_str in cart:
                if product.quantity >= cart[product_id_str] + quantity_to_buy:
                    cart[product_id_str] += quantity_to_buy
                    messages.success(request, f'Added {quantity_to_buy} more {product.name} to cart.')
                else:
                    messages.error(request, f'Not enough stock to add {quantity_to_buy} more.')
            else:
                cart[product_id_str] = quantity_to_buy
                messages.success(request, f'Added {quantity_to_buy} of {product.name} to cart.')
            request.session['cart'] = cart
        else:
            messages.error(request, 'Invalid quantity or insufficient stock.')
    return redirect('shop')

def remove_from_cart(request, product_id):
    cart = request.session.get('cart', {})
    if str(product_id) in cart:
        del cart[str(product_id)]
        request.session['cart'] = cart
        messages.success(request, 'Item removed from cart.')
    return redirect('cart')

def checkout_view(request):
    cart_items, total_price = get_cart_data(request)
    if not cart_items:
        messages.error(request, "Your cart is empty.")
        return redirect('shop')
        
    if request.method == 'POST':
        name = request.POST.get('name')
        contact = request.POST.get('contact')
        
        if not name or not contact:
            messages.error(request, "Please provide your name and contact info.")
            return redirect('checkout')
            
        # Create Order
        order = Order.objects.create(
            customer_name=name,
            customer_contact=contact,
            total_price=total_price
        )
        
        # Create Order Items and deduct stock
        for item in cart_items:
            product = item['product']
            quantity = item['quantity']
            
            OrderItem.objects.create(
                order=order,
                product=product,
                quantity=quantity,
                price_at_purchase=product.price
            )
            
            product.quantity -= quantity
            product.save()
            
            StockTransaction.objects.create(
                product=product,
                quantity=-quantity,
                transaction_type='usage'
            )
            
        request.session['cart'] = {}
        messages.success(request, f"Order #{order.id} placed successfully!")
        return redirect('shop')
        
    return render(request, 'inventory/checkout.html', {'cart_items': cart_items, 'total_price': total_price})

class OrderListView(StaffRequiredMixin, ListView):
    model = Order
    template_name = 'inventory/order_list.html'
    context_object_name = 'orders'
    ordering = ['-created_at']

@user_passes_test(admin_check)
def delete_order(request, pk):
    if request.method == 'POST':
        order = get_object_or_404(Order, pk=pk)
        
        # Note: If we want to restore stock, we could do it here before deleting
        # but for simplicity and standard accounting, we'll just delete the record.
        # Restoring stock:
        # for item in order.items.all():
        #     if item.product:
        #         item.product.quantity += item.quantity
        #         item.product.save()
                
        order.delete()
        messages.success(request, f'Order #{pk} has been successfully deleted.')
    return redirect('admin_orders')
