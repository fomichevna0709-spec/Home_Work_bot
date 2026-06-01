import re

def parse_homework(text):
    # Простой пример: ищем предмет и задание
    # Формат: "Математика: стр. 45 упр. 3"
    match = re.search(r"(?P<subject>[А-Яа-яA-Za-z]+):\s*(?P<task>.+)", text)
    if match:
        return match.group("subject"), match.group("task")
    return None, None
