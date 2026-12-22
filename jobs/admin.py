from django.contrib import admin
from .models import Job, Proposal
# Register your models here.


@admin.register(Job)
class Jobadmin(admin.ModelAdmin):
    list_display = ('title', 'client', 'status', 'budget')
    list_filter = ('status',)
    search_fields = ('title', 'description', 'client__username')



@admin.register(Proposal)
class Proposaladmin(admin.ModelAdmin):
    list_display = ('job', 'freelancer', 'status', 'created_at')
    list_filter = ('status',)
    search_fields = ('freelancer', 'status',)