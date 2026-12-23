from aiogram import F, Router
from aiogram.filters import Command, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message

from aiogram.exceptions import TelegramAPIError

from config import ADMIN_ID, PAYMENT_INFO
from handlers_user import show
from keyboards import paid_kb
from keyboards_admin import (admin_menu_kb, after_save_kb, back_to_product_kb,
                             cancel_kb, category_kb, condition_kb,
                             confirm_cancel_kb, confirm_delete_kb,
                             order_admin_kb, orders_list_kb, photo_kb,
                             product_admin_kb, products_list_kb, save_kb,
                             sizes_admin_kb, to_admin_kb)
from queries import (add_product_sizes, cancel_order_by_seller,
                     confirm_order_by_seller, delete_product, get_all_categories,
                     get_order_admin, get_orders_by_status, get_product_admin,
                     get_stats,
                     get_products_page, get_size, save_product, set_quantity,
                     toggle_product)
from texts import order_details, status_name
from validators import check_product_name, parse_price, parse_sizes

router = Router()
# Все обработчики этого файла работают только для продавца (по Telegram ID)
router.message.filter(F.from_user.id == ADMIN_ID)
router.callback_query.filter(F.from_user.id == ADMIN_ID)

ADMIN_TEXT = "С возвращением! Желаете добавить новые товары или же посмотреть статистику?"


# Шаги добавления товара
class AddProduct(StatesGroup):
    photo = State()
    name = State()
    description = State()
    price = State()
    condition = State()
    category = State()
    new_category = State()
    sizes = State()
    confirm = State()


@router.message(Command("admin"))
async def cmd_admin(message: Message, state: FSMContext):
    await state.clear()
    await message.answer(ADMIN_TEXT, reply_markup=admin_menu_kb())


@router.callback_query(F.data == "adm:menu")
async def admin_menu(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    await show(callback, ADMIN_TEXT, admin_menu_kb())
    await callback.answer()


@router.callback_query(F.data == "adm:stub")
async def admin_stub(callback: CallbackQuery):
    await callback.answer("Этот раздел появится на следующих шагах", show_alert=True)


# ---------- Добавление товара ----------

@router.callback_query(F.data == "adm:add")
async def add_start(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    await state.set_state(AddProduct.photo)
    await show(callback, "Добавление товара.\n\nОтправьте фото товара:", photo_kb())
    await callback.answer()


@router.message(AddProduct.photo, F.photo)
async def add_photo(message: Message, state: FSMContext):
    await state.update_data(photo_id=message.photo[-1].file_id)  # самое большое фото
    await state.set_state(AddProduct.name)
    await message.answer("Введите название товара:", reply_markup=cancel_kb())


@router.message(AddProduct.photo)
async def add_photo_error(message: Message):
    await message.answer("Отправьте именно фото (не файл) или нажмите «Без фото».",
                         reply_markup=photo_kb())


@router.callback_query(F.data == "adm:nophoto", StateFilter(AddProduct.photo))
async def add_no_photo(callback: CallbackQuery, state: FSMContext):
    await state.update_data(photo_id=None)
    await state.set_state(AddProduct.name)
    await callback.message.answer("Введите название товара:", reply_markup=cancel_kb())
    await callback.answer()


@router.message(AddProduct.name)
async def add_name(message: Message, state: FSMContext):
    text = (message.text or "").strip()
    if not check_product_name(text):
        await message.answer("Название должно быть от 2 до 100 символов. Попробуйте ещё раз:",
                             reply_markup=cancel_kb())
        return
    await state.update_data(name=text)
    await state.set_state(AddProduct.description)
    await message.answer("Введите описание товара (до 600 символов). "
                         "Если описание не нужно, отправьте «-»:", reply_markup=cancel_kb())


@router.message(AddProduct.description)
async def add_description(message: Message, state: FSMContext):
    text = (message.text or "").strip()
    if not text or len(text) > 600:
        await message.answer("Описание должно быть текстом до 600 символов (или «-»). "
                             "Попробуйте ещё раз:", reply_markup=cancel_kb())
        return
    if text == "-":
        text = None
    await state.update_data(description=text)
    await state.set_state(AddProduct.price)
    await message.answer("Введите цену в BYN, например: 25 или 25.50", reply_markup=cancel_kb())


@router.message(AddProduct.price)
async def add_price(message: Message, state: FSMContext):
    price = parse_price(message.text or "")
    if price is None:
        await message.answer("Неверная цена. Введите число больше нуля, например: 25 или 25.50",
                             reply_markup=cancel_kb())
        return
    await state.update_data(price=price)
    await state.set_state(AddProduct.condition)
    await message.answer("Выберите состояние товара:", reply_markup=condition_kb())


@router.callback_query(F.data.startswith("cond:"), StateFilter(AddProduct.condition))
async def add_condition(callback: CallbackQuery, state: FSMContext):
    await state.update_data(condition=callback.data.split(":")[1])
    await state.set_state(AddProduct.category)
    categories = await get_all_categories()
    await show(callback, "Выберите категорию или создайте новую:", category_kb(categories))
    await callback.answer()


@router.callback_query(F.data.startswith("catsel:"), StateFilter(AddProduct.category))
async def add_category(callback: CallbackQuery, state: FSMContext):
    category_id = int(callback.data.split(":")[1])
    categories = await get_all_categories()
    name = ""
    for category in categories:
        if category.id == category_id:
            name = category.name
    await state.update_data(category_id=category_id, category_name=name)
    await state.set_state(AddProduct.sizes)
    await ask_sizes(callback.message)
    await callback.answer()


@router.callback_query(F.data == "catnew", StateFilter(AddProduct.category))
async def add_new_category(callback: CallbackQuery, state: FSMContext):
    await state.set_state(AddProduct.new_category)
    await show(callback, "Введите название новой категории:", cancel_kb())
    await callback.answer()


@router.message(AddProduct.new_category)
async def add_new_category_name(message: Message, state: FSMContext):
    text = (message.text or "").strip()
    if not 2 <= len(text) <= 50:
        await message.answer("Название категории должно быть от 2 до 50 символов. "
                             "Попробуйте ещё раз:", reply_markup=cancel_kb())
        return
    await state.update_data(category_id=None, new_category_name=text, category_name=text)
    await state.set_state(AddProduct.sizes)
    await ask_sizes(message)


async def ask_sizes(message):
    await message.answer(
        "Введите размеры и количество каждого размера через запятую.\n"
        "Пример: S:1, M:3, L:2\n"
        "Для одного размера, например: 42:2", reply_markup=cancel_kb())


@router.message(AddProduct.sizes)
async def add_sizes(message: Message, state: FSMContext):
    sizes, error = parse_sizes(message.text or "")
    if error:
        await message.answer(error, reply_markup=cancel_kb())
        return
    await state.update_data(sizes=sizes)
    await state.set_state(AddProduct.confirm)

    data = await state.get_data()
    if data["condition"] == "used":
        condition = "б/у"
    else:
        condition = "новое"
    size_lines = []
    for size, quantity in sizes.items():
        size_lines.append(size + " – " + str(quantity) + " шт.")
    text = "Проверьте товар:\n\n"
    text += "Название: " + data["name"] + "\n"
    text += "Описание: " + (data["description"] or "нет") + "\n"
    text += "Цена: {:.2f} BYN\n".format(data["price"])
    text += "Состояние: " + condition + "\n"
    text += "Категория: " + data["category_name"] + "\n"
    text += "Размеры: " + ", ".join(size_lines)
    if data["photo_id"]:
        await message.answer_photo(data["photo_id"], caption=text, reply_markup=save_kb())
    else:
        await message.answer(text + "\nФото: нет", reply_markup=save_kb())


@router.callback_query(F.data == "adm:save", StateFilter(AddProduct.confirm))
async def add_save(callback: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    await state.clear()  # сразу сбрасываем, чтобы товар не сохранился дважды
    product_id = await save_product(data)
    await show(callback, "Товар «" + data["name"] + "» добавлен в каталог (№" + str(product_id) + ").",
               after_save_kb())
    await callback.answer()


@router.callback_query(F.data == "adm:save")
async def add_save_old(callback: CallbackQuery):
    await callback.answer("Эта форма уже закрыта. Начните добавление заново.", show_alert=True)


# ---------- Управление товарами ----------

class EditProduct(StatesGroup):
    quantity = State()
    new_sizes = State()


@router.callback_query(F.data.startswith("adm:plist:"))
async def products_list(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    page = int(callback.data.split(":")[2])
    products, pages = await get_products_page(page)
    if not products and page > 0:
        page = 0
        products, pages = await get_products_page(page)
    if not products:
        await show(callback, "В каталоге пока нет товаров.", admin_menu_kb())
    else:
        text = "Товары (страница " + str(page + 1) + " из " + str(pages) + "):"
        await show(callback, text, products_list_kb(products, page, pages))
    await callback.answer()


async def send_product_card(message, product_id):
    # Отправляет карточку товара для продавца (с фото, если оно есть)
    product, sizes, category_name = await get_product_admin(product_id)
    if product is None:
        await message.answer("Товар не найден.")
        return
    if product.condition == "used":
        condition = "б/у"
    else:
        condition = "новое"
    if product.is_active:
        status = "показывается в каталоге"
    else:
        status = "скрыт"
    size_lines = []
    for size in sizes:
        size_lines.append(size.size + " – " + str(size.quantity) + " шт.")
    text = product.name + "\n\n"
    if product.description:
        text += product.description + "\n\n"
    text += "Цена: {:.2f} BYN\n".format(product.price)
    text += "Состояние: " + condition + "\n"
    text += "Категория: " + category_name + "\n"
    text += "Статус: " + status + "\n"
    text += "Размеры: " + ", ".join(size_lines)
    keyboard = product_admin_kb(product)
    if product.photo_id:
        await message.answer_photo(product.photo_id, caption=text, reply_markup=keyboard)
    else:
        await message.answer(text, reply_markup=keyboard)


@router.callback_query(F.data.startswith("adm:pr:"))
async def open_product(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    product_id = int(callback.data.split(":")[2])
    await callback.message.delete()
    await send_product_card(callback.message, product_id)
    await callback.answer()


@router.callback_query(F.data.startswith("adm:toggle:"))
async def toggle(callback: CallbackQuery):
    product_id = int(callback.data.split(":")[2])
    await toggle_product(product_id)
    await callback.message.delete()
    await send_product_card(callback.message, product_id)
    await callback.answer("Готово")


@router.callback_query(F.data.startswith("adm:qty:"))
async def choose_size(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    product_id = int(callback.data.split(":")[2])
    product, sizes, category_name = await get_product_admin(product_id)
    if product is None:
        await callback.answer("Товар не найден", show_alert=True)
        return
    await show(callback, "Выберите размер, количество которого нужно изменить:",
               sizes_admin_kb(product_id, sizes))
    await callback.answer()


@router.callback_query(F.data.startswith("adm:qsz:"))
async def ask_quantity(callback: CallbackQuery, state: FSMContext):
    size_id = int(callback.data.split(":")[2])
    size = await get_size(size_id)
    if size is None:
        await callback.answer("Размер не найден", show_alert=True)
        return
    await state.set_state(EditProduct.quantity)
    await state.update_data(size_id=size_id, product_id=size.product_id)
    await show(callback, "Размер " + size.size + ": сейчас " + str(size.quantity) + " шт.\n"
               "Введите новое количество (от 0 до 999). 0 – размер снимается с продажи:",
               back_to_product_kb(size.product_id))
    await callback.answer()


@router.message(EditProduct.quantity)
async def save_quantity(message: Message, state: FSMContext):
    text = (message.text or "").strip()
    data = await state.get_data()
    if not text.isdigit() or int(text) > 999:
        await message.answer("Введите целое число от 0 до 999:",
                             reply_markup=back_to_product_kb(data["product_id"]))
        return
    await set_quantity(data["size_id"], int(text))
    await state.clear()
    await message.answer("Количество обновлено.")
    await send_product_card(message, data["product_id"])


@router.callback_query(F.data.startswith("adm:newsize:"))
async def ask_new_sizes(callback: CallbackQuery, state: FSMContext):
    product_id = int(callback.data.split(":")[2])
    await state.set_state(EditProduct.new_sizes)
    await state.update_data(product_id=product_id)
    await show(callback, "Введите новые размеры и количество, например: L:2 или XL:1, XXL:1.\n"
               "Если такой размер уже есть, его количество будет заменено.",
               back_to_product_kb(product_id))
    await callback.answer()


@router.message(EditProduct.new_sizes)
async def save_new_sizes(message: Message, state: FSMContext):
    data = await state.get_data()
    sizes, error = parse_sizes(message.text or "")
    if error:
        await message.answer(error, reply_markup=back_to_product_kb(data["product_id"]))
        return
    await add_product_sizes(data["product_id"], sizes)
    await state.clear()
    await message.answer("Размеры сохранены.")
    await send_product_card(message, data["product_id"])


@router.callback_query(F.data.startswith("adm:del:"))
async def ask_delete(callback: CallbackQuery):
    product_id = int(callback.data.split(":")[2])
    product, sizes, category_name = await get_product_admin(product_id)
    if product is None:
        await callback.answer("Товар не найден", show_alert=True)
        return
    await show(callback, "Удалить товар «" + product.name + "»?\n"
               "Это действие нельзя отменить.", confirm_delete_kb(product_id))
    await callback.answer()


@router.callback_query(F.data.startswith("adm:delok:"))
async def do_delete(callback: CallbackQuery):
    product_id = int(callback.data.split(":")[2])
    ok, reason = await delete_product(product_id)
    if not ok:
        await callback.answer(reason, show_alert=True)
        return
    products, pages = await get_products_page(0)
    if products:
        await show(callback, "Товар удалён.\n\nТовары (страница 1 из " + str(pages) + "):",
                   products_list_kb(products, 0, pages))
    else:
        await show(callback, "Товар удалён. В каталоге больше нет товаров.", admin_menu_kb())
    await callback.answer()


# ---------- Заказы ----------

@router.callback_query(F.data == "adm:olist")
async def new_orders(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    orders = await get_orders_by_status("not_confirmed")
    if not orders:
        await show(callback, "Новых заказов нет.", to_admin_kb())
    else:
        await show(callback, "Новые заказы (ожидают подтверждения):", orders_list_kb(orders))
    await callback.answer()


async def show_order_card(callback, order_id):
    order, items, client = await get_order_admin(order_id)
    if order is None:
        await callback.answer("Заказ не найден", show_alert=True)
        return
    text = ("Заказ №" + str(order.id) + " от " + order.created_at.strftime("%d.%m.%Y %H:%M") + "\n"
            + "Статус: " + status_name(order.status) + "\n"
            + "Пользователь: " + (client.full_name or "без имени"))
    if client.username:
        text += " (@" + client.username + ")"
    text += "\n\n" + order_details(order, items)
    await show(callback, text, order_admin_kb(order))
    await callback.answer()


@router.callback_query(F.data.startswith("adm:order:"))
async def open_order(callback: CallbackQuery):
    await show_order_card(callback, int(callback.data.split(":")[2]))


@router.callback_query(F.data.startswith("adm:req:"))
async def send_requisites(callback: CallbackQuery):
    order_id = int(callback.data.split(":")[2])
    order, items, client = await get_order_admin(order_id)
    if order is None or order.status != "not_confirmed":
        await callback.answer("Заказ уже обработан или не найден", show_alert=True)
        return
    text = ("Заказ №" + str(order.id) + ". Сумма к оплате: {:.2f} BYN\n\n".format(order.total)
            + "Реквизиты для оплаты:\n" + PAYMENT_INFO + "\n\n"
            + "После оплаты нажмите кнопку «Я оплатил».")
    try:
        await callback.bot.send_message(client.telegram_id, text, reply_markup=paid_kb(order.id))
    except TelegramAPIError as error:
        print("Не удалось отправить реквизиты:", error)
        await callback.answer("Не удалось отправить сообщение пользователю", show_alert=True)
        return
    await callback.answer("Реквизиты отправлены пользователю", show_alert=True)


async def notify_user(callback, telegram_id, text):
    # Отправляет сообщение пользователю, при ошибке предупреждает продавца
    try:
        await callback.bot.send_message(telegram_id, text)
    except TelegramAPIError as error:
        print("Не удалось уведомить пользователя:", error)
        await callback.message.answer("Не удалось отправить уведомление пользователю.")


@router.callback_query(F.data.startswith("adm:confirm:"))
async def confirm_order(callback: CallbackQuery):
    order_id = int(callback.data.split(":")[2])
    telegram_id, error = await confirm_order_by_seller(order_id)
    if error:
        await callback.answer(error, show_alert=True)
        return
    await notify_user(callback, telegram_id, "Оплата заказа №" + str(order_id)
                      + " получена. Статус заказа: подтверждён. Спасибо за покупку!")
    await show_order_card(callback, order_id)


@router.callback_query(F.data.startswith("adm:cancel:"))
async def ask_cancel(callback: CallbackQuery):
    order_id = int(callback.data.split(":")[2])
    await show(callback, "Отменить заказ №" + str(order_id) + "?\n"
               "Товары вернутся в наличие, пользователь получит уведомление.",
               confirm_cancel_kb(order_id))
    await callback.answer()


@router.callback_query(F.data.startswith("adm:cancelok:"))
async def do_cancel(callback: CallbackQuery):
    order_id = int(callback.data.split(":")[2])
    telegram_id, error = await cancel_order_by_seller(order_id)
    if error:
        await callback.answer(error, show_alert=True)
        return
    await notify_user(callback, telegram_id, "Заказ №" + str(order_id)
                      + " отменён продавцом. Если есть вопросы, напишите продавцу через "
                        "«Связаться с продавцом».")
    await show_order_card(callback, order_id)


# ---------- Статистика ----------

@router.callback_query(F.data == "adm:stats")
async def show_stats(callback: CallbackQuery):
    s = await get_stats()
    text = ("Статистика магазина\n\n"
            + "Пользователей в боте: " + str(s["clients"]) + "\n"
            + "Всего заказов: " + str(s["all"]) + "\n"
            + "Заказов сегодня: " + str(s["today"]) + "\n\n"
            + "Не подтверждено: " + str(s["not_confirmed"]) + "\n"
            + "Подтверждено: " + str(s["confirmed"]) + "\n"
            + "Отменено: " + str(s["cancelled"]) + "\n\n"
            + "Сумма подтверждённых заказов: {:.2f} BYN".format(s["sum"]))
    await show(callback, text, to_admin_kb())
    await callback.answer()
