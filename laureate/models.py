from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models

BIHAR_DISTRICTS = [
    'Araria', 'Arwal', 'Aurangabad', 'Banka', 'Begusarai', 'Bhagalpur',
    'Bhojpur', 'Buxar', 'Darbhanga', 'East Champaran', 'Gaya', 'Gopalganj',
    'Jamui', 'Jehanabad', 'Kaimur', 'Katihar', 'Khagaria', 'Kishanganj',
    'Lakhisarai', 'Madhepura', 'Madhubani', 'Munger', 'Muzaffarpur', 'Nalanda',
    'Nawada', 'Patna', 'Purnia', 'Rohtas', 'Saharsa', 'Samastipur', 'Saran',
    'Sheikhpura', 'Sheohar', 'Sitamarhi', 'Siwan', 'Supaul', 'Vaishali',
    'West Champaran',
]
DISTRICT_CHOICES = [(d, d) for d in BIHAR_DISTRICTS]


class Nomination(models.Model):
    THIRD_PARTY = 'third_party'
    SELF = 'self'
    MODE_CHOICES = [
        (THIRD_PARTY, 'Third-Party Nomination'),
        (SELF, 'Self-Nomination'),
    ]
    DISCIPLINE_CHOICES = [
        ('sporting', 'Sporting Grit'),
        ('innovation', 'Grassroots Innovation & Enterprise'),
        ('education', 'Education & Social Upliftment'),
        ('arts', 'Arts & Folk Heritage'),
        ('civic', 'Civic Courage & Stewardship'),
        ('other', 'Other'),
    ]
    GENDER_CHOICES = [
        ('female', 'Female'),
        ('male', 'Male'),
        ('other', 'Other'),
        ('undisclosed', 'Prefer not to say'),
    ]

    # Part A — Nomination type
    submission_mode = models.CharField('Submission mode', max_length=20, choices=MODE_CHOICES)
    discipline = models.CharField('Primary discipline', max_length=20, choices=DISCIPLINE_CHOICES)

    # Part B — Nominee profile
    nominee_name = models.CharField('Full name of nominee', max_length=150)
    nominee_age = models.PositiveSmallIntegerField('Age', validators=[MinValueValidator(1), MaxValueValidator(120)])
    nominee_gender = models.CharField('Gender', max_length=20, choices=GENDER_CHOICES)
    nominee_district = models.CharField('Home district (Bihar)', max_length=50, choices=DISTRICT_CHOICES)
    nominee_location = models.CharField('Village / Town / Current city', max_length=150)
    nominee_phone = models.CharField('Phone number', max_length=15)
    nominee_alt_contact = models.CharField('Alternate contact', max_length=100, blank=True)
    nominee_email = models.EmailField('Email address (if available)', blank=True)

    # Part C — The story & impact
    hardship = models.TextField('What seemed impossible in their journey?')
    breakthrough = models.TextField('What breakthrough or milestone did they achieve?')
    inspiration = models.TextField('Why will their story inspire the people of Bihar?')

    # Part D — Verification & supporting evidence
    supporting_links = models.TextField('Supporting links', help_text='One link per line.')
    proof_file = models.FileField('Proof document', upload_to='laureate/proofs/%Y/%m/', blank=True)
    reference_name = models.CharField('Reference name', max_length=150, blank=True)
    reference_designation = models.CharField('Reference designation', max_length=150, blank=True)
    reference_phone = models.CharField('Reference phone', max_length=15, blank=True)

    # Part E — Nominator details (third-party only)
    nominator_name = models.CharField('Your full name', max_length=150, blank=True)
    nominator_relationship = models.CharField('Relationship to nominee', max_length=100, blank=True)
    nominator_phone = models.CharField('Your phone', max_length=15, blank=True)
    nominator_email = models.EmailField('Your email', blank=True)
    declaration = models.BooleanField('Declaration accepted', default=False)

    submitted_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-submitted_at']

    def __str__(self):
        return f'{self.nominee_name} ({self.nominee_district}) - {self.get_discipline_display()}'

    @property
    def is_self_nomination(self):
        return self.submission_mode == self.SELF


class PartnerInquiry(models.Model):
    INTEREST_CHOICES = [
        ('title', 'Title Sponsor'),
        ('powered_by', 'Powered By'),
        ('associate', 'Associate Partner'),
    ]

    organization_name = models.CharField('Organization name', max_length=200)
    contact_person = models.CharField('Contact person', max_length=150)
    designation = models.CharField('Designation', max_length=150)
    work_email = models.EmailField('Work email')
    phone = models.CharField('Phone number', max_length=15)
    partnership_interest = models.CharField('Partnership interest', max_length=20, choices=INTEREST_CHOICES)
    submitted_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-submitted_at']
        verbose_name_plural = 'Partner inquiries'

    def __str__(self):
        return f'{self.organization_name} - {self.get_partnership_interest_display()}'
