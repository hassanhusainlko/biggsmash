from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse

from .models import Nomination

import tempfile

VALID = {
    'submission_mode': 'third_party',
    'discipline': 'education',
    'nominee_name': 'Asha Devi',
    'nominee_age': '42',
    'nominee_gender': 'female',
    'nominee_district': 'Gaya',
    'nominee_location': 'Bodh Gaya',
    'nominee_phone': '9876543210',
    'hardship': 'Grew up without electricity and left school at twelve to support her family.',
    'breakthrough': 'Runs a free evening school for over two hundred children in her village.',
    'inspiration': 'Education can be built by anyone, anywhere, with persistence.',
    'link_1': 'https://example.com/news/asha-devi',
    'nominator_name': 'Ravi Kumar',
    'nominator_relationship': 'Neighbour',
    'nominator_phone': '9123456789',
    'declaration': 'on',
}


@override_settings(MEDIA_ROOT=tempfile.mkdtemp())
class LaureateNominationTests(TestCase):
    url = reverse('laureate_nominate')

    def post(self, **changes):
        data = {**VALID, **changes}
        return self.client.post(self.url, {k: v for k, v in data.items() if v is not None})

    def test_landing_links_to_nomination_form(self):
        response = self.client.get(reverse('bihar_laureate'))
        self.assertContains(response, self.url)

    def test_form_renders_all_five_parts(self):
        response = self.client.get(self.url)
        for part in ('Part A', 'Part B', 'Part C', 'Part D', 'Part E'):
            self.assertContains(response, part)
        self.assertContains(response, 'West Champaran')
        self.assertContains(response, 'Submit Official Nomination')

    def test_valid_third_party_nomination_is_saved(self):
        response = self.client.post(self.url, VALID, follow=True)
        self.assertRedirects(response, self.url)
        nomination = Nomination.objects.get()
        self.assertEqual(nomination.supporting_links, VALID['link_1'])
        self.assertTrue(nomination.declaration)
        self.assertContains(response, 'Nomination <em>received.</em>', html=False)

    def test_self_nomination_needs_no_nominator_details(self):
        response = self.post(submission_mode='self', nominator_name=None,
                             nominator_relationship=None, nominator_phone=None)
        self.assertEqual(response.status_code, 302)
        self.assertEqual(Nomination.objects.get().nominator_name, '')

    def test_third_party_requires_nominator_details(self):
        response = self.post(nominator_name=None, nominator_phone=None)
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Nomination.objects.exists())
        self.assertContains(response, 'required for third-party nominations')

    def test_declaration_is_required(self):
        response = self.post(declaration=None)
        self.assertFalse(Nomination.objects.exists())
        self.assertContains(response, 'Please confirm the declaration')

    def test_word_limit_enforced(self):
        response = self.post(inspiration='word ' * 101)
        self.assertFalse(Nomination.objects.exists())
        self.assertContains(response, '100 words or fewer')

    def test_proof_upload_type_and_size(self):
        bad = SimpleUploadedFile('proof.exe', b'x', content_type='application/octet-stream')
        response = self.client.post(self.url, {**VALID, 'proof_file': bad})
        self.assertContains(response, 'Upload a PDF, JPG or PNG file.')
        big = SimpleUploadedFile('proof.pdf', b'x' * (10 * 1024 * 1024 + 1), content_type='application/pdf')
        response = self.client.post(self.url, {**VALID, 'proof_file': big})
        self.assertContains(response, '10 MB or smaller')
        ok = SimpleUploadedFile('proof.pdf', b'%PDF-1.4 test', content_type='application/pdf')
        response = self.client.post(self.url, {**VALID, 'proof_file': ok})
        self.assertEqual(response.status_code, 302)
        self.assertTrue(Nomination.objects.get().proof_file.name.endswith('.pdf'))


class PartnerInquiryTests(TestCase):
    url = reverse('laureate_partner')
    VALID = {
        'organization_name': 'Example Foundation',
        'contact_person': 'Meera Singh',
        'designation': 'Head of CSR',
        'work_email': 'meera@example.org',
        'phone': '9876543210',
        'partnership_interest': 'title',
    }

    def test_page_shows_hero_copy_and_form(self):
        response = self.client.get(self.url)
        self.assertContains(response, 'not a routine event sponsorship')
        self.assertContains(response, 'Associate Partner')
        self.assertContains(response, 'Request the 2027 Partnership Deck')

    def test_valid_inquiry_is_saved(self):
        from .models import PartnerInquiry
        response = self.client.post(self.url, self.VALID, follow=True)
        self.assertEqual(PartnerInquiry.objects.get().partnership_interest, 'title')
        self.assertContains(response, 'Request <em>received.</em>', html=False)

    def test_invalid_inquiry_shows_errors(self):
        from .models import PartnerInquiry
        response = self.client.post(self.url, {**self.VALID, 'phone': '12', 'partnership_interest': ''})
        self.assertEqual(response.status_code, 200)
        self.assertFalse(PartnerInquiry.objects.exists())
        self.assertContains(response, 'Enter a valid phone number')


class LaureateIntroTests(TestCase):
    url = reverse('bihar_laureate')

    def test_first_visit_plays_animated_logo_and_sets_one_day_cookie(self):
        response = self.client.get(self.url)
        self.assertContains(response, 'id="lintro"')
        self.assertContains(response, 'The%20Bihar%20Laureate_Logo.mp4')
        cookie = response.cookies['laureate_intro_seen']
        self.assertEqual(cookie['max-age'], 60 * 60 * 24)

    def test_returning_visit_within_a_day_skips_it(self):
        self.client.get(self.url)
        response = self.client.get(self.url)
        self.assertNotContains(response, 'id="lintro"')
        self.assertNotContains(response, 'Laureate_Logo.mp4')
        self.assertNotIn('laureate_intro_seen', response.cookies)
