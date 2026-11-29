from django import forms
from django.core.exceptions import ValidationError
from django.core.validators import validate_email

from .models import ContactEnquiry


class ContactForm(forms.ModelForm):
    contact = forms.CharField(
        label='Email or mobile',
        max_length=254,
        widget=forms.TextInput(attrs={
            'placeholder': 'you@organisation.com',
            'autocomplete': 'email',
            'inputmode': 'email',
        }),
    )
    # Honeypot: hidden from people, bots tend to fill it in.
    website = forms.CharField(required=False, widget=forms.TextInput(attrs={
        'tabindex': '-1', 'autocomplete': 'off',
    }))

    class Meta:
        model = ContactEnquiry
        fields = ['name', 'visitor_type', 'message']
        widgets = {
            'name': forms.TextInput(attrs={'placeholder': 'Full name', 'autocomplete': 'name'}),
            'visitor_type': forms.RadioSelect,
            'message': forms.Textarea(attrs={
                'rows': 4, 'minlength': 10,
                'placeholder': 'Tell us about your campaign, event or brand…',
            }),
        }
        labels = {'name': 'Your name'}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['visitor_type'].choices = ContactEnquiry.VISITOR_TYPES
        self.fields['visitor_type'].required = False
        self.order_fields(['name', 'contact', 'visitor_type', 'message', 'website'])

    def clean_contact(self):
        value = self.cleaned_data['contact'].strip()
        if '@' in value:
            try:
                validate_email(value)
            except ValidationError:
                raise ValidationError('Enter a valid email address.')
            self.cleaned_data['_email'], self.cleaned_data['_phone'] = value.lower(), ''
            return value
        digits = value.replace('+', '').replace('-', '').replace(' ', '')
        if not digits.isdigit() or not (10 <= len(digits) <= 15):
            raise ValidationError('Enter a valid email address or a 10–15 digit mobile number.')
        self.cleaned_data['_email'], self.cleaned_data['_phone'] = '', value
        return value

    def clean_message(self):
        message = self.cleaned_data['message'].strip()
        if len(message) < 10:
            raise ValidationError('Please tell us a little more (at least 10 characters).')
        return message

    @property
    def is_spam(self):
        return bool(self.cleaned_data.get('website'))

    def save(self, commit=True):
        enquiry = super().save(commit=False)
        enquiry.email = self.cleaned_data.get('_email', '')
        enquiry.phone = self.cleaned_data.get('_phone', '')
        if commit:
            enquiry.save()
        return enquiry
