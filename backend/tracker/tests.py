import json
from django.contrib.auth.models import User
from django.test import TestCase
from .models import Entry, UserToken


class DevPulseApiTests(TestCase):
    def setUp(self):
        self.user_a = User.objects.create_user(username="alice", password="secret123")
        self.token_a = UserToken.objects.create(user=self.user_a)
        self.auth_a = {"HTTP_AUTHORIZATION": f"Bearer {self.token_a.key}"}

        self.user_b = User.objects.create_user(username="bob", password="secret456")
        self.token_b = UserToken.objects.create(user=self.user_b)
        self.auth_b = {"HTTP_AUTHORIZATION": f"Bearer {self.token_b.key}"}

    def test_login_returns_token(self):
        res = self.client.post(
            "/api/login/",
            data=json.dumps({"username": "alice", "password": "secret123"}),
            content_type="application/json",
        )
        self.assertEqual(res.status_code, 200)
        body = res.json()
        self.assertEqual(body["token"], self.token_a.key)
        self.assertEqual(body["username"], "alice")

    def test_login_rejects_bad_password(self):
        res = self.client.post(
            "/api/login/",
            data=json.dumps({"username": "alice", "password": "wrong"}),
            content_type="application/json",
        )
        self.assertEqual(res.status_code, 401)

    def test_unauthenticated_request_is_blocked(self):
        res = self.client.get("/api/entries/")
        self.assertEqual(res.status_code, 401)

    def test_create_list_and_filter_entries(self):
        self.client.post(
            "/api/entries/",
            data=json.dumps({"title": "Learn Rust", "category": "Rust"}),
            content_type="application/json",
            **self.auth_a,
        )
        self.client.post(
            "/api/entries/",
            data=json.dumps({"title": "Build Django API", "category": "Python"}),
            content_type="application/json",
            **self.auth_a,
        )

        # List all
        res_all = self.client.get("/api/entries/", **self.auth_a)
        self.assertEqual(res_all.status_code, 200)
        self.assertEqual(len(res_all.json()["entries"]), 2)

        # Filter case-insensitively by category
        res_filtered = self.client.get("/api/entries/?category=rust", **self.auth_a)
        entries = res_filtered.json()["entries"]
        self.assertEqual(len(entries), 1)
        self.assertEqual(entries[0]["title"], "Learn Rust")

    def test_patch_and_delete_entry(self):
        entry = Entry.objects.create(user=self.user_a, title="Draft", category="General")

        # PATCH title only (preserves category)
        res_patch = self.client.patch(
            f"/api/entries/{entry.id}/",
            data=json.dumps({"title": "Final Title"}),
            content_type="application/json",
            **self.auth_a,
        )
        self.assertEqual(res_patch.status_code, 200)
        self.assertEqual(res_patch.json()["title"], "Final Title")
        self.assertEqual(res_patch.json()["category"], "General")

        # DELETE
        res_del = self.client.delete(f"/api/entries/{entry.id}/", **self.auth_a)
        self.assertEqual(res_del.status_code, 200)
        self.assertFalse(Entry.objects.filter(id=entry.id).exists())

    def test_user_cannot_modify_another_users_entry(self):
        entry_a = Entry.objects.create(user=self.user_a, title="Alice Secret", category="Private")

        res = self.client.delete(f"/api/entries/{entry_a.id}/", **self.auth_b)
        self.assertEqual(res.status_code, 404)
        self.assertTrue(Entry.objects.filter(id=entry_a.id).exists())

        def test_rust_stats_endpoint(self):
            Entry.objects.create(user=self.user_a, title="Hello Rust World", category="Rust")
        Entry.objects.create(user=self.user_a, title="Django PyO3", category="Rust")
        Entry.objects.create(user=self.user_a, title="TypeScript", category="Frontend")

        res = self.client.get("/api/stats/", **self.auth_a)
        self.assertEqual(res.status_code, 200)
        data = res.json()

        self.assertEqual(data["total_entries"], 3)
        self.assertEqual(data["total_words"], 6)
        self.assertEqual(data["by_category"], {"Rust": 2, "Frontend": 1})

    def test_rust_bulk_csv_import_endpoint(self):
        csv_payload = (
            "title,category\n"
            "Build PyO3 extension,Rust\n"
            "Default category task\n"
            "# Ignored comment\n"
        )
        res = self.client.post(
            "/api/import/",
            data=json.dumps({"csv": csv_payload}),
            content_type="application/json",
            **self.auth_a,
        )
        self.assertEqual(res.status_code, 201)
        self.assertEqual(res.json()["imported"], 2)

        entries = list(Entry.objects.filter(user=self.user_a).values_list("title", "category"))
        self.assertIn(("Build PyO3 extension", "Rust"), entries)
        self.assertIn(("Default category task", "Imported"), entries)
