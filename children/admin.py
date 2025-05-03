from django.contrib import admin
from .models import Child

class ChildAdmin(admin.ModelAdmin):
    list_display = ('name', 'age', 'gender', 'parent', 'created_at')
    list_filter = ('gender', 'age')
    search_fields = ('name', 'parent__user__email')

admin.site.register(Child, ChildAdmin)
