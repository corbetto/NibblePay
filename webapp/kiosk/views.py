from django.shortcuts import render
from django.http import JsonResponse, HttpResponse
from django.utils import timezone
from django.contrib.auth import get_user_model
import json
import csv
from io import StringIO
from decimal import Decimal
from .models import Product, Cart, CartItem, Card, KioskSettings

def index(request):
    product_list = Product.objects.filter(enabled=True).order_by('ordering_priority')
    context = {'product_list': product_list}
    return render(request, 'kiosk/index.html', context)

def add_to_cart(request):
    if request.method == 'POST':
        try:
            request_data = json.load(request)

            # If there is no cart_id set yet we are going to need one, otherwise use what we were given
            if "cart_id" not in request_data or request_data['cart_id'] == -1:
                cart = Cart()
                if 'user_id' in request_data:
                    user = get_user_model().objects.filter(pk=request_data['user_id']).first()
                    if user:
                        cart.user = user
                cart.save()
            else:
                cart = Cart.objects.filter(pk=request_data['cart_id']).first()
                if not cart:
                    return JsonResponse({'error': 'Cart not found'}, status=404)
                if 'user_id' in request_data:
                    user = get_user_model().objects.filter(pk=request_data['user_id']).first()
                    if user:
                        cart.user = user
                        cart.save()

            # Create a cartitem with the product selected
            added_product = Product.objects.filter(pk=request_data['product_id']).first()
            if not added_product:
                return JsonResponse({'error': 'Product not found'}, status=404)
            
            cart_item = CartItem(cart=cart, product=added_product, price=added_product.price)
            cart_item.save()

            # Update card balance if cart has a card
            if cart.card:
                cart.card.balance += added_product.price
                cart.card.save()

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
            
            # Deduct from card balance before removing
            if cart.card:
                cart.card.balance -= cart_item.price
                cart.card.save()
            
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
        balance = 0.00
    else:
        card_number = cart.card.card_number
        balance = cart.card.balance

    # Send back a web consumable objects
    return {
        'id': cart.id,
        'cart_items': [{'id': cart_item.id, 'name': cart_item.product.name,'price': cart_item.price, 'discount_text': cart_item.product.discount_text} for cart_item in cart_items],
        'total_price': sum([cart_item.price for cart_item in cart_items]),
        'card_number': card_number,
        'balance': balance,
        'user': cart.user.username if cart.user else ''
    }

def card_scanned(request):
    if request.method == 'POST':
        try:
            request_data = json.load(request)

            if "card_number" not in request_data or not request_data['card_number']:
                return JsonResponse({'error': 'Card number required'}, status=400)

            # If there is no cart_id set yet we are going to need one, otherwise use what we were given
            if "cart_id" not in request_data or request_data['cart_id'] == -1:
                cart = Cart()
                cart.save()
            else:
                cart = Cart.objects.filter(pk=request_data['cart_id']).first()
                if not cart:
                    return JsonResponse({'error': 'Cart not found'}, status=404)

            # If this is the first time seeing this card number create it
            card, created = Card.objects.get_or_create(card_number=request_data['card_number'])

            # Decide whether this cardholder should be asked to identify themselves
            kiosk_settings = KioskSettings.load()
            if not card.alias:
                if created and kiosk_settings.prompt_new_cards:
                    card.alias_required = True
                elif not created and kiosk_settings.prompt_missing_alias:
                    card.alias_required = True

            # Update the scanned field for this card
            card.last_scanned = timezone.now()
            card.save()

            # Add this card to the cart and optionally assign a user
            cart.card = card
            if 'user_id' in request_data:
                user = get_user_model().objects.filter(pk=request_data['user_id']).first()
                if user:
                    cart.user = user
            cart.save()

            response = get_cart_content(cart.id)
            if card.alias_required:
                response['prompt_required'] = True
                response['prompt_question'] = kiosk_settings.prompt_question
                response['card_id'] = card.id

            return JsonResponse(response)
        except (json.JSONDecodeError, KeyError, ValueError) as e:
            return JsonResponse({'error': 'Invalid request data'}, status=400)

def submit_card_prompt(request):
    """Store the answer a cardholder typed into the prompt as their card alias"""
    if request.method == 'POST':
        try:
            request_data = json.load(request)

            card = Card.objects.filter(pk=request_data['card_id']).first()
            if not card:
                return JsonResponse({'error': 'Card not found'}, status=404)

            answer = str(request_data['answer']).strip()
            if not answer:
                return JsonResponse({'error': 'An answer is required'}, status=400)

            card.alias = answer[:64]
            card.alias_required = False
            card.save()

            return JsonResponse({'success': True, 'alias': card.alias})
        except (json.JSONDecodeError, KeyError, ValueError) as e:
            return JsonResponse({'error': 'Invalid request data'}, status=400)

    return JsonResponse({'error': 'POST request required'}, status=400)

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
    """Export unbilled transaction data to CSV and mark as billed"""
    if request.method == 'POST':
        try:
            # Get all completed, unbilled carts with their items
            carts = Cart.objects.filter(completion_status='complete', billed=False).select_related('card', 'user')
            
            if not carts.exists():
                return JsonResponse({'error': 'No unbilled transactions to export'}, status=400)
            
            # Create CSV response
            output = StringIO()
            writer = csv.writer(output)
            
            # Write header
            writer.writerow(['Transaction ID', 'Card Number', 'User', 'Product Name', 'Price', 'Date Created', 'Date Completed'])
            
            # Write transaction data
            for cart in carts:
                cart_items = CartItem.objects.filter(cart=cart, removed=False)
                for item in cart_items:
                    writer.writerow([
                        cart.id,
                        cart.card.card_number if cart.card else 'No Card',
                        cart.user.username if cart.user else '',
                        item.product.name,
                        item.price,
                        cart.datetime_created.strftime("%Y-%m-%d %H:%M:%S"),
                        cart.datetime_completed.strftime("%Y-%m-%d %H:%M:%S") if cart.datetime_completed else ''
                    ])
            
            # Create HTTP response
            response = HttpResponse(output.getvalue(), content_type='text/csv')
            response['Content-Disposition'] = 'attachment; filename="nibblepay_export.csv"'
            
            # After successful export, mark carts as billed (don't delete)
            carts.update(billed=True)
            
            return response
            
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=500)
    
    return JsonResponse({'error': 'POST request required'}, status=400)

