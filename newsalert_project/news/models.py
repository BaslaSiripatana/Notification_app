from django.db import models

class LineUser(models.Model):
    user_id = models.CharField(max_length=100, unique=True)
    display_name = models.CharField(max_length=100, blank=True, null=True)
    rank = models.CharField(max_length=30, blank=True, null=True)  # ยศ
    full_name = models.CharField(max_length=100, blank=True, null=True)
    student_id = models.CharField(max_length=30, blank=True, null=True)
    position = models.CharField(max_length=50, blank=True, null=True)  # ตำแหน่ง
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.full_name or self.display_name or self.user_id
    

#-------------News Report-----------#
class NewsReport(models.Model):
    AGENCY_CHOICES = [
        ('กองช่าง', 'กองช่าง'),
        ('กองการศึกษา', 'กองการศึกษา'),
        ('ป้องกันฯ', 'ฝ่ายป้องกันและบรรเทาสาธารณภัย'),
        # เพิ่มตามที่มีจริง
    ]

    TYPE_CHOICES = [
        ('ไฟไหม้', 'ไฟไหม้'),
        ('น้ำรั่ว', 'น้ำรั่ว'),
        ('ไฟรั่ว', 'ไฟรั่ว'),
        ('สัตว์เลื้อยคลาน', 'สัตว์เลื้อยคลาน'),
        ('อื่นๆ', 'อื่นๆ'),
    ]

    LOCATION_CHOICES = [
        ('อาคารเรียน 1', 'อาคารเรียน 1'),
        ('อาคารเรียน 2', 'อาคารเรียน 2'),
        ('โรงอาหาร', 'โรงอาหาร'),
        ('หอพัก', 'หอพัก'),
        ('อื่นๆ', 'อื่นๆ'),
    ]

    agency = models.CharField(max_length=100, choices=AGENCY_CHOICES)
    incident_type = models.CharField(max_length=100, choices=TYPE_CHOICES)
    location = models.CharField(max_length=100, choices=LOCATION_CHOICES)
    detail = models.TextField()
    image = models.ImageField(upload_to='news_images/', blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"[{self.agency}] {self.incident_type} - {self.location}"






