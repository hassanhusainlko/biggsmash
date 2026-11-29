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
