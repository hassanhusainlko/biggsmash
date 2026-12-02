from django.test import TestCase
from django.urls import reverse

from .models import ContactEnquiry


class ContactFormTests(TestCase):
    url = reverse('contact')
    VALID = {
        'name': 'Anita Sharma',
        'contact': 'Anita@Example.org',
        'visitor_type': 'business',
        'message': 'We are planning a product launch in Patna next spring.',
    }

    def test_page_renders_real_form(self):
        response = self.client.get(self.url)
        self.assertContains(response, 'method="POST"')
        self.assertContains(response, 'csrfmiddlewaretoken')
        self.assertContains(response, 'name="contact"')
        self.assertContains(response, 'type="radio" name="visitor_type" value="government"')
        self.assertContains(response, 'href="tel:+918787471137"')
        self.assertContains(response, 'href="tel:+918210690025"', count=2)  # contact details + footer
        self.assertNotContains(response, 'data-demo')

    def test_email_enquiry_is_saved_and_confirmed(self):
        response = self.client.post(self.url, self.VALID, follow=True)
        self.assertRedirects(response, self.url + '#enquiry', fetch_redirect_response=False)
        enquiry = ContactEnquiry.objects.get()
        self.assertEqual((enquiry.email, enquiry.phone), ('anita@example.org', ''))
        self.assertEqual(enquiry.visitor_type, 'business')
        self.assertContains(response, 'Message <em>received.</em>', html=False)

    def test_mobile_enquiry_without_visitor_type(self):
        data = {**self.VALID, 'contact': '87874 71137', 'visitor_type': ''}
        self.assertEqual(self.client.post(self.url, data).status_code, 302)
        enquiry = ContactEnquiry.objects.get()
        self.assertEqual((enquiry.email, enquiry.phone, enquiry.visitor_type), ('', '8787471137', ''))

    def test_mobile_must_be_10_digits_starting_6_to_9(self):
        for bad in ('98765432101', '987654321', '5876543210', '0876543210', '+91 87874 71137'):
            response = self.client.post(self.url, {**self.VALID, 'contact': bad})
            self.assertContains(response, 'a 10-digit mobile number starting with 6, 7, 8 or 9', msg_prefix=bad)
        self.assertFalse(ContactEnquiry.objects.exists())

    def test_invalid_input_shows_errors_and_saves_nothing(self):
        response = self.client.post(self.url, {'name': '', 'contact': 'not-a-contact', 'message': 'hi'})
        self.assertEqual(response.status_code, 200)
        self.assertFalse(ContactEnquiry.objects.exists())
        self.assertContains(response, 'This field is required.')
        self.assertContains(response, 'Enter a valid email address, or a 10-digit mobile number starting with 6, 7, 8 or 9.')
        self.assertContains(response, 'at least 10 characters')

    def test_bad_email_rejected(self):
        response = self.client.post(self.url, {**self.VALID, 'contact': 'anita@'})
        self.assertContains(response, 'Enter a valid email address.')
        self.assertFalse(ContactEnquiry.objects.exists())

    def test_honeypot_submission_is_not_saved(self):
        response = self.client.post(self.url, {**self.VALID, 'website': 'http://spam.example'})
        self.assertEqual(response.status_code, 302)
        self.assertFalse(ContactEnquiry.objects.exists())

    def test_submission_with_csrf_enforced_like_a_browser(self):
        from django.test import Client
        browser = Client(enforce_csrf_checks=True)
        page = browser.get(self.url)
        token = page.cookies['csrftoken'].value
        rejected = browser.post(self.url, self.VALID)  # no token → blocked
        self.assertEqual(rejected.status_code, 403)
        accepted = browser.post(self.url, {**self.VALID, 'csrfmiddlewaretoken': token})
        self.assertEqual(accepted.status_code, 302)
        self.assertEqual(ContactEnquiry.objects.count(), 1)
