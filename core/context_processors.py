import hashlib
import os

from django.conf import settings

# The site's main CSS/JS keep the same file names, so browsers keep serving old copies after a deploy.
# Appending ?v=<fingerprint> to their URLs makes browsers fetch the new file whenever its contents change.
_ASSETS = ('assets/style.css', 'assets/main.js')
_cache = {'key': None, 'version': ''}


def _asset_paths():
    for directory in settings.STATICFILES_DIRS:
        for name in _ASSETS:
            path = os.path.join(directory, name)
            if os.path.exists(path):
                yield path


def asset_version(request):
    paths = list(_asset_paths())
    key = tuple((p, os.stat(p).st_mtime_ns, os.stat(p).st_size) for p in paths)
    if key != _cache['key']:
        digest = hashlib.sha256()
        for path in paths:
            with open(path, 'rb') as fh:
                digest.update(fh.read())
        _cache.update(key=key, version=digest.hexdigest()[:10])
    return {'asset_version': _cache['version']}
