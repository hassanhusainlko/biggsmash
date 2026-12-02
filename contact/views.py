from django.contrib import messages
from django.shortcuts import redirect, render
from django.urls import reverse

from core.ratelimit import ratelimit

from .forms import ContactForm


@ratelimit('contact', '10/h')
def contact(request):
    if request.method == 'POST':
        form = ContactForm(request.POST)
        if form.is_valid():
            # Bots that fill the hidden honeypot field get the same success page, but nothing is saved.
            if not form.is_spam:
                form.save()
            messages.success(
                request,
                f'Thank you, {form.cleaned_data["name"]}! Your message has reached our team — '
                'we will get back to you soon.',
            )
            return redirect(f"{reverse('contact')}#enquiry")
    else:
        form = ContactForm()

    return render(request, 'contact/index.html', {'form': form})
