import os

from django import forms

from .models import Nomination, PartnerInquiry

WORD_LIMITS = {'hardship': 150, 'breakthrough': 200, 'inspiration': 100}
MAX_PROOF_SIZE = 10 * 1024 * 1024  # 10 MB
PROOF_EXTENSIONS = {'.pdf', '.jpg', '.jpeg', '.png'}
NOMINATOR_REQUIRED = ['nominator_name', 'nominator_relationship', 'nominator_phone']


def _clean_phone(value, required=True):
    value = (value or '').strip()
    if not value and not required:
        return value
    digits = value.replace('+', '').replace('-', '').replace(' ', '')
    if not digits.isdigit() or not (10 <= len(digits) <= 15):
        raise forms.ValidationError('Enter a valid phone number (10 to 15 digits).')
    return value


class NominationForm(forms.ModelForm):
    link_1 = forms.URLField(label='Supporting link', assume_scheme='https', widget=forms.URLInput(
        attrs={'placeholder': 'https://… news article, YouTube video or federation record'}))
    link_2 = forms.URLField(label='Another link (optional)', required=False, assume_scheme='https',
                            widget=forms.URLInput(attrs={'placeholder': 'https://… (optional)'}))
    link_3 = forms.URLField(label='Another link (optional)', required=False, assume_scheme='https',
                            widget=forms.URLInput(attrs={'placeholder': 'https://… (optional)'}))
    declaration = forms.BooleanField(
        required=True,
        error_messages={'required': 'Please confirm the declaration to submit your nomination.'},
    )

    class Meta:
        model = Nomination
        exclude = ['supporting_links', 'submitted_at']
        widgets = {
            'submission_mode': forms.RadioSelect,
            'nominee_name': forms.TextInput(attrs={'placeholder': 'As it should appear on the honour'}),
            'nominee_age': forms.NumberInput(attrs={'placeholder': 'Age'}),
            'nominee_location': forms.TextInput(attrs={'placeholder': 'e.g. Bodh Gaya, Gaya'}),
            'nominee_phone': forms.TextInput(attrs={'placeholder': '10-digit mobile number', 'inputmode': 'tel'}),
            'nominee_alt_contact': forms.TextInput(attrs={'placeholder': 'Another phone or a family contact (optional)'}),
            'nominee_email': forms.EmailInput(attrs={'placeholder': 'name@example.com (optional)'}),
            'hardship': forms.Textarea(attrs={'rows': 5}),
            'breakthrough': forms.Textarea(attrs={'rows': 6}),
            'inspiration': forms.Textarea(attrs={'rows': 4}),
            'proof_file': forms.ClearableFileInput(attrs={'accept': '.pdf,.jpg,.jpeg,.png'}),
            'reference_name': forms.TextInput(attrs={'placeholder': 'Full name'}),
            'reference_designation': forms.TextInput(attrs={'placeholder': 'e.g. Journalist, Headmaster, Mukhiya'}),
            'reference_phone': forms.TextInput(attrs={'placeholder': 'Phone number', 'inputmode': 'tel'}),
            'nominator_name': forms.TextInput(attrs={'placeholder': 'Your full name'}),
            'nominator_relationship': forms.TextInput(attrs={'placeholder': 'e.g. Coach, Teacher, Neighbour, Journalist'}),
            'nominator_phone': forms.TextInput(attrs={'placeholder': 'Your phone number', 'inputmode': 'tel'}),
            'nominator_email': forms.EmailInput(attrs={'placeholder': 'you@example.com (optional)'}),
        }
        help_texts = {
            'hardship': 'Describe the financial, physical, social, or resource barriers they faced.',
            'breakthrough': 'Detail specific medals, inventions, community impact, cultural preservation, or enterprise milestones.',
            'inspiration': 'Share the core lesson or message their journey offers to others.',
            'proof_file': 'PDF or JPG of certificates, press clippings, or recognition letters. Max 10 MB.',
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        placeholders = {
            'discipline': 'Select a discipline',
            'nominee_gender': 'Select gender',
            'nominee_district': 'Select a district',
        }
        for name, text in placeholders.items():
            field = self.fields[name]
            field.choices = [('', text)] + [c for c in field.choices if c[0] != '']
        self.fields['submission_mode'].choices = Nomination.MODE_CHOICES
        for name, limit in WORD_LIMITS.items():
            self.fields[name].widget.attrs['data-max-words'] = limit
        for name in NOMINATOR_REQUIRED:
            self.fields[name].widget.attrs['data-third-party-required'] = 'true'
        # Mirror the server rules in the HTML so the browser can check them before submitting.
        self.fields['nominee_age'].widget.attrs.update({'min': 1, 'max': 120, 'step': 1})
        for name in ('nominee_phone', 'reference_phone', 'nominator_phone'):
            self.fields[name].widget.attrs['data-phone'] = 'true'
        self.fields['proof_file'].widget.attrs.update({
            'data-max-bytes': MAX_PROOF_SIZE,
            'data-extensions': ','.join(sorted(PROOF_EXTENSIONS)),
        })

    @property
    def word_limits(self):
        return WORD_LIMITS

    def clean_nominee_phone(self):
        return _clean_phone(self.cleaned_data.get('nominee_phone'))

    def clean_reference_phone(self):
        return _clean_phone(self.cleaned_data.get('reference_phone'), required=False)

    def clean_nominator_phone(self):
        return _clean_phone(self.cleaned_data.get('nominator_phone'), required=False)

    def _word_limit(self, name):
        text = self.cleaned_data.get(name, '').strip()
        limit = WORD_LIMITS[name]
        if len(text.split()) > limit:
            raise forms.ValidationError(f'Please keep this to {limit} words or fewer.')
        return text

    def clean_hardship(self):
        return self._word_limit('hardship')

    def clean_breakthrough(self):
        return self._word_limit('breakthrough')

    def clean_inspiration(self):
        return self._word_limit('inspiration')

    def clean_proof_file(self):
        proof = self.cleaned_data.get('proof_file')
        if proof and hasattr(proof, 'size'):
            if os.path.splitext(proof.name)[1].lower() not in PROOF_EXTENSIONS:
                raise forms.ValidationError('Upload a PDF, JPG or PNG file.')
            if proof.size > MAX_PROOF_SIZE:
                raise forms.ValidationError('File must be 10 MB or smaller.')
        return proof

    def clean(self):
        cleaned = super().clean()
        if cleaned.get('submission_mode') == Nomination.THIRD_PARTY:
            for name in NOMINATOR_REQUIRED:
                if not cleaned.get(name) and name not in self.errors:
                    self.add_error(name, 'This field is required for third-party nominations.')
        elif cleaned.get('submission_mode') == Nomination.SELF:
            for name in NOMINATOR_REQUIRED + ['nominator_email']:
                cleaned[name] = ''
        return cleaned

    def save(self, commit=True):
        nomination = super().save(commit=False)
        links = [self.cleaned_data.get(f'link_{i}') for i in (1, 2, 3)]
        nomination.supporting_links = '\n'.join(link for link in links if link)
        if commit:
            nomination.save()
        return nomination


class PartnerInquiryForm(forms.ModelForm):
    class Meta:
        model = PartnerInquiry
        fields = ['organization_name', 'contact_person', 'designation', 'work_email', 'phone', 'partnership_interest']
        widgets = {
            'organization_name': forms.TextInput(attrs={'placeholder': 'Company, institution or foundation'}),
            'contact_person': forms.TextInput(attrs={'placeholder': 'Full name'}),
            'designation': forms.TextInput(attrs={'placeholder': 'e.g. Head of CSR, Marketing Director'}),
            'work_email': forms.EmailInput(attrs={'placeholder': 'name@organization.com'}),
            'phone': forms.TextInput(attrs={'placeholder': 'Phone number', 'inputmode': 'tel'}),
            'partnership_interest': forms.RadioSelect,
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['partnership_interest'].choices = PartnerInquiry.INTEREST_CHOICES

    def clean_phone(self):
        return _clean_phone(self.cleaned_data.get('phone'))
