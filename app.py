import os
import sqlite3
from datetime import datetime
from functools import wraps

from flask import Flask, render_template, request, redirect, url_for, flash, session, g
from werkzeug.security import generate_password_hash, check_password_hash

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
DATABASE = os.path.join(BASE_DIR, "mercado.db")

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "troque-esta-chave-antes-de-publicar")
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DATABASE)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


@app.teardown_appcontext
def close_db(error=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    db = sqlite3.connect(DATABASE)
    db.execute("PRAGMA foreign_keys = ON")
    db.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            price REAL NOT NULL CHECK(price >= 0),
            quantity INTEGER NOT NULL CHECK(quantity >= 0),
            minimum_stock INTEGER NOT NULL CHECK(minimum_stock >= 0),
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS movements (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            product_id INTEGER NOT NULL,
            movement_type TEXT NOT NULL CHECK(movement_type IN ('entrada', 'saida')),
            quantity INTEGER NOT NULL CHECK(quantity > 0),
            created_at TEXT NOT NULL,
            FOREIGN KEY(product_id) REFERENCES products(id) ON DELETE CASCADE
        );
    """)
    user = db.execute("SELECT id FROM users WHERE username = ?", ("admin",)).fetchone()
    if user is None:
        db.execute(
            "INSERT INTO users (username, password_hash) VALUES (?, ?)",
            ("admin", generate_password_hash("admin123", method="scrypt"))
        )
    count = db.execute("SELECT COUNT(*) FROM products").fetchone()[0]
    if count == 0:
        examples = [
            ("Arroz", 25.00, 20, 5),
            ("Feijão", 18.50, 8, 5),
            ("Leite", 4.50, 2, 5),
            ("Macarrão", 7.00, 15, 5),
            ("Óleo", 8.90, 12, 5),
        ]
        db.executemany(
            "INSERT INTO products (name, price, quantity, minimum_stock, created_at) VALUES (?, ?, ?, ?, ?)",
            [(n, p, q, m, datetime.now().isoformat(timespec="seconds")) for n, p, q, m in examples]
        )
    db.commit()
    db.close()


def login_required(view):
    @wraps(view)
    def wrapped_view(**kwargs):
        if session.get("user_id") is None:
            return redirect(url_for("login"))
        return view(**kwargs)
    return wrapped_view


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        user = get_db().execute(
            "SELECT * FROM users WHERE username = ?", (username,)
        ).fetchone()
        if user and check_password_hash(user["password_hash"], password):
            session.clear()
            session["user_id"] = user["id"]
            session["username"] = user["username"]
            return redirect(url_for("index"))
        flash("Usuário ou senha inválidos.", "error")
    return render_template("login.html")


@app.route("/logout")
@login_required
def logout():
    session.clear()
    flash("Você saiu do sistema.", "success")
    return redirect(url_for("login"))


@app.route("/")
@login_required
def index():
    db = get_db()
    total = db.execute("SELECT COUNT(*) FROM products").fetchone()[0]
    low_stock = db.execute(
        "SELECT COUNT(*) FROM products WHERE quantity <= minimum_stock"
    ).fetchone()[0]
    recent = db.execute(
        "SELECT * FROM products ORDER BY name LIMIT 5"
    ).fetchall()
    return render_template("index.html", total=total, low_stock=low_stock, recent=recent)


@app.route("/produtos")
@login_required
def products():
    search = request.args.get("q", "").strip()
    rows = get_db().execute(
        """SELECT * FROM products
           WHERE name LIKE ?
           ORDER BY name""",
        (f"%{search}%",)
    ).fetchall()
    return render_template("products.html", products=rows, search=search)


def read_product_form():
    name = request.form.get("name", "").strip()
    try:
        price = float(request.form.get("price", ""))
        quantity = int(request.form.get("quantity", ""))
        minimum_stock = int(request.form.get("minimum_stock", ""))
    except (TypeError, ValueError):
        raise ValueError("Preencha preço e quantidades com valores válidos.")
    if not name:
        raise ValueError("O nome do produto é obrigatório.")
    if price < 0 or quantity < 0 or minimum_stock < 0:
        raise ValueError("Preço e quantidades não podem ser negativos.")
    return name, price, quantity, minimum_stock


@app.route("/produtos/novo", methods=["GET", "POST"])
@login_required
def new_product():
    if request.method == "POST":
        try:
            name, price, quantity, minimum_stock = read_product_form()
            db = get_db()
            db.execute(
                """INSERT INTO products (name, price, quantity, minimum_stock, created_at)
                   VALUES (?, ?, ?, ?, ?)""",
                (name, price, quantity, minimum_stock, datetime.now().isoformat(timespec="seconds"))
            )
            db.commit()
            flash("Produto cadastrado com sucesso.", "success")
            return redirect(url_for("products"))
        except ValueError as error:
            flash(str(error), "error")
    return render_template("product_form.html", product=None)


@app.route("/produtos/<int:product_id>/editar", methods=["GET", "POST"])
@login_required
def edit_product(product_id):
    db = get_db()
    product = db.execute("SELECT * FROM products WHERE id = ?", (product_id,)).fetchone()
    if product is None:
        flash("Produto não encontrado.", "error")
        return redirect(url_for("products"))
    if request.method == "POST":
        try:
            name, price, quantity, minimum_stock = read_product_form()
            db.execute(
                """UPDATE products
                   SET name = ?, price = ?, quantity = ?, minimum_stock = ?
                   WHERE id = ?""",
                (name, price, quantity, minimum_stock, product_id)
            )
            db.commit()
            flash("Produto atualizado com sucesso.", "success")
            return redirect(url_for("products"))
        except ValueError as error:
            flash(str(error), "error")
    return render_template("product_form.html", product=product)


@app.route("/produtos/<int:product_id>/excluir", methods=["POST"])
@login_required
def delete_product(product_id):
    db = get_db()
    product = db.execute("SELECT id FROM products WHERE id = ?", (product_id,)).fetchone()
    if product is None:
        flash("Produto não encontrado.", "error")
    else:
        db.execute("DELETE FROM products WHERE id = ?", (product_id,))
        db.commit()
        flash("Produto excluído.", "success")
    return redirect(url_for("products"))


@app.route("/alertas")
@login_required
def alerts():
    rows = get_db().execute(
        """SELECT * FROM products
           WHERE quantity <= minimum_stock
           ORDER BY quantity ASC, name"""
    ).fetchall()
    return render_template("alerts.html", products=rows)


@app.route("/movimentacoes", methods=["GET", "POST"])
@login_required
def movements():
    db = get_db()
    if request.method == "POST":
        try:
            product_id = int(request.form.get("product_id", ""))
            movement_type = request.form.get("movement_type", "")
            quantity = int(request.form.get("quantity", ""))
            product = db.execute("SELECT * FROM products WHERE id = ?", (product_id,)).fetchone()
            if product is None:
                raise ValueError("Selecione um produto válido.")
            if movement_type not in ("entrada", "saida") or quantity <= 0:
                raise ValueError("Informe o tipo e uma quantidade maior que zero.")
            if movement_type == "saida" and quantity > product["quantity"]:
                raise ValueError("A saída não pode ser maior que o estoque disponível.")
            new_quantity = product["quantity"] + quantity if movement_type == "entrada" else product["quantity"] - quantity
            db.execute("UPDATE products SET quantity = ? WHERE id = ?", (new_quantity, product_id))
            db.execute(
                """INSERT INTO movements (product_id, movement_type, quantity, created_at)
                   VALUES (?, ?, ?, ?)""",
                (product_id, movement_type, quantity, datetime.now().isoformat(timespec="seconds"))
            )
            db.commit()
            flash("Movimentação registrada e estoque atualizado.", "success")
            return redirect(url_for("movements"))
        except (ValueError, TypeError):
            flash("Não foi possível registrar. Confira os dados informados.", "error")

    product_rows = db.execute("SELECT * FROM products ORDER BY name").fetchall()
    movement_rows = db.execute(
        """SELECT movements.*, products.name AS product_name
           FROM movements JOIN products ON products.id = movements.product_id
           ORDER BY movements.id DESC LIMIT 30"""
    ).fetchall()
    return render_template("movements.html", products=product_rows, movements=movement_rows)


@app.errorhandler(404)
def not_found(error):
    return render_template("404.html"), 404


if __name__ == "__main__":
    init_db()
    app.run(debug=os.environ.get("FLASK_DEBUG") == "1")
