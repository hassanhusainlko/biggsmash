from django.contrib import admin

from .models import ContactEnquiry


@admin.register(ContactEnquiry)
class ContactEnquiryAdmin(admin.ModelAdmin):
    list_display = ('name', 'email', 'phone', 'visitor_type', 'submitted_at', 'handled')
    list_filter = ('handled', 'visitor_type', 'submitted_at')
    list_editable = ('handled',)
    search_fields = ('name', 'email', 'phone', 'message')
    readonly_fields = ('submitted_at',)
    ordering = ('-submitted_at',)
