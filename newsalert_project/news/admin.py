# from django.contrib import admin
# from .models import LineUser

# admin.site.register(LineUser)


from django.contrib import admin
from .models import LineUser, NewsReport

@admin.register(LineUser)
class LineUserAdmin(admin.ModelAdmin):
    list_display = ['full_name', 'student_id', 'position', 'created_at']

@admin.register(NewsReport)
class NewsReportAdmin(admin.ModelAdmin):
    list_display = ['agency', 'incident_type', 'location', 'created_at']
    readonly_fields = ['image']  # ให้ดูรูปได้แบบ readonly
