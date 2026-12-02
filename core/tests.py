import os
import re
import tempfile

from django.test import TestCase, override_settings
from django.urls import reverse


class AssetVersionTests(TestCase):
    def test_css_and_js_links_carry_a_version(self):
        html = self.client.get(reverse('about')).content.decode()
        css = re.search(r'assets/style\.css\?v=([0-9a-f]{10})"', html)
        js = re.search(r'assets/main\.js\?v=([0-9a-f]{10})"', html)
        self.assertTrue(css and js)
        self.assertEqual(css.group(1), js.group(1))

    def test_version_changes_when_a_file_changes(self):
        with tempfile.TemporaryDirectory() as tmp:
            os.makedirs(os.path.join(tmp, 'assets'))
            css = os.path.join(tmp, 'assets', 'style.css')
            with open(css, 'w') as fh:
                fh.write('body{color:red}')
            with override_settings(STATICFILES_DIRS=[tmp]):
                from core.context_processors import asset_version
                first = asset_version(None)['asset_version']
                with open(css, 'w') as fh:
                    fh.write('body{color:blue}')
                os.utime(css, ns=(1, 1))  # force a different mtime
                second = asset_version(None)['asset_version']
        self.assertNotEqual(first, second)


class MobileValidatorTests(TestCase):
    def test_rule(self):
        from django.core.exceptions import ValidationError
        from core.validators import clean_mobile
        for good, expected in [('9876543210', '9876543210'), ('6000000000', '6000000000'), ('98765 43210', '9876543210'), ('7-012-345-678', '7012345678')]:
            self.assertEqual(clean_mobile(good), expected)
        for bad in ('98765432101', '987654321', '5876543210', '0987654321', '+919876543210', '98765abcde', 'abc'):
            with self.assertRaises(ValidationError, msg=bad):
                clean_mobile(bad)
        self.assertEqual(clean_mobile('', required=False), '')
        with self.assertRaises(ValidationError):
            clean_mobile('')


from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse as _reverse


class FormRateLimitTests(TestCase):
    CONTACT = {'name': 'Asha', 'contact': 'asha@example.org', 'message': 'Planning a launch event in Patna.'}

    def test_eleventh_submission_in_an_hour_is_refused(self):
        url = _reverse('contact')
        for i in range(10):
            self.assertEqual(self.client.post(url, self.CONTACT).status_code, 302, f'submission {i + 1}')
        response = self.client.post(url, self.CONTACT)
        self.assertEqual(response.status_code, 429)
        self.assertContains(response, 'Please try again', status_code=429)
        self.assertTrue(response.has_header('Retry-After'))

    def test_viewing_the_page_is_never_limited(self):
        url = _reverse('contact')
        for _ in range(11):
            self.client.post(url, self.CONTACT)
        self.assertEqual(self.client.get(url).status_code, 200)

    def test_limit_is_per_visitor_using_cloudflare_ip(self):
        url = _reverse('contact')
        for _ in range(11):
            self.client.post(url, self.CONTACT, HTTP_CF_CONNECTING_IP='203.0.113.7')
        self.assertEqual(self.client.post(url, self.CONTACT, HTTP_CF_CONNECTING_IP='203.0.113.7').status_code, 429)
        # a different visitor behind the same Cloudflare/nginx is not affected
        self.assertEqual(self.client.post(url, self.CONTACT, HTTP_CF_CONNECTING_IP='198.51.100.9').status_code, 302)

    def test_every_form_is_limited(self):
        for name in ('contact', 'laureate_nominate', 'laureate_partner', 'career_apply'):
            url = _reverse(name)
            for _ in range(10):
                self.client.post(url, {}, HTTP_CF_CONNECTING_IP=f'192.0.2.{len(name)}')
            self.assertEqual(self.client.post(url, {}, HTTP_CF_CONNECTING_IP=f'192.0.2.{len(name)}').status_code, 429, name)


class AdminLoginLockoutTests(TestCase):
    def setUp(self):
        get_user_model().objects.create_superuser('boss', 'boss@example.org', 'Correct-Horse-9')
        self.url = _reverse('admin:login')

    def login(self, password, **extra):
        return self.client.post(self.url, {'username': 'boss', 'password': password, 'next': '/admin/'}, **extra)

    def test_five_wrong_passwords_lock_out_even_the_right_one(self):
        for _ in range(5):
            self.assertEqual(self.login('wrong').status_code, 200)   # normal "incorrect password" page
        response = self.login('Correct-Horse-9')
        self.assertEqual(response.status_code, 429)
        self.assertContains(response, 'Login temporarily', status_code=429)

    def test_lockout_is_per_ip(self):
        for _ in range(5):
            self.login('wrong', HTTP_CF_CONNECTING_IP='203.0.113.50')
        self.assertEqual(self.login('Correct-Horse-9', HTTP_CF_CONNECTING_IP='198.51.100.1').status_code, 302)

    def test_successful_login_clears_earlier_failures(self):
        for _ in range(4):
            self.login('wrong')
        self.assertEqual(self.login('Correct-Horse-9').status_code, 302)
        self.client.logout()
        for _ in range(4):
            self.assertEqual(self.login('wrong').status_code, 200)   # counter started again


class HoneypotTests(TestCase):
    def test_bots_filling_hidden_field_get_success_but_nothing_saved(self):
        from career.models import JobApplication
        from laureate.models import Nomination, PartnerInquiry
        from laureate.tests import VALID

        r = self.client.post(_reverse('laureate_nominate'), {**VALID, 'website': 'http://spam.example'})
        self.assertEqual(r.status_code, 302)
        r = self.client.post(_reverse('laureate_partner'), {
            'organization_name': 'Spam Co', 'contact_person': 'Bot', 'designation': 'Bot', 'work_email': 'bot@example.org',
            'phone': '9876543210', 'partnership_interest': 'title', 'website': 'x'})
        self.assertEqual(r.status_code, 302)
        cv = SimpleUploadedFile('cv.pdf', b'%PDF-1.4', content_type='application/pdf')
        r = self.client.post(_reverse('career_apply'), {'name': 'Bot', 'mobile': '9876543210', 'resume': cv, 'website': 'x'})
        self.assertEqual(r.status_code, 302)
        self.assertEqual((Nomination.objects.count(), PartnerInquiry.objects.count(), JobApplication.objects.count()), (0, 0, 0))

    def test_hidden_field_is_on_every_form(self):
        for name in ('laureate_nominate', 'laureate_partner', 'career_apply', 'contact'):
            self.assertContains(self.client.get(_reverse(name)), 'name="website"', msg_prefix=name)


class RateLimitFailOpenTests(TestCase):
    @override_settings(CACHES={
        'default': {'BACKEND': 'django.core.cache.backends.locmem.LocMemCache'},
        'ratelimit': {'BACKEND': 'django.core.cache.backends.db.DatabaseCache', 'LOCATION': 'table_that_does_not_exist'},
    })
    def test_missing_counter_table_never_breaks_the_forms(self):
        data = {'name': 'Asha', 'contact': 'asha@example.org', 'message': 'Planning a launch event in Patna.'}
        with self.assertLogs('core.ratelimit', level='WARNING'):
            for _ in range(12):
                self.assertEqual(self.client.post(_reverse('contact'), data).status_code, 302)
