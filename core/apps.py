from django.apps import AppConfig


class CoreConfig(AppConfig):
    name = 'core'

    def ready(self):
        from django.contrib.auth.signals import user_logged_in, user_login_failed
        from django.urls import reverse

        from .ratelimit import clear_admin_login_failures, record_admin_login_failure

        def on_login_failed(sender, credentials, request=None, **kwargs):
            if request is not None and request.path == reverse('admin:login'):
                record_admin_login_failure(request, credentials.get('username'))

        def on_logged_in(sender, request, user, **kwargs):
            if request is not None:
                clear_admin_login_failures(request, user.get_username())

        user_login_failed.connect(on_login_failed, dispatch_uid='core.admin_login_failed')
        user_logged_in.connect(on_logged_in, dispatch_uid='core.admin_logged_in')
