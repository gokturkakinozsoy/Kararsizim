from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction

from polls.models import Choice, Poll

User = get_user_model()

DEMO_USERS = [
    ("deniz_k", "deniz_k@kararsizim.local"),
    ("selin_a", "selin_a@kararsizim.local"),
    ("kerem_y", "kerem_y@kararsizim.local"),
    ("melis_t", "melis_t@kararsizim.local"),
]

SAMPLE_POLLS = [
    {
        "author": "deniz_k",
        "question": "Bu akşam evde ne izlesem?",
        "choices": [
            ("Bilim kurgu filmi", 14),
            ("Mini polisiye dizi", 19),
            ("Stand-up / komedi", 11),
            ("Belgesel", 6),
        ],
    },
    {
        "author": "selin_a",
        "question": "Hafta sonu kaçamağı için hangisi daha iyi?",
        "choices": [
            ("Sahil kenarında sakin bir gün", 23),
            ("Doğa yürüyüşü ve kamp", 17),
            ("Şehir içi kafe & müze turu", 12),
        ],
    },
    {
        "author": "kerem_y",
        "question": "Gece acıkınca ilk tercih hangisi olur?",
        "choices": [
            ("Pizza", 21),
            ("Tantuni / Dürüm", 28),
            ("Burger", 16),
            ("Sadece tost yeter", 9),
        ],
    },
    {
        "author": "melis_t",
        "question": "Sabah uyanınca güne neyle başlıyorsun?",
        "choices": [
            ("Filtre kahve", 24),
            ("Demli çay", 31),
            ("Latte / soğuk kahve", 15),
            ("Sadece su", 7),
        ],
    },
    {
        "author": "deniz_k",
        "question": "Yeni bir hobiye başlayacağım, hangisini seçmeliyim?",
        "choices": [
            ("Analog fotoğrafçılık", 13),
            ("Seramik atölyesi", 18),
            ("Bouldering / tırmanış", 15),
            ("Elektro gitar", 20),
            ("Koşu kulübü", 8),
        ],
    },
    {
        "author": "selin_a",
        "question": "Çalışırken arkada ne çalsın?",
        "choices": [
            ("Lo-fi beats", 27),
            ("Tamamen sessizlik", 14),
            ("Film müzikleri", 12),
            ("Türkçe rock / indie", 19),
        ],
    },
    {
        "author": "kerem_y",
        "question": "İlk kez yurtdışına çıkacak birine hangi şehri önerirsin?",
        "choices": [
            ("Roma", 25),
            ("Prag", 22),
            ("Barselona", 19),
            ("Amsterdam", 14),
        ],
    },
]


class Command(BaseCommand):
    help = "Kararsızım için örnek topluluk anketleri ve demo kullanıcıları oluşturur."

    @transaction.atomic
    def handle(self, *args, **options):
        users_by_name = {}
        for username, email in DEMO_USERS:
            user, created = User.objects.get_or_create(
                username=username,
                defaults={"email": email},
            )
            if created:
                user.set_unusable_password()
                user.save(update_fields=["password"])
            users_by_name[username] = user

        created_count = 0
        for item in SAMPLE_POLLS:
            author = users_by_name[item["author"]]
            poll, created = Poll.objects.get_or_create(
                question=item["question"],
                defaults={"author": author},
            )
            if not created:
                continue

            Choice.objects.bulk_create(
                [
                    Choice(poll=poll, text=text, votes=votes)
                    for text, votes in item["choices"]
                ]
            )
            created_count += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"{created_count} yeni anket oluşturuldu (toplam anket: {Poll.objects.count()})."
            )
        )
