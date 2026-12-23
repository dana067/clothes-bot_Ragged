from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup


def main_menu_kb():
    rows = [
        [InlineKeyboardButton(text="Каталог", callback_data="catalog")],
        [
            InlineKeyboardButton(text="Корзина", callback_data="cart"),
            InlineKeyboardButton(text="Мои заказы", callback_data="orders"),
        ],
        [InlineKeyboardButton(text="Статус заказа", callback_data="status")],
        [InlineKeyboardButton(text="Связаться с продавцом", callback_data="contact")],
    ]
    return InlineKeyboardMarkup(inline_keyboard=rows)


def menu_only_kb():
    rows = [[InlineKeyboardButton(text="В главное меню", callback_data="menu")]]
    return InlineKeyboardMarkup(inline_keyboard=rows)


def categories_kb(categories):
    rows = [[InlineKeyboardButton(text="Подбор по размеру", callback_data="sizes")]]
    for category in categories:
        rows.append([InlineKeyboardButton(
            text=category.name, callback_data="cat:" + str(category.id))])
    rows.append([InlineKeyboardButton(text="В главное меню", callback_data="menu")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def sizes_kb(sizes):
    # Кнопки размеров, по три в ряду
    rows = []
    row = []
    for size in sizes:
        row.append(InlineKeyboardButton(text=size, callback_data="size:" + size))
        if len(row) == 3:
            rows.append(row)
            row = []
    if row:
        rows.append(row)
    rows.append([
        InlineKeyboardButton(text="Назад", callback_data="catalog"),
        InlineKeyboardButton(text="В главное меню", callback_data="menu"),
    ])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def products_kb(products, source, back_to, reset_button=False):
    # source - откуда открыт список (cat:1 или size:M), нужно для кнопки "Назад" в карточке
    # back_to - куда ведёт кнопка "Назад" в самом списке
    rows = []
    for product in products:
        text = product.name + " – {:.2f} BYN".format(product.price)
        rows.append([InlineKeyboardButton(
            text=text, callback_data="prod:" + str(product.id) + ":" + source)])
    nav = [InlineKeyboardButton(text="Назад", callback_data=back_to)]
    if reset_button:
        nav.append(InlineKeyboardButton(text="Сбросить размер", callback_data="catalog"))
    rows.append(nav)
    rows.append([InlineKeyboardButton(text="В главное меню", callback_data="menu")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def product_kb(back_to, sizes):
    # Кнопки размеров: нажатие на размер добавляет товар в корзину
    rows = []
    row = []
    for size in sizes:
        row.append(InlineKeyboardButton(text=size.size, callback_data="add:" + str(size.id)))
        if len(row) == 3:
            rows.append(row)
            row = []
    if row:
        rows.append(row)
    rows.append([
        InlineKeyboardButton(text="Назад", callback_data=back_to),
        InlineKeyboardButton(text="В главное меню", callback_data="menu"),
    ])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def empty_cart_kb():
    rows = [
        [InlineKeyboardButton(text="Перейти в каталог", callback_data="catalog")],
        [InlineKeyboardButton(text="В главное меню", callback_data="menu")],
    ]
    return InlineKeyboardMarkup(inline_keyboard=rows)


def cart_kb(items):
    # Кнопки с номерами позиций (по 5 в ряду): нажатие открывает экран позиции
    rows = []
    row = []
    number = 1
    for item in items:
        row.append(InlineKeyboardButton(
            text=str(number), callback_data="item:" + str(item["id"])))
        if len(row) == 5:
            rows.append(row)
            row = []
        number += 1
    if row:
        rows.append(row)
    rows.append([InlineKeyboardButton(text="Оформить заказ", callback_data="checkout")])
    rows.append([InlineKeyboardButton(text="Очистить корзину", callback_data="cart_clear")])
    rows.append([InlineKeyboardButton(text="В главное меню", callback_data="menu")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def item_kb(item):
    # Экран одной позиции корзины
    item_id = str(item["id"])
    rows = []
    # Менять количество можно, только если в наличии несколько штук
    if item["stock"] > 1:
        rows.append([
            InlineKeyboardButton(text="−", callback_data="dec:" + item_id),
            InlineKeyboardButton(text=str(item["quantity"]) + " шт.", callback_data="noop"),
            InlineKeyboardButton(text="+", callback_data="inc:" + item_id),
        ])
    rows.append([InlineKeyboardButton(text="Убрать из корзины", callback_data="del:" + item_id)])
    rows.append([InlineKeyboardButton(text="Назад к корзине", callback_data="cart")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def cancel_checkout_kb():
    rows = [[InlineKeyboardButton(text="Отменить оформление", callback_data="order_cancel")]]
    return InlineKeyboardMarkup(inline_keyboard=rows)


def confirm_order_kb():
    rows = [
        [InlineKeyboardButton(text="Подтвердить заказ", callback_data="order_confirm")],
        [InlineKeyboardButton(text="Отменить оформление", callback_data="order_cancel")],
    ]
    return InlineKeyboardMarkup(inline_keyboard=rows)


def after_order_kb():
    rows = [
        [InlineKeyboardButton(text="Мои заказы", callback_data="orders")],
        [InlineKeyboardButton(text="В главное меню", callback_data="menu")],
    ]
    return InlineKeyboardMarkup(inline_keyboard=rows)


def to_cart_kb():
    rows = [[InlineKeyboardButton(text="Перейти в корзину", callback_data="cart")]]
    return InlineKeyboardMarkup(inline_keyboard=rows)


def orders_kb(orders):
    rows = []
    for order in orders:
        text = ("№" + str(order.id) + " · " + order.created_at.strftime("%d.%m.%Y")
                + " · {:.2f} BYN".format(order.total))
        rows.append([InlineKeyboardButton(text=text, callback_data="order:" + str(order.id))])
    rows.append([InlineKeyboardButton(text="В главное меню", callback_data="menu")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def order_card_kb():
    rows = [
        [InlineKeyboardButton(text="К списку заказов", callback_data="orders")],
        [InlineKeyboardButton(text="В главное меню", callback_data="menu")],
    ]
    return InlineKeyboardMarkup(inline_keyboard=rows)


def status_kb(order_id):
    rows = [
        [InlineKeyboardButton(text="Подробнее о заказе", callback_data="order:" + str(order_id))],
        [InlineKeyboardButton(text="В главное меню", callback_data="menu")],
    ]
    return InlineKeyboardMarkup(inline_keyboard=rows)


def contact_cancel_kb():
    rows = [[InlineKeyboardButton(text="Отмена", callback_data="menu")]]
    return InlineKeyboardMarkup(inline_keyboard=rows)


def paid_kb(order_id):
    rows = [[InlineKeyboardButton(text="Я оплатил", callback_data="paid:" + str(order_id))]]
    return InlineKeyboardMarkup(inline_keyboard=rows)
