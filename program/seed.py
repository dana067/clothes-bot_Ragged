import asyncio

from sqlalchemy import select

from database import Session, init_db
from models import Category, Product, ProductSize

# Тестовые товары: (название, описание, цена, состояние, {размер: количество})
DATA = {
    "Футболки": [
        ("Футболка Nirvana", "Хлопок, винтажный принт.", 25, "used", {"S": 1, "M": 3, "L": 2}),
        ("Футболка базовая белая", "Плотный хлопок, новая.", 18.5, "new", {"M": 5, "L": 5}),
    ],
    "Джинсы": [
        ("Джинсы Levi's 501", "Классический прямой крой.", 60, "used", {"30": 1, "32": 1}),
        ("Джинсы Wrangler", "Тёмно-синие, почти новые.", 55, "used", {"32": 2, "34": 1}),
    ],
    "Куртки": [
        ("Куртка джинсовая", "Оверсайз, лёгкая.", 75, "used", {"M": 1}),
        ("Куртка-бомбер", "Новая, чёрная.", 120, "new", {"S": 2, "M": 2, "L": 2}),
    ],
}


async def main():
    await init_db()
    async with Session() as session:
        result = await session.execute(select(Category))
        if result.first() is not None:
            print("В базе уже есть данные, ничего не добавлено.")
            return
        for category_name, products in DATA.items():
            category = Category(name=category_name)
            session.add(category)
            await session.flush()  # чтобы получить category.id
            for name, description, price, condition, sizes in products:
                product = Product(category_id=category.id, name=name,
                                  description=description, price=price,
                                  condition=condition)
                session.add(product)
                await session.flush()
                for size, quantity in sizes.items():
                    session.add(ProductSize(product_id=product.id,
                                            size=size, quantity=quantity))
        await session.commit()
        print("Тестовые товары добавлены.")


if __name__ == "__main__":
    asyncio.run(main())
