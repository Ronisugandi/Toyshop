from flask import Flask, render_template, redirect, url_for, request, session, flash
from models import db, User, Product, Order, OrderItem
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from functools import wraps
from config import Config
from models import db, User
import os

ADMIN_WA = "6283132091003"


app = Flask(__name__)
app.config.from_object(Config)
db.init_app(app)

with app.app_context():
    db.create_all()

os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)



# ======================
# ADMIN DECORATOR (FIXED)
# ======================

def create_default_admin():
    admin_email = "admintoyshop@gmail.com"

    admin = User.query.filter_by(email=admin_email).first()
    if not admin:
        admin = User(
            email=admin_email,
            password=generate_password_hash("admin123"),
            is_admin=True
        )
        db.session.add(admin)
        db.session.commit()
        print("✅ Admin default dibuat")

def admin_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        if not session.get('is_admin'):
            return "Akses ditolak", 403
        return f(*args, **kwargs)
    return wrapper

# ======================
# AUTH
# ======================
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        nama = request.form['nama']
        email = request.form['email']
        password = request.form['password']
        no_hp = request.form['no_hp']

        # 🔒 CEK EMAIL
        user_exist = User.query.filter_by(email=email).first()
        if user_exist:
            flash('Email sudah terdaftar, silakan login', 'danger')
            return redirect(url_for('login'))

        hashed_pw = generate_password_hash(password)

        user = User(
            nama=nama,
            email=email,
            password=hashed_pw,
            no_hp=no_hp,
            is_admin=False
        )

        db.session.add(user)
        db.session.commit()

        flash('Register berhasil, silakan login', 'success')
        return redirect(url_for('login'))

    return render_template('register.html')



@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']

        user = User.query.filter_by(email=email).first()

        if user and check_password_hash(user.password, password):
            session['user_id'] = user.id
            session['is_admin'] = user.is_admin
            flash('Login berhasil', 'success')
            return redirect(url_for('index'))

        flash('Email atau password salah', 'danger')
        return redirect(url_for('login'))

    return render_template('login.html')





@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

# ======================
# USER
# ======================
@app.route('/')
def index():
    return render_template('index.html')


@app.route('/profile', methods=['GET', 'POST'])
def profile():
    if 'user_id' not in session:
        return redirect('/login')

    user = User.query.get(session['user_id'])

    if request.method == 'POST':
        user.nama = request.form['nama']
        user.no_hp = request.form['no_hp']

        file = request.files.get('foto')
        if file and file.filename:
            filename = secure_filename(file.filename)
            file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
            user.foto = filename

        db.session.commit()
        return redirect('/profile')

    return render_template('profile.html', profile=user)




@app.route('/akun', methods=['GET', 'POST'])
def akun():
    if 'user_id' not in session:
        return redirect('/login')

    user = User.query.get(session['user_id'])

    if request.method == 'POST':
        user.nama = request.form.get('nama')
        user.no_hp = request.form.get('no_hp')

        file = request.files.get('foto')
        if file and file.filename:
            filename = secure_filename(file.filename)
            file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
            user.foto = filename

        db.session.commit()
        return redirect('/akun')

    return render_template('profile.html', profile=user)



# ======================
# PRODUCTS (USER)
# ======================
@app.route('/products')
def products():
    products = Product.query.all()
    return render_template('products.html', products=products)


# ======================
# ADMIN DASHBOARD
# ======================
@app.route('/admin')
@admin_required
def admin_dashboard():
    return render_template('dashboard.html')



@app.route('/admin/products')
@admin_required
def admin_products():
    products = Product.query.all()
    return render_template('admin/products.html', products=products)


@app.route('/admin/product/add', methods=['GET','POST'])
@admin_required
def add_product():
    if request.method == 'POST':
        file = request.files['image']
        filename = secure_filename(file.filename)
        file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))

        product = Product(
            name=request.form['name'],
            price=request.form['price'],
            image=filename
        )
        db.session.add(product)
        db.session.commit()
        return redirect('/admin')

    return render_template('add_product.html')

@app.route('/admin/product/delete/<int:id>')
@admin_required
def delete_product(id):
    product = Product.query.get_or_404(id)
    db.session.delete(product)
    db.session.commit()
    return redirect('/admin')

@app.route('/admin/product/edit/<int:id>', methods=['GET', 'POST'])
@admin_required
def edit_product(id):
    product = Product.query.get_or_404(id)

    if request.method == 'POST':
        product.name = request.form['name']
        product.price = request.form['price']

        file = request.files.get('image')
        if file and file.filename:
            filename = secure_filename(file.filename)
            file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
            product.image = filename

        db.session.commit()
        flash('Produk berhasil diupdate')
        return redirect(url_for('admin_products'))

    return render_template('admin/edit_product.html', product=product)


@app.route('/admin/orders')
@admin_required
def admin_orders():
    orders = Order.query.order_by(Order.created_at.desc()).all()
    return render_template('admin_orders.html', orders=orders)

@app.route('/admin/users')
@admin_required
def admin_users():
    users = User.query.all()
    return render_template('admin/users.html', users=users)

@app.route('/add-to-cart/<int:product_id>')
def add_to_cart(product_id):
    product = Product.query.get_or_404(product_id)

    cart = session.get('cart', [])

    cart.append({
        'id': product.id,
        'name': product.name,
        'price': product.price,
        'qty': 1
    })

    session['cart'] = cart
    return redirect('/cart')

@app.route('/admin/order/paid/<int:id>')
def order_paid(id):
    order = Order.query.get(id)
    order.status = 'paid'
    db.session.commit()
    return redirect('/admin/orders')

@app.route('/admin/order/<int:order_id>/<action>')
def admin_order_action(order_id, action):
    order = Order.query.get_or_404(order_id)

    if action == 'paid':
        order.status = 'paid'

    elif action == 'done':
        order.status = 'done'

    elif action == 'delete':
        db.session.delete(order)

    db.session.commit()
    return redirect('/admin/orders')


@app.route('/admin/order/done/<int:id>')
def order_done(id):
    order = Order.query.get(id)
    order.status = 'done'
    db.session.commit()
    return redirect('/admin/orders')


@app.route('/admin/order/delete/<int:id>')
def order_delete(id):
    order = Order.query.get(id)
    db.session.delete(order)
    db.session.commit()
    return redirect('/admin/orders')



@app.route('/cart')
def cart():
    cart = session.get('cart', [])
    total = sum(item['price'] * item['qty'] for item in cart)
    return render_template('cart.html', cart=cart, total=total)



@app.route('/checkout')
def checkout():
    cart = session.get('cart', [])
    if not cart:
        return redirect('/cart')

    from urllib.parse import quote
    import json
    from flask import g

    # ==== DATA USER ====
    user_id = session.get('user_id')
    user_name = session.get('username', 'Guest')

    ADMIN_WA = "6283132091003"
    pesan = "Halo Admin ToyShop 👋\nSaya ingin memesan:\n\n"

    total = 0
    items = []

    for item in cart:
        subtotal = item['price'] * item['qty']
        total += subtotal
        items.append(f"{item['name']} x{item['qty']}")
        pesan += f"- {item['name']} x{item['qty']} = Rp {subtotal:,}\n"

    pesan += f"\n💰 Total: Rp {total:,}"
    pesan += "\n\nMohon info pembayaran & pengiriman 🙏"

    # ==== SIMPAN KE DATABASE ====
    order = Order(
        user_id=user_id,
        user_name=user_name,
        items=", ".join(items),
        total=total,
        status="pending"
    )
    db.session.add(order)
    db.session.commit()

    # ==== WHATSAPP ====
    wa_url = f"https://wa.me/{ADMIN_WA}?text={quote(pesan)}"

    # ==== CLEAR CART ====
    session.pop('cart', None)

    return redirect(wa_url)



@app.route('/orders')
def orders():
    if 'user_id' not in session:
        return redirect('/login')

    orders = Order.query.filter_by(user_id=session['user_id']).all()
    return render_template('orders.html', orders=orders)



# ======================
# RUN
# ======================
if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True)
