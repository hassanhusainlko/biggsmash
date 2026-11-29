from django.test import TestCase
from django.urls import reverse

from .views import INTRO_COOKIE


class HomeIntroTests(TestCase):
    def test_first_visit_shows_intro_and_sets_cookie(self):
        response = self.client.get(reverse('home'))
        self.assertContains(response, 'id="intro"')
        self.assertContains(response, 'Biggsmash_LOGO.mp4')
        cookie = response.cookies[INTRO_COOKIE]
        self.assertEqual(cookie.value, '1')
        self.assertEqual(cookie['max-age'], 60 * 60 * 24)  # one day

    def test_returning_visit_skips_intro(self):
        self.client.get(reverse('home'))  # first visit sets the cookie
        response = self.client.get(reverse('home'))
        self.assertNotContains(response, 'id="intro"')
        self.assertNotContains(response, 'Biggsmash_LOGO.mp4')
        self.assertNotIn(INTRO_COOKIE, response.cookies)  # not re-set on every visit
        self.assertContains(response, 'class="hero2"')
        self.assertContains(response, 'id="laureatePop"')  # popup still offered
