from django import forms

from core.forms import HoneypotFormMixin
from core.validators import MOBILE_WIDGET_ATTRS, clean_mobile

from .models import JobApplication


class JobApplicationForm(HoneypotFormMixin, forms.ModelForm):
    class Meta:
        model = JobApplication
        fields = ['name', 'mobile', 'resume']
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Your Full Name',
                'required': True,
            }),
            'mobile': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': '10-digit mobile number',
                'required': True,
                **MOBILE_WIDGET_ATTRS,
            }),
        }

    def clean_mobile(self):
        return clean_mobile(self.cleaned_data.get('mobile'))

    def clean_resume(self):
        resume = self.cleaned_data['resume']
        max_size = 5 * 1024 * 1024  # 5 MB
        if resume.size > max_size:
            raise forms.ValidationError('Resume file must be 5 MB or smaller.')
        return resume
