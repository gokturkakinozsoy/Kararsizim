from django.contrib.auth import get_user_model
from django.db import IntegrityError
from django.test import TestCase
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
