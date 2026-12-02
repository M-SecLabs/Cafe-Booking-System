from datetime import datetime

from flask import Blueprint, flash, redirect, render_template, request, session, url_for
from flask_login import current_user, login_required, login_user, logout_user

from app import db
from app.decorators import role_required
from app.validators import validate_feedback, validate_registration
from app.models import Booking, CafeTable, Feedback, MenuItem, Order, OrderItem, User

main_bp = Blueprint("main", __name__)
auth_bp = Blueprint("auth", __name__)
admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


@main_bp.route("/")
def home():
    return render_template("index.html")


@main_bp.route("/dashboard")
@login_required
@role_required("customer")
def dashboard():
    bookings = Booking.query.filter_by(user_id=current_user.id).order_by(Booking.created_at.desc()).all()
    orders = Order.query.filter_by(user_id=current_user.id).order_by(Order.created_at.desc()).all()
    return render_template("dashboard.html", bookings=bookings, orders=orders)


@main_bp.route("/menu")
@login_required
@role_required("customer")
def menu():
    items = MenuItem.query.filter_by(is_available=True).order_by(MenuItem.name).all()
    return render_template("menu.html", items=items)


@main_bp.route("/cart", methods=["GET", "POST"])
@login_required
@role_required("customer")
def cart():
    if request.method == "POST":
        item_id = request.form.get("item_id", type=int)
        quantity = request.form.get("quantity", type=int, default=1)
        item = db.session.get(MenuItem, item_id)

        if not item or not item.is_available or quantity < 1:
            flash("Invalid menu item or quantity.", "danger")
            return redirect(url_for("main.menu"))

        cart_items = session.get("cart", {})
        key = str(item.id)
        cart_items[key] = cart_items.get(key, 0) + quantity
        session["cart"] = cart_items
        flash(f"{item.name} added to your cart.", "success")
        return redirect(url_for("main.cart"))

    cart_items = []
    total = 0
    for item_id, quantity in session.get("cart", {}).items():
        item = db.session.get(MenuItem, int(item_id))
        if item and item.is_available:
            line_total = item.price * quantity
            total += line_total
            cart_items.append({"item": item, "quantity": quantity, "line_total": line_total})

    return render_template("cart.html", cart_items=cart_items, total=total)


@main_bp.route("/cart/remove/<int:item_id>", methods=["POST"])
@login_required
@role_required("customer")
def remove_from_cart(item_id):
    cart_items = session.get("cart", {})
    cart_items.pop(str(item_id), None)
    session["cart"] = cart_items
    return redirect(url_for("main.cart"))


@main_bp.route("/orders/checkout", methods=["POST"])
@login_required
@role_required("customer")
def checkout():
    cart_items = session.get("cart", {})
    if not cart_items:
        flash("Your cart is empty.", "danger")
        return redirect(url_for("main.menu"))

    order = Order(user_id=current_user.id, status="placed")
    db.session.add(order)
    db.session.flush()

    for item_id, quantity in cart_items.items():
        item = db.session.get(MenuItem, int(item_id))
        if item and item.is_available and quantity > 0:
            db.session.add(OrderItem(
                order_id=order.id,
                menu_item_id=item.id,
                item_name=item.name,
                unit_price=item.price,
                quantity=quantity,
            ))

    db.session.commit()
    session.pop("cart", None)
    flash("Order placed successfully.", "success")
    return redirect(url_for("main.dashboard"))


@main_bp.route("/booking", methods=["GET", "POST"])
@login_required
@role_required("customer")
def booking():
    tables = CafeTable.query.filter_by(is_available=True).all()

    if request.method == "POST":
        table_id = request.form.get("table_id", type=int)
        booking_date = request.form.get("booking_date")
        start_time = request.form.get("start_time")
        end_time = request.form.get("end_time")

        if not table_id or not booking_date or not start_time or not end_time:
            flash("Please complete all booking details.", "danger")
            return render_template("booking.html", tables=tables)

        if end_time <= start_time:
            flash("End time must be later than start time.", "danger")
            return render_template("booking.html", tables=tables)

        booking_date_obj = datetime.strptime(booking_date, "%Y-%m-%d").date()
        start_obj = datetime.strptime(start_time, "%H:%M").time()
        end_obj = datetime.strptime(end_time, "%H:%M").time()

        existing = Booking.query.filter(
            Booking.table_id == table_id,
            Booking.booking_date == booking_date_obj,
            Booking.status != "cancelled",
            ((Booking.start_time <= start_obj) & (Booking.end_time > start_obj)) |
            ((Booking.start_time < end_obj) & (Booking.end_time >= end_obj))
        ).first()

        if existing:
            flash("This table is already booked for that time period.", "danger")
            return render_template("booking.html", tables=tables)

        new_booking = Booking(
            user_id=current_user.id,
            table_id=table_id,
            booking_date=booking_date_obj,
            start_time=start_obj,
            end_time=end_obj,
            status="pending",
        )
        db.session.add(new_booking)
        db.session.commit()
        flash("Booking created successfully.", "success")
        return redirect(url_for("main.dashboard"))

    return render_template("booking.html", tables=tables)


@main_bp.route("/feedback", methods=["GET", "POST"])
@login_required
@role_required("customer")
def feedback():
    if request.method == "POST":
        message = request.form.get("message", "").strip()
        error = validate_feedback(message)
        if error:
            flash(error, "danger")
            return redirect(url_for("main.feedback"))
        # Stored via the ORM (parameterised) - safe from SQL injection.
        db.session.add(Feedback(user_id=current_user.id, message=message))
        db.session.commit()
        flash("Thank you for your feedback.", "success")
        return redirect(url_for("main.feedback"))

    my_feedback = (Feedback.query
                   .filter_by(user_id=current_user.id)
                   .order_by(Feedback.created_at.desc())
                   .all())
    return render_template("feedback.html", feedback_items=my_feedback)


# --------------------------- Authentication ---------------------------

@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")

        error = validate_registration(username, email, password)
        if error:
            flash(error, "danger")
            return render_template("register.html")

        if User.query.filter((User.username == username) | (User.email == email)).first():
            flash("Username or email already exists.", "danger")
            return render_template("register.html")

        # Public registration always creates a customer; admin is seeded only.
        user = User(username=username, email=email, role="customer")
        user.set_password(password)
        db.session.add(user)
        db.session.commit()

        flash("Registration successful. Please log in.", "success")
        return redirect(url_for("auth.login"))

    return render_template("register.html")


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")

        user = User.query.filter_by(email=email).first()
        if user and user.check_password(password):
            session.permanent = True  # apply the idle-timeout lifetime
            login_user(user)
            flash("Login successful.", "success")
            if user.role == "admin":
                return redirect(url_for("admin.admin_dashboard"))
            return redirect(url_for("main.dashboard"))

        flash("Invalid email or password.", "danger")

    return render_template("login.html")


@auth_bp.route("/logout")
@login_required
def logout():
    logout_user()
    flash("You have been logged out.", "success")
    return redirect(url_for("main.home"))


# ------------------------------- Admin --------------------------------

@admin_bp.route("/")
@login_required
@role_required("admin")
def admin_dashboard():
    # Overview only - no customer personal data is loaded or shown here.
    stats = {
        "users": User.query.count(),
        "customers": User.query.filter_by(role="customer").count(),
        "orders": Order.query.count(),
        "bookings": Booking.query.count(),
        "menu_items": MenuItem.query.count(),
    }
    return render_template("admin_dashboard.html", stats=stats)


# --------------------------- Admin: Menu CRUD -------------------------

def _validate_menu_item(name, price):
    """Server-side validation for menu-item create/edit. Returns an error
    string, or None when the input is valid."""
    if not name:
        return "Name is required."
    if len(name) > 120:
        return "Name must be 120 characters or fewer."
    try:
        price_value = float(price)
    except (TypeError, ValueError):
        return "Price must be a valid number."
    if price_value < 0:
        return "Price cannot be negative."
    if price_value > 10000:
        return "Price is unrealistically high."
    return None


@admin_bp.route("/menu")
@login_required
@role_required("admin")
def admin_menu():
    items = MenuItem.query.order_by(MenuItem.name).all()
    return render_template("admin_menu.html", items=items)


@admin_bp.route("/menu/create", methods=["GET", "POST"])
@login_required
@role_required("admin")
def admin_menu_create():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        description = request.form.get("description", "").strip()
        price = request.form.get("price", "").strip()
        is_available = request.form.get("is_available") == "on"

        error = _validate_menu_item(name, price)
        if error:
            flash(error, "danger")
            return render_template("admin_menu_form.html", item=None, action="Create")

        db.session.add(MenuItem(
            name=name,
            description=description or None,
            price=float(price),
            is_available=is_available,
        ))
        db.session.commit()
        flash(f"Menu item '{name}' created.", "success")
        return redirect(url_for("admin.admin_menu"))

    return render_template("admin_menu_form.html", item=None, action="Create")


@admin_bp.route("/menu/<int:item_id>/edit", methods=["GET", "POST"])
@login_required
@role_required("admin")
def admin_menu_edit(item_id):
    item = db.session.get(MenuItem, item_id)
    if not item:
        flash("Menu item not found.", "danger")
        return redirect(url_for("admin.admin_menu"))

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        description = request.form.get("description", "").strip()
        price = request.form.get("price", "").strip()
        is_available = request.form.get("is_available") == "on"

        error = _validate_menu_item(name, price)
        if error:
            flash(error, "danger")
            return render_template("admin_menu_form.html", item=item, action="Edit")

        item.name = name
        item.description = description or None
        item.price = float(price)
        item.is_available = is_available
        db.session.commit()
        flash(f"Menu item '{name}' updated.", "success")
        return redirect(url_for("admin.admin_menu"))

    return render_template("admin_menu_form.html", item=item, action="Edit")


@admin_bp.route("/menu/<int:item_id>/delete", methods=["POST"])
@login_required
@role_required("admin")
def admin_menu_delete(item_id):
    item = db.session.get(MenuItem, item_id)
    if not item:
        flash("Menu item not found.", "danger")
        return redirect(url_for("admin.admin_menu"))

    name = item.name
    db.session.delete(item)
    db.session.commit()
    flash(f"Menu item '{name}' deleted.", "success")
    return redirect(url_for("admin.admin_menu"))


# --------------------- Admin: Order management -----------------------

ORDER_STATUSES = ["placed", "preparing", "ready", "completed", "cancelled"]


@admin_bp.route("/orders")
@login_required
@role_required("admin")
def admin_orders():
    # Orders reference the customer by ID only - no PII is exposed.
    orders = Order.query.order_by(Order.created_at.desc()).all()
    return render_template("admin_orders.html", orders=orders, statuses=ORDER_STATUSES)


@admin_bp.route("/orders/<int:order_id>/status", methods=["POST"])
@login_required
@role_required("admin")
def admin_order_status(order_id):
    order = db.session.get(Order, order_id)
    if not order:
        flash("Order not found.", "danger")
        return redirect(url_for("admin.admin_orders"))

    new_status = request.form.get("status", "")
    if new_status not in ORDER_STATUSES:
        flash("Invalid order status.", "danger")
        return redirect(url_for("admin.admin_orders"))

    order.status = new_status
    db.session.commit()
    flash(f"Order #{order.id} updated to '{new_status}'.", "success")
    return redirect(url_for("admin.admin_orders"))


@admin_bp.route("/orders/<int:order_id>/delete", methods=["POST"])
@login_required
@role_required("admin")
def admin_order_delete(order_id):
    order = db.session.get(Order, order_id)
    if not order:
        flash("Order not found.", "danger")
        return redirect(url_for("admin.admin_orders"))

    db.session.delete(order)  # cascade removes the order's items
    db.session.commit()
    flash(f"Order #{order_id} deleted.", "success")
    return redirect(url_for("admin.admin_orders"))


# --------------------- Admin: User management ------------------------

@admin_bp.route("/users")
@login_required
@role_required("admin")
def admin_users():
    # Data minimisation: expose only non-identifying fields to the admin.
    # Usernames and emails (PII) are deliberately never passed to the view.
    users = [
        {"id": u.id, "role": u.role, "created_at": u.created_at}
        for u in User.query.order_by(User.created_at.desc()).all()
    ]
    return render_template("admin_users.html", users=users)


@admin_bp.route("/users/<int:user_id>/delete", methods=["POST"])
@login_required
@role_required("admin")
def admin_user_delete(user_id):
    user = db.session.get(User, user_id)
    if not user:
        flash("User not found.", "danger")
        return redirect(url_for("admin.admin_users"))
    if user.id == current_user.id:
        flash("You cannot delete your own account.", "danger")
        return redirect(url_for("admin.admin_users"))
    if user.role == "admin":
        flash("Administrator accounts cannot be deleted here.", "danger")
        return redirect(url_for("admin.admin_users"))

    db.session.delete(user)  # cascade removes the user's bookings and orders
    db.session.commit()
    flash(f"User #{user_id} and all associated data deleted.", "success")
    return redirect(url_for("admin.admin_users"))


@admin_bp.route("/feedback")
@login_required
@role_required("admin")
def admin_feedback():
    # Feedback shown without customer PII - identified by ID only.
    items = Feedback.query.order_by(Feedback.created_at.desc()).all()
    return render_template("admin_feedback.html", items=items)
