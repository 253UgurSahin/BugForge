from django import template

register = template.Library()


@register.filter
def euro(cents):
    whole, rest = divmod(int(cents or 0), 100)
    return "€ %s,%02d" % (f"{whole:,}".replace(",", "."), rest)
