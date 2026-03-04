# news/serializers.py
from rest_framework import serializers
from .models import NewsReport

class NewsReportSerializer(serializers.ModelSerializer):
    image_url = serializers.SerializerMethodField()

    class Meta:
        model = NewsReport
        fields = ['id', 'agency', 'incident_type', 'location', 'detail', 'created_at', 'image_url']

    def get_image_url(self, obj):
        request = self.context.get('request')
        if obj.image:
            return request.build_absolute_uri(obj.image.url)
        return None
