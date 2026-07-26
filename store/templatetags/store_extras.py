from django import template

register = template.Library()


@register.filter
def sub(value, arg):
    try:
        return float(value) - float(arg)
    except (TypeError, ValueError):
        return value


@register.filter
def is_full_star(position, average):
    try:
        return position <= round(float(average))
    except (TypeError, ValueError):
        return False
