from django.contrib import messages
from django.shortcuts import redirect, render
from django.urls import reverse

from core.ratelimit import ratelimit

from .forms import NominationForm, PartnerInquiryForm


# The animated Bihar Laureate logo plays on a visitor's first visit to the page, then not again for a day.
INTRO_COOKIE = 'laureate_intro_seen'
INTRO_COOKIE_MAX_AGE = 60 * 60 * 24 * 1  # one day


def index(request):
    show_intro = INTRO_COOKIE not in request.COOKIES
    response = render(request, 'laureate/index.html', {'show_intro': show_intro})
    if show_intro:
        response.set_cookie(
            INTRO_COOKIE,
            '1',
            max_age=INTRO_COOKIE_MAX_AGE,
            samesite='Lax',
            secure=request.is_secure(),
        )
    return response


@ratelimit('partner', '10/h')
def partner(request):
    if request.method == 'POST':
        form = PartnerInquiryForm(request.POST)
        if form.is_valid():
            if not form.is_spam:  # bots that fill the hidden field see success, but nothing is saved
                form.save()
            data = form.cleaned_data
            messages.success(
                request,
                f'Thank you, {data["contact_person"]}. Your request for the 2027 Partnership Deck '
                f'has been received — our partnerships team will email it to {data["work_email"]} shortly.',
            )
            return redirect(f"{reverse('laureate_partner')}#inquiry")
    else:
        form = PartnerInquiryForm()

    return render(request, 'laureate/partner.html', {'form': form})


@ratelimit('nominate', '10/h')
def nominate(request):
    if request.method == 'POST':
        form = NominationForm(request.POST, request.FILES)
        if form.is_valid():
            if not form.is_spam:  # bots that fill the hidden field see success, but nothing is saved
                form.save()
            messages.success(
                request,
                f'Thank you! The nomination for {form.cleaned_data["nominee_name"]} has been received. '
                'Every entry goes through independent ground verification — our team will '
                'reach out if we need more details.',
            )
            return redirect('laureate_nominate')
    else:
        form = NominationForm()

    return render(request, 'laureate/nominate.html', {'form': form})
