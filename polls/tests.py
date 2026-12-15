from django.contrib.auth import get_user_model
from django.db import IntegrityError
from django.test import TestCase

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
