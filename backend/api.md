# API — планы

## Уже готово

- **Авторизация:** `POST /api/login`, `POST /api/admin/login`
- **Пользователи:** `POST /api/users/register`, `GET / DELETE /api/users/me`, `PUT /api/users/me/{password,email,phone}`
- **Админы:** `POST /api/admin/register`, `GET /api/admin/me`, `DELETE /api/admin/me` (каскадно уносит свои отели)
- **Отели:** `POST /api/hotels`, `GET /api/hotels`, `GET /api/hotels/{hotel_id}`, `PATCH /api/hotels/{hotel_id}`, `DELETE /api/hotels/{hotel_id}`, `POST /api/hotels/{hotel_id}/admins`
- **Категории:** `GET /api/categories`
- **Статика:** `GET /uploads/...` (фото отелей)

## В планах

### 1. Типы номеров (`RoomType`) — ядро номерного фонда

| Метод | Путь | Доступ | Описание |
|-------|------|--------|----------|
| POST | `/api/hotels/{hotel_id}/room_types` | админ со связью с отелем | создать тип номера: `name`, `category_id`, `description`, `price`, `max_guests`, `quantity` (сколько одинаковых номеров), `is_active`, фото (опционально) |
| GET | `/api/hotels/{hotel_id}/room_types` | админ со связью | список типов номера отеля (для админки) |
| PATCH | `/api/room_types/{room_type_id}` | админ со связью | изменить цену/название/описание/`max_guests`/`quantity`/`is_active`/фото |
| DELETE | `/api/room_types/{room_type_id}` | админ со связью | удалить; только если на тип нет броней (FK у `roomrent` без `ondelete`) |

### 2. Бронирования (`Roomrent`)

| Метод | Путь | Доступ | Описание |
|-------|------|--------|----------|
| POST | `/api/roomrents` | пользователь | бронь типа номера на даты: `room_type_id`, `from_date`, `to_date`; `total_price` считается на сервере (price × ночи); статус `pending` |
| GET | `/api/users/me/roomrents` | пользователь | мои брони |
| PATCH | `/api/roomrents/{id}/cancel` | пользователь | отменить свою бронь |
| GET | `/api/hotels/{hotel_id}/roomrents` | админ со связью | брони отеля |
| PATCH | `/api/roomrents/{id}/status` | админ со связью | смена статуса (подтвердить/отклонить) |

Валидация при брони: даты корректны (`from < to`), не пересекаются с существующими бронями и блоками этого типа номера.

**Открытые вопросы:**
- какие статусы закладываем: `pending` / `confirmed` / `cancelled`?
- кто подтверждает бронь — админ отеля или автоматически?

### 3. Блокировка дат (`RoomBlock`)

| Метод | Путь | Доступ | Описание |
|-------|------|--------|----------|
| POST | `/api/room_types/{room_type_id}/blocks` | админ со связью | заблокировать даты: `from_date`, `to_date`, `reason` (enum `Room_condition`) |
| GET | `/api/room_types/{room_type_id}/blocks` | админ / пользователь | список занятых дат типа номера |

### 4. Опционально позже

- логи действий (`Logs`, `AdminLogs` — модели есть, эндпоинтов нет);
- вынос общей константы `UPLOADS_DIR` в одно место (сейчас дублируется в `main.py` и `hotel.py`);
- `tags` для роутера `admin.py` (сейчас его эндпоинты в /docs висят в «Default»).