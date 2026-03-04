from django.shortcuts import render
from rest_framework.decorators import api_view, parser_classes
from rest_framework.response import Response
import requests
from rest_framework import status
from django.shortcuts import redirect
from django.conf import settings
from django.http import JsonResponse
from .models import LineUser

from rest_framework.parsers import MultiPartParser, FormParser
from .models import NewsReport

import uuid
import os
from django.core.files.base import ContentFile

from .serializers import NewsReportSerializer

import secrets

from urllib.parse import quote_plus

@api_view(['POST'])
def webhook(request):
    try:
        print("📦 Webhook raw body:", request.body)
        print("🧾 Webhook parsed data:", request.data)

        events = request.data.get('events')
        if not events:
            print("❌ No 'events' found in request.")
            return Response({"error": "No events field"}, status=status.HTTP_400_BAD_REQUEST)

        for event in events:
            user_id = event['source']['userId']
            print("👉 USER_ID:", user_id)

        return Response({"message": "Received"}, status=status.HTTP_200_OK)
    except Exception as e:
        print("❌ Exception in webhook:", e)
        return Response({"error": "Exception occurred"}, status=status.HTTP_400_BAD_REQUEST)


CHANNEL_ACCESS_TOKEN = 'ROZ6vFO53SZ7sJd6ZhxUA6FGAdStQoy4B6/SBkwWMBAGnIFEQ4/fF5KjzHDcaR5jpDi/pF7VWFnIcqfOD120IZft1QIA/I5XP25SHccbhOvSiReit5Nnd6DIR6if38p3IWKfXXUdiuSE2c1UAdDI5QdB04t89/1O/w1cDnyilFU='

#----------------LINE SIGNUP-------------------#

# LINE Login config
LINE_CLIENT_ID = "2007671792"
LINE_CLIENT_SECRET = "1aa744527811f849949e46482cf8392b"
REDIRECT_URI = "http://109.123.235.200:8000/api/line_callback/"
# FRONTEND_LOGIN_URL = "http://localhost:3000/login"  # ปลายทางหลังล็อกอินสำเร็จ

# setup on server terminal
# export LINE_CLIENT_ID=2007671792
# export LINE_CLIENT_SECRET=1aa744527811f849949e46482cf8392b
# export LINE_REDIRECT_URI=http://109.123.235.200:8000/api/line_callback/


def line_signup(request):
    login_url = (
        "https://access.line.me/oauth2/v2.1/authorize"
        f"?response_type=code&client_id={LINE_CLIENT_ID}"
        f"&redirect_uri={REDIRECT_URI}"
        "&state=12345abcde&scope=profile%20openid"
    )
    return redirect(login_url)


def line_callback(request):
    code = request.GET.get("code")

    # 1. ขอ access token
    token_url = "https://api.line.me/oauth2/v2.1/token"
    headers = {"Content-Type": "application/x-www-form-urlencoded"}
    data = {
        "grant_type": "authorization_code",
        "code": code,
        "redirect_uri": REDIRECT_URI,
        "client_id": LINE_CLIENT_ID,
        "client_secret": LINE_CLIENT_SECRET,
    }
    token_res = requests.post(token_url, headers=headers, data=data).json()
    access_token = token_res.get("access_token")

    # 2. ขอ profile
    profile_res = requests.get(
        "https://api.line.me/v2/profile",
        headers={"Authorization": f"Bearer {access_token}"}
    ).json()

    # ดึงข้อมูล user
    user_id = profile_res.get("userId")
    display_name = profile_res.get("displayName")

    # 👉 ตรงนี้คุณสามารถ save ลง DB ได้เลย
    print("LINE USER:", user_id, display_name)

    user_id = profile_res.get("userId")
    display_name = profile_res.get("displayName")

    # สร้างหรือดึง user
    user, created = LineUser.objects.get_or_create(
        user_id=user_id,
        defaults={"display_name": display_name}
    )

    # ถ้ายังไม่กรอกข้อมูลเพิ่ม → redirect ไปกรอกฟอร์ม
    if not user.full_name or not user.student_id:
        request.session['line_user_id'] = user.user_id  # เก็บใน session
        return redirect('/api/complete-profile/')

    # ถ้ากรอกครบแล้ว ส่งกลับ JSON หรือหน้า Dashboard ได้เลย
    return JsonResponse({"userId": user_id, "name": display_name})


def complete_profile(request):
    user_id = request.session.get('line_user_id')
    if not user_id:
        return redirect('/line_signup/')

    user = LineUser.objects.get(user_id=user_id)

    if request.method == 'POST':
        user.rank = request.POST.get('rank')
        user.full_name = request.POST.get('full_name')
        user.student_id = request.POST.get('student_id') or None
        user.position = request.POST.get('position')
        user.save()
        return JsonResponse({"message": "Saved successfully", "name": user.full_name})

    return render(request, 'complete_profile.html')


#----------------LINE LOGIN-------------------#

# ใช้ callback แยกคนละตัว เพื่อไม่ชนกับ flow signup เดิม
LINE_LOGIN_REDIRECT_URI = "http://109.123.235.200:8000/api/line_callback_login/"
FRONTEND_LOGIN_URL = "http://109.123.235.200:3000/login"
FRONTEND_SIGNUP_URL = "http://109.123.235.200:3000/signup"

@api_view(['GET'])
def line_login(request):
    """
    เริ่มต้นกระบวนการ Login ด้วย LINE (ไม่สร้าง/บันทึก user ใหม่)
    """
    # ป้องกัน CSRF ด้วย state (อย่าใช้คงที่)
    state = secrets.token_urlsafe(16)
    request.session['line_login_state'] = state

    login_url = (
        "https://access.line.me/oauth2/v2.1/authorize"
        f"?response_type=code"
        f"&client_id={LINE_CLIENT_ID}"
        f"&redirect_uri={quote_plus(LINE_LOGIN_REDIRECT_URI)}"
        f"&state={state}"
        f"&scope={quote_plus('profile openid')}"
    )
    return redirect(login_url)


@api_view(['GET'])
def line_callback_login(request):
    """
    รับ callback จาก LINE เฉพาะกรณี 'Login':
    - ถ้า user มีอยู่แล้วใน DB -> ให้ล็อกอินสำเร็จ (เซ็ต session/ส่ง JSON กลับ)
    - ถ้าไม่มี -> บอกให้ไป signup ก่อน (HTTP 403 + reason)
    """
    # 1) กรณี LINE ส่ง error กลับมา
    if request.GET.get('error'):
        return JsonResponse({
            "ok": False,
            "error": request.GET.get('error'),
            "error_description": request.GET.get('error_description'),
        }, status=400)

    # 2) ตรวจสอบ state
    state = request.GET.get('state')
    if not state or state != request.session.get('line_login_state'):
        return JsonResponse({"ok": False, "error": "Invalid state"}, status=400)

    # 3) ต้องมี code
    code = request.GET.get("code")
    if not code:
        return JsonResponse({"ok": False, "error": "Missing code"}, status=400)

    # 4) แลก token
    token_url = "https://api.line.me/oauth2/v2.1/token"
    headers = {"Content-Type": "application/x-www-form-urlencoded"}
    data = {
        "grant_type": "authorization_code",
        "code": code,
        "redirect_uri": LINE_LOGIN_REDIRECT_URI,  # ต้องตรงกับที่ใช้ตอน authorize
        "client_id": LINE_CLIENT_ID,
        "client_secret": LINE_CLIENT_SECRET,
    }
    token_res = requests.post(token_url, headers=headers, data=data)
    token_json = token_res.json()
    access_token = token_json.get("access_token")
    if not access_token:
        return JsonResponse({"ok": False, "error": "Token exchange failed", "detail": token_json}, status=400)

    # 5) ขอโปรไฟล์เพื่อเอา userId
    profile_res = requests.get(
        "https://api.line.me/v2/profile",
        headers={"Authorization": f"Bearer {access_token}"}
    ).json()

    user_id = profile_res.get("userId")
    display_name = profile_res.get("displayName")

    if not user_id:
        return JsonResponse({"ok": False, "error": "Missing userId from LINE profile"}, status=400)

    # 6) เช็คว่ามี user นี้ในระบบแล้วหรือยัง (ไม่สร้างใหม่ใน flow login)
    try:
        user = LineUser.objects.get(user_id=user_id)
    except LineUser.DoesNotExist:
        # ยังไม่เคย signup
        # return JsonResponse({
        #     "ok": False,
        #     "need_signup": True,
        #     "message": "Please sign up first.",
        #     "signup_url": "/api/line_signup/"
        # }, status=403)

        # ยังไม่เคยสมัคร → ส่งกลับ frontend พร้อม flag
        return redirect(f"{FRONTEND_SIGNUP_URL}?need_signup=1")

    # 7) ผ่าน -> ถือว่าล็อกอินสำเร็จ (ตัวอย่างใช้ session)
    request.session['auth_user_id'] = user.user_id
    request.session['auth_display_name'] = user.display_name or display_name

    # return JsonResponse({
    #     "ok": True,
    #     "userId": user.user_id,
    #     "name": user.display_name or display_name
    # })
    return redirect(f"{FRONTEND_LOGIN_URL}?login=ok")


@api_view(['GET'])
def me(request):
    uid = request.session.get('auth_user_id')
    if not uid:
        return JsonResponse({"authenticated": False, "reason": "expired_or_not_logged_in"}, status=401)
    u = LineUser.objects.get(user_id=uid)
    return JsonResponse({
        "authenticated": True,
        "userId": u.user_id,
        "name": u.full_name or u.display_name,
        "rank": u.rank,
        "student_id": u.student_id,
        "position": u.position,
    })


@api_view(['POST'])
def logout_view(request):
    request.session.flush()
    return JsonResponse({"ok": True})


#--------------News Report-------------#

@api_view(['POST'])
@parser_classes([MultiPartParser, FormParser])
def send_news(request):
    if request.method != 'POST':
        return Response({'detail': 'Method not allowed'}, status=405)
    agency = request.data.get("agency")
    incident_type = request.data.get("incident_type")
    location = request.data.get("location")
    detail = request.data.get("detail")
    image = request.FILES.get("image")

    # ✅ เปลี่ยนชื่อไฟล์ให้ clean (เช่น fire_<uuid>.jpg)
    renamed_image = None
    if image:
        ext = os.path.splitext(image.name)[1]  # เช่น ".png"
        clean_filename = f"{incident_type}_{uuid.uuid4().hex}{ext}".replace(" ", "_")
        renamed_image = ContentFile(image.read(), name=clean_filename)

    # สร้าง record
    report = NewsReport.objects.create(
        agency=agency,
        incident_type=incident_type,
        location=location,
        detail=detail,
        image=renamed_image
    )

    # ข้อความหลัก
    message_text = f"📢 แจ้งเหตุจาก {agency}\nประเภท: {incident_type}\nสถานที่: {location}\nรายละเอียด: {detail}"

    # เตรียม URL รูป
    image_url = request.build_absolute_uri(report.image.url) if report.image else None

    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {CHANNEL_ACCESS_TOKEN}"
    }

    success_count, fail_count = 0, 0

    for user in LineUser.objects.all():
        # ส่งเป็น text + link แทน ถ้ายังใช้ https ไม่ได้
        messages = [{"type": "text", "text": message_text}]
        if image_url:
            messages.append({
                "type": "text",
                "text": f"📷 ดูรูปภาพประกอบ:\n{image_url}"
            })

        body = {
            "to": user.user_id,
            "messages": messages
        }

        res = requests.post("https://api.line.me/v2/bot/message/push", headers=headers, json=body)
        if res.status_code == 200:
            success_count += 1
        else:
            fail_count += 1

    return Response({
        "message": f"ส่งสำเร็จ {success_count} คน / ล้มเหลว {fail_count} คน",
        "image_url": image_url
    })


#------------News Feed--------------#

@api_view(['GET'])
def get_news_feed(request):
    reports = NewsReport.objects.order_by('-created_at')  # เรียงจากใหม่ → เก่า
    serializer = NewsReportSerializer(reports, many=True, context={'request': request})
    return Response(serializer.data)
