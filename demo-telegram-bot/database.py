"""Database models and operations using SQLAlchemy async."""

from datetime import datetime

from sqlalchemy import (
    BigInteger, Boolean, DateTime, Float, ForeignKey, Integer, String, Text,
    func, select,
)
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

from config import DATABASE_PATH, DATABASE_URL


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    telegram_id: Mapped[int] = mapped_column(BigInteger, unique=True, index=True)
    username: Mapped[str | None] = mapped_column(String(100), nullable=True)
    full_name: Mapped[str] = mapped_column(String(200))
    is_admin: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    bookings: Mapped[list["Booking"]] = relationship(back_populates="user")


class Category(Base):
    __tablename__ = "categories"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(100))
    description: Mapped[str | None] = mapped_column(Text, nullable=True)

    products: Mapped[list["Product"]] = relationship(back_populates="category")


class Product(Base):
    __tablename__ = "products"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(200))
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    price: Mapped[float] = mapped_column(Float)
    category_id: Mapped[int] = mapped_column(ForeignKey("categories.id"))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    category: Mapped["Category"] = relationship(back_populates="products")


class Booking(Base):
    __tablename__ = "bookings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    service_name: Mapped[str] = mapped_column(String(200))
    booking_date: Mapped[str] = mapped_column(String(20))
    booking_time: Mapped[str] = mapped_column(String(10))
    status: Mapped[str] = mapped_column(String(20), default="pending")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    user: Mapped["User"] = relationship(back_populates="bookings")


engine = create_async_engine(DATABASE_URL, echo=False)
async_session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


async def init_db() -> None:
    """Create all tables."""
    DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def get_or_create_user(
    telegram_id: int,
    username: str | None,
    full_name: str,
    is_admin: bool = False,
) -> User:
    async with async_session() as session:
        result = await session.execute(
            select(User).where(User.telegram_id == telegram_id)
        )
        user = result.scalar_one_or_none()
        if user is None:
            user = User(
                telegram_id=telegram_id,
                username=username,
                full_name=full_name,
                is_admin=is_admin,
            )
            session.add(user)
            await session.commit()
            await session.refresh(user)
        return user


async def get_categories() -> list[Category]:
    async with async_session() as session:
        result = await session.execute(select(Category))
        return list(result.scalars().all())


async def get_products_by_category(category_id: int) -> list[Product]:
    async with async_session() as session:
        result = await session.execute(
            select(Product).where(
                Product.category_id == category_id,
                Product.is_active == True,
            )
        )
        return list(result.scalars().all())


async def add_category(name: str, description: str | None = None) -> Category:
    async with async_session() as session:
        cat = Category(name=name, description=description)
        session.add(cat)
        await session.commit()
        await session.refresh(cat)
        return cat


async def add_product(
    name: str, description: str, price: float, category_id: int
) -> Product:
    async with async_session() as session:
        product = Product(
            name=name,
            description=description,
            price=price,
            category_id=category_id,
        )
        session.add(product)
        await session.commit()
        await session.refresh(product)
        return product


async def create_booking(
    user_id: int, service_name: str, booking_date: str, booking_time: str
) -> Booking:
    async with async_session() as session:
        booking = Booking(
            user_id=user_id,
            service_name=service_name,
            booking_date=booking_date,
            booking_time=booking_time,
        )
        session.add(booking)
        await session.commit()
        await session.refresh(booking)
        return booking


async def get_user_bookings(telegram_id: int) -> list[Booking]:
    async with async_session() as session:
        result = await session.execute(
            select(Booking)
            .join(User)
            .where(User.telegram_id == telegram_id)
            .order_by(Booking.created_at.desc())
        )
        return list(result.scalars().all())


async def get_all_bookings() -> list[Booking]:
    async with async_session() as session:
        result = await session.execute(
            select(Booking).order_by(Booking.created_at.desc()).limit(20)
        )
        return list(result.scalars().all())


async def get_stats() -> dict:
    async with async_session() as session:
        users_count = await session.scalar(select(func.count(User.id)))
        products_count = await session.scalar(select(func.count(Product.id)))
        bookings_count = await session.scalar(select(func.count(Booking.id)))
        return {
            "users": users_count or 0,
            "products": products_count or 0,
            "bookings": bookings_count or 0,
        }


async def get_all_user_ids() -> list[int]:
    async with async_session() as session:
        result = await session.execute(select(User.telegram_id))
        return [row[0] for row in result.all()]
