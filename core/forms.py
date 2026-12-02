from django import forms


class HoneypotFormMixin(forms.Form):
    """Adds a hidden 'website' field. People never see it; spam bots tend to fill it in.

    Views should check ``form.is_spam`` and, if true, show the normal success page without saving.
    Render it with ``{% include 'partials/_honeypot.html' %}`` inside the form.
    """
    website = forms.CharField(required=False, widget=forms.TextInput(attrs={'tabindex': '-1', 'autocomplete': 'off'}))

    @property
    def is_spam(self):
        return bool(self.cleaned_data.get('website'))
