from products.models import Category
from .models import CartItem


def store_globals(request):
    return {
        "STORE_NAME": "Booties Haven",
        "categories_nav": Category.objects.all(),
    }


def cart_count(request):
    count = 0
    if request.user.is_authenticated:
        count = CartItem.objects.filter(user=request.user).count()
    else:
        # Guest cart is stored in the session
        guest_cart = request.session.get("guest_cart", {})
        count = len(guest_cart)
    return {"cart_count": count}
