# RPG Character Tracker

A simple terminal program for creating RPG characters, tracking HP, XP and inventory, rolling dice, and linking a moderated character image.

## Setup

Open this folder in PyCharm. In the terminal run `python -m pip install -r requirements.txt`.

Run each service in its own terminal or PyCharm run window:

- `python hp/hp_service.py` (5555)
- `python xp/xp_service.py` (5556)
- `python inventory/inventory_service.py` (5557)
- `python rng/app.py` (5002)
- `python main.py` (the tracker)

The first three services use ZeroMQ and JSON. RNG uses HTTP and JSON. The tracker saves characters to characters.json after each completed menu action. Keep this file private and back it up. Item names are case-sensitive. XP thresholds are entered by the user; checking a level does not reset XP or change a level automatically.

## Character images

Use your teammate's original content moderator project separately. Follow its README to configure Sightengine credentials and run `uv sync` and `uv run uvicorn main:app --port 8001` in that project. No moderator files are changed or included here. The tracker sends multipart fields image and age_group to POST /moderate. Only an explicit successful approval for the selected audience links the local file path. Images are not copied or displayed in the terminal. Keep the original file in place. Rejected, review, or failed requests do not replace the previous image. The moderator is incomplete (nudity detection is TODO), so approval is not a guarantee of age suitability. Images are sent to Sightengine only after confirmation.

## Testing

With the HP, XP and inventory services running, run `python test_tracker.py`. For RNG, start its service and run the tracker dice option. For images, start the moderator and try an approved and rejected image using the menu. Verify a rejected image does not replace an existing link. Stop a service and verify the tracker reports an error rather than changing the character. Restart the tracker and verify saved characters remain.

HP preview supports changing the amount, switching damage/healing, canceling, and undoing the applied change. B cancels input. Stop services with Ctrl+C.
