"""Template filter hiển thị tiền theo kiểu Việt Nam: 1.000.000đ."""
from django import template

from core.utils import format_money

register = template.Library()


@register.filter(name="money")
def money(value):
    return format_money(value)
