from fastapi import FastAPI
from menu import MENU_ITEMS

app = FastAPI(title="API Кафе Вкусный день")

@app.get("/api/menu")
def get_menu():
    """Возвращает всё меню кафе в формате JSON."""
    return {"status": "success", "items": MENU_ITEMS}

@app.get("/api/menu/{item_id}")
def get_item(item_id: int):
    """Возвращает одно блюдо по его ID."""
    for item in MENU_ITEMS:
        if item["id"] == item_id:
            return item
    return {"error": "Блюдо не найдено"}