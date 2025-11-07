
from collections import UserDict
from datetime import datetime, date, timedelta
import pickle  # Імпортуємо pickle для серіалізації

# ----------------------------------------------------------------
# --- БЛОК 1: Логіка класів (без змін) ---
# ----------------------------------------------------------------

class Field:
    def __init__(self, value):
        self.value = value

    def __str__(self):
        return str(self.value)


class Name(Field):
    pass


class Phone(Field):
    def __init__(self, value):
        if not (len(value) == 10 and value.isdigit()):
            raise ValueError("Телефон має складатися рівно з 10 цифр.")
        super().__init__(value)


class Birthday(Field):
    """
    Новий клас для дня народження.
    Валідує та зберігає дату у форматі DD.MM.YYYY.
    """
    def __init__(self, value):
        try:
            # Перетворюємо рядок на об'єкт date
            date_obj = datetime.strptime(value, "%d.%m.%Y").date()
            super().__init__(date_obj)
        except ValueError:
            # Якщо формат неправильний, "прокидаємо" помилку
            raise ValueError("Неправильний формат дати. Використовуйте ДД.ММ.РРРР")


class Record:
    def __init__(self, name):
        self.name = Name(name)
        self.phones = []
        self.birthday = None  # Нове поле для дня народження

    def add_phone(self, phone_str):
        phone = Phone(phone_str)
        self.phones.append(phone)
        return phone

    def add_birthday(self, birthday_str):
        """
        Новий метод для додавання дня народження.
        """
        self.birthday = Birthday(birthday_str)
        return True

    def find_phone(self, phone_str):
        for phone in self.phones:
            if phone.value == phone_str:
                return phone
        return None

    def remove_phone(self, phone_str):
        phone_to_remove = self.find_phone(phone_str)
        if phone_to_remove:
            self.phones.remove(phone_to_remove)
            return True
        return False

    def edit_phone(self, old_phone_str, new_phone_str):
        new_phone = Phone(new_phone_str)
        old_phone_obj = self.find_phone(old_phone_str)
        if old_phone_obj:
            index = self.phones.index(old_phone_obj)
            self.phones[index] = new_phone
            return True
        return False

    def __str__(self):
        """
        Оновлений __str__ для відображення дня народження.
        """
        birthday_str = ""
        if self.birthday:
            # Форматуємо дату назад у рядок
            birthday_str = (
                f", birthday: "
                f"{self.birthday.value.strftime('%d.%m.%Y')}"
            )

        return (
            f"Contact name: {self.name.value}, "
            f"phones: {'; '.join(p.value for p in self.phones)}"
            f"{birthday_str}"
        )


class AddressBook(UserDict):
    def add_record(self, record: Record):
        name_key = record.name.value
        self.data[name_key] = record

    def find(self, name: str):
        return self.data.get(name)

    def delete(self, name: str):
        if name in self.data:
            del self.data[name]
            return True
        return False

    def get_upcoming_birthdays(self):
        """
        Новий метод для отримання списку привітань на тиждень.
        """
        today = date.today()
        upcoming_birthdays = []

        for record in self.data.values():
            if record.birthday:
                birthday_date = record.birthday.value
                birthday_this_year = birthday_date.replace(year=today.year)

                if birthday_this_year < today:
                    birthday_this_year = birthday_date.replace(
                        year=today.year + 1
                    )

                days_to_birthday = (birthday_this_year - today).days
                if 0 <= days_to_birthday < 7:
                    congratulation_date = birthday_this_year
                    weekday = birthday_this_year.weekday()

                    if weekday == 5:  # Субота
                        congratulation_date += timedelta(days=2)
                    elif weekday == 6:  # Неділя
                        congratulation_date += timedelta(days=1)

                    upcoming_birthdays.append({
                        "name": record.name.value,
                        "congratulation_date": (
                            congratulation_date.strftime("%d.%m.%Y")
                        )
                    })

        return upcoming_birthdays


# ----------------------------------------------------------------
# --- БЛОК 2: Логіка бота (без змін) ---
# ----------------------------------------------------------------

def input_error(func):
    """
    Декоратор для обробки помилок вводу.
    """
    def inner(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except ValueError as e:
            return str(e)
        except KeyError:
            return "Contact not found."
        except IndexError:
            return "Not enough arguments."
        except AttributeError:
            return "Contact not found."
    return inner


def parse_input(user_input):
    """
    Розбиває введений рядок на команду та аргументи.
    """
    cmd, *args = user_input.split()
    cmd = cmd.strip().lower()
    return cmd, *args


@input_error
def add_contact(args, book: AddressBook):
    name, phone, *_ = args
    record = book.find(name)
    message = "Contact updated."
    if record is None:
        record = Record(name)
        book.add_record(record)
        message = "Contact added."
    if phone:
        record.add_phone(phone)
    return message


@input_error
def change_contact(args, book: AddressBook):
    name, old_phone, new_phone, *_ = args
    record = book.find(name)
    if record.edit_phone(old_phone, new_phone):
        return "Contact phone changed."
    else:
        return "Old phone number not found."


@input_error
def show_phone(args, book: AddressBook):
    name, *_ = args
    record = book.find(name)
    if record.phones:
        return f"{name}'s phones: {'; '.join(p.value for p in record.phones)}"
    else:
        return f"{name} has no phones saved."


def show_all(book: AddressBook):
    if not book.data:
        return "No contacts found."
    return "\n".join(str(record) for record in book.data.values())


@input_error
def add_birthday(args, book: AddressBook):
    name, birthday_str, *_ = args
    record = book.find(name)
    record.add_birthday(birthday_str)
    return "Birthday added."


@input_error
def show_birthday(args, book: AddressBook):
    name, *_ = args
    record = book.find(name)
    if record.birthday:
        return (
            f"{name}'s birthday: "
            f"{record.birthday.value.strftime('%d.%m.%Y')}"
        )
    else:
        return "Birthday not set for this contact."


def birthdays(book: AddressBook):
    upcoming = book.get_upcoming_birthdays()
    if not upcoming:
        return "No upcoming birthdays in the next 7 days."
    message = "Upcoming birthdays:\n"
    for entry in upcoming:
        message += f"{entry['name']}: {entry['congratulation_date']}\n"
    return message.strip()


# ----------------------------------------------------------------
# --- БЛОК 3: Функції збереження та завантаження (НОВИЙ БЛОК) ---
# ----------------------------------------------------------------

def save_data(book, filename="addressbook.pkl"):
    """
    Зберігає адресну книгу у файл.
    """
    with open(filename, "wb") as f:
        pickle.dump(book, f)


def load_data(filename="addressbook.pkl"):
    """
    Завантажує адресну книгу з файлу.
    Якщо файл не знайдено, повертає нову, порожню книгу.
    """
    try:
        with open(filename, "rb") as f:
            return pickle.load(f)
    except FileNotFoundError:
        return AddressBook()  # Повернення нової адресної книги


# ----------------------------------------------------------------
# --- БЛОК 4: Головна функція (ОНОВЛЕНО) ---
# ----------------------------------------------------------------

def main():
    # Завантажуємо книгу при старті
    book = load_data()
    print("Welcome to the assistant bot!")
    
    while True:
        user_input = input("Enter a command: ")

        if not user_input:
            continue

        command, *args = parse_input(user_input)

        if command in ["close", "exit"]:
            # Зберігаємо книгу перед виходом
            save_data(book)
            print("Good bye!")
            break

        elif command == "hello":
            print("How can I help you?")

        elif command == "add":
            print(add_contact(args, book))

        elif command == "change":
            print(change_contact(args, book))

        elif command == "phone":
            print(show_phone(args, book))

        elif command == "all":
            print(show_all(book))

        elif command == "add-birthday":
            print(add_birthday(args, book))

        elif command == "show-birthday":
            print(show_birthday(args, book))

        elif command == "birthdays":
            print(birthdays(book))

        else:
            print("Invalid command.")


if __name__ == "__main__":
    main()