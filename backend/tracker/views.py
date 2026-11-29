import json
from functools import wraps
from django.contrib.auth import authenticate
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, render
from django.views.decorators.csrf import csrf_exempt
from .models import Entry, UserToken
from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
import pulse_engine  # <-- Your native Rust extension!


def token_required(view_func):
    @wraps(view_func)
    def wrapped(request, *args, **kwargs):
        auth_header = request.headers.get("Authorization", "")
        if not auth_header.startswith("Bearer "):
            return JsonResponse({"error": "Missing Bearer token"}, status=401)

        token_key = auth_header.removeprefix("Bearer ").strip()
        try:
            token = UserToken.objects.select_related("user").get(key=token_key)
            request.user = token.user
        except UserToken.DoesNotExist:
            return JsonResponse({"error": "Invalid token"}, status=401)

        return view_func(request, *args, **kwargs)
    return wrapped

def index(request):
    return render(request, "index.html")

@csrf_exempt
def api_login(request):
    if request.method != "POST":
        return JsonResponse({"error": "POST required"}, status=405)

    data = json.loads(request.body)
    user = authenticate(
        username=data.get("username", ""),
        password=data.get("password", ""),
    )
    if user is None:
        return JsonResponse({"error": "Invalid credentials"}, status=401)

    token, _ = UserToken.objects.get_or_create(user=user)
    return JsonResponse({"token": token.key, "username": user.username})

@csrf_exempt
@token_required
def api_entries(request):
    if request.method == "GET":
        qs = Entry.objects.filter(user=request.user).order_by("-created_at")
        category = request.GET.get("category")
        if category:
            qs = qs.filter(category__iexact=category)
        return JsonResponse({"entries": [e.to_dict() for e in qs]})

    if request.method == "POST":
        data = json.loads(request.body)
        entry = Entry.objects.create(
            user=request.user,
            title=data.get("title", "Untitled"),
            category=data.get("category", "General"),
        )
        notify_user(request.user.id, "created", entry.id)
        return JsonResponse(entry.to_dict(), status=201)

@csrf_exempt
@token_required
def api_entry_detail(request, entry_id):
    entry = get_object_or_404(Entry, id=entry_id, user=request.user)

    if request.method == "PATCH":
        data = json.loads(request.body)
        if "title" in data and data["title"].strip():
            entry.title = data["title"].strip()
        if "category" in data and data["category"].strip():
            entry.category = data["category"].strip()
        entry.save()
        notify_user(request.user.id, "updated", entry.id)
        return JsonResponse(entry.to_dict())

    if request.method == "DELETE":
        entry.delete()
        notify_user(request.user.id, "deleted", entry_id)
        return JsonResponse({"deleted": entry_id})

    return JsonResponse({"error": "Method not allowed"}, status=405)

def notify_user(user_id, action, entry_id=None):
    channel_layer = get_channel_layer()
    async_to_sync(channel_layer.group_send)(
        f"user_{user_id}",
        {
            "type": "entry_changed",
            "action": action,
            "entry_id": entry_id,
        },
    )

@token_required
def api_stats(request):
    if request.method != "GET":
        return JsonResponse({"error": "GET required"}, status=405)

    qs = Entry.objects.filter(user=request.user).values_list("title", "category")
    titles = [row[0] for row in qs]
    categories = [row[1] for row in qs]

    # Executed at native machine speed in Rust!
    stats = pulse_engine.compute_stats(titles, categories)
    return JsonResponse(stats)

@csrf_exempt
@token_required
def api_import(request):
    if request.method != "POST":
        return JsonResponse({"error": "POST required"}, status=405)

    data = json.loads(request.body)
    raw_csv = data.get("csv", "")

    # 1. Parse raw CSV text in native Rust (via PyO3)
    parsed_rows = pulse_engine.parse_bulk_csv(raw_csv)
    if not parsed_rows:
        return JsonResponse({"imported": 0})

    # 2. Insert all rows in a single SQL query
    entries = [
        Entry(user=request.user, title=title, category=category)
        for title, category in parsed_rows
    ]
    Entry.objects.bulk_create(entries)

    # 3. Broadcast 1 WebSocket refresh to all open browser tabs
    notify_user(request.user.id, "bulk_imported")
    return JsonResponse({"imported": len(entries)}, status=201)
