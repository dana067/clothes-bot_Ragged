from aiogram import F, Router
from aiogram.exceptions import TelegramAPIError
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message

from config import ADMIN_ID
from handlers_user import show, show_cart_screen
from keyboards_admin import open_order_kb
from keyboards import (after_order_kb, cancel_checkout_kb, confirm_order_kb,
                       to_cart_kb)
from queries import create_order, get_cart
from texts import cart_lines
from validators import check_city, check_index, check_name, format_phone

router = Router()


# Шаги оформления заказа
class Checkout(StatesGroup):
    index = State()
    city = State()
    name = State()
    phone = State()


@router.callback_query(F.data == "checkout")
async def start_checkout(callback: CallbackQuery, state: FSMContext):
    items = await get_cart(callback.from_user.id)
    if not items:
        await callback.answer("Корзина пуста", show_alert=True)
        return
    await state.set_state(Checkout.index)
    await show(callback, "Введите почтовый индекс отделения Белпочты "
                         "(6 цифр, например 220030):", cancel_checkout_kb())
    await callback.answer()


@router.message(Checkout.index)
async def get_index(message: Message, state: FSMContext):
    text = (message.text or "").strip()
    if not check_index(text):
        await message.answer("Неверный индекс. Нужно 6 цифр, начиная с 21, 22, 23 или 24, "
                             "например 220030. Попробуйте ещё раз:",
                             reply_markup=cancel_checkout_kb())
        return
    await state.update_data(index=text)
    await state.set_state(Checkout.city)
    await message.answer("Введите город:", reply_markup=cancel_checkout_kb())


@router.message(Checkout.city)
async def get_city(message: Message, state: FSMContext):
    text = (message.text or "").strip()
    if not check_city(text):
        await message.answer("Название города должно состоять из букв (от 2 до 50 символов). "
                             "Попробуйте ещё раз:", reply_markup=cancel_checkout_kb())
        return
    await state.update_data(city=text)
    await state.set_state(Checkout.name)
    await message.answer("Введите ФИО получателя, например: Иванова Анна Сергеевна",
                         reply_markup=cancel_checkout_kb())


@router.message(Checkout.name)
async def get_name(message: Message, state: FSMContext):
    text = (message.text or "").strip()
    if not check_name(text):
        await message.answer("Введите фамилию и имя (можно с отчеством) буквами, "
                             "например: Иванова Анна Сергеевна",
                             reply_markup=cancel_checkout_kb())
        return
    await state.update_data(name=text)
    await state.set_state(Checkout.phone)
    await message.answer("Введите номер телефона, например: +375 29 123-45-67",
                         reply_markup=cancel_checkout_kb())


@router.message(Checkout.phone)
async def get_phone(message: Message, state: FSMContext):
    phone = format_phone(message.text or "")
    if phone is None:
        await message.answer("Неверный формат номера. Пример: +375 (29) 123-45-67 "
                             "(коды операторов: 25, 29, 33, 44). Попробуйте ещё раз:",
                             reply_markup=cancel_checkout_kb())
        return
    await state.update_data(phone=phone)
    await state.set_state(None)  # ввод закончен, ждём подтверждения кнопкой

    data = await state.get_data()
    items = await get_cart(message.from_user.id)
    if not items:
        await state.clear()
        await message.answer("Корзина пуста.")
        return
    lines, total = cart_lines(items)
    text = "Проверьте данные заказа:\n\n" + lines
    text += "\nИтого: {:.2f} BYN\n\n".format(total)
    text += "Доставка: Белпочта, «До востребования»\n"
    text += "Индекс: " + data["index"] + "\n"
    text += "Город: " + data["city"] + "\n"
    text += "Получатель: " + data["name"] + "\n"
    text += "Телефон: " + data["phone"]
    await message.answer(text, reply_markup=confirm_order_kb())


@router.callback_query(F.data == "order_confirm")
async def confirm_order(callback: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    if "phone" not in data:
        await callback.answer("Оформление устарело. Начните заново из корзины.",
                              show_alert=True)
        return
    await state.clear()  # сразу сбрасываем, чтобы заказ не создался дважды

    order_id, error, total = await create_order(callback.from_user.id, data)
    if error:
        await callback.message.answer(error, reply_markup=to_cart_kb())
        await callback.answer()
        return

    # Уведомляем продавца о новом заказе
    try:
        await callback.bot.send_message(
            ADMIN_ID, "Новый заказ №" + str(order_id) + " на сумму {:.2f} BYN.".format(total),
            reply_markup=open_order_kb(order_id))
    except TelegramAPIError as error:
        print("Не удалось уведомить продавца о заказе:", error)

    await show(callback, "Заказ №" + str(order_id) + " оформлен.\n\n"
               "Статус: не подтверждён\n\n"
               "Продавец получил заказ и пришлёт Вам реквизиты для оплаты.",
               after_order_kb())
    await callback.answer()


@router.callback_query(F.data == "order_cancel")
async def cancel_order(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    await show_cart_screen(callback)
    await callback.answer("Оформление отменено")
