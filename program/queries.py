from datetime import datetime

from sqlalchemy import delete, func, select

from database import Session
from models import (CartItem, Category, Client, Order, OrderItem, Product,
                    ProductSize)


async def register_client(telegram_id, username, full_name):
    # Сохраняет пользователя в базе при первом /start
    async with Session() as session:
        result = await session.execute(
            select(Client).where(Client.telegram_id == telegram_id))
        client = result.scalar_one_or_none()
        if client is None:
            client = Client(telegram_id=telegram_id, username=username,
                            full_name=full_name)
            session.add(client)
        else:
            client.username = username
            client.full_name = full_name
        await session.commit()


async def get_categories():
    # Только категории, где есть хотя бы один видимый товар в наличии
    query = (
        select(Category)
        .join(Product, Product.category_id == Category.id)
        .join(ProductSize, ProductSize.product_id == Product.id)
        .where(Product.is_active == True, ProductSize.quantity > 0)
        .distinct()
        .order_by(Category.name)
    )
    async with Session() as session:
        result = await session.execute(query)
        return result.scalars().all()


async def get_products(category_id):
    # Видимые товары категории, у которых есть размеры в наличии
    query = (
        select(Product)
        .join(ProductSize, ProductSize.product_id == Product.id)
        .where(Product.category_id == category_id,
               Product.is_active == True,
               ProductSize.quantity > 0)
        .distinct()
        .order_by(Product.name)
    )
    async with Session() as session:
        result = await session.execute(query)
        return result.scalars().all()


async def get_product(product_id):
    async with Session() as session:
        return await session.get(Product, product_id)


async def get_sizes_in_stock(product_id):
    query = (
        select(ProductSize)
        .where(ProductSize.product_id == product_id, ProductSize.quantity > 0)
        .order_by(ProductSize.id)
    )
    async with Session() as session:
        result = await session.execute(query)
        return result.scalars().all()


# Порядок размеров для списка кнопок: S, M, L, затем числа, затем остальное
SIZE_ORDER = ["XXS", "XS", "S", "M", "L", "XL", "XXL", "XXXL"]


def size_key(size):
    if size in SIZE_ORDER:
        return (0, SIZE_ORDER.index(size), "")
    if size.isdigit():
        return (1, int(size), "")
    return (2, 0, size)


async def get_available_sizes():
    # Все размеры, которые есть в наличии у видимых товаров
    query = (
        select(ProductSize.size)
        .join(Product, Product.id == ProductSize.product_id)
        .where(Product.is_active == True, ProductSize.quantity > 0)
        .distinct()
    )
    async with Session() as session:
        result = await session.execute(query)
        sizes = result.scalars().all()
    return sorted(sizes, key=size_key)


async def get_products_by_size(size):
    # Видимые товары, у которых выбранный размер есть в наличии
    query = (
        select(Product)
        .join(ProductSize, ProductSize.product_id == Product.id)
        .where(ProductSize.size == size,
               ProductSize.quantity > 0,
               Product.is_active == True)
        .distinct()
        .order_by(Product.name)
    )
    async with Session() as session:
        result = await session.execute(query)
        return result.scalars().all()


# ---------- Корзина ----------

async def get_client(session, telegram_id):
    # Находит пользователя в базе (если его нет - создаёт)
    result = await session.execute(
        select(Client).where(Client.telegram_id == telegram_id))
    client = result.scalar_one_or_none()
    if client is None:
        client = Client(telegram_id=telegram_id)
        session.add(client)
        await session.flush()
    return client


async def add_to_cart(telegram_id, size_id):
    # Добавляет товар выбранного размера в корзину, возвращает текст для пользователя
    async with Session() as session:
        size = await session.get(ProductSize, size_id)
        if size is None or size.quantity <= 0:
            return "Этого размера нет в наличии"
        product = await session.get(Product, size.product_id)
        if not product.is_active:
            return "Товар недоступен"

        client = await get_client(session, telegram_id)
        result = await session.execute(
            select(CartItem).where(CartItem.client_id == client.id,
                                   CartItem.size_id == size_id))
        item = result.scalar_one_or_none()

        if item is None:
            session.add(CartItem(client_id=client.id, size_id=size_id, quantity=1))
            message = "Товар добавлен в корзину"
        elif item.quantity < size.quantity:
            item.quantity += 1
            message = "Количество в корзине: " + str(item.quantity)
        else:
            message = "Больше нет в наличии. В корзине уже " + str(item.quantity) + " шт."
        await session.commit()
        return message


async def get_cart(telegram_id):
    # Возвращает список товаров корзины (каждый товар - словарь)
    async with Session() as session:
        client = await get_client(session, telegram_id)
        query = (
            select(CartItem, ProductSize, Product)
            .join(ProductSize, CartItem.size_id == ProductSize.id)
            .join(Product, ProductSize.product_id == Product.id)
            .where(CartItem.client_id == client.id)
            .order_by(CartItem.id)
        )
        result = await session.execute(query)
        items = []
        for item, size, product in result.all():
            # Если товар скрыт или закончился - убираем из корзины
            if size.quantity <= 0 or not product.is_active:
                await session.delete(item)
                continue
            # Если остаток уменьшился - уменьшаем количество в корзине
            if item.quantity > size.quantity:
                item.quantity = size.quantity
            items.append({
                "id": item.id,
                "name": product.name,
                "size": size.size,
                "price": product.price,
                "quantity": item.quantity,
                "stock": size.quantity,
            })
        await session.commit()
        return items


async def change_quantity(telegram_id, item_id, delta):
    # Меняет количество на delta (+1 или -1), не выходя за границы 1..остаток
    async with Session() as session:
        client = await get_client(session, telegram_id)
        item = await session.get(CartItem, item_id)
        if item is None or item.client_id != client.id:
            return None
        size = await session.get(ProductSize, item.size_id)
        new_quantity = item.quantity + delta
        message = None
        if new_quantity > size.quantity:
            new_quantity = size.quantity
            message = "В наличии только " + str(size.quantity) + " шт."
        if new_quantity < 1:
            new_quantity = 1
        item.quantity = new_quantity
        await session.commit()
        return message


async def remove_from_cart(telegram_id, item_id):
    async with Session() as session:
        client = await get_client(session, telegram_id)
        await session.execute(
            delete(CartItem).where(CartItem.id == item_id,
                                   CartItem.client_id == client.id))
        await session.commit()


async def clear_cart(telegram_id):
    async with Session() as session:
        client = await get_client(session, telegram_id)
        await session.execute(
            delete(CartItem).where(CartItem.client_id == client.id))
        await session.commit()


# ---------- Заказ ----------

async def create_order(telegram_id, data):
    # Создаёт заказ из корзины. Возвращает (номер заказа, None, сумма) или (None, текст ошибки, 0)
    async with Session() as session:
        client = await get_client(session, telegram_id)
        query = (
            select(CartItem, ProductSize, Product)
            .join(ProductSize, CartItem.size_id == ProductSize.id)
            .join(Product, ProductSize.product_id == Product.id)
            .where(CartItem.client_id == client.id)
            .order_by(CartItem.id)
        )
        result = await session.execute(query)
        rows = result.all()
        if not rows:
            return None, "Корзина пуста.", 0

        # Проверяем, что всё ещё есть в наличии нужное количество
        for item, size, product in rows:
            if not product.is_active or size.quantity < item.quantity:
                return None, ("Состав корзины изменился: некоторых товаров "
                              "не хватает. Проверьте корзину."), 0

        order = Order(
            client_id=client.id,
            status="not_confirmed",
            total=0,
            recipient_name=data["name"],
            phone=data["phone"],
            post_index=data["index"],
            city=data["city"],
            address="Белпочта, до востребования",
        )
        session.add(order)
        await session.flush()  # чтобы получить order.id

        total = 0
        for item, size, product in rows:
            session.add(OrderItem(order_id=order.id, size_id=size.id,
                                  quantity=item.quantity, price=product.price))
            size.quantity -= item.quantity     # списываем остаток
            total += product.price * item.quantity
            await session.delete(item)         # убираем из корзины
        order.total = total
        await session.commit()
        return order.id, None, total


# ---------- Просмотр заказов ----------

async def get_orders(telegram_id, limit=10):
    # Последние заказы пользователя (новые сверху)
    async with Session() as session:
        client = await get_client(session, telegram_id)
        result = await session.execute(
            select(Order).where(Order.client_id == client.id)
            .order_by(Order.id.desc()).limit(limit))
        return result.scalars().all()


async def get_order(telegram_id, order_id):
    # Заказ с составом. Возвращает (заказ, список позиций) или (None, None),
    # если заказа нет или он принадлежит другому пользователю
    async with Session() as session:
        client = await get_client(session, telegram_id)
        order = await session.get(Order, order_id)
        if order is None or order.client_id != client.id:
            return None, None
        query = (
            select(OrderItem, ProductSize, Product)
            .join(ProductSize, OrderItem.size_id == ProductSize.id)
            .join(Product, ProductSize.product_id == Product.id)
            .where(OrderItem.order_id == order_id)
            .order_by(OrderItem.id)
        )
        result = await session.execute(query)
        items = []
        for item, size, product in result.all():
            items.append({
                "name": product.name,
                "size": size.size,
                "price": item.price,
                "quantity": item.quantity,
            })
        return order, items


# ---------- Панель продавца ----------

async def get_all_categories():
    async with Session() as session:
        result = await session.execute(select(Category).order_by(Category.name))
        return result.scalars().all()


async def save_product(data):
    # Сохраняет новый товар (и новую категорию, если нужно). Возвращает id товара
    async with Session() as session:
        category_id = data.get("category_id")
        if category_id is None:
            # Если такая категория уже есть (с другим регистром букв), берём её
            name = data["new_category_name"]
            result = await session.execute(select(Category))
            for category in result.scalars().all():
                if category.name.lower() == name.lower():
                    category_id = category.id
            if category_id is None:
                category = Category(name=name)
                session.add(category)
                await session.flush()
                category_id = category.id

        product = Product(
            category_id=category_id,
            name=data["name"],
            description=data["description"],
            price=data["price"],
            photo_id=data["photo_id"],
            condition=data["condition"],
            is_active=True,
        )
        session.add(product)
        await session.flush()
        for size, quantity in data["sizes"].items():
            session.add(ProductSize(product_id=product.id, size=size, quantity=quantity))
        await session.commit()
        return product.id


PAGE_SIZE = 8


async def get_products_page(page):
    # Страница списка товаров для продавца (включая скрытые). Возвращает (товары, всего страниц)
    async with Session() as session:
        count = await session.scalar(select(func.count()).select_from(Product))
        pages = max(1, (count + PAGE_SIZE - 1) // PAGE_SIZE)
        result = await session.execute(
            select(Product).order_by(Product.name)
            .limit(PAGE_SIZE).offset(page * PAGE_SIZE))
        return result.scalars().all(), pages


async def get_product_admin(product_id):
    # Товар, все его размеры (в том числе с нулевым остатком) и название категории
    async with Session() as session:
        product = await session.get(Product, product_id)
        if product is None:
            return None, None, None
        result = await session.execute(
            select(ProductSize).where(ProductSize.product_id == product_id)
            .order_by(ProductSize.id))
        sizes = result.scalars().all()
        category = await session.get(Category, product.category_id)
        return product, sizes, category.name


async def toggle_product(product_id):
    # Скрывает товар или возвращает его в каталог
    async with Session() as session:
        product = await session.get(Product, product_id)
        if product is None:
            return
        product.is_active = not product.is_active
        await session.commit()


async def get_size(size_id):
    async with Session() as session:
        return await session.get(ProductSize, size_id)


async def set_quantity(size_id, quantity):
    async with Session() as session:
        size = await session.get(ProductSize, size_id)
        if size is not None:
            size.quantity = quantity
            await session.commit()


async def add_product_sizes(product_id, sizes):
    # Добавляет размеры к товару. Если размер уже есть - заменяет его количество
    async with Session() as session:
        result = await session.execute(
            select(ProductSize).where(ProductSize.product_id == product_id))
        existing = {}
        for size in result.scalars().all():
            existing[size.size] = size
        for name, quantity in sizes.items():
            if name in existing:
                existing[name].quantity = quantity
            else:
                session.add(ProductSize(product_id=product_id, size=name, quantity=quantity))
        await session.commit()


async def delete_product(product_id):
    # Удаляет товар, если его нет в оформленных заказах. Возвращает (успех, причина отказа)
    async with Session() as session:
        product = await session.get(Product, product_id)
        if product is None:
            return False, "Товар не найден."
        result = await session.execute(
            select(ProductSize.id).where(ProductSize.product_id == product_id))
        size_ids = result.scalars().all()
        if size_ids:
            used = await session.scalar(
                select(func.count()).select_from(OrderItem)
                .where(OrderItem.size_id.in_(size_ids)))
            if used:
                return False, ("Товар есть в оформленных заказах, поэтому его нельзя удалить. "
                               "Скройте его из каталога кнопкой «Скрыть товар».")
            await session.execute(delete(CartItem).where(CartItem.size_id.in_(size_ids)))
            await session.execute(delete(ProductSize).where(ProductSize.product_id == product_id))
        await session.delete(product)
        await session.commit()
        return True, None


# ---------- Заказы в панели продавца ----------

async def get_orders_by_status(status, limit=20):
    # Заказы с нужным статусом (новые сверху)
    async with Session() as session:
        result = await session.execute(
            select(Order).where(Order.status == status)
            .order_by(Order.id.desc()).limit(limit))
        return result.scalars().all()


async def get_order_admin(order_id):
    # Заказ, его состав и покупатель (для продавца). Если заказа нет: (None, None, None)
    async with Session() as session:
        order = await session.get(Order, order_id)
        if order is None:
            return None, None, None
        client = await session.get(Client, order.client_id)
        query = (
            select(OrderItem, ProductSize, Product)
            .join(ProductSize, OrderItem.size_id == ProductSize.id)
            .join(Product, ProductSize.product_id == Product.id)
            .where(OrderItem.order_id == order_id)
            .order_by(OrderItem.id)
        )
        result = await session.execute(query)
        items = []
        for item, size, product in result.all():
            items.append({
                "name": product.name,
                "size": size.size,
                "price": item.price,
                "quantity": item.quantity,
            })
        return order, items, client


async def confirm_order_by_seller(order_id):
    # Подтверждает оплату. Возвращает (Telegram ID покупателя, None) или (None, текст ошибки)
    async with Session() as session:
        order = await session.get(Order, order_id)
        if order is None:
            return None, "Заказ не найден."
        if order.status != "not_confirmed":
            return None, "Заказ уже обработан."
        order.status = "confirmed"
        client = await session.get(Client, order.client_id)
        await session.commit()
        return client.telegram_id, None


async def cancel_order_by_seller(order_id):
    # Отменяет неподтверждённый заказ и возвращает товары на склад
    async with Session() as session:
        order = await session.get(Order, order_id)
        if order is None:
            return None, "Заказ не найден."
        if order.status != "not_confirmed":
            return None, "Заказ уже обработан."
        result = await session.execute(
            select(OrderItem).where(OrderItem.order_id == order_id))
        for item in result.scalars().all():
            size = await session.get(ProductSize, item.size_id)
            size.quantity += item.quantity
        order.status = "cancelled"
        client = await session.get(Client, order.client_id)
        await session.commit()
        return client.telegram_id, None


async def get_stats():
    # Числа для статистики продавца
    async with Session() as session:
        stats = {}
        stats["all"] = await session.scalar(select(func.count()).select_from(Order))
        today = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
        stats["today"] = await session.scalar(
            select(func.count()).select_from(Order).where(Order.created_at >= today))
        for status in ("not_confirmed", "confirmed", "cancelled"):
            stats[status] = await session.scalar(
                select(func.count()).select_from(Order).where(Order.status == status))
        stats["sum"] = await session.scalar(
            select(func.coalesce(func.sum(Order.total), 0)).where(Order.status == "confirmed"))
        stats["clients"] = await session.scalar(select(func.count()).select_from(Client))
        return stats
