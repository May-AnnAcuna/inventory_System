import csv
from django.shortcuts import render, redirect, get_object_or_404
from django.http import HttpResponse
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.views.generic import ListView, CreateView, UpdateView, DeleteView, TemplateView
from django.urls import reverse_lazy
from django.db.models import Q, Count, Sum
from django.db.models.functions import TruncMonth
from .models import Product, StockTransaction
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
