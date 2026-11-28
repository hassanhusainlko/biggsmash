from django.shortcuts import render

# The logo intro plays only on a visitor's first visit to the home page.
INTRO_COOKIE = 'intro_seen'
INTRO_COOKIE_MAX_AGE = 60 * 60 * 24 * 365  # remember for one year


def home(request):
    show_intro = INTRO_COOKIE not in request.COOKIES
    response = render(request, 'home/index.html', {'show_intro': show_intro})
    if show_intro:
        response.set_cookie(
            INTRO_COOKIE,
            '1',
            max_age=INTRO_COOKIE_MAX_AGE,
            samesite='Lax',
            secure=request.is_secure(),
        )
    return response
