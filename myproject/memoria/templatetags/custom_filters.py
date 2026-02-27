from django import template
import re

register = template.Library()

@register.filter(name='regex_replace')
def regex_replace(value, arg):
    """
    This custom filter replaces all non-numeric characters from the phone number string.
    :param value: The string to process.
    :param arg: A regex pattern to match for removal.
    :return: A processed string with characters replaced as per regex.
    """
    return re.sub(arg, '', value)