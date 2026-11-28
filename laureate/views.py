from django.contrib import messages
from django.shortcuts import redirect, render
from django.urls import reverse

from .forms import NominationForm, PartnerInquiryForm


def index(request):
    return render(request, 'laureate/index.html')


def partner(request):
    if request.method == 'POST':
        form = PartnerInquiryForm(request.POST)
        if form.is_valid():
            inquiry = form.save()
            messages.success(
                request,
                f'Thank you, {inquiry.contact_person}. Your request for the 2027 Partnership Deck '
                f'has been received — our partnerships team will email it to {inquiry.work_email} shortly.',
            )
            return redirect(f"{reverse('laureate_partner')}#inquiry")
    else:
        form = PartnerInquiryForm()

    return render(request, 'laureate/partner.html', {'form': form})


def nominate(request):
    if request.method == 'POST':
        form = NominationForm(request.POST, request.FILES)
        if form.is_valid():
            nomination = form.save()
            messages.success(
                request,
                f'Thank you! The nomination for {nomination.nominee_name} has been received. '
                'Every entry goes through independent ground verification — our team will '
                'reach out if we need more details.',
            )
            return redirect('laureate_nominate')
    else:
        form = NominationForm()

    return render(request, 'laureate/nominate.html', {'form': form})
