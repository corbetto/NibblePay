from django.conf import settings
from django.db import models
from django.utils import timezone

def nice_time_format(dt):
    if dt is None:
        return "None"
    
    # Convert to local time if timezone-aware
    if timezone.is_aware(dt):
        dt = timezone.localtime(dt)
    
    return dt.strftime("%Y-%m-%d %H:%M:%S")

class Product(models.Model):
    name = models.CharField(max_length=100)
    price = models.DecimalField(max_digits=5, decimal_places=2, default=0.4)
    enabled = models.BooleanField(default=True)
    notes = models.CharField(max_length=1024, default="", blank=True)
    discount_text = models.CharField(max_length=100, default="", blank=True)
    thumbnail_file = models.CharField(max_length=2048)
    ordering_priority = models.IntegerField(default=50, blank=True)

    def __str__(self):
        enabled_text = "" if self.enabled else "[Disabled] "
        discount_text = "" if self.discount_text == "" else ", Discounted '%s'" % self.discount_text
        notes = "" if self.notes == "" else ", '%s'" % self.notes
        return ("%s%s, $%s, thumbnail: %s, order: %d%s%s") % (enabled_text, self.name, self.price, self.thumbnail_file, self.ordering_priority, notes, discount_text)

class Card(models.Model):
    card_number = models.CharField(max_length=20)
    alias = models.CharField(max_length=64, default='')
    alias_required = models.BooleanField(default=False, blank=True)
    datetime_created = models.DateTimeField("Date Created", auto_now_add=True, blank=True)
    last_scanned = models.DateTimeField("Last Scanned", blank=True, null=True)
    balance = models.DecimalField(max_digits=8, decimal_places=2, default=0.00)
    last_billed_date = models.DateTimeField("Last Billed", blank=True, null=True)

    @property
    def display_balance(self):
        """Balance from the cardholder's point of view: negative when money is owed.

        The stored `balance` field counts up as items are bought, so it is the
        amount owed. Everything shown to a person - kiosk and admin alike -
        flips that sign so a debt reads as negative and credit as positive.
        """
        return -self.balance

    @property
    def formatted_balance(self):
        """display_balance as currency, e.g. '-$12.50' owing or '$7.25' in credit"""
        amount = self.display_balance
        return "%s$%s" % ("-" if amount < 0 else "", abs(amount))

    def __str__(self):
        alias_text = "" if self.alias == "" else " '%s'" % (self.alias)
        return ("(%s) %s%s, balance: %s, created: %s, last_scanned: %s") % (self.id, self.card_number, alias_text, self.formatted_balance, nice_time_format(self.datetime_created), nice_time_format(self.last_scanned))

class KioskSettings(models.Model):
    """Singleton row of kiosk-wide settings, always at pk=1

    Field names and defaults match BaronPay so the exported database is
    readable by applications built against that schema.
    """
    prompt_question = models.CharField(max_length=256, default='Please enter your name')
    prompt_new_cards = models.BooleanField(default=False, blank=True)
    # NibblePay addition. BaronPay has no equivalent, so it is left out of the
    # BaronPay export rather than widening the meaning of prompt_new_cards.
    prompt_missing_alias = models.BooleanField(
        "Prompt cards with no alias", default=False, blank=True,
        help_text="Also ask already-known cards that have never given an alias")

    class Meta:
        verbose_name = "Kiosk Settings"
        verbose_name_plural = "Kiosk Settings"

    def __str__(self):
        return "Kiosk Settings"

    def save(self, *args, **kwargs):
        self.pk = 1
        super().save(*args, **kwargs)

    @classmethod
    def load(cls):
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj

class Cart(models.Model):
    card = models.ForeignKey(Card, on_delete=models.CASCADE, blank=True, null=True)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, blank=True, null=True)
    datetime_created = models.DateTimeField("Date Created", auto_now_add=True, blank=True)
    datetime_completed = models.DateTimeField("Date Completed", blank=True, null=True)
    completion_status = models.CharField(max_length=64, default='')
    billed = models.BooleanField(default=False)

    def __str__(self):

        completed_text = "Completed " if self.completion_status == "complete" else "[%s] " % (self.completion_status)

        card_number = "[No Card]" if self.card is None else self.card.card_number
        user_name = "No User" if self.user is None else self.user.username

        # Get a list of items associated with this cart
        cart_items = [item.product.name for item in list(CartItem.objects.filter(cart=self, removed=False))]
        
        return ("(%s) %s (user: %s), created: %s, %s%s, status: %s, Items: %s") % (self.id, card_number, user_name, completed_text, nice_time_format(self.datetime_completed), nice_time_format(self.datetime_created), self.completion_status, cart_items)

class CartItem(models.Model):
    cart = models.ForeignKey(Cart, on_delete=models.CASCADE)
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    removed = models.BooleanField(default=False)
    price = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    datetime_created = models.DateTimeField("date created", auto_now_add=True, blank=True)

    def __str__(self):
        removed_text = "" if not self.removed else ", [REMOVED]"
        return ("(%s)%s, added: %s%s") % (self.id, self.product.name, nice_time_format(self.datetime_created), removed_text)
