from django.contrib import admin

from .models import Nomination, PartnerInquiry


@admin.register(Nomination)
class NominationAdmin(admin.ModelAdmin):
    list_display = ('nominee_name', 'nominee_district', 'discipline', 'submission_mode', 'nominee_phone', 'submitted_at')
    list_filter = ('discipline', 'submission_mode', 'nominee_district', 'nominee_gender', 'submitted_at')
    search_fields = ('nominee_name', 'nominee_location', 'nominee_phone', 'nominator_name', 'hardship', 'breakthrough')
    readonly_fields = ('submitted_at',)
    ordering = ('-submitted_at',)
    fieldsets = (
        ('Part A — Nomination type', {'fields': ('submission_mode', 'discipline')}),
        ('Part B — Nominee profile', {'fields': (
            'nominee_name', ('nominee_age', 'nominee_gender'), 'nominee_district', 'nominee_location',
            ('nominee_phone', 'nominee_alt_contact'), 'nominee_email')}),
        ('Part C — The story & impact', {'fields': ('hardship', 'breakthrough', 'inspiration')}),
        ('Part D — Verification & evidence', {'fields': (
            'supporting_links', 'proof_file', ('reference_name', 'reference_designation', 'reference_phone'))}),
        ('Part E — Nominator', {'fields': (
            'nominator_name', 'nominator_relationship', ('nominator_phone', 'nominator_email'), 'declaration', 'submitted_at')}),
    )


@admin.register(PartnerInquiry)
class PartnerInquiryAdmin(admin.ModelAdmin):
    list_display = ('organization_name', 'contact_person', 'designation', 'partnership_interest', 'work_email', 'phone', 'submitted_at')
    list_filter = ('partnership_interest', 'submitted_at')
    search_fields = ('organization_name', 'contact_person', 'work_email', 'phone')
    readonly_fields = ('submitted_at',)
