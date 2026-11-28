# Legislator Trucking Services Inventory

## Running the app

Run `python main.py` from the project directory to open the desktop inventory.

## Inventory features

- Search and filter inventory in a table-style list.
- Add and edit item details, including multiple pictures per item.
- Select an item name to browse its pictures and read its description and details.
- Adjust quantities directly from the inventory list.

## Backing up or moving your inventory

The app stores pictures in `inventory_images/` beside `inventory.db` and saves
relative picture paths in the database. Close the app, then copy both
`inventory.db` and the complete `inventory_images/` folder together. To restore
or move the inventory, place both beside `main.py` in the project folder.