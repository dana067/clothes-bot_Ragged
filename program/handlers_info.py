from html import escape

from aiogram import F, Router
from aiogram.exceptions import TelegramAPIError
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message

from config import ADMIN_ID
from handlers_user import show
from keyboards import (contact_cancel_kb, menu_only_kb, order_card_kb,
                       orders_kb, status_kb)
from keyboards_admin import open_order_kb
from queries import get_order, get_orders
from texts import order_details, status_name

router = Router()


class Contact(StatesGroup):
    message = State()


@router.callback_query(F.data == "orders")
async def show_orders(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    orders = await get_orders(callback.from_user.id)
    if not orders:
        await show(callback, "У Вас пока нет заказов.", menu_only_kb())
    else:
        await show(callback, "Ваши заказы (последние 10):", orders_kb(orders))
    await callback.answer()


@router.callback_query(F.data.startswith("order:"))
async def show_order(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    order_id = int(callback.data.split(":")[1])
    order, items = await get_order(callback.from_user.id, order_id)
    if order is None:
        await callback.answer("Заказ не найден", show_alert=True)
        return
    text = ("Заказ №" + str(order.id) + " от "
            + order.created_at.strftime("%d.%m.%Y %H:%M") + "\n"
            + "Статус: " + status_name(order.status) + "\n\n"
            + order_details(order, items))
    await show(callback, text, order_card_kb())
    await callback.answer()


@router.callback_query(F.data == "status")
async def show_status(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    orders = await get_orders(callback.from_user.id, limit=1)
    if not orders:
        await show(callback, "У Вас пока нет заказов.", menu_only_kb())
        await callback.answer()
        return
    order = orders[0]
    text = ("Ваш последний заказ №" + str(order.id) + " от "
            + order.created_at.strftime("%d.%m.%Y") + "\n"
            + "Статус: " + status_name(order.status) + "\n\n"
            + "«Не подтверждён» – продавец ещё не подтвердил оплату.\n"
            + "«Подтверждён» – оплата получена, заказ принят в работу.\n"
            + "«Отменён» – заказ отменён продавцом.")
    await show(callback, text, status_kb(order.id))
    await callback.answer()


@router.callback_query(F.data == "contact")
async def start_contact(callback: CallbackQuery, state: FSMContext):
    await state.set_state(Contact.message)
    await show(callback, "Напишите сообщение для продавца одним сообщением. "
                         "Продавец получит его и ответит Вам.", contact_cancel_kb())
    await callback.answer()


@router.message(Contact.message)
async def send_to_seller(message: Message, state: FSMContext):
    if not message.text:
        await message.answer("Отправьте, пожалуйста, текстовое сообщение.",
                             reply_markup=contact_cancel_kb())
        return
    user = message.from_user
    name = escape(user.full_name)
    text = "Сообщение от пользователя <a href=\"tg://user?id=" + str(user.id) + "\">" + name + "</a>"
    if user.username:
        text += " (@" + user.username + ")"
    text += ":\n\n" + escape(message.text)
    try:
        await message.bot.send_message(ADMIN_ID, text, parse_mode="HTML")
    except TelegramAPIError as error:
        print("Не удалось отправить сообщение продавцу:", error)
        await message.answer("Не удалось отправить сообщение. Попробуйте позже.",
                             reply_markup=menu_only_kb())
        await state.clear()
        return
    await state.clear()
    await message.answer("Сообщение отправлено продавцу.", reply_markup=menu_only_kb())


@router.callback_query(F.data.startswith("paid:"))
async def order_paid(callback: CallbackQuery):
    # Пользователь сообщает, что оплатил заказ
    order_id = int(callback.data.split(":")[1])
    order, items = await get_order(callback.from_user.id, order_id)
    if order is None:
        await callback.answer("Заказ не найден", show_alert=True)
        return
    if order.status != "not_confirmed":
        await callback.answer("Заказ уже обработан продавцом. Статус: " + status_name(order.status),
                              show_alert=True)
        return
    try:
        await callback.bot.send_message(
            ADMIN_ID, "Пользователь сообщает об оплате заказа №" + str(order_id)
            + " на сумму {:.2f} BYN. Проверьте поступление денег.".format(order.total),
            reply_markup=open_order_kb(order_id))
    except TelegramAPIError as error:
        print("Не удалось уведомить продавца об оплате:", error)
        await callback.answer("Не удалось сообщить продавцу. Попробуйте позже.", show_alert=True)
        return
    await callback.message.edit_text(callback.message.text + "\n\nПродавцу отправлено уведомление об оплате. "
                                     "Статус заказа изменится после проверки.")
    await callback.answer("Продавец уведомлён")
