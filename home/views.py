from django.shortcuts import render

# The logo intro plays on a visitor's first visit to the home page, then not again for a day.
INTRO_COOKIE = 'intro_seen'
INTRO_COOKIE_MAX_AGE = 60 * 60 * 24 * 1  # one day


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
