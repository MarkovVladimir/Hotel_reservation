from enum import Enum as EnumPy
from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    Column,
    Date,
    DateTime,
    Enum,
    ForeignKey,
    Identity,
    Numeric,
    String,
    func,
    text,
)
from sqlalchemy.dialects import postgresql
from sqlalchemy.dialects.postgresql import INET
from .database import Base

class Stars(EnumPy):
    one = 1
    two = 2
    three = 3
    four = 4
    five = 5

class Admin(Base):
    __tablename__ = "admin"

    id = Column(
        BigInteger, Identity(always=True, start=1, increment=1), primary_key=True
    )
    email = Column(String, nullable=False, unique=True)
    password_hash = Column(String, nullable=False)
    created_at = Column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class Hotel(Base):
    __tablename__ = "hotel"

    id = Column(
        BigInteger, Identity(always=True, start=1, increment=1), primary_key=True
    )
    name = Column(String(128), nullable=False)
    description = Column(String(2048), nullable=True)
    # файл кладётся в uploads/hotels/{hotel_id}/main_photo.jpg|png
    main_photo_url = Column(String, nullable=True)
    stars = Column(Enum(Stars), nullable=False)

class AdminHotel(Base):
    __tablename__ = "admin_hotel"

    admin_id = Column(
        BigInteger, ForeignKey("admin.id", ondelete="CASCADE"), primary_key=True
    )
    hotel_id = Column(
        BigInteger, ForeignKey("hotel.id", ondelete="CASCADE"), primary_key=True
    )
    role = Column(String, nullable=True)


class Category(Base):
    __tablename__ = "category"

    id = Column(
        BigInteger, Identity(always=True, start=1, increment=1), primary_key=True
    )
    name = Column(String, nullable=False, unique=True)


class RoomType(Base):
    __tablename__ = "room_type"

    id = Column(
        BigInteger, Identity(always=True, start=1, increment=1), primary_key=True
    )
    hotel_id = Column(
        BigInteger, ForeignKey("hotel.id", ondelete="CASCADE"), nullable=False
    )
    category_id = Column(
        BigInteger, ForeignKey("category.id"), nullable=False
    )
    name = Column(String, nullable=False)
    description = Column(String, nullable=True)
    # фото: uploads/hotels/{hotel_id}/room/{room_id}
    photo_url = Column(String, nullable=True)
    price = Column(Numeric(10, 2), nullable=False)
    is_active = Column(Boolean, server_default="True", nullable=False)
    max_guests = Column(BigInteger, nullable=False, server_default="1")
    # сколько одинаковых номеров этого типа есть в отеле
    quantity = Column(BigInteger, nullable=False, server_default="1")


class User(Base):
    __tablename__ = "user"

    id = Column(
        BigInteger, Identity(always=True, start=1, increment=1), primary_key=True
    )
    name = Column(String, nullable=False)
    email = Column(String, nullable=False, unique=True)
    phone = Column(String, unique=True, nullable=True)
    password_hash = Column(String, nullable=False)
    created_at = Column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class Roomrent(Base):
    __tablename__ = "roomrent"

    id = Column(
        BigInteger, Identity(always=True, start=1, increment=1), primary_key=True
    )
    user_id = Column(
        BigInteger, ForeignKey("user.id", ondelete="CASCADE"), nullable=False
    )
    room_type_id = Column(
        BigInteger, ForeignKey("room_type.id"), nullable=False
    )
    from_date = Column(Date, nullable=False)
    to_date = Column(Date, nullable=False)
    status = Column(String, nullable=False, server_default="pending")
    created_at = Column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    total_price = Column(Numeric(10, 2), nullable=False)
    __table_args__ = (
        CheckConstraint(
            "status IN ('pending', 'confirmed', 'cancelled', 'completed')",
            name="roomrent_status_check",
        ),
    )

class Room_condition(EnumPy):
    repair = "Ремонт"
    maintaince = "Техобслуживание"
    other = "Другое"

class RoomBlock(Base):
    __tablename__ = "room_block"

    id = Column(
        BigInteger, Identity(always=True, start=1, increment=1), primary_key=True
    )
    room_type_id = Column(
        BigInteger, ForeignKey("room_type.id", ondelete="CASCADE"), nullable=False
    )
    from_date = Column(Date, nullable=False)
    to_date = Column(Date, nullable=False)
    # ремонт | техобслуживание | другое
    reason = Column(Enum(Room_condition), nullable=False)
    created_by_admin_id = Column(
        BigInteger, ForeignKey("admin.id"), nullable=False
    )
    created_at = Column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class Logs(Base):
    __tablename__ = "logs"

    id = Column(
        BigInteger, Identity(always=True, start=1, increment=1), primary_key=True
    )
    user_id = Column(
        BigInteger, ForeignKey("user.id", ondelete="SET NULL"), nullable=True
    )
    action = Column(String, nullable=False)
    payload = Column(
        postgresql.JSONB, nullable=False, server_default=text("'{}'::jsonb")
    )
    ip_addr = Column(INET, nullable=True)
    created_at = Column(
        DateTime(timezone=True), server_default=text("now()"), nullable=False
    )


class AdminLogs(Base):
    __tablename__ = "admin_logs"

    id = Column(
        BigInteger, Identity(always=True, start=1, increment=1), primary_key=True
    )
    admin_id = Column(
        BigInteger, ForeignKey("admin.id", ondelete="SET NULL"), nullable=True
    )
    hotel_id = Column(BigInteger, ForeignKey("hotel.id"), nullable=True)
    action = Column(String, nullable=False)
    payload = Column(
        postgresql.JSONB, nullable=False, server_default=text("'{}'::jsonb")
    )
    ip_addr = Column(INET, nullable=True)
    created_at = Column(
        DateTime(timezone=True), server_default=text("now()"), nullable=False
    )
