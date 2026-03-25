from flask import Flask, render_template, redirect, url_for, flash, request
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from sqlalchemy.exc import OperationalError
from .config import Config
from .models import db, User, Category, Product
from .forms import RegistrationForm, LoginForm


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    db.init_app(app)

    login_manager = LoginManager()
    login_manager.login_view = 'login'
    login_manager.login_message_category = 'info'
    login_manager.init_app(app)

    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))

    @app.route('/')
    def index():
        try:
            products = Product.query.order_by(Product.created_at.desc()).limit(20).all()
            return render_template('index.html', products=products)
        except OperationalError:
            db.create_all()
            if not Category.query.first():
                sample = Category(name='Sample', slug='sample')
                db.session.add(sample)
                db.session.commit()
                p = Product(name='Example Product', description='Demo product', price=9.99, category_id=sample.id, stock_quantity=100)
                db.session.add(p)
                db.session.commit()
            flash('Database tables were missing and have been initialized.', 'success')
            return redirect(url_for('index'))

    @app.route('/register', methods=['GET', 'POST'])
    def register():
        if current_user.is_authenticated:
            return redirect(url_for('dashboard'))

        form = RegistrationForm()
        if form.validate_on_submit():
            user = User(username=form.username.data, email=form.email.data)
            user.set_password(form.password.data)
            db.session.add(user)
            db.session.commit()
            flash('Registration successful. You can log in now.', 'success')
            return redirect(url_for('login'))

        return render_template('register.html', form=form)

    @app.route('/login', methods=['GET', 'POST'])
    def login():
        if current_user.is_authenticated:
            return redirect(url_for('dashboard'))

        form = LoginForm()
        if form.validate_on_submit():
            identifier = form.username_or_email.data
            user = User.query.filter((User.username == identifier) | (User.email == identifier)).first()
            if user and user.check_password(form.password.data):
                login_user(user, remember=form.remember_me.data)
                flash('Logged in successfully.', 'success')
                next_page = request.args.get('next')
                return redirect(next_page or url_for('dashboard'))

            flash('Invalid username/email or password.', 'danger')

        return render_template('login.html', form=form)

    @app.route('/logout')
    @login_required
    def logout():
        logout_user()
        flash('You have been logged out.', 'info')
        return redirect(url_for('index'))

    @app.route('/dashboard')
    @login_required
    def dashboard():
        return render_template('dashboard.html')

    @app.route('/init-db')
    def init_db():
        db.create_all()
        if not User.query.filter_by(username='admin').first():
            admin = User(username='admin', email='admin@example.com', is_admin=True)
            admin.set_password('adminpass')
            db.session.add(admin)
        if not Category.query.first():
            sample = Category(name='Sample', slug='sample')
            db.session.add(sample)
            db.session.commit()
            p = Product(name='Example Product', description='Demo product', price=9.99, category_id=sample.id, stock_quantity=100)
            db.session.add(p)
        db.session.commit()
        flash('Database has been initialized.', 'success')
        return redirect(url_for('index'))

    return app

if __name__ == '__main__':
    app = create_app()
    app.run(debug=True)
