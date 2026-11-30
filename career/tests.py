from django.test import TestCase

from .forms import JobApplicationForm


class CareerMobileRuleTests(TestCase):
    MSG = 'Enter a valid 10-digit mobile number starting with 6, 7, 8 or 9.'

    def form(self, mobile):
        from django.core.files.uploadedfile import SimpleUploadedFile
        cv = SimpleUploadedFile('cv.pdf', b'%PDF-1.4', content_type='application/pdf')
        return JobApplicationForm({'name': 'Ravi Kumar', 'mobile': mobile}, {'resume': cv})

    def test_rejects_wrong_length_or_first_digit(self):
        for bad in ('98765432101', '987654321', '5876543210', '+919876543210'):
            form = self.form(bad)
            self.assertFalse(form.is_valid(), bad)
            self.assertEqual(form.errors['mobile'], [self.MSG])

    def test_accepts_and_cleans_valid_number(self):
        form = self.form('98765 43210')
        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(form.cleaned_data['mobile'], '9876543210')

    def test_input_carries_browser_rule(self):
        html = str(self.form('')['mobile'])
        self.assertIn('data-mobile', html)
        self.assertIn('pattern="[6-9][0-9]{9}"', html)
