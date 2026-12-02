"""Rate limiting for form submissions and the admin login.

* Form views use the ``@ratelimit(scope, '10/h')`` decorator: it counts POST requests per visitor IP
  in a fixed time window and answers with a friendly 429 page once the limit is passed.
  Viewing pages (GET) is never limited.
* The admin login is protected by ``AdminLoginThrottleMiddleware`` together with the login signals in
  ``core.apps``: too many failed logins from one IP (for one username, or overall) lock that IP out
  of the admin login for a while — even the correct password is refused until the lockout ends.

Counters live in the ``ratelimit`` cache (a database table, so they are shared between gunicorn
workers and survive restarts). If that table is missing, checks fail open (requests are allowed and
a warning is logged) so a misconfiguration never takes the forms down.

The site runs behind Cloudflare → nginx → gunicorn, so the visitor's real IP is read from the headers
in ``settings.CLIENT_IP_HEADERS`` (Cloudflare's CF-Connecting-IP first).
"""
import logging
import time
from functools import wraps

from django.conf import settings
from django.core.cache import caches
from django.db import DatabaseError, transaction
from django.shortcuts import render
from django.urls import reverse

logger = logging.getLogger(__name__)

DEFAULT_IP_HEADERS = ('HTTP_CF_CONNECTING_IP', 'HTTP_X_REAL_IP', 'REMOTE_ADDR')
_UNITS = {'s': 1, 'm': 60, 'h': 3600, 'd': 86400}

# Admin login: lock out after this many failures in the window.
ADMIN_FAILS_PER_USER = (5, 15 * 60)    # 5 failures for one username from one IP → 15-minute lockout
ADMIN_FAILS_PER_IP = (20, 60 * 60)     # 20 failures from one IP (any usernames) → 1-hour lockout


def client_ip(request):
    """The visitor's IP, taking Cloudflare and nginx into account."""
    for header in getattr(settings, 'CLIENT_IP_HEADERS', DEFAULT_IP_HEADERS):
        value = request.META.get(header, '')
        if value:
            return value.split(',')[0].strip()[:64]
    return 'unknown'


def parse_rate(rate):
    """'10/h' → (10, 3600)."""
    count, unit = rate.split('/')
    return int(count), _UNITS[unit.strip()[0].lower()]


def _window(period):
    now = time.time()
    return int(now // period), period - int(now % period)


def _store():
    return caches['ratelimit']


def hit(key, limit, period):
    """Count one request for ``key``. Returns (allowed, seconds_until_reset)."""
    window, retry_after = _window(period)
    full_key = f'rl:{key}:{window}'
    try:
        with transaction.atomic():  # savepoint: a cache error can't break the request's own queries
            store = _store()
            store.add(full_key, 0, period)
            count = store.incr(full_key)
    except (DatabaseError, ValueError) as exc:
        logger.warning('Rate limit check skipped for %s: %s', key, exc)
        return True, 0
    return count <= limit, retry_after


def count(key, period):
    """Current count for ``key`` in this window (without adding to it)."""
    window, retry_after = _window(period)
    try:
        with transaction.atomic():
            return _store().get(f'rl:{key}:{window}', 0), retry_after
    except DatabaseError as exc:
        logger.warning('Rate limit lookup skipped for %s: %s', key, exc)
        return 0, 0


def reset(key, period):
    window, _ = _window(period)
    try:
        with transaction.atomic():
            _store().delete(f'rl:{key}:{window}')
    except DatabaseError:
        pass


def too_many_requests(request, retry_after, reason='form'):
    minutes = max(1, -(-retry_after // 60))  # round up
    response = render(request, '429.html', {'minutes': minutes, 'reason': reason}, status=429)
    response['Retry-After'] = str(retry_after)
    return response


def ratelimit(scope, rate, methods=('POST',)):
    """Limit ``methods`` requests to ``rate`` (e.g. '10/h') per visitor IP for this view."""
    limit, period = parse_rate(rate)

    def decorator(view):
        @wraps(view)
        def wrapped(request, *args, **kwargs):
            if getattr(settings, 'RATELIMIT_ENABLED', True) and request.method in methods:
                allowed, retry_after = hit(f'{scope}:{client_ip(request)}', limit, period)
                if not allowed:
                    logger.warning('Rate limit hit: %s from %s', scope, client_ip(request))
                    return too_many_requests(request, retry_after)
            return view(request, *args, **kwargs)
        return wrapped
    return decorator


# ---------- admin login protection ----------

def _admin_keys(request, username):
    ip = client_ip(request)
    username = (username or '').strip().lower()[:150]
    return f'adminfail:user:{ip}:{username}', f'adminfail:ip:{ip}'


def record_admin_login_failure(request, username):
    user_key, ip_key = _admin_keys(request, username)
    hit(user_key, ADMIN_FAILS_PER_USER[0], ADMIN_FAILS_PER_USER[1])
    hit(ip_key, ADMIN_FAILS_PER_IP[0], ADMIN_FAILS_PER_IP[1])


def clear_admin_login_failures(request, username):
    user_key, _ = _admin_keys(request, username)
    reset(user_key, ADMIN_FAILS_PER_USER[1])


def admin_login_blocked(request, username):
    """(blocked, seconds_until_unlock)."""
    user_key, ip_key = _admin_keys(request, username)
    for key, (limit, period) in ((user_key, ADMIN_FAILS_PER_USER), (ip_key, ADMIN_FAILS_PER_IP)):
        n, retry_after = count(key, period)
        if n >= limit:
            return True, retry_after
    return False, 0


class AdminLoginThrottleMiddleware:
    """Refuse admin login attempts from an IP that has failed too often."""

    def __init__(self, get_response):
        self.get_response = get_response
        self._login_path = None

    def __call__(self, request):
        if request.method == 'POST' and getattr(settings, 'RATELIMIT_ENABLED', True):
            if self._login_path is None:
                self._login_path = reverse('admin:login')
            if request.path == self._login_path:
                blocked, retry_after = admin_login_blocked(request, request.POST.get('username'))
                if blocked:
                    logger.warning('Admin login locked out for %s', client_ip(request))
                    return too_many_requests(request, retry_after, reason='admin')
        return self.get_response(request)
