"""Terminal menu for the RPG Character Tracker."""
import json
from pathlib import Path
import requests
import zmq
import service_client as services

SAVE_FILE = Path(__file__).with_name('characters.json')


def get_text(message):
    while True:
        answer = input(message).strip()
        if answer.upper() == 'B':
            return None
        if answer:
            return answer
        print('Please enter a value or B to cancel.')


def get_number(message, minimum=1):
    while True:
        answer = get_text(message)
        if answer is None:
            return None
        try:
            number = int(answer)
            if number >= minimum:
                return number
        except ValueError:
            pass
        print(f'Enter a whole number of at least {minimum}.')


def get_choice(message, choices):
    while True:
        answer = input(message).strip().lower()
        if answer in choices:
            return answer
        print('Please choose a listed option.')


def load_characters():
    if not SAVE_FILE.exists():
        return []
    with SAVE_FILE.open(encoding='utf-8') as saved_file:
        characters = json.load(saved_file)
    if not isinstance(characters, list):
        raise ValueError('Character file must contain a list.')
    return characters


def save_characters(characters):
    # Replace the old file only after the new file is written successfully.
    temporary_file = SAVE_FILE.with_suffix('.tmp')
    temporary_file.write_text(json.dumps(characters, indent=4), encoding='utf-8')
    temporary_file.replace(SAVE_FILE)


def create_character(characters):
    name = get_text('Name (B to cancel): ')
    if name is None:
        return
    character_class = get_text('Class (B to cancel): ')
    if character_class is None:
        return
    maximum = get_number('Maximum HP (B to cancel): ')
    if maximum is None:
        return
    characters.append({'name': name, 'class': character_class, 'hp': maximum,
                       'max_hp': maximum, 'xp': 0, 'inventory': {}, 'image': ''})
    print(f'Created {name} with {maximum} HP.')


def choose_character(characters: list[dict]) -> dict | None:
    if not characters:
        print('No characters yet. Create one first.')
        return None
    for number, character in enumerate(characters, 1):
        print(f"{number}. {character['name']} - {character['class']}")
    choices = [str(number) for number in range(1, len(characters) + 1)]
    choice = get_choice('Choose a character (B to cancel): ', choices + ['b'])
    if choice != 'b':
        return characters[int(choice) - 1]
    return None


def view_character(character):
    print(f"\n{character['name']} | {character['class']}")
    print(f"HP: {character['hp']}/{character['max_hp']}")
    print(f"XP: {character['xp']}")
    print('Inventory:')
    for name, quantity in character['inventory'].items():
        print(f'  {name}: {quantity}')
    if not character['inventory']:
        print('  Empty')
    print('Image:', character['image'] or 'None')


def preview_hp(character, action, amount):
    payload = {'current_hp': character['hp'], 'max_hp': character['max_hp'],
               'amount': amount, 'action': action}
    return services.ask_service(services.HP_ADDRESS, payload)['new_hp']


def confirm_hp(character, new_hp):
    old_hp = character['hp']
    character['hp'] = new_hp
    print(f'HP updated to {new_hp}.')
    if input('U = Undo, Enter = Keep change: ').strip().lower() == 'u':
        character['hp'] = old_hp
        print(f'HP restored to {old_hp}.')


def update_hp(character):
    action = get_choice('Damage or heal (B to cancel): ', ['damage', 'heal', 'b'])
    if action == 'b':
        return
    amount = get_number('Amount (B to cancel): ')
    while amount is not None:
        new_hp = preview_hp(character, action, amount)
        print(f"Preview: {character['hp']} -> {new_hp} HP")
        choice = get_choice('Y Apply / T Try amount / S Switch / B Cancel: ',
                            ['y', 't', 's', 'b'])
        if choice == 'y':
            confirm_hp(character, new_hp)
            return
        if choice == 'b':
            return
        if choice == 't':
            amount = get_number('New amount (B to cancel): ')
        else:
            action = 'heal' if action == 'damage' else 'damage'


def add_xp(character):
    earned = get_number('Earned XP (B to cancel): ', minimum=0)
    if earned is None:
        return
    payload = {'action': 'add', 'current_xp': character['xp'], 'earned_xp': earned}
    reply = services.ask_service(services.XP_ADDRESS, payload)
    character['xp'] = reply['new_xp']
    print(f"Updated XP: {character['xp']}")


def check_level(character):
    required = get_number('XP required for next level (B to cancel): ')
    if required is None:
        return
    payload = {'action': 'check', 'current_xp': character['xp'], 'required_xp': required}
    reply = services.ask_service(services.XP_ADDRESS, payload)
    if reply['can_level_up']:
        print('Ready to level up!')
    else:
        print(f"XP still needed: {reply['xp_needed']}")


def update_inventory(character):
    action = get_choice('Add or remove (B to cancel): ', ['add', 'remove', 'b'])
    if action == 'b':
        return
    name = get_text('Item name (B to cancel): ')
    if name is None:
        return
    quantity = get_number('Quantity (B to cancel): ')
    if quantity is None:
        return
    payload = {'action': action, 'inventory': character['inventory'],
               'item_name': name, 'quantity': quantity}
    reply = services.ask_service(services.INVENTORY_ADDRESS, payload)
    character['inventory'] = reply['inventory']
    print('Inventory updated.')


def roll_dice():
    sides = get_number('Number of die sides (B to cancel): ', minimum=2)
    if sides is not None:
        print(f'd{sides} result: {services.roll_die(sides)}')


def update_image(character):
    print('The image will be sent to the moderation service and Sightengine.')
    print('Image screening is incomplete; nudity detection is not implemented.')
    path = get_text('Image file path (B to cancel): ')
    if path is None:
        return
    age = get_choice('Audience: child / teen / adult / B: ',
                     ['child', 'teen', 'adult', 'b'])
    if age == 'b':
        return
    if get_choice('Send image for screening? Y/N: ', ['y', 'n']) == 'n':
        return
    path = Path(path).expanduser().resolve()
    services.moderate_image(path, age)
    character['image'] = str(path)
    print('Image approved and linked to character.')


CHARACTER_ACTIONS = {'2': view_character, '3': update_hp, '4': add_xp,
                     '5': check_level, '6': update_inventory, '8': update_image}


def show_menu():
    print('\nRPG CHARACTER TRACKER')
    print('1. Create Character\n2. View Character\n3. Update Hit Points')
    print('4. Add XP\n5. Check Level Progress\n6. Manage Inventory')
    print('7. Roll Dice\n8. Character Image\n9. Exit')
    return get_choice('Choose 1-9: ', list('123456789'))


def run_action(choice, characters):
    if choice == '1':
        create_character(characters)
    elif choice == '7':
        roll_dice()
    else:
        character = choose_character(characters)
        if character is not None:
            CHARACTER_ACTIONS[choice](character)


def main():
    try:
        characters = load_characters()
    except (OSError, ValueError) as error:
        print('Cannot load characters:', error)
        return
    try:
        while True:
            choice = show_menu()
            if choice == '9':
                break
            try:
                run_action(choice, characters)
                save_characters(characters)
            except (OSError, ValueError, KeyError, zmq.ZMQError,
                    requests.RequestException) as error:
                print('Operation could not finish:', error)
    except (KeyboardInterrupt, EOFError):
        print('\nSession ended.')


if __name__ == '__main__':
    main()
