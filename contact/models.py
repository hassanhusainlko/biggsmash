from django.db import models


class ContactEnquiry(models.Model):
    VISITOR_TYPES = [
        ('individual', 'Individual'),
        ('business', 'Business'),
        ('government', 'Government'),
    ]

    name = models.CharField(max_length=100)
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=15, blank=True)
    visitor_type = models.CharField('I am a', max_length=20, choices=VISITOR_TYPES, blank=True)
    message = models.TextField('What are you planning?')
    handled = models.BooleanField(default=False, help_text='Tick once someone has replied.')
    submitted_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-submitted_at']
        verbose_name_plural = 'Contact enquiries'

    def __str__(self):
        return f'{self.name} ({self.email or self.phone})'

    @property
    def contact(self):
        return self.email or self.phone
