def cart_lines(items):
    # Список позиций корзины в виде текста и общая сумма
    text = ""
    total = 0
    number = 1
    for item in items:
        cost = item["price"] * item["quantity"]
        total += cost
        text += (str(number) + ". " + item["name"] + ", размер " + item["size"] + "\n"
                 + "    {:.2f} BYN × {} шт. = {:.2f} BYN\n".format(
                     item["price"], item["quantity"], cost))
        number += 1
    return text, total


STATUS_NAMES = {
    "not_confirmed": "не подтверждён",
    "confirmed": "подтверждён",
    "cancelled": "отменён",
}


def status_name(status):
    return STATUS_NAMES.get(status, status)


def order_details(order, items):
    # Состав и данные доставки заказа (одинаково для пользователя и продавца)
    lines, total = cart_lines(items)
    text = lines + "\nИтого: {:.2f} BYN\n\n".format(order.total)
    text += "Доставка: Белпочта, «До востребования»\n"
    text += "Индекс: " + order.post_index + "\n"
    text += "Город: " + order.city + "\n"
    text += "Получатель: " + order.recipient_name + "\n"
    text += "Телефон: " + order.phone
    return text
