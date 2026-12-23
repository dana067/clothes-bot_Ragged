from aiogram import F, Router
from aiogram.exceptions import TelegramBadRequest
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from keyboards import (cart_kb, categories_kb, empty_cart_kb, item_kb,
                       main_menu_kb, menu_only_kb, product_kb, products_kb, sizes_kb)
from texts import cart_lines
from queries import (add_to_cart, change_quantity, clear_cart,
                     get_available_sizes, get_cart, get_categories, get_product,
                     get_products, get_products_by_size, get_sizes_in_stock,
                     register_client, remove_from_cart)

router = Router()

WELCOME = (
    "Добро пожаловать в бот магазина одежды RAGGED!\n"
    "Здесь Вы можете ознакомиться с ассортиментом и оформить заказ."
)


async def show(callback, text, keyboard):
    # Показывает экран: меняет текст сообщения или заменяет сообщение с фото
    message = callback.message
    if message.photo:
        await message.delete()
        await message.answer(text, reply_markup=keyboard)
    else:
        try:
            await message.edit_text(text, reply_markup=keyboard)
        except TelegramBadRequest:
            pass  # текст не изменился (кнопку нажали повторно)


@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext):
    await state.clear()  # сбрасываем незавершённое оформление заказа
    user = message.from_user
    await register_client(user.id, user.username, user.full_name)
    await message.answer(WELCOME, reply_markup=main_menu_kb())


@router.callback_query(F.data == "menu")
async def show_menu(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    await show(callback, WELCOME, main_menu_kb())
    await callback.answer()


@router.callback_query(F.data == "catalog")
async def show_catalog(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    categories = await get_categories()
    if not categories:
        await show(callback, "Каталог пока пуст.", menu_only_kb())
    else:
        await show(callback, "Выберите категорию:", categories_kb(categories))
    await callback.answer()


@router.callback_query(F.data.startswith("cat:"))
async def show_category(callback: CallbackQuery):
    category_id = int(callback.data.split(":")[1])
    products = await get_products(category_id)
    if not products:
        await callback.answer("В этой категории пока нет товаров", show_alert=True)
        return
    keyboard = products_kb(products, "cat:" + str(category_id), "catalog")
    await show(callback, "Выберите товар:", keyboard)
    await callback.answer()


@router.callback_query(F.data == "sizes")
async def show_sizes(callback: CallbackQuery):
    sizes = await get_available_sizes()
    if not sizes:
        await callback.answer("Товаров в наличии пока нет", show_alert=True)
        return
    await show(callback, "Выберите свой размер:", sizes_kb(sizes))
    await callback.answer()


@router.callback_query(F.data.startswith("size:"))
async def show_size_products(callback: CallbackQuery):
    size = callback.data.split(":", 1)[1]
    products = await get_products_by_size(size)
    if not products:
        await callback.answer("Товаров этого размера нет в наличии", show_alert=True)
        return
    keyboard = products_kb(products, "size:" + size, "sizes", reset_button=True)
    await show(callback, "Товары размера " + size + ":", keyboard)
    await callback.answer()


@router.callback_query(F.data.startswith("prod:"))
async def show_product(callback: CallbackQuery):
    # Формат: prod:ID:откуда_пришли (например prod:5:cat:1 или prod:5:size:M)
    parts = callback.data.split(":", 2)
    product_id = int(parts[1])
    back_to = parts[2]
    product = await get_product(product_id)
    sizes = await get_sizes_in_stock(product_id)
    if product is None or not product.is_active or not sizes:
        await callback.answer("Товар недоступен", show_alert=True)
        return

    if product.condition == "used":
        condition = "б/у"
    else:
        condition = "новое"
    size_names = []
    for size in sizes:
        size_names.append(size.size)

    text = product.name + "\n\n"
    if product.description:
        text += product.description + "\n\n"
    text += "Цена: {:.2f} BYN\n".format(product.price)
    text += "Состояние: " + condition + "\n"
    text += "Размеры в наличии: " + ", ".join(size_names) + "\n\n"
    text += "Нажмите на размер, чтобы добавить товар в корзину."

    keyboard = product_kb(back_to, sizes)
    if product.photo_id:
        await callback.message.delete()
        await callback.message.answer_photo(
            product.photo_id, caption=text, reply_markup=keyboard)
    else:
        await show(callback, text, keyboard)
    await callback.answer()


@router.callback_query(F.data.startswith("add:"))
async def add_item(callback: CallbackQuery):
    size_id = int(callback.data.split(":")[1])
    message = await add_to_cart(callback.from_user.id, size_id)
    await callback.answer(message)


async def show_cart_screen(callback):
    # Собирает текст корзины и показывает его
    items = await get_cart(callback.from_user.id)
    if not items:
        await show(callback, "Ваша корзина пуста.", empty_cart_kb())
        return
    lines, total = cart_lines(items)
    text = "Ваша корзина:\n\n" + lines
    text += "\nИтого: {:.2f} BYN\n\n".format(total)
    text += "Чтобы изменить количество или убрать товар, нажмите номер позиции."
    await show(callback, text, cart_kb(items))


async def show_item_screen(callback, item_id):
    # Экран одной позиции: количество, сумма, кнопки + - и "Убрать"
    items = await get_cart(callback.from_user.id)
    for item in items:
        if item["id"] == item_id:
            cost = item["price"] * item["quantity"]
            text = (item["name"] + ", размер " + item["size"] + "\n\n"
                    + "Цена: {:.2f} BYN\n".format(item["price"])
                    + "Количество: " + str(item["quantity"]) + " шт.\n"
                    + "Сумма: {:.2f} BYN".format(cost))
            await show(callback, text, item_kb(item))
            return
    await show_cart_screen(callback)  # позиции уже нет - возвращаемся в корзину


@router.callback_query(F.data == "cart")
async def show_cart(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    await show_cart_screen(callback)
    await callback.answer()


@router.callback_query(F.data.startswith("item:"))
async def open_item(callback: CallbackQuery):
    await show_item_screen(callback, int(callback.data.split(":")[1]))
    await callback.answer()


@router.callback_query(F.data.startswith("inc:") | F.data.startswith("dec:"))
async def change_item(callback: CallbackQuery):
    action, item_id = callback.data.split(":")
    if action == "inc":
        delta = 1
    else:
        delta = -1
    message = await change_quantity(callback.from_user.id, int(item_id), delta)
    await show_item_screen(callback, int(item_id))
    await callback.answer(message)


@router.callback_query(F.data.startswith("del:"))
async def delete_item(callback: CallbackQuery):
    item_id = int(callback.data.split(":")[1])
    await remove_from_cart(callback.from_user.id, item_id)
    await show_cart_screen(callback)
    await callback.answer("Товар убран из корзины")


@router.callback_query(F.data == "cart_clear")
async def clear_cart_handler(callback: CallbackQuery):
    await clear_cart(callback.from_user.id)
    await show_cart_screen(callback)
    await callback.answer("Корзина очищена")


@router.callback_query(F.data == "noop")
async def do_nothing(callback: CallbackQuery):
    await callback.answer()
