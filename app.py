from flask import Flask, render_template, request, redirect, url_for, session
import json
import os
import random  # Добавлено для генерации номера заказа
from datetime import datetime
from menu import MENU_ITEMS

app = Flask(__name__)
app.secret_key = 'super_secret_key_for_exam'


# ==========================================
# ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ
# ==========================================
def get_cart():
    cart = session.get('cart', {})
    if not isinstance(cart, dict):
        cart = {}
    return cart


def get_cart_details():
    cart = get_cart()
    cart_items = []
    total = 0
    for item in MENU_ITEMS:
        qty = cart.get(str(item["id"]), 0)
        if qty > 0:
            position_total = item["price"] * qty
            cart_items.append({
                "id": item["id"],
                "name": item["name"],
                "price": item["price"],
                "qty": qty,
                "position_total": position_total,
                "image": item.get("image", "placeholder.jpg")
            })
            total += position_total
    return cart_items, total


def save_order(name, phone, address, cart_items, total, delivery, delivery_date, preorder, payment):
    """Сохраняет заказ в файл orders.txt в формате JSON и возвращает номер заказа."""
    order_number = f"ORD-{random.randint(1000, 9999)}"

    order_data = {
        "order_number": order_number,
        "date_created": datetime.now().strftime("%d.%m.%Y %H:%M"),
        "name": name,
        "phone": phone,
        "delivery": delivery,
        "address": address if delivery == 'Доставка' else '—',
        "delivery_date": delivery_date,
        "preorder": preorder,
        "payment": payment,
        "items": [f"{item['name']} — {item['qty']} шт. x {item['price']} ₽ = {item['position_total']} ₽" for item in
                  cart_items],
        "total": total
    }
    with open('orders.txt', 'a', encoding='utf-8') as f:
        f.write(json.dumps(order_data, ensure_ascii=False) + "\n")

    return order_number


def load_users():
    if os.path.exists('users.json'):
        with open('users.json', 'r', encoding='utf-8') as f:
            return json.load(f)
    return {}


def save_users(users):
    with open('users.json', 'w', encoding='utf-8') as f:
        json.dump(users, f, ensure_ascii=False, indent=4)


# ==========================================
# МАРШРУТЫ
# ==========================================
@app.route('/')
def home():
    return render_template('home.html')


@app.route('/menu')
def index():
    return render_template('index.html', items=MENU_ITEMS, page_title="Меню")


@app.route('/add_to_cart/<int:item_id>')
def add_to_cart(item_id):
    cart = get_cart()
    key = str(item_id)
    cart[key] = cart.get(key, 0) + 1
    session['cart'] = cart
    session.modified = True
    return redirect(url_for('cart'))


@app.route('/increase/<int:item_id>')
def increase(item_id):
    cart = get_cart()
    key = str(item_id)
    cart[key] = cart.get(key, 0) + 1
    session['cart'] = cart
    session.modified = True
    return redirect(url_for('cart'))


@app.route('/decrease/<int:item_id>')
def decrease(item_id):
    cart = get_cart()
    key = str(item_id)
    if key in cart:
        cart[key] -= 1
        if cart[key] <= 0:
            del cart[key]
    session['cart'] = cart
    session.modified = True
    return redirect(url_for('cart'))


@app.route('/remove/<int:item_id>')
def remove(item_id):
    cart = get_cart()
    cart.pop(str(item_id), None)
    session['cart'] = cart
    session.modified = True
    return redirect(url_for('cart'))


@app.route('/cart')
def cart():
    cart_items, total = get_cart_details()
    return render_template('cart.html', cart_items=cart_items, total=total, page_title='Корзина')


@app.route('/order', methods=['GET', 'POST'])
def order():
    if request.method == 'POST':
        name = request.form.get('name')
        phone = request.form.get('phone', '').strip()
        delivery = request.form.get('delivery', 'Самовывоз')
        address = request.form.get('address', '')
        delivery_date = request.form.get('delivery_date')
        delivery_time = request.form.get('delivery_time')
        is_preorder = "Да" if request.form.get('is_preorder') else "Нет"
        payment = request.form.get('payment', 'Картой онлайн')

        cart_items, total = get_cart_details()

        clean_phone = phone.replace(' ', '').replace('-', '').replace('(', '').replace(')', '').replace('+', '')
        if not clean_phone.isdigit() or len(clean_phone) < 10:
            error = "Пожалуйста, введите корректный номер телефона (минимум 10 цифр)."
            return render_template('order.html', cart_items=cart_items, total=total, error=error, page_title='Оформление заказа')

        full_delivery_date = f"{delivery_date} в {delivery_time}"

        # Сохраняем заказ и получаем его номер
        order_num = save_order(name, phone, address, cart_items, total, delivery, full_delivery_date, is_preorder, payment)

        # Начисляем баллы, если пользователь авторизован
        if session.get('user'):
            users = load_users()
            username = session.get('user')
            if username in users:
                earned_points = int(total * 0.05)
                users[username]['points'] += earned_points
                save_users(users)

        session['cart'] = {}
        session.modified = True

        # Передаем order_num в success.html
        return render_template('success.html', name=name, phone=phone,
                               address=address, total=total, items=cart_items,
                               delivery=delivery, page_title='Заказ оформлен',
                               order_number=order_num)

    cart_items, total = get_cart_details()
    if not cart_items:
        return redirect(url_for('index'))
    return render_template('order.html', cart_items=cart_items, total=total, page_title='Оформление заказа')

@app.route('/orders')
def orders_history():
    all_orders = []
    try:
        with open('orders.txt', 'r', encoding='utf-8') as f:
            for line in f:
                if line.strip():
                    all_orders.append(json.loads(line))
    except FileNotFoundError:
        pass
    all_orders.reverse()
    return render_template('orders.html', orders=all_orders, page_title='История заказов')

@app.route('/clear_orders')
def clear_orders():
    with open('orders.txt', 'w', encoding='utf-8') as f:
        f.write('')
    return redirect(url_for('orders_history'))

@app.route('/booking', methods=['POST'])
def booking():
    if request.method == 'POST':
        name = request.form.get('name')
        phone = request.form.get('phone')
        date = request.form.get('date')
        time = request.form.get('time')
        guests = request.form.get('guests')

        booking_data = {
            "date_created": datetime.now().strftime("%d.%m.%Y %H:%M"),
            "name": name,
            "phone": phone,
            "date": date,
            "time": time,
            "guests": guests
        }
        with open('bookings.txt', 'a', encoding='utf-8') as f:
            f.write(json.dumps(booking_data, ensure_ascii=False) + "\n")

        return render_template('success.html',
                               page_title='Бронь подтверждена',
                               message=f"Спасибо, {name}! Ждем вас {date} в {time}. Столик на {guests} чел. забронирован.")

@app.route('/reviews')
def reviews():
    reviews_list = []
    bot_reviews = [
        {"name": "Анна", "rating": 5, "text": "Очень уютное место! Латте просто божественный, а сырный суп — лучший в городе."},
        {"name": "Дмитрий", "rating": 5, "text": "Заказывал доставку, привезли быстро, пицца горячая. Обязательно загляну в зал."},
        {"name": "Елена", "rating": 4, "text": "Вкусные десерты, особенно тирамису. Единственное, в выходные много людей."},
        {"name": "Максим", "rating": 5, "text": "Отличное место для бизнес-ланча. Порции большие, цены адекватные."}
    ]

    if os.path.exists('reviews.txt'):
        with open('reviews.txt', 'r', encoding='utf-8') as f:
            for line in f:
                if line.strip():
                    reviews_list.append(json.loads(line))

    all_reviews = reviews_list[::-1] + bot_reviews
    return render_template('reviews.html', reviews=all_reviews, page_title='Отзывы')

@app.route('/add_review', methods=['POST'])
def add_review():
    name = request.form.get('name')
    text = request.form.get('text')
    rating = request.form.get('rating', 5)

    if name and text:
        review_data = {"name": name, "rating": int(rating), "text": text}
        with open('reviews.txt', 'a', encoding='utf-8') as f:
            f.write(json.dumps(review_data, ensure_ascii=False) + "\n")

    return redirect(url_for('reviews'))

@app.route('/contacts')
def contacts():
    return render_template('contacts.html', page_title='Контакты')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        users = load_users()

        if username in users:
            return render_template('register.html', error="Это имя уже занято", page_title='Регистрация')
        if len(password) < 4:
            return render_template('register.html', error="Пароль должен быть минимум 4 символа", page_title='Регистрация')

        users[username] = {"password": password, "points": 0}
        save_users(users)

        session['user'] = username
        return redirect(url_for('home'))

    return render_template('register.html', page_title='Регистрация')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        users = load_users()

        if username in users and users[username]['password'] == password:
            session['user'] = username
            return redirect(url_for('home'))
        else:
            return render_template('login.html', error="Неверное имя или пароль", page_title='Вход')

    return render_template('login.html', page_title='Вход')

@app.route('/logout')
def logout():
    session.pop('user', None)
    return redirect(url_for('home'))

# ==========================================
# ЗАПУСК ПРИЛОЖЕНИЯ
# ==========================================
if __name__ == '__main__':
    app.run(debug=True)