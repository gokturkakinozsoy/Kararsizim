from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.db import IntegrityError
from django.test import TestCase, override_settings
from django.urls import reverse

from .models import Choice, Poll, VoteRecord

User = get_user_model()


class PollModelTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="deniz",
            email="deniz@example.com",
            password="StrongPassword123!",
        )
        self.poll = Poll.objects.create(
            author=self.user,
            question="Bugün sinemaya mı gitsem yoksa restorana mı?",
        )
        self.choice1 = Choice.objects.create(poll=self.poll, text="Sinema")
        self.choice2 = Choice.objects.create(poll=self.poll, text="Restoran")

    def test_poll_total_votes(self):
        self.choice1.votes = 3
        self.choice1.save()
        self.choice2.votes = 5
        self.choice2.save()
        self.assertEqual(self.poll.total_votes, 8)

    def test_user_cannot_vote_twice_on_same_poll(self):
        VoteRecord.objects.create(
            poll=self.poll,
            choice=self.choice1,
            user=self.user,
        )
        with self.assertRaises(IntegrityError):
            VoteRecord.objects.create(
                poll=self.poll,
                choice=self.choice2,
                user=self.user,
            )

    def test_guest_session_cannot_vote_twice_on_same_poll(self):
        VoteRecord.objects.create(
            poll=self.poll,
            choice=self.choice1,
            session_key="guest-session-abc",
        )
        with self.assertRaises(IntegrityError):
            VoteRecord.objects.create(
                poll=self.poll,
                choice=self.choice2,
                session_key="guest-session-abc",
            )


class AuthenticationTests(TestCase):
    def setUp(self):
        self.password = "GucluParola123!"
        self.user = User.objects.create_user(
            username="ada_yilmaz",
            email="ada@example.com",
            password=self.password,
        )

    def test_register_creates_user_logs_in_and_hides_email(self):
        response = self.client.post(
            reverse("polls:register"),
            {
                "username": "kerem",
                "email": "Kerem@Example.COM",
                "password1": "YeniParola123!",
                "password2": "YeniParola123!",
            },
            follow=True,
        )
        self.assertEqual(response.status_code, 200)
        created = User.objects.get(username="kerem")
        self.assertEqual(created.email, "kerem@example.com")
        self.assertTrue(response.context["user"].is_authenticated)
        self.assertContains(response, "@kerem")
        self.assertNotContains(response, "kerem@example.com")

    def test_register_rejects_duplicate_username_and_email(self):
        response = self.client.post(
            reverse("polls:register"),
            {
                "username": "ADA_YILMAZ",
                "email": "ADA@EXAMPLE.COM",
                "password1": "YeniParola123!",
                "password2": "YeniParola123!",
            },
        )
        self.assertEqual(response.status_code, 200)
        form = response.context["form"]
        self.assertIn("username", form.errors)
        self.assertIn("email", form.errors)

    def test_login_with_username(self):
        response = self.client.post(
            reverse("polls:login"),
            {"username": "ada_yilmaz", "password": self.password},
            follow=True,
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context["user"].is_authenticated)
        self.assertContains(response, "@ada_yilmaz")
        self.assertNotContains(response, "ada@example.com")

    def test_login_with_email(self):
        response = self.client.post(
            reverse("polls:login"),
            {"username": "ADA@example.com", "password": self.password},
            follow=True,
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context["user"].is_authenticated)
        self.assertEqual(response.context["user"], self.user)

    def test_login_with_wrong_password_fails(self):
        response = self.client.post(
            reverse("polls:login"),
            {"username": "ada@example.com", "password": "YanlisParola!"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.context["user"].is_authenticated)
        self.assertContains(response, "Kullanıcı adı/e-posta veya parola hatalı.")

    def test_logout_post_logs_user_out(self):
        self.client.force_login(self.user)
        response = self.client.post(reverse("polls:logout"), follow=True)
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.context["user"].is_authenticated)
        self.assertContains(response, "Giriş Yap")
        self.assertContains(response, "Kayıt Ol")

    def test_navbar_visibility_for_guest_and_authenticated_user(self):
        guest_response = self.client.get(reverse("polls:index"))
        self.assertContains(guest_response, "Giriş Yap")
        self.assertContains(guest_response, "Kayıt Ol")
        self.assertNotContains(guest_response, "Çıkış Yap")

        self.client.force_login(self.user)
        auth_response = self.client.get(reverse("polls:index"))
        self.assertContains(auth_response, "@ada_yilmaz")
        self.assertContains(auth_response, "Anket Oluştur")
        self.assertContains(auth_response, "Çıkış Yap")
        self.assertNotContains(auth_response, "ada@example.com")

    def test_create_requires_login(self):
        response = self.client.get(reverse("polls:create"))
        self.assertRedirects(
            response,
            f"{reverse('polls:login')}?next={reverse('polls:create')}",
        )


class PollWorkflowTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user(
            username="mert",
            email="mert@example.com",
            password="GucluParola123!",
        )
        self.other_user = User.objects.create_user(
            username="selin",
            email="selin@example.com",
            password="GucluParola123!",
        )

    def test_create_poll_and_list_newest_first_hiding_email(self):
        self.client.force_login(self.owner)
        first = Poll.objects.create(author=self.owner, question="Eski soru?")
        Choice.objects.create(poll=first, text="A")
        Choice.objects.create(poll=first, text="B")

        response = self.client.post(
            reverse("polls:create"),
            {
                "question": "Akşam ne yesem?",
                "choices": ["Pizza", "Sushi", "Burger"],
            },
            follow=True,
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(Poll.objects.count(), 2)
        newest_poll = Poll.objects.first()
        self.assertEqual(newest_poll.question, "Akşam ne yesem?")
        self.assertEqual(newest_poll.choices.count(), 3)

        content = response.content.decode("utf-8")
        self.assertLess(content.index("Akşam ne yesem?"), content.index("Eski soru?"))
        self.assertIn("@mert", content)
        self.assertNotIn("mert@example.com", content)

    def test_create_poll_enforces_min_2_and_max_5_choices(self):
        self.client.force_login(self.owner)

        resp_too_few = self.client.post(
            reverse("polls:create"),
            {"question": "Tek seçenek?", "choices": ["Sadece 1", "   "]},
        )
        self.assertEqual(resp_too_few.status_code, 200)
        self.assertContains(resp_too_few, "En az 2 seçenek girmelisin.")
        self.assertEqual(Poll.objects.count(), 0)

        resp_too_many = self.client.post(
            reverse("polls:create"),
            {
                "question": "Çok seçenek?",
                "choices": ["1", "2", "3", "4", "5", "6"],
            },
        )
        self.assertEqual(resp_too_many.status_code, 200)
        self.assertContains(resp_too_many, "En fazla 5 seçenek ekleyebilirsin.")
        self.assertEqual(Poll.objects.count(), 0)

    def test_guest_voting_and_duplicate_prevention(self):
        poll = Poll.objects.create(author=self.owner, question="Kahve mi çay mı?")
        c1 = Choice.objects.create(poll=poll, text="Kahve")
        c2 = Choice.objects.create(poll=poll, text="Çay")

        resp1 = self.client.post(reverse("polls:vote", args=[c1.id]), follow=True)
        self.assertEqual(resp1.status_code, 200)
        c1.refresh_from_db()
        c2.refresh_from_db()
        self.assertEqual(c1.votes, 1)
        self.assertEqual(c2.votes, 0)
        self.assertContains(resp1, "%100")
        self.assertContains(resp1, "1 oy")

        # Second vote by same guest session on different choice is blocked
        resp2 = self.client.post(reverse("polls:vote", args=[c2.id]), follow=True)
        self.assertEqual(resp2.status_code, 200)
        c1.refresh_from_db()
        c2.refresh_from_db()
        self.assertEqual(c1.votes, 1)
        self.assertEqual(c2.votes, 0)
        self.assertContains(resp2, "Bu ankete daha önce oy verdin.")

    def test_authenticated_user_voting_and_json_response(self):
        poll = Poll.objects.create(author=self.owner, question="Tatil nereye?")
        c1 = Choice.objects.create(poll=poll, text="Kaş", votes=1)
        c2 = Choice.objects.create(poll=poll, text="Bodrum", votes=0)

        self.client.force_login(self.other_user)
        resp1 = self.client.post(
            reverse("polls:vote", args=[c2.id]),
            HTTP_X_REQUESTED_WITH="XMLHttpRequest",
        )
        self.assertEqual(resp1.status_code, 200)
        data = resp1.json()
        self.assertFalse(data["already_voted"])
        self.assertEqual(data["total_votes"], 2)
        self.assertEqual(data["voted_choice_id"], c2.id)
        percentages = {item["id"]: item["percentage"] for item in data["choices"]}
        self.assertEqual(percentages[c1.id], 50)
        self.assertEqual(percentages[c2.id], 50)

        # Duplicate AJAX vote returns 409 and does not increment votes
        resp2 = self.client.post(
            reverse("polls:vote", args=[c1.id]),
            HTTP_X_REQUESTED_WITH="XMLHttpRequest",
        )
        self.assertEqual(resp2.status_code, 409)
        self.assertTrue(resp2.json()["already_voted"])
        c1.refresh_from_db()
        self.assertEqual(c1.votes, 1)

    def test_only_poll_owner_can_delete_poll(self):
        poll = Poll.objects.create(author=self.owner, question="Silinecek anket?")
        Choice.objects.create(poll=poll, text="Evet")
        Choice.objects.create(poll=poll, text="Hayır")

        delete_url = reverse("polls:delete", args=[poll.id])

        # Guest redirected to login
        guest_resp = self.client.post(delete_url)
        self.assertEqual(guest_resp.status_code, 302)
        self.assertTrue(Poll.objects.filter(pk=poll.id).exists())

        # Non-owner gets 403
        self.client.force_login(self.other_user)
        other_resp = self.client.post(delete_url)
        self.assertEqual(other_resp.status_code, 403)
        self.assertTrue(Poll.objects.filter(pk=poll.id).exists())

        # Owner deletes successfully
        self.client.force_login(self.owner)
        owner_resp = self.client.post(delete_url, follow=True)
        self.assertEqual(owner_resp.status_code, 200)
        self.assertFalse(Poll.objects.filter(pk=poll.id).exists())


class SecurityHardeningTests(TestCase):
    def setUp(self):
        cache.clear()
        self.password = "GucluParola123!"
        self.owner = User.objects.create_user(
            username="yazar",
            email="yazar@example.com",
            password=self.password,
        )
        self.poll = Poll.objects.create(
            author=self.owner,
            question="Çay mı kahve mi?",
        )
        self.c1 = Choice.objects.create(poll=self.poll, text="Çay")
        self.c2 = Choice.objects.create(poll=self.poll, text="Kahve")

    def tearDown(self):
        cache.clear()

    def test_database_enforces_case_insensitive_unique_email(self):
        with self.assertRaises(IntegrityError):
            User.objects.create_user(
                username="baska_kullanici",
                email="YAZAR@EXAMPLE.COM",
                password=self.password,
            )

    def test_register_handles_integrity_error_gracefully(self):
        with patch("polls.forms.RegisterForm.save", side_effect=IntegrityError("duplicate")):
            response = self.client.post(
                reverse("polls:register"),
                {
                    "username": "yeni_uye",
                    "email": "yeni@example.com",
                    "password1": "GucluParola123!",
                    "password2": "GucluParola123!",
                },
            )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Bu kullanıcı adı veya e-posta adresi zaten kayıtlı.")

    def test_guest_vote_is_claimed_on_login_preventing_double_vote(self):
        # Vote as guest first
        guest_resp = self.client.post(
            reverse("polls:vote", args=[self.c1.id]),
            HTTP_X_REQUESTED_WITH="XMLHttpRequest",
        )
        self.assertEqual(guest_resp.status_code, 200)

        # Log in with an existing account
        login_resp = self.client.post(
            reverse("polls:login"),
            {"username": "yazar", "password": self.password},
        )
        self.assertEqual(login_resp.status_code, 302)

        # Attempting to vote again on the same poll must return 409
        second_vote = self.client.post(
            reverse("polls:vote", args=[self.c2.id]),
            HTTP_X_REQUESTED_WITH="XMLHttpRequest",
        )
        self.assertEqual(second_vote.status_code, 409)
        self.assertTrue(second_vote.json()["already_voted"])
        self.c1.refresh_from_db()
        self.c2.refresh_from_db()
        self.assertEqual(self.c1.votes, 1)
        self.assertEqual(self.c2.votes, 0)

    def test_guest_vote_is_claimed_on_register_preventing_double_vote(self):
        guest_resp = self.client.post(
            reverse("polls:vote", args=[self.c1.id]),
            HTTP_X_REQUESTED_WITH="XMLHttpRequest",
        )
        self.assertEqual(guest_resp.status_code, 200)

        reg_resp = self.client.post(
            reverse("polls:register"),
            {
                "username": "misafir_uye",
                "email": "misafir@example.com",
                "password1": "GucluParola123!",
                "password2": "GucluParola123!",
            },
        )
        self.assertEqual(reg_resp.status_code, 302)

        second_vote = self.client.post(
            reverse("polls:vote", args=[self.c2.id]),
            HTTP_X_REQUESTED_WITH="XMLHttpRequest",
        )
        self.assertEqual(second_vote.status_code, 409)
        self.assertTrue(second_vote.json()["already_voted"])
        self.c2.refresh_from_db()
        self.assertEqual(self.c2.votes, 0)

    @override_settings(RATELIMIT_ENABLED=True)
    def test_login_rate_limit_returns_429(self):
        url = reverse("polls:login")
        for _ in range(10):
            resp = self.client.post(
                url,
                {"username": "yazar", "password": "wrong-password"},
            )
            self.assertEqual(resp.status_code, 200)

        blocked = self.client.post(
            url,
            {"username": "yazar", "password": "wrong-password"},
        )
        self.assertEqual(blocked.status_code, 429)

    @override_settings(RATELIMIT_ENABLED=True)
    def test_vote_rate_limit_returns_429_json(self):
        url = reverse("polls:vote", args=[self.c1.id])
        for _ in range(30):
            resp = self.client.post(url, HTTP_X_REQUESTED_WITH="XMLHttpRequest")
            self.assertIn(resp.status_code, (200, 409))

        blocked = self.client.post(url, HTTP_X_REQUESTED_WITH="XMLHttpRequest")
        self.assertEqual(blocked.status_code, 429)
        self.assertIn("error", blocked.json())

    def test_index_paginates_polls_and_shows_total_count(self):
        # 1 poll already created in setUp; create 24 more => 25 total (20 + 5)
        for idx in range(24):
            poll = Poll.objects.create(author=self.owner, question=f"Soru #{idx + 1}?")
            Choice.objects.create(poll=poll, text="A")
            Choice.objects.create(poll=poll, text="B")

        page1 = self.client.get(reverse("polls:index"))
        self.assertEqual(page1.status_code, 200)
        self.assertEqual(len(page1.context["poll_items"]), 20)
        self.assertEqual(page1.context["total_poll_count"], 25)
        self.assertContains(page1, "25 anket")
        self.assertContains(page1, "Sayfa 1 / 2")

        page2 = self.client.get(f"{reverse('polls:index')}?page=2")
        self.assertEqual(page2.status_code, 200)
        self.assertEqual(len(page2.context["poll_items"]), 5)
        self.assertContains(page2, "Sayfa 2 / 2")

    def test_login_unknown_user_runs_dummy_password_hasher(self):
        from .backends import UsernameOrEmailBackend

        backend = UsernameOrEmailBackend()
        with patch.object(User, "set_password", autospec=True) as mock_set_password:
            result = backend.authenticate(
                None,
                username="olmayan@example.com",
                password="SomePassword123!",
            )
        self.assertIsNone(result)
        mock_set_password.assert_called_once()
