from django.shortcuts import render
from django.http import JsonResponse, HttpResponse
from django.utils import timezone
import json
import csv
from io import StringIO
from .models import Product, Cart, CartItem, Card

def index(request):
    product_list = Product.objects.filter(enabled=True).order_by('ordering_priority')
    context = {'product_list': product_list}
    return render(request, 'kiosk/index.html', context)

def add_to_cart(request):
    if request.method == 'POST':
        try:
            request_data = json.load(request)

            # If there is no cart_id set yet we are going to need one, otherwise use whet we were given
            if "cart_id" not in request_data or request_data['cart_id'] == -1:
                cart = Cart()
                cart.save()
            else:
                cart = Cart.objects.filter(pk=request_data['cart_id']).first()
                if not cart:
                    return JsonResponse({'error': 'Cart not found'}, status=404)

            # Create a cartitem with the product selected
            added_product = Product.objects.filter(pk=request_data['product_id']).first()
            if not added_product:
                return JsonResponse({'error': 'Product not found'}, status=404)
            
            cart_item = CartItem(cart=cart, product=added_product, price=added_product.price)
            cart_item.save()

            return JsonResponse(get_cart_content(cart.id))
        except (json.JSONDecodeError, KeyError, ValueError) as e:
            return JsonResponse({'error': 'Invalid request data'}, status=400)

def remove_from_cart(request):
    if request.method == 'POST':
        try:
            request_data = json.load(request)

            cart = Cart.objects.filter(pk=request_data['cart_id']).first()
            if not cart:
                return JsonResponse({'error': 'Cart not found'}, status=404)

            cart_item = CartItem.objects.filter(id=request_data['cart_item_id']).first()
            if not cart_item:
                return JsonResponse({'error': 'Cart item not found'}, status=404)
            
            cart_item.removed = True
            cart_item.save()

            return JsonResponse(get_cart_content(cart.id))
        except (json.JSONDecodeError, KeyError, ValueError) as e:
            return JsonResponse({'error': 'Invalid request data'}, status=400)

def get_cart_content(cart):

    # Get the cart in question along with the card number and all items in it
    cart = Cart.objects.get(pk=cart)
    cart_items = list(CartItem.objects.filter(cart=cart, removed=False))
    if cart.card is None:
        card_number = ''
    else:
        card_number = cart.card.card_number

    # Send back a web consumable objects
    return {
        'id': cart.id,
        'cart_items': [{'id': cart_item.id, 'name': cart_item.product.name,'price': cart_item.price, 'discount_text': cart_item.product.discount_text} for cart_item in cart_items],
        'total_price': sum([cart_item.price for cart_item in cart_items]),
        'card_number': card_number
    }

def card_scanned(request):
    if request.method == 'POST':
        try:
            request_data = json.load(request)

            if "card_number" not in request_data or not request_data['card_number']:
                return JsonResponse({'error': 'Card number required'}, status=400)

            # If there is no cart_id set yet we are going to need one, otherwise use whet we were given
            if "cart_id" not in request_data or request_data['cart_id'] == -1:
                cart = Cart()
                cart.save()
            else:
                cart = Cart.objects.filter(pk=request_data['cart_id']).first()
                if not cart:
                    return JsonResponse({'error': 'Cart not found'}, status=404)

            # If this is the first time seeing this card number create it
            card = Card.objects.filter(card_number=request_data['card_number']).first()
            if card is None:
                card = Card(card_number=request_data['card_number'])
                card.save()

            # Update the scanned field for this card
            card.last_scanned = timezone.now()
            card.save()

            # Add this card to the cart
            cart.card = card
            cart.save()

            return JsonResponse(get_cart_content(cart.id))
        except (json.JSONDecodeError, KeyError, ValueError) as e:
            return JsonResponse({'error': 'Invalid request data'}, status=400)

def finish_cart(request):
    if request.method == 'POST':
        try:
            request_data = json.load(request)

            cart = Cart.objects.filter(pk=request_data['cart_id']).first()
            if not cart:
                return JsonResponse({'error': 'Cart not found'}, status=404)
            
            if 'completion_status' not in request_data:
                return JsonResponse({'error': 'Completion status required'}, status=400)

            cart.completion_status = request_data['completion_status']
            cart.datetime_completed = timezone.now()
            cart.save()

            return JsonResponse({'success': True})
        except (json.JSONDecodeError, KeyError, ValueError) as e:
            return JsonResponse({'error': 'Invalid request data'}, status=400)


def export_data(request):
    """Export all transaction data to CSV and reset transaction data"""
    if request.method == 'POST':
        try:
            # Get all completed carts with their items
            carts = Cart.objects.filter(completion_status='complete').select_related('card')
            
            if not carts.exists():
                return JsonResponse({'error': 'No completed transactions to export'}, status=400)
            
            # Create CSV response
            output = StringIO()
            writer = csv.writer(output)
            
            # Write header
            writer.writerow(['Transaction ID', 'Card Number', 'Product Name', 'Price', 'Date Created', 'Date Completed'])
            
            # Write transaction data
            for cart in carts:
                cart_items = CartItem.objects.filter(cart=cart, removed=False)
                for item in cart_items:
                    writer.writerow([
                        cart.id,
                        cart.card.card_number if cart.card else 'No Card',
                        item.product.name,
                        item.price,
                        cart.datetime_created.strftime("%Y-%m-%d %H:%M:%S"),
                        cart.datetime_completed.strftime("%Y-%m-%d %H:%M:%S") if cart.datetime_completed else ''
                    ])
            
            # Create HTTP response
            response = HttpResponse(output.getvalue(), content_type='text/csv')
            response['Content-Disposition'] = 'attachment; filename="cleanpay_export.csv"'
            
            # After successful export, delete completed carts and their items
            cart_ids = list(carts.values_list('id', flat=True))
            CartItem.objects.filter(cart_id__in=cart_ids).delete()
            Cart.objects.filter(id__in=cart_ids).delete()
            
            return response
            
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=500)
    
    return JsonResponse({'error': 'POST request required'}, status=400)

