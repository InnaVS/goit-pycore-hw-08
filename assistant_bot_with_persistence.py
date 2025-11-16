from collections import UserDict
from datetime import datetime, timedelta
import pickle


def input_error(func):
    """Decorator for handling input errors"""
    def inner(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except ValueError as e:
            return f"Error: {e}"
        except KeyError as e:
            return f"Error: Contact not found - {e}"
        except IndexError:
            return "Error: Invalid command format. Please provide all required arguments."
        except Exception as e:
            return f"Error: {e}"
    return inner


class Field:
    """Base class for record fields"""
    def __init__(self, value):
        self.value = value

    def __str__(self):
        return str(self.value)


class Name(Field):
    """Class for storing contact name. Required field."""
    def __init__(self, value):
        if not value or not value.strip():
            raise ValueError("Name cannot be empty")
        super().__init__(value)


class Phone(Field):
    """Class for storing phone number with format validation (10 digits)"""
    def __init__(self, value):
        if not self.validate(value):
            raise ValueError("Phone number must contain exactly 10 digits")
        super().__init__(value)

    @staticmethod
    def validate(phone):
        """Validate phone number format - must be exactly 10 digits"""
        return phone.isdigit() and len(phone) == 10


class Birthday(Field):
    """Class for storing birthday with format validation (DD.MM.YYYY)"""
    def __init__(self, value):
        try:
            # Validate and convert string to datetime object
            birthday_date = datetime.strptime(value, "%d.%m.%Y")
            # Check if date is not in the future
            if birthday_date > datetime.now():
                raise ValueError("Birthday cannot be in the future")
            super().__init__(value)
            self.date = birthday_date
        except ValueError:
            raise ValueError("Invalid date format. Use DD.MM.YYYY")


class Record:
    """Class for storing contact information including name, phones, and birthday"""
    def __init__(self, name):
        self.name = Name(name)
        self.phones = []
        self.birthday = None

    def add_phone(self, phone):
        """Add a phone number to the contact"""
        phone_obj = Phone(phone)
        self.phones.append(phone_obj)

    def remove_phone(self, phone):
        """Remove a phone number from the contact"""
        phone_to_remove = self.find_phone(phone)
        if phone_to_remove:
            self.phones.remove(phone_to_remove)
        else:
            raise ValueError(f"Phone {phone} not found")

    def edit_phone(self, old_phone, new_phone):
        """Edit an existing phone number"""
        phone_to_edit = self.find_phone(old_phone)
        if phone_to_edit:
            # Validate new phone before editing
            if not Phone.validate(new_phone):
                raise ValueError("New phone number must contain exactly 10 digits")
            phone_to_edit.value = new_phone
        else:
            raise ValueError(f"Phone {old_phone} not found")

    def find_phone(self, phone):
        """Find and return a phone number object"""
        for phone_obj in self.phones:
            if phone_obj.value == phone:
                return phone_obj
        return None

    def add_birthday(self, birthday):
        """Add birthday to the contact"""
        self.birthday = Birthday(birthday)

    def __str__(self):
        phones_str = '; '.join(p.value for p in self.phones)
        birthday_str = f", birthday: {self.birthday.value}" if self.birthday else ""
        return f"Contact name: {self.name.value}, phones: {phones_str}{birthday_str}"


class AddressBook(UserDict):
    """Class for storing and managing contact records"""

    def add_record(self, record):
        """Add a record to the address book"""
        self.data[record.name.value] = record

    def find(self, name):
        """Find and return a record by name"""
        return self.data.get(name)

    def delete(self, name):
        """Delete a record by name"""
        if name in self.data:
            del self.data[name]
        else:
            raise KeyError(f"Contact {name} not found")

    def get_upcoming_birthdays(self):
        """Get list of contacts with birthdays in the next 7 days"""
        upcoming_birthdays = []
        today = datetime.now().date()

        for record in self.data.values():
            if record.birthday is None:
                continue

            # Get birthday date for this year
            birthday_date = record.birthday.date.date()
            birthday_this_year = birthday_date.replace(year=today.year)

            # If birthday already passed this year, check next year
            if birthday_this_year < today:
                birthday_this_year = birthday_date.replace(year=today.year + 1)

            # Calculate days until birthday
            days_until_birthday = (birthday_this_year - today).days

            # Check if birthday is within next 7 days
            if 0 <= days_until_birthday <= 7:
                # Adjust for weekends
                congratulation_date = birthday_this_year

                # If birthday falls on Saturday, move to Monday
                if birthday_this_year.weekday() == 5:  # Saturday
                    congratulation_date = birthday_this_year + timedelta(days=2)
                # If birthday falls on Sunday, move to Monday
                elif birthday_this_year.weekday() == 6:  # Sunday
                    congratulation_date = birthday_this_year + timedelta(days=1)

                upcoming_birthdays.append({
                    "name": record.name.value,
                    "birthday": birthday_this_year.strftime("%d.%m.%Y"),
                    "congratulation_date": congratulation_date.strftime("%d.%m.%Y")
                })

        return upcoming_birthdays


def save_data(book, filename="addressbook.pkl"):
    try:
        with open(filename, "wb") as f:
            pickle.dump(book, f)
        print(f"Address book saved to {filename}")
    except Exception as e:
        print(f"Error saving address book: {e}")


def load_data(filename="addressbook.pkl"):
    try:
        with open(filename, "rb") as f:
            book = pickle.load(f)
        print(f"Address book loaded from {filename}")
        return book
    except FileNotFoundError:
        print(f"No saved address book found. Starting with empty address book.")
        return AddressBook()  # Return new address book if file not found
    except Exception as e:
        print(f"Error loading address book: {e}. Starting with empty address book.")
        return AddressBook()


def parse_input(user_input):
    """Parse user input into command and arguments"""
    parts = user_input.strip().split()
    command = parts[0].lower() if parts else ""
    args = parts[1:]
    return command, args


@input_error
def add_contact(args, book: AddressBook):
    """Add new contact or update existing contact with phone number"""
    if len(args) < 2:
        raise IndexError("Please provide name and phone number")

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
    """Change phone number for existing contact"""
    if len(args) < 3:
        raise IndexError("Please provide name, old phone, and new phone")

    name, old_phone, new_phone, *_ = args
    record = book.find(name)

    if record is None:
        raise KeyError(name)

    record.edit_phone(old_phone, new_phone)
    return "Contact updated."


@input_error
def show_phone(args, book: AddressBook):
    """Show phone numbers for contact"""
    if len(args) < 1:
        raise IndexError("Please provide contact name")

    name = args[0]
    record = book.find(name)

    if record is None:
        raise KeyError(name)

    if not record.phones:
        return f"{name} has no phone numbers."

    phones = ', '.join(p.value for p in record.phones)
    return f"{name}: {phones}"


@input_error
def show_all(args, book: AddressBook):
    """Show all contacts in address book"""
    if not book.data:
        return "Address book is empty."

    result = "All contacts:\n"
    for record in book.data.values():
        result += f"{record}\n"

    return result.strip()


@input_error
def add_birthday(args, book: AddressBook):
    """Add birthday to contact"""
    if len(args) < 2:
        raise IndexError("Please provide name and birthday (DD.MM.YYYY)")

    name, birthday, *_ = args
    record = book.find(name)

    if record is None:
        raise KeyError(name)

    record.add_birthday(birthday)
    return f"Birthday added for {name}."


@input_error
def show_birthday(args, book: AddressBook):
    """Show birthday for contact"""
    if len(args) < 1:
        raise IndexError("Please provide contact name")

    name = args[0]
    record = book.find(name)

    if record is None:
        raise KeyError(name)

    if record.birthday is None:
        return f"{name} has no birthday set."

    return f"{name}'s birthday: {record.birthday.value}"


@input_error
def birthdays(args, book: AddressBook):
    """Show upcoming birthdays in the next week"""
    upcoming = book.get_upcoming_birthdays()

    if not upcoming:
        return "No upcoming birthdays in the next week."

    result = "Upcoming birthdays:\n"
    for item in upcoming:
        result += f"{item['name']}: {item['birthday']} (congratulate on {item['congratulation_date']})\n"

    return result.strip()


def main():
    """Main function to run the assistant bot with data persistence"""
    # Load address book from file at startup
    book = load_data()

    print("\n" + "=" * 60)
    print("Welcome to the assistant bot!")
    print("=" * 60)

    # Show number of contacts loaded
    if book.data:
        print(f"Loaded {len(book.data)} contact(s) from previous session.")

    print("\nType 'help' to see available commands.")
    print("=" * 60 + "\n")

    while True:
        user_input = input("Enter a command: ")
        command, args = parse_input(user_input)

        if command in ["close", "exit"]:
            # Save address book before exiting
            save_data(book)
            print("Good bye!")
            break

        elif command == "hello":
            print("How can I help you?")

        elif command == "help":
            print("""
Available commands:
  add [name] [phone]           - Add new contact or phone to existing contact
  change [name] [old] [new]    - Change phone number
  phone [name]                 - Show phone numbers for contact
  all                          - Show all contacts
  add-birthday [name] [date]   - Add birthday (DD.MM.YYYY)
  show-birthday [name]         - Show birthday for contact
  birthdays                    - Show upcoming birthdays (next 7 days)
  hello                        - Get greeting from bot
  help                         - Show this help message
  close / exit                 - Save and close the program
            """)

        elif command == "add":
            print(add_contact(args, book))

        elif command == "change":
            print(change_contact(args, book))

        elif command == "phone":
            print(show_phone(args, book))

        elif command == "all":
            print(show_all(args, book))

        elif command == "add-birthday":
            print(add_birthday(args, book))

        elif command == "show-birthday":
            print(show_birthday(args, book))

        elif command == "birthdays":
            print(birthdays(args, book))

        else:
            print("Invalid command. Type 'help' to see available commands.")


if __name__ == "__main__":
    main()
