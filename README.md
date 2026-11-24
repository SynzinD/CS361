# RPG Character Tracker - Sprint 1

This is a simple Python program for keeping track of RPG characters and their hit points (HP). You can create characters, view their information, and change their HP when they take damage or get healed.

The program uses a separate microservice to calculate HP changes.

## Project Files

- `main.py` - Runs the character tracker and its menu.
- `hp_service.py` - Calculates damage and healing.
- `requirements.txt` - Lists the Python package needed for the project.

## How to Set It Up

1. Open the project in PyCharm.
2. Open the terminal and enter:

   ```bash
   python -m pip install -r requirements.txt
   ```

   If that doesn't work on Windows, try `py -m pip install -r requirements.txt`.

## How to Run It

1. Run `hp_service.py` first and leave it running.
2. Run `main.py` in another run window.
3. Use the menu to create a character, view a character, or update HP.
4. When you're done, exit the main program and stop the microservice with Ctrl+C.

Both programs need to be running for damage and healing to work.

## How the Microservice Works

The main program sends the character's current HP, maximum HP, and the amount of damage or healing to `hp_service.py`. The microservice calculates the new HP and sends the result back.

The programs communicate using ZeroMQ with JSON messages on `tcp://127.0.0.1:5555`.

For example, if a character has 30 HP and takes 8 damage:

Request:
```json
{"current_hp": 30, "max_hp": 30, "amount": 8, "action": "damage"}
```

Response:
```json
{"status": "success", "new_hp": 22}
```

## Testing the Program

1. Create a character with 30 maximum HP.
2. View the character to make sure the HP starts at 30/30.
3. Try applying 8 damage. The preview should show 22 HP.
4. Try changing the amount or switching between damage and healing.
5. Apply an HP change, then use Undo to restore the previous HP.
6. Exit and restart the program to check that the character list starts empty.

## Other Notes

- HP cannot go below 0 or above the character's maximum HP.
- You can preview HP changes before applying them.
- Characters are only saved while the program is running. They disappear when you exit.
- This version uses a text menu instead of a graphical interface.

If the HP service is unavailable, the main program stops waiting after about two seconds and leaves HP unchanged. Restart the service and try again.
