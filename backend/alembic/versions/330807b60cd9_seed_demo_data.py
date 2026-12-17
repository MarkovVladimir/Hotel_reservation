"""seed demo data

Демо-данные для курсового: 4 отеля, 10 типов номера, 5 юзеров, 15 броней,
2 ремонта + админ из env. Выполняется один раз (отмечается в alembic_version).

Без фото: фото грузятся через админку (uploads/), в миграции сети нет.
Если сид-отели уже есть в БД — миграция ничего не делает (защита от дублей).

Revision ID: 330807b60cd9
Revises: 9ae25c11dd83
Create Date: 2026-12-17
"""
import os
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "330807b60cd9"
down_revision: Union[str, Sequence[str], None] = "9ae25c11dd83"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


SEED_HOTELS = ["Белые ночи", "Сосновый бор", "Маяк", "Гранд Палас"]

HOTELS = [
    ("Белые ночи", "four", "Бутик-отель в самом центре, в 5 минутах от Кремля. Завтрак включён, парковка бесплатная."),
    ("Сосновый бор", "three", "Отель у леса, 40 км от города. Баня, мангал и тишина гарантированы."),
    ("Маяк", "two", "Небольшой отель у самого моря. шум волн и рассветы включены."),
    ("Гранд Палас", "five", "Пятизвездочный отель в историческом центре. Спа-центр, ресторан высокой кухни, консьерж-сервис."),
]

ROOM_TYPES = [
    ("Белые ночи", "Стандарт dbl", "Стандарт", 3000, 2, 5, "Двухместный номер 20 м², кондиционер и Smart TV."),
    ("Белые ночи", "Люкс угловой", "Люкс", 6500, 2, 3, "Угловой номер с панорамными окнами, 32 м²."),
    ("Белые ночи", "Президентский", "Премиум", 12000, 3, 1, "Номер-сюит с гостиной и джакузи, 55 м²."),
    ("Сосновый бор", "Лесной стандарт", "Стандарт", 2200, 2, 8, "Уютный номер с видом на лес, 18 м²."),
    ("Сосновый бор", "Премиум-шатёр", "Премиум", 5500, 3, 2, "Просторный шатёр с каминной зоной и террасой."),
    ("Маяк", "Морской стандарт", "Стандарт", 1500, 1, 6, "Компактный номер для одного, 14 м², окно во всю стену."),
    ("Маяк", "Капитанская каюта", "Люкс", 3200, 2, 2, "Номер в морском стиле с балконом к морю, 25 м²."),
    ("Гранд Палас", "Палас стандарт", "Стандарт", 5000, 2, 6, "Классический номер 28 м² с мраморной ванной."),
    ("Гранд Палас", "Империал люкс", "Люкс", 9000, 2, 4, "Люкс с гостиной и видом на реку, 45 м²."),
    ("Гранд Палас", "Империал премиум", "Премиум", 15000, 4, 2, "Двухкомнатный номер премиум-класса, 78 м²."),
]

USERS = [
    ("Анна Смирнова", "seed-anna@example.com"),
    ("Дмитрий Козлов", "seed-dmitry@example.com"),
    ("Елена Волкова", "seed-elena@example.com"),
    ("Игорь Соколов", "seed-igor@example.com"),
    ("Мария Лебедева", "seed-maria@example.com"),
]

BOOKINGS = [
    ("Белые ночи", "Стандарт dbl", "seed-anna@example.com", -20, -18, "completed"),
    ("Белые ночи", "Люкс угловой", "seed-dmitry@example.com", -15, -12, "completed"),
    ("Сосновый бор", "Лесной стандарт", "seed-elena@example.com", -12, -10, "completed"),
    ("Маяк", "Морской стандарт", "seed-igor@example.com", -8, -6, "completed"),
    ("Гранд Палас", "Империал люкс", "seed-maria@example.com", -6, -4, "completed"),
    ("Белые ночи", "Стандарт dbl", "seed-elena@example.com", -4, -2, "completed"),
    ("Белые ночи", "Люкс угловой", "seed-anna@example.com", 0, 3, "confirmed"),
    ("Сосновый бор", "Лесной стандарт", "seed-dmitry@example.com", 0, 2, "confirmed"),
    ("Гранд Палас", "Палас стандарт", "seed-elena@example.com", 0, 5, "confirmed"),
    ("Белые ночи", "Стандарт dbl", "seed-igor@example.com", 2, 4, "pending"),
    ("Сосновый бор", "Премиум-шатёр", "seed-maria@example.com", 4, 6, "confirmed"),
    ("Маяк", "Капитанская каюта", "seed-anna@example.com", 5, 7, "pending"),
    ("Гранд Палас", "Империал премиум", "seed-dmitry@example.com", 3, 5, "confirmed"),
    ("Белые ночи", "Президентский", "seed-maria@example.com", 7, 9, "pending"),
    ("Маяк", "Морской стандарт", "seed-elena@example.com", 9, 11, "confirmed"),
]

BLOCKS = [
    ("Белые ночи", "Стандарт dbl", 10, 13, "repair"),
    ("Сосновый бор", "Лесной стандарт", 0, 1, "maintaince"),
]


def upgrade() -> None:
    conn = op.get_bind()

    already = conn.execute(
        sa.text("SELECT 1 FROM hotel WHERE name = ANY(:names) LIMIT 1"),
        {"names": SEED_HOTELS},
    ).first()
    if already:
        return

    from app.utils import encode

    admin_email = os.getenv("admin_email") or "admin@example.com"
    admin_row = conn.execute(
        sa.text("SELECT id FROM admin WHERE email = :e"), {"e": admin_email}
    ).first()
    if admin_row is None:
        conn.execute(
            sa.text("INSERT INTO admin (email, password_hash) VALUES (:e, :h)"),
            {"e": admin_email, "h": encode(os.getenv("admin_password") or "password123")},
        )
        admin_row = conn.execute(
            sa.text("SELECT id FROM admin WHERE email = :e"), {"e": admin_email}
        ).first()
    admin_id = admin_row[0]

    for name, stars, desc in HOTELS:
        conn.execute(
            sa.text("INSERT INTO hotel (name, description, stars) VALUES (:n, :d, :s)"),
            {"n": name, "d": desc, "s": stars},
        )
        conn.execute(
            sa.text(
                "INSERT INTO admin_hotel (admin_id, hotel_id, role) "
                "VALUES (:a, (SELECT id FROM hotel WHERE name = :n), 'owner')"
            ),
            {"a": admin_id, "n": name},
        )

    for hotel, rt_name, cat, price, guests, qty, desc in ROOM_TYPES:
        conn.execute(
            sa.text(
                "INSERT INTO room_type (hotel_id, category_id, name, description, price, max_guests, quantity, is_active) "
                "SELECT h.id, c.id, :rt, :d, :p, :g, :q, true "
                "FROM hotel h JOIN category c ON c.name = :cat WHERE h.name = :hotel"
            ),
            {"hotel": hotel, "rt": rt_name, "cat": cat, "d": desc, "p": price, "g": guests, "q": qty},
        )

    password_hash = encode("password123")
    for name, email in USERS:
        conn.execute(
            sa.text('INSERT INTO "user" (name, email, password_hash) VALUES (:n, :e, :h)'),
            {"n": name, "e": email, "h": password_hash},
        )

    for hotel, rt_name, user_email, f, t, status in BOOKINGS:
        conn.execute(
            sa.text(
                'INSERT INTO roomrent (user_id, room_type_id, from_date, to_date, status, total_price) '
                "SELECT u.id, rt.id, CURRENT_DATE + :f, CURRENT_DATE + :t, :st, rt.price * (:t - :f) "
                'FROM "user" u JOIN room_type rt ON rt.name = :rt '
                "JOIN hotel h ON h.id = rt.hotel_id WHERE u.email = :ue AND h.name = :hotel"
            ),
            {"hotel": hotel, "rt": rt_name, "ue": user_email, "f": f, "t": t, "st": status},
        )

    for hotel, rt_name, f, t, reason in BLOCKS:
        conn.execute(
            sa.text(
                "INSERT INTO room_block (room_type_id, from_date, to_date, reason, created_by_admin_id) "
                "SELECT rt.id, CURRENT_DATE + :f, CURRENT_DATE + :t, :r, :admin "
                "FROM room_type rt JOIN hotel h ON h.id = rt.hotel_id "
                "WHERE rt.name = :rt AND h.name = :hotel"
            ),
            {"hotel": hotel, "rt": rt_name, "f": f, "t": t, "r": reason, "admin": admin_id},
        )


def downgrade() -> None:
    conn = op.get_bind()
    names = SEED_HOTELS
    conn.execute(
        sa.text(
            "DELETE FROM roomrent WHERE room_type_id IN ("
            "SELECT rt.id FROM room_type rt JOIN hotel h ON h.id = rt.hotel_id WHERE h.name = ANY(:names))"
        ),
        {"names": names},
    )
    conn.execute(
        sa.text(
            "DELETE FROM room_block WHERE room_type_id IN ("
            "SELECT rt.id FROM room_type rt JOIN hotel h ON h.id = rt.hotel_id WHERE h.name = ANY(:names))"
        ),
        {"names": names},
    )
    conn.execute(
        sa.text("DELETE FROM admin_hotel WHERE hotel_id IN (SELECT id FROM hotel WHERE name = ANY(:names))"),
        {"names": names},
    )
    conn.execute(
        sa.text("DELETE FROM room_type WHERE hotel_id IN (SELECT id FROM hotel WHERE name = ANY(:names))"),
        {"names": names},
    )
    conn.execute(
        sa.text("UPDATE admin_logs SET hotel_id = NULL WHERE hotel_id IN (SELECT id FROM hotel WHERE name = ANY(:names))"),
        {"names": names},
    )
    conn.execute(sa.text("DELETE FROM hotel WHERE name = ANY(:names)"), {"names": names})
    conn.execute(sa.text("DELETE FROM \"user\" WHERE email LIKE 'seed-%@example.com'"))