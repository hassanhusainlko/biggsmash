"""Shared validation for Indian mobile numbers, used by every form on the site.

Rule: exactly 10 digits, starting with 6, 7, 8 or 9.
Spaces and dashes are ignored ("98765 43210" is fine) and the number is stored as plain digits.
The browser applies the same rule (static/assets/main.js, inputs marked data-mobile).
"""
import re

from django.core.exceptions import ValidationError

MOBILE_PATTERN = r'[6-9][0-9]{9}'
MOBILE_RULE = '10-digit mobile number starting with 6, 7, 8 or 9'
MOBILE_MESSAGE = f'Enter a valid {MOBILE_RULE}.'

# HTML attributes for mobile inputs: numeric keypad and the same rule for the browser.
# (The 10-digit limit is enforced by main.js, so a pasted '+91 98765 43210' is cleaned rather than cut off.)
MOBILE_WIDGET_ATTRS = {
    'inputmode': 'numeric',
    'pattern': MOBILE_PATTERN,
    'title': MOBILE_MESSAGE,
    'autocomplete': 'tel-national',
    'data-mobile': 'true',
}


def clean_mobile(value, required=True):
    """Return the 10-digit mobile number, or raise ValidationError."""
    value = (value or '').strip()
    if not value:
        if required:
            raise ValidationError('This field is required.')
        return ''
    digits = re.sub(r'[\s-]', '', value)
    if not re.fullmatch(MOBILE_PATTERN, digits):
        raise ValidationError(MOBILE_MESSAGE)
    return digits


def is_mobile(value):
    return bool(re.fullmatch(MOBILE_PATTERN, re.sub(r'[\s-]', '', value or '')))
