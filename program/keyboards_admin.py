from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup


def admin_menu_kb():
    rows = [
        [InlineKeyboardButton(text="Новые заказы", callback_data="adm:olist")],
        [InlineKeyboardButton(text="Товары", callback_data="adm:plist:0")],
        [InlineKeyboardButton(text="Добавить товар", callback_data="adm:add")],
        [InlineKeyboardButton(text="Статистика", callback_data="adm:stats")],
        [InlineKeyboardButton(text="Меню покупателя", callback_data="menu")],
    ]
    return InlineKeyboardMarkup(inline_keyboard=rows)


def cancel_kb():
    rows = [[InlineKeyboardButton(text="Отменить", callback_data="adm:menu")]]
    return InlineKeyboardMarkup(inline_keyboard=rows)


def photo_kb():
    rows = [
        [InlineKeyboardButton(text="Без фото", callback_data="adm:nophoto")],
        [InlineKeyboardButton(text="Отменить", callback_data="adm:menu")],
    ]
    return InlineKeyboardMarkup(inline_keyboard=rows)


def condition_kb():
    rows = [
        [
            InlineKeyboardButton(text="Новое", callback_data="cond:new"),
            InlineKeyboardButton(text="Б/у", callback_data="cond:used"),
        ],
        [InlineKeyboardButton(text="Отменить", callback_data="adm:menu")],
    ]
    return InlineKeyboardMarkup(inline_keyboard=rows)


def category_kb(categories):
    rows = []
    for category in categories:
        rows.append([InlineKeyboardButton(
            text=category.name, callback_data="catsel:" + str(category.id))])
    rows.append([InlineKeyboardButton(text="Новая категория", callback_data="catnew")])
    rows.append([InlineKeyboardButton(text="Отменить", callback_data="adm:menu")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def save_kb():
    rows = [
        [InlineKeyboardButton(text="Сохранить товар", callback_data="adm:save")],
        [InlineKeyboardButton(text="Отменить", callback_data="adm:menu")],
    ]
    return InlineKeyboardMarkup(inline_keyboard=rows)


def after_save_kb():
    rows = [
        [InlineKeyboardButton(text="Добавить ещё товар", callback_data="adm:add")],
        [InlineKeyboardButton(text="В админ-панель", callback_data="adm:menu")],
    ]
    return InlineKeyboardMarkup(inline_keyboard=rows)


def products_list_kb(products, page, pages):
    rows = []
    for product in products:
        text = product.name + " – {:.2f} BYN".format(product.price)
        if not product.is_active:
            text += " [скрыт]"
        rows.append([InlineKeyboardButton(text=text, callback_data="adm:pr:" + str(product.id))])
    nav = []
    if page > 0:
        nav.append(InlineKeyboardButton(text="« Пред.", callback_data="adm:plist:" + str(page - 1)))
    if page < pages - 1:
        nav.append(InlineKeyboardButton(text="След. »", callback_data="adm:plist:" + str(page + 1)))
    if nav:
        rows.append(nav)
    rows.append([InlineKeyboardButton(text="В админ-панель", callback_data="adm:menu")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def product_admin_kb(product):
    pid = str(product.id)
    if product.is_active:
        toggle_text = "Скрыть товар"
    else:
        toggle_text = "Показать товар"
    rows = [
        [InlineKeyboardButton(text=toggle_text, callback_data="adm:toggle:" + pid)],
        [InlineKeyboardButton(text="Изменить количество", callback_data="adm:qty:" + pid)],
        [InlineKeyboardButton(text="Удалить товар", callback_data="adm:del:" + pid)],
        [InlineKeyboardButton(text="К списку товаров", callback_data="adm:plist:0")],
        [InlineKeyboardButton(text="В админ-панель", callback_data="adm:menu")],
    ]
    return InlineKeyboardMarkup(inline_keyboard=rows)


def sizes_admin_kb(product_id, sizes):
    rows = []
    for size in sizes:
        text = size.size + " – " + str(size.quantity) + " шт."
        rows.append([InlineKeyboardButton(text=text, callback_data="adm:qsz:" + str(size.id))])
    rows.append([InlineKeyboardButton(text="Добавить размер", callback_data="adm:newsize:" + str(product_id))])
    rows.append([InlineKeyboardButton(text="Назад к товару", callback_data="adm:pr:" + str(product_id))])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def back_to_product_kb(product_id):
    rows = [[InlineKeyboardButton(text="Отмена", callback_data="adm:pr:" + str(product_id))]]
    return InlineKeyboardMarkup(inline_keyboard=rows)


def confirm_delete_kb(product_id):
    rows = [
        [InlineKeyboardButton(text="Да, удалить", callback_data="adm:delok:" + str(product_id))],
        [InlineKeyboardButton(text="Нет, оставить", callback_data="adm:pr:" + str(product_id))],
    ]
    return InlineKeyboardMarkup(inline_keyboard=rows)


def orders_list_kb(orders):
    rows = []
    for order in orders:
        text = ("№" + str(order.id) + " · " + order.created_at.strftime("%d.%m %H:%M")
                + " · {:.2f} BYN".format(order.total))
        rows.append([InlineKeyboardButton(text=text, callback_data="adm:order:" + str(order.id))])
    rows.append([InlineKeyboardButton(text="В админ-панель", callback_data="adm:menu")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def order_admin_kb(order):
    oid = str(order.id)
    rows = []
    if order.status == "not_confirmed":
        rows.append([InlineKeyboardButton(text="Отправить реквизиты", callback_data="adm:req:" + oid)])
        rows.append([InlineKeyboardButton(text="Подтвердить оплату", callback_data="adm:confirm:" + oid)])
        rows.append([InlineKeyboardButton(text="Отменить заказ", callback_data="adm:cancel:" + oid)])
    rows.append([InlineKeyboardButton(text="К новым заказам", callback_data="adm:olist")])
    rows.append([InlineKeyboardButton(text="В админ-панель", callback_data="adm:menu")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def confirm_cancel_kb(order_id):
    rows = [
        [InlineKeyboardButton(text="Да, отменить заказ", callback_data="adm:cancelok:" + str(order_id))],
        [InlineKeyboardButton(text="Нет, оставить", callback_data="adm:order:" + str(order_id))],
    ]
    return InlineKeyboardMarkup(inline_keyboard=rows)


def open_order_kb(order_id):
    rows = [[InlineKeyboardButton(text="Открыть заказ", callback_data="adm:order:" + str(order_id))]]
    return InlineKeyboardMarkup(inline_keyboard=rows)


def to_admin_kb():
    rows = [[InlineKeyboardButton(text="В админ-панель", callback_data="adm:menu")]]
    return InlineKeyboardMarkup(inline_keyboard=rows)
