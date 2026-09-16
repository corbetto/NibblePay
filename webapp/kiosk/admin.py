from django.contrib import admin
from django.urls import reverse, path
from django.utils.html import format_html
from django.shortcuts import render
from django.http import HttpResponse
from django.utils import timezone
from collections import defaultdict
import csv
from io import StringIO
from .models import Product, Card, Cart, CartItem, Payment

class ProductAdmin(admin.ModelAdmin):
    list_display = ('id', 'name', 'price', 'enabled', 'notes', 'discount_text', 'thumbnail_file', 'ordering_priority')
admin.site.register(Product, ProductAdmin)

class PaymentInline(admin.TabularInline):
    model = Payment
    extra = 0
    readonly_fields = ('amount', 'datetime_created', 'note')
    fields = ('amount', 'datetime_created', 'note')
    ordering = ('-datetime_created',)
    can_delete = False
    verbose_name_plural = 'Payment History'

class CartInline(admin.TabularInline):
    model = Cart
    extra = 0
    readonly_fields = ('id', 'cart_items_summary', 'total', 'completion_status', 'datetime_created', 'datetime_completed')
    fields = ('id', 'cart_items_summary', 'total', 'completion_status', 'datetime_created', 'datetime_completed')
    ordering = ('-datetime_created',)
    can_delete = False
    verbose_name_plural = 'Purchase History'

    def cart_items_summary(self, obj):
        items = CartItem.objects.filter(cart=obj, removed=False)
        return ', '.join(item.product.name for item in items) or '—'
    cart_items_summary.short_description = 'Items'

    def total(self, obj):
        return '$%s' % sum(item.price for item in CartItem.objects.filter(cart=obj, removed=False))
    total.short_description = 'Total'

class CardAdmin(admin.ModelAdmin):
    list_display = ('id', 'card_number', 'alias', 'balance_display', 'alias_required', 'datetime_created', 'last_scanned', 'last_billed_date')
    inlines = [CartInline, PaymentInline]
    actions = ['export_balances_for_billing']

    def balance_display(self, obj):
        """Show the balance the way the kiosk does: red and negative when owing"""
        colour = '#dc2626' if obj.display_balance < 0 else '#16a34a'
        return format_html('<span style="color: {}; font-weight: 600;">{}</span>', colour, obj.formatted_balance)
    balance_display.short_description = 'Balance'
    # Sorting follows the displayed sign, so the biggest debts sort to the top
    balance_display.admin_order_field = '-balance'

    def export_balances_for_billing(self, request, queryset):
        """Export selected cards' balances for billing and stamp last_billed_date"""
        output = StringIO()
        writer = csv.writer(output)
        writer.writerow(['Card Number', 'Alias', 'Balance', 'Last Billed'])

        now = timezone.now()
        for card in queryset:
            writer.writerow([
                card.card_number,
                card.alias,
                # Negative means the cardholder owes this much, matching the kiosk
                card.display_balance,
                now.strftime("%Y-%m-%d"),
            ])

        queryset.update(last_billed_date=now)

        response = HttpResponse(output.getvalue(), content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename="nibblepay_billing.csv"'
        return response
    export_balances_for_billing.short_description = "Export balances for billing"

admin.site.register(Card, CardAdmin)

class PaymentAdmin(admin.ModelAdmin):
    list_display = ('id', 'card_link', 'amount', 'datetime_created', 'note')
    list_filter = ('datetime_created',)
    readonly_fields = ('card', 'amount', 'datetime_created')

    def card_link(self, obj):
        link = reverse("admin:kiosk_card_change", args=[obj.card.id])
        return format_html('<a href="{}">{}</a>', link, obj.card.card_number)
    card_link.short_description = 'Card'

admin.site.register(Payment, PaymentAdmin)

class CartAdmin(admin.ModelAdmin):
    list_display = ('id', 'card_number', 'user_name', 'datetime_created', 'datetime_completed', 'sold', 'completion_status', 'total', 'items')
    actions = ['export_selected_transactions', 'export_full_database']
    
    def user_name(self, obj):
        return obj.user.username if obj.user else 'No User'
    user_name.short_description = 'User'
    
    def items(self, obj):
        return [item.product.name for item in list(CartItem.objects.filter(cart=obj, removed=False))]
    
    def total(self, obj):
        return "$%s" % (sum([cart_item.price for cart_item in list(CartItem.objects.filter(cart=obj, removed=False))]))
    
    def sold(self, obj):
        if obj.completion_status == 'complete':
            return True
        return False
    sold.boolean = True
    
    def card_number(self, obj):
        if obj.card is not None:
            link = reverse("admin:kiosk_card_change", args=[obj.card.id])
            return format_html('<a href="{}">{}</a>', link, obj.card.card_number)
        return "[No Card]"
    
    def export_selected_transactions(self, request, queryset):
        """Export selected transactions to CSV"""
        output = StringIO()
        writer = csv.writer(output)
        writer.writerow(['Transaction ID', 'Card Number', 'User', 'Product Name', 'Price', 'Status', 'Date Created', 'Date Completed'])
        
        for cart in queryset:
            cart_items = CartItem.objects.filter(cart=cart, removed=False)
            for item in cart_items:
                writer.writerow([
                    cart.id,
                    cart.card.card_number if cart.card else 'No Card',
                    cart.user.username if cart.user else '',
                    item.product.name,
                    item.price,
                    cart.completion_status,
                    cart.datetime_created.strftime("%Y-%m-%d %H:%M:%S"),
                    cart.datetime_completed.strftime("%Y-%m-%d %H:%M:%S") if cart.datetime_completed else ''
                ])
        
        response = HttpResponse(output.getvalue(), content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename="nibblepay_selected_export.csv"'
        return response
    export_selected_transactions.short_description = "Export selected transactions to CSV"
    
    def export_full_database(self, request, queryset):
        """Export entire database to CSV"""
        output = StringIO()
        writer = csv.writer(output)
        writer.writerow(['Transaction ID', 'Card Number', 'User', 'Product Name', 'Price', 'Status', 'Date Created', 'Date Completed'])
        
        all_carts = Cart.objects.all().select_related('card', 'user')
        for cart in all_carts:
            cart_items = CartItem.objects.filter(cart=cart, removed=False)
            for item in cart_items:
                writer.writerow([
                    cart.id,
                    cart.card.card_number if cart.card else 'No Card',
                    cart.user.username if cart.user else '',
                    item.product.name,
                    item.price,
                    cart.completion_status,
                    cart.datetime_created.strftime("%Y-%m-%d %H:%M:%S"),
                    cart.datetime_completed.strftime("%Y-%m-%d %H:%M:%S") if cart.datetime_completed else ''
                ])
        
        response = HttpResponse(output.getvalue(), content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename="nibblepay_full_export.csv"'
        return response
    export_full_database.short_description = "Export entire database to CSV"
admin.site.register(Cart, CartAdmin)

class CartItemAdmin(admin.ModelAdmin):
    list_display = ('id', 'cart_id', 'product_name', 'price', 'retained', 'sold', 'datetime_created')
    def cart_id(self, obj):
        link = reverse("admin:kiosk_cart_change", args=[obj.cart.id])
        return format_html('<a href="{}">{}</a>', link, obj.cart.id)
    def product_name(self, obj):
        link = reverse("admin:kiosk_product_change", args=[obj.product.id])
        return format_html('<a href="{}">{}</a>', link, obj.product.name)
    def retained(self, obj):
        return not obj.removed
    retained.boolean = True
    def sold(self, obj):
        if obj.cart.completion_status == 'complete':
            return True
        return False
    sold.boolean = True
admin.site.register(CartItem, CartItemAdmin)

# Custom Admin Views
class KioskAdminSite(admin.AdminSite):
    site_header = 'NibblePay Administration'
    site_title = 'NibblePay Admin'
    index_title = 'NibblePay Admin'

    def get_urls(self):
        urls = super().get_urls()
        custom_urls = [
            path('daily-sales/', self.admin_view(self.daily_sales_view), name='daily_sales'),
        ]
        return custom_urls + urls

    def index(self, request, extra_context=None):
        extra_context = extra_context or {}
        extra_context['show_daily_sales_link'] = True
        return super().index(request, extra_context)

    def daily_sales_view(self, request):
        # Get all completed carts with their items
        completed_carts = Cart.objects.filter(completion_status='complete').exclude(datetime_completed=None)

        # Group sales by date
        daily_sales = defaultdict(lambda: {'products': defaultdict(lambda: {'count': 0, 'revenue': 0}), 'total': 0})

        for cart in completed_carts:
            # Get the date of completion (without time)
            completion_date = cart.datetime_completed.date()

            # Get all cart items that weren't removed
            cart_items = CartItem.objects.filter(cart=cart, removed=False)

            for item in cart_items:
                product_name = item.product.name
                price = float(item.price)

                daily_sales[completion_date]['products'][product_name]['count'] += 1
                daily_sales[completion_date]['products'][product_name]['revenue'] += price
                daily_sales[completion_date]['total'] += price

        # Convert to sorted list for template (most recent first)
        sales_data = []
        for date in sorted(daily_sales.keys(), reverse=True):
            products = []
            for product_name, data in sorted(daily_sales[date]['products'].items()):
                products.append({
                    'name': product_name,
                    'count': data['count'],
                    'revenue': data['revenue']
                })

            sales_data.append({
                'date': date,
                'products': products,
                'total': daily_sales[date]['total']
            })

        context = {
            **self.each_context(request),
            'title': 'Daily Sales Summary',
            'sales_data': sales_data,
        }

        return render(request, 'admin/kiosk/daily_sales.html', context)

# Register the custom admin site
admin_site = KioskAdminSite(name='kioskadmin')
admin_site.register(Product, ProductAdmin)
admin_site.register(Card, CardAdmin)
admin_site.register(Payment, PaymentAdmin)
admin_site.register(Cart, CartAdmin)
admin_site.register(CartItem, CartItemAdmin)