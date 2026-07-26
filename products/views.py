from django.core.paginator import Paginator
from django.shortcuts import render, get_object_or_404
from .models import Category, Brand, ProductSize
from .utils import PAGE_SIZE, SORT_OPTIONS, filter_and_sort_products, querystring_excluding, querystring_without_page


def category_detail(request, slug):
    category = get_object_or_404(Category, slug=slug)
    products = (
        category.products.filter(status="active")
        .select_related("category", "brand")
        .prefetch_related("images", "sizes")
    )
    products, sort = filter_and_sort_products(products, request)

    paginator = Paginator(products, PAGE_SIZE)
    page_obj = paginator.get_page(request.GET.get("page"))

    return render(request, "store/category.html", {
        "category": category,
        "products": page_obj,
        "page_obj": page_obj,
        "brands": Brand.objects.filter(products__category=category).distinct().order_by("name"),
        "available_sizes": ProductSize.objects.filter(product__category=category).order_by("size").values_list("size", flat=True).distinct(),
        "selected_brands": request.GET.getlist("brand"),
        "selected_sizes": request.GET.getlist("size"),
        "sort": sort,
        "sort_options": SORT_OPTIONS,
        "price_min": request.GET.get("price_min", ""),
        "price_max": request.GET.get("price_max", ""),
        "base_qs": querystring_without_page(request),
        "sort_qs": querystring_excluding(request, "page", "sort"),
        "clear_qs": querystring_excluding(request, "page", "sort", "brand", "size", "price_min", "price_max"),
    })
