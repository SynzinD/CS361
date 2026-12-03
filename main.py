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
    print('\nCREATE CHARACTER')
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
    print('\nSELECT CHARACTER')
    for number, character in enumerate(characters, 1):
        print(f"[{number}] {character['name']} - {character['class']}")
    choices = [str(number) for number in range(1, len(characters) + 1)]
    print('[B] Back - Return to main menu')
    choice = get_choice('Select a character: ', choices + ['b'])
    if choice != 'b':
        return characters[int(choice) - 1]
    return None


def delete_character(characters):
    print('\nDELETE CHARACTER')
    character = choose_character(characters)
    if character is None:
        return

    print(f"Permanently delete {character['name']}?")
    print('[Y] Yes - Delete this character')
    print('[N] No - Keep this character')
    print('[B] Back - Cancel and return')
    choice = get_choice('Select an option: ', ['y', 'n', 'b'])
    if choice != 'y':
        print('Deletion canceled.')
        return

    # Remove the selected record, even if another character is identical.
    for index, saved_character in enumerate(characters):
        if saved_character is character:
            del characters[index]
            break
    print(f"Deleted {character['name']}.")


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
    if character['image']:
        print('Image screening:', character.get('image_screening', 'Unknown'))


def preview_hp(character, action, amount):
    payload = {'current_hp': character['hp'], 'max_hp': character['max_hp'],
               'amount': amount, 'action': action}
    return services.ask_service(services.HP_ADDRESS, payload)['new_hp']


def confirm_hp(character, new_hp):
    old_hp = character['hp']
    character['hp'] = new_hp
    print(f'HP updated to {new_hp}.')
    print('[U] Undo - Restore previous HP')
    print('[K] Keep - Save the HP change (or press Enter)')
    choice = get_choice('Select an option: ', ['u', 'k', ''])
    if choice == 'u':
        character['hp'] = old_hp
        print(f'HP restored to {old_hp}.')


def update_hp(character):
    print('\nUPDATE HIT POINTS')
    print('[D] Damage - Reduce current HP')
    print('[H] Heal - Restore current HP')
    print('[B] Back - Cancel and return')
    action = get_choice('Select an option: ', ['d', 'h', 'b'])
    if action == 'b':
        return
    # Send the full action name to the HP microservice.
    action = 'damage' if action == 'd' else 'heal'
    amount = get_number('HP amount (B to cancel): ')
    while amount is not None:
        new_hp = preview_hp(character, action, amount)
        print(f"{action.title()} preview: {character['hp']} -> {new_hp} HP")
        print('[Y] Apply - Accept the preview')
        print('[T] Try again - Enter a different amount')
        print('[S] Switch - Toggle damage and healing')
        print('[B] Back - Cancel without changes')
        choice = get_choice('Select an option: ', ['y', 't', 's', 'b'])
        if choice == 'y':
            confirm_hp(character, new_hp)
            return
        if choice == 'b':
            return
        if choice == 't':
            amount = get_number('New amount (B to cancel): ')
        elif choice == 's':
            action = 'heal' if action == 'damage' else 'damage'


def add_xp(character):
    print('\nADD EXPERIENCE POINTS')
    earned = get_number('Earned XP (B to cancel): ', minimum=0)
    if earned is None:
        return
    payload = {'action': 'add', 'current_xp': character['xp'], 'earned_xp': earned}
    reply = services.ask_service(services.XP_ADDRESS, payload)
    character['xp'] = reply['new_xp']
    print(f"Updated XP: {character['xp']}")


def check_level(character):
    print('\nCHECK LEVEL PROGRESS')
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
    print('\nMANAGE INVENTORY')
    print('[A] Add - Add items to inventory')
    print('[R] Remove - Remove items from inventory')
    print('[B] Back - Cancel and return')
    action = get_choice('Select an option: ', ['a', 'r', 'b'])
    if action == 'b':
        return
    # Send the full action name to the inventory microservice.
    action = 'add' if action == 'a' else 'remove'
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
    print('\nROLL DICE')
    sides = get_number('Number of die sides (B to cancel): ', minimum=2)
    if sides is None:
        return

    count = get_number('Number of dice (B to cancel): ')
    if count is None:
        return

    # Request a random number for each die.
    rolls = []
    for _ in range(count):
        rolls.append(services.roll_die(sides))

    # Display each roll and the combined total.
    print('Rolls:', ', '.join(str(roll) for roll in rolls))
    print(f'{count}d{sides} total: {sum(rolls)}')


def update_image(character):
    print('\nCHARACTER IMAGE')
    print('The image will be sent to the moderation service and Sightengine.')
    print('Image screening is incomplete; nudity detection is not implemented.')
    path = get_text('Image file path (B to cancel): ')
    if path is None:
        return
    # Remove quotes added by Windows Copy as path.
    path = Path(path.strip().strip('"').strip("'")).expanduser().resolve()
    if not path.is_file():
        print('Image file not found. Please check the file path.')
        return
    print('\nSELECT AUDIENCE')
    print('[C] Child - Screen for a child audience')
    print('[T] Teen - Screen for a teen audience')
    print('[A] Adult - Screen for an adult audience')
    print('[B] Back - Cancel and return')
    age = get_choice('Select an option: ', ['c', 't', 'a', 'b'])
    if age == 'b':
        return
    # Convert the selection to the age group expected by the service.
    age = {'c': 'child', 't': 'teen', 'a': 'adult'}[age]
    print('[Y] Yes - Send image for screening')
    print('[N] No - Cancel without sending')
    if get_choice('Select an option: ', ['y', 'n']) == 'n':
        return
    # Only allow offline fallback for connection failures or timeouts.
    try:
        services.moderate_image(path, age)
    except (requests.exceptions.ConnectionError, requests.exceptions.Timeout):
        print('Image moderation service is unavailable.')
        print('Warning: This image has not been screened.')
        print('[Y] Yes - Link image without screening')
        print('[N] No - Cancel and keep the previous image')
        if get_choice('Select an option: ', ['y', 'n']) == 'n':
            return
        character['image'] = str(path)
        character['image_screening'] = 'Not screened'
        print('Unscreened image linked to character.')
        return

    # A rejected image raises an error and never reaches this section.
    character['image'] = str(path)
    character['image_screening'] = f'Approved for {age}'
    print('Image approved and linked to character.')


CHARACTER_ACTIONS = {'2': view_character, '3': update_hp, '4': add_xp,
                     '5': check_level, '6': update_inventory, '8': update_image}


def show_menu():
    print('\nRPG CHARACTER TRACKER')
    print('[1] Create Character - Add a new character')
    print('[2] View Character - Display character details')
    print('[3] Update Hit Points - Apply damage or healing')
    print('[4] Add XP - Record earned experience')
    print('[5] Check Level Progress - Check XP needed to level up')
    print('[6] Manage Inventory - Add or remove items')
    print('[7] Roll Dice - Generate a random die result')
    print('[8] Character Image - Screen and link an image')
    print('[9] Delete Character - Permanently remove a character')
    print('[0] Exit - Close the program')
    return get_choice('Select an option: ', list('1234567890'))


def run_action(choice, characters):
    if choice == '1':
        create_character(characters)
    elif choice == '7':
        roll_dice()
    elif choice == '9':
        delete_character(characters)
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
            if choice == '0':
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
