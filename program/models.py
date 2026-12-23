from datetime import datetime

from sqlalchemy import (BigInteger, Boolean, Column, DateTime, ForeignKey,
                        Integer, Numeric, String, Text)
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass


# Категории товаров
class Category(Base):
    __tablename__ = "categories"

    id = Column(Integer, primary_key=True)
    name = Column(String, nullable=False)


# Товары
class Product(Base):
    __tablename__ = "products"

    id = Column(Integer, primary_key=True)
    category_id = Column(Integer, ForeignKey("categories.id"))
    name = Column(String, nullable=False)
    description = Column(Text)
    price = Column(Numeric(10, 2, asdecimal=False), nullable=False)
    photo_id = Column(String)                    # file_id фото в Telegram
    condition = Column(String, default="new")    # new (новое) или used (б/у)
    is_active = Column(Boolean, default=True)    # показывать ли в каталоге


# Размеры товара и количество каждого размера
class ProductSize(Base):
    __tablename__ = "product_sizes"

    id = Column(Integer, primary_key=True)
    product_id = Column(Integer, ForeignKey("products.id"))
    size = Column(String, nullable=False)
    quantity = Column(Integer, default=0)


# Пользователи бота
class Client(Base):
    __tablename__ = "clients"

    id = Column(Integer, primary_key=True)
    telegram_id = Column(BigInteger, unique=True, nullable=False)
    username = Column(String)
    full_name = Column(String)
    phone = Column(String)
    created_at = Column(DateTime, default=datetime.now)


# Корзина
class CartItem(Base):
    __tablename__ = "cart_items"

    id = Column(Integer, primary_key=True)
    client_id = Column(Integer, ForeignKey("clients.id"))
    size_id = Column(Integer, ForeignKey("product_sizes.id"))
    quantity = Column(Integer, default=1)


# Заказы
class Order(Base):
    __tablename__ = "orders"

    id = Column(Integer, primary_key=True)
    client_id = Column(Integer, ForeignKey("clients.id"))
    status = Column(String, default="not_confirmed")  # not_confirmed или confirmed
    total = Column(Numeric(10, 2, asdecimal=False))
    recipient_name = Column(String)
    phone = Column(String)
    post_index = Column(String)
    city = Column(String)
    address = Column(String)
    created_at = Column(DateTime, default=datetime.now)


# Состав заказа
class OrderItem(Base):
    __tablename__ = "order_items"

    id = Column(Integer, primary_key=True)
    order_id = Column(Integer, ForeignKey("orders.id"))
    size_id = Column(Integer, ForeignKey("product_sizes.id"))
    quantity = Column(Integer, default=1)
    price = Column(Numeric(10, 2, asdecimal=False))