import re


def check_index(text):
    # Почтовый индекс Беларуси: 6 цифр, начинается с 21, 22, 23 или 24
    return re.fullmatch(r"2[1-4][0-9]{4}", text.strip()) is not None


def format_phone(text):
    # Приводит номер к виду +375 (XX) XXX-XX-XX или возвращает None, если номер неверный
    phone = re.sub(r"[ ()\-]", "", text)
    if phone.startswith("+"):
        phone = phone[1:]
    elif phone.startswith("80"):
        phone = "375" + phone[2:]
    if not re.fullmatch(r"375(25|29|33|44)[0-9]{7}", phone):
        return None
    code = phone[3:5]
    number = phone[5:]
    return "+375 (" + code + ") " + number[:3] + "-" + number[3:5] + "-" + number[5:]


def check_city(text):
    return re.fullmatch(r"[A-Za-zА-Яа-яЁё][A-Za-zА-Яа-яЁё .\-]{1,49}", text.strip()) is not None


def check_name(text):
    # Фамилия и имя (можно с отчеством), только буквы и дефис
    return re.fullmatch(
        r"[A-Za-zА-Яа-яЁё\-]+( [A-Za-zА-Яа-яЁё\-]+){1,3}", text.strip()) is not None


def check_product_name(text):
    return 2 <= len(text.strip()) <= 100


def parse_price(text):
    # Цена: 25, 25.5, 25,50 -> число или None
    text = text.strip().replace(",", ".")
    if not re.fullmatch(r"[0-9]{1,5}(\.[0-9]{1,2})?", text):
        return None
    price = float(text)
    if price <= 0:
        return None
    return price


def parse_sizes(text):
    # "S:1, M:3, L:2" -> ({"S": 1, "M": 3, "L": 2}, None) или (None, текст ошибки)
    result = {}
    for part in re.split(r"[,;\n]+", text):
        part = part.strip()
        if not part:
            continue
        match = re.fullmatch(r"([^:\s]{1,10})\s*[: ]\s*([0-9]{1,3})", part)
        if match is None:
            return None, "Не удалось разобрать «" + part + "». Пример: S:1, M:3, L:2"
        size = match.group(1).upper()
        quantity = int(match.group(2))
        if quantity < 1:
            return None, "Количество размера «" + size + "» должно быть не меньше 1"
        if size in result:
            return None, "Размер «" + size + "» указан дважды"
        result[size] = quantity
    if not result:
        return None, "Нужно указать хотя бы один размер. Пример: S:1, M:3, L:2"
    return result, None
