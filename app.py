import os
import uuid
from datetime import datetime
from functools import wraps

from flask import Flask, render_template, redirect, url_for, flash, request, jsonify, send_from_directory
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from werkzeug.utils import secure_filename
from PIL import Image

from config import Config
from models import db, User, Room, Item, ItemPhoto, Receipt, WalkthroughVideo, ITEM_CATEGORIES

app = Flask(__name__)
app.config.from_object(Config)

# Initialize extensions
db.init_app(app)
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'
login_manager.login_message_category = 'info'


@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))


# Ensure upload directories exist
def ensure_upload_dirs():
    for subdir in ['photos', 'receipts', 'videos']:
        path = os.path.join(app.config['UPLOAD_FOLDER'], subdir)
        os.makedirs(path, exist_ok=True)


def allowed_file(filename, file_type='image'):
    if '.' not in filename:
        return False
    ext = filename.rsplit('.', 1)[1].lower()
    if file_type == 'image':
        return ext in app.config['ALLOWED_IMAGE_EXTENSIONS']
    elif file_type == 'video':
        return ext in app.config['ALLOWED_VIDEO_EXTENSIONS']
    elif file_type == 'document':
        return ext in app.config['ALLOWED_DOCUMENT_EXTENSIONS']
    return False


def save_file(file, subdir, resize_image=True, max_size=(1200, 1200)):
    """Save uploaded file with unique name"""
    if not file or not file.filename:
        return None, None
    
    original_filename = secure_filename(file.filename)
    ext = original_filename.rsplit('.', 1)[1].lower() if '.' in original_filename else ''
    unique_filename = f"{uuid.uuid4().hex}.{ext}"
    
    save_path = os.path.join(app.config['UPLOAD_FOLDER'], subdir, unique_filename)
    
    # For images, optionally resize
    if resize_image and ext in {'png', 'jpg', 'jpeg', 'gif', 'webp'}:
        try:
            img = Image.open(file)
            img.thumbnail(max_size, Image.Resampling.LANCZOS)
            img.save(save_path, quality=85, optimize=True)
        except Exception:
            file.seek(0)
            file.save(save_path)
    else:
        file.save(save_path)
    
    return unique_filename, original_filename


# ==================== AUTH ROUTES ====================

@app.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    
    if request.method == 'POST':
        email = request.form.get('email', '').strip().lower()
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        confirm_password = request.form.get('confirm_password', '')
        
        # Validation
        errors = []
        if not email or '@' not in email:
            errors.append('Valid email is required')
        if not username or len(username) < 3:
            errors.append('Username must be at least 3 characters')
        if not password or len(password) < 6:
            errors.append('Password must be at least 6 characters')
        if password != confirm_password:
            errors.append('Passwords do not match')
        if User.query.filter_by(email=email).first():
            errors.append('Email already registered')
        if User.query.filter_by(username=username).first():
            errors.append('Username already taken')
        
        if errors:
            for error in errors:
                flash(error, 'error')
            return render_template('register.html')
        
        # Create user
        user = User(email=email, username=username)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        
        login_user(user)
        flash('Welcome to ProofVault! Start by adding your first room.', 'success')
        return redirect(url_for('dashboard'))
    
    return render_template('register.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    
    if request.method == 'POST':
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')
        remember = request.form.get('remember', False)
        
        user = User.query.filter_by(email=email).first()
        
        if user and user.check_password(password):
            login_user(user, remember=remember)
            next_page = request.args.get('next')
            flash('Welcome back!', 'success')
            return redirect(next_page or url_for('dashboard'))
        else:
            flash('Invalid email or password', 'error')
    
    return render_template('login.html')


@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('You have been logged out', 'info')
    return redirect(url_for('login'))


# ==================== MAIN ROUTES ====================

@app.route('/')
def index():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    return render_template('landing.html')


@app.route('/dashboard')
@login_required
def dashboard():
    rooms = current_user.rooms.all()
    recent_items = current_user.items.order_by(Item.created_at.desc()).limit(5).all()
    videos = current_user.videos.order_by(WalkthroughVideo.created_at.desc()).all()
    
    # Stats
    total_value = current_user.total_value
    total_original_cost = sum(item.purchase_price or 0 for item in current_user.items)
    item_count = current_user.item_count
    room_count = len(rooms)
    
    # Value by category
    category_values = {}
    for item in current_user.items:
        cat = item.category or 'Other'
        category_values[cat] = category_values.get(cat, 0) + (item.value or 0)
    
    return render_template('dashboard.html',
                         rooms=rooms,
                         recent_items=recent_items,
                         videos=videos,
                         total_value=total_value,
                         total_original_cost=total_original_cost,
                         item_count=item_count,
                         room_count=room_count,
                         category_values=category_values,
                         coverage_amount=current_user.coverage_amount or 0)


# ==================== ROOM ROUTES ====================

@app.route('/rooms')
@login_required
def rooms():
    rooms = current_user.rooms.order_by(Room.name).all()
    return render_template('rooms.html', rooms=rooms)


@app.route('/rooms/add', methods=['GET', 'POST'])
@login_required
def add_room():
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        description = request.form.get('description', '').strip()
        floor = request.form.get('floor', '').strip()
        
        if not name:
            flash('Room name is required', 'error')
            return render_template('add_room.html')
        
        room = Room(
            user_id=current_user.id,
            name=name,
            description=description,
            floor=floor
        )
        db.session.add(room)
        db.session.commit()
        
        flash(f'Room "{name}" added!', 'success')
        return redirect(url_for('view_room', room_id=room.id))
    
    return render_template('add_room.html')


@app.route('/rooms/<int:room_id>')
@login_required
def view_room(room_id):
    room = Room.query.filter_by(id=room_id, user_id=current_user.id).first_or_404()
    items = room.items.order_by(Item.name).all()
    return render_template('view_room.html', room=room, items=items, categories=ITEM_CATEGORIES)


@app.route('/rooms/<int:room_id>/edit', methods=['GET', 'POST'])
@login_required
def edit_room(room_id):
    room = Room.query.filter_by(id=room_id, user_id=current_user.id).first_or_404()
    
    if request.method == 'POST':
        room.name = request.form.get('name', '').strip() or room.name
        room.description = request.form.get('description', '').strip()
        room.floor = request.form.get('floor', '').strip()
        db.session.commit()
        flash('Room updated!', 'success')
        return redirect(url_for('view_room', room_id=room.id))
    
    return render_template('edit_room.html', room=room)


@app.route('/rooms/<int:room_id>/delete', methods=['POST'])
@login_required
def delete_room(room_id):
    room = Room.query.filter_by(id=room_id, user_id=current_user.id).first_or_404()
    name = room.name
    db.session.delete(room)
    db.session.commit()
    flash(f'Room "{name}" and all its items deleted', 'info')
    return redirect(url_for('rooms'))


# ==================== ITEM ROUTES ====================

@app.route('/items')
@login_required
def items():
    category = request.args.get('category')
    search = request.args.get('search', '').strip()
    
    query = current_user.items
    
    if category:
        query = query.filter_by(category=category)
    if search:
        query = query.filter(Item.name.ilike(f'%{search}%'))
    
    items = query.order_by(Item.name).all()
    return render_template('items.html', items=items, categories=ITEM_CATEGORIES, 
                         current_category=category, search=search)


@app.route('/rooms/<int:room_id>/items/add', methods=['GET', 'POST'])
@login_required
def add_item(room_id):
    room = Room.query.filter_by(id=room_id, user_id=current_user.id).first_or_404()
    
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        
        if not name:
            flash('Item name is required', 'error')
            return render_template('add_item.html', room=room, categories=ITEM_CATEGORIES)
        
        # Parse dates
        purchase_date = None
        warranty_expires = None
        try:
            pd = request.form.get('purchase_date', '')
            if pd:
                purchase_date = datetime.strptime(pd, '%Y-%m-%d').date()
            we = request.form.get('warranty_expires', '')
            if we:
                warranty_expires = datetime.strptime(we, '%Y-%m-%d').date()
        except ValueError:
            pass
        
        # Parse values
        try:
            value = float(request.form.get('value', 0) or 0)
        except ValueError:
            value = 0
        try:
            purchase_price = float(request.form.get('purchase_price', 0) or 0)
        except ValueError:
            purchase_price = 0
        
        item = Item(
            user_id=current_user.id,
            room_id=room.id,
            name=name,
            description=request.form.get('description', '').strip(),
            category=request.form.get('category'),
            brand=request.form.get('brand', '').strip(),
            model=request.form.get('model', '').strip(),
            serial_number=request.form.get('serial_number', '').strip(),
            value=value,
            purchase_date=purchase_date,
            purchase_price=purchase_price,
            warranty_expires=warranty_expires
        )
        db.session.add(item)
        db.session.commit()
        
        # Handle photo uploads
        photos = request.files.getlist('photos')
        for i, photo in enumerate(photos):
            if photo and photo.filename and allowed_file(photo.filename, 'image'):
                filename, original = save_file(photo, 'photos')
                if filename:
                    item_photo = ItemPhoto(
                        item_id=item.id,
                        filename=filename,
                        original_filename=original,
                        is_primary=(i == 0)
                    )
                    db.session.add(item_photo)
        
        # Handle receipt uploads
        receipts = request.files.getlist('receipts')
        for receipt in receipts:
            if receipt and receipt.filename and allowed_file(receipt.filename, 'document'):
                filename, original = save_file(receipt, 'receipts', resize_image=False)
                if filename:
                    receipt_record = Receipt(
                        item_id=item.id,
                        filename=filename,
                        original_filename=original,
                        receipt_date=purchase_date,
                        amount=purchase_price
                    )
                    db.session.add(receipt_record)
        
        db.session.commit()
        flash(f'"{name}" added to {room.name}!', 'success')
        return redirect(url_for('view_item', item_id=item.id))
    
    return render_template('add_item.html', room=room, categories=ITEM_CATEGORIES)


@app.route('/items/<int:item_id>')
@login_required
def view_item(item_id):
    item = Item.query.filter_by(id=item_id, user_id=current_user.id).first_or_404()
    return render_template('view_item.html', item=item)


@app.route('/items/<int:item_id>/edit', methods=['GET', 'POST'])
@login_required
def edit_item(item_id):
    item = Item.query.filter_by(id=item_id, user_id=current_user.id).first_or_404()
    rooms = current_user.rooms.all()
    
    if request.method == 'POST':
        item.name = request.form.get('name', '').strip() or item.name
        item.description = request.form.get('description', '').strip()
        item.category = request.form.get('category')
        item.brand = request.form.get('brand', '').strip()
        item.model = request.form.get('model', '').strip()
        item.serial_number = request.form.get('serial_number', '').strip()
        
        try:
            item.value = float(request.form.get('value', 0) or 0)
        except ValueError:
            pass
        try:
            item.purchase_price = float(request.form.get('purchase_price', 0) or 0)
        except ValueError:
            pass
        
        try:
            pd = request.form.get('purchase_date', '')
            item.purchase_date = datetime.strptime(pd, '%Y-%m-%d').date() if pd else None
        except ValueError:
            pass
        try:
            we = request.form.get('warranty_expires', '')
            item.warranty_expires = datetime.strptime(we, '%Y-%m-%d').date() if we else None
        except ValueError:
            pass
        
        new_room_id = request.form.get('room_id')
        if new_room_id:
            new_room = Room.query.filter_by(id=new_room_id, user_id=current_user.id).first()
            if new_room:
                item.room_id = new_room.id
        
        db.session.commit()
        flash('Item updated!', 'success')
        return redirect(url_for('view_item', item_id=item.id))
    
    return render_template('edit_item.html', item=item, rooms=rooms, categories=ITEM_CATEGORIES)


@app.route('/items/<int:item_id>/delete', methods=['POST'])
@login_required
def delete_item(item_id):
    item = Item.query.filter_by(id=item_id, user_id=current_user.id).first_or_404()
    room_id = item.room_id
    name = item.name
    db.session.delete(item)
    db.session.commit()
    flash(f'"{name}" deleted', 'info')
    return redirect(url_for('view_room', room_id=room_id))


@app.route('/items/<int:item_id>/photos/add', methods=['POST'])
@login_required
def add_item_photo(item_id):
    item = Item.query.filter_by(id=item_id, user_id=current_user.id).first_or_404()
    
    photos = request.files.getlist('photos')
    added = 0
    for photo in photos:
        if photo and photo.filename and allowed_file(photo.filename, 'image'):
            filename, original = save_file(photo, 'photos')
            if filename:
                item_photo = ItemPhoto(
                    item_id=item.id,
                    filename=filename,
                    original_filename=original,
                    caption=request.form.get('caption', '').strip()
                )
                db.session.add(item_photo)
                added += 1
    
    db.session.commit()
    flash(f'{added} photo(s) added!', 'success')
    return redirect(url_for('view_item', item_id=item.id))


@app.route('/items/<int:item_id>/receipts/add', methods=['POST'])
@login_required
def add_item_receipt(item_id):
    item = Item.query.filter_by(id=item_id, user_id=current_user.id).first_or_404()
    
    receipt = request.files.get('receipt')
    if receipt and receipt.filename and allowed_file(receipt.filename, 'document'):
        filename, original = save_file(receipt, 'receipts', resize_image=False)
        if filename:
            try:
                amount = float(request.form.get('amount', 0) or 0)
            except ValueError:
                amount = 0
            try:
                rd = request.form.get('receipt_date', '')
                receipt_date = datetime.strptime(rd, '%Y-%m-%d').date() if rd else None
            except ValueError:
                receipt_date = None
            
            receipt_record = Receipt(
                item_id=item.id,
                filename=filename,
                original_filename=original,
                receipt_date=receipt_date,
                store_name=request.form.get('store_name', '').strip(),
                amount=amount,
                notes=request.form.get('notes', '').strip()
            )
            db.session.add(receipt_record)
            db.session.commit()
            flash('Receipt added!', 'success')
    else:
        flash('Please upload a valid receipt (PDF, PNG, JPG)', 'error')
    
    return redirect(url_for('view_item', item_id=item.id))


# ==================== VIDEO ROUTES ====================

@app.route('/videos')
@login_required
def videos():
    videos = current_user.videos.order_by(WalkthroughVideo.created_at.desc()).all()
    return render_template('videos.html', videos=videos)


@app.route('/videos/add', methods=['GET', 'POST'])
@login_required
def add_video():
    rooms = current_user.rooms.all()
    
    if request.method == 'POST':
        video = request.files.get('video')
        
        if not video or not video.filename:
            flash('Please select a video file', 'error')
            return render_template('add_video.html', rooms=rooms)
        
        if not allowed_file(video.filename, 'video'):
            flash('Invalid video format. Allowed: MP4, MOV, AVI, WebM, MKV', 'error')
            return render_template('add_video.html', rooms=rooms)
        
        filename, original = save_file(video, 'videos', resize_image=False)
        if filename:
            room_id = request.form.get('room_id')
            if room_id:
                room = Room.query.filter_by(id=room_id, user_id=current_user.id).first()
                room_id = room.id if room else None
            else:
                room_id = None
            
            walkthrough = WalkthroughVideo(
                user_id=current_user.id,
                room_id=room_id,
                filename=filename,
                original_filename=original,
                title=request.form.get('title', '').strip() or 'Walkthrough',
                description=request.form.get('description', '').strip()
            )
            db.session.add(walkthrough)
            db.session.commit()
            
            flash('Video uploaded!', 'success')
            return redirect(url_for('videos'))
    
    return render_template('add_video.html', rooms=rooms)


@app.route('/videos/<int:video_id>/delete', methods=['POST'])
@login_required
def delete_video(video_id):
    video = WalkthroughVideo.query.filter_by(id=video_id, user_id=current_user.id).first_or_404()
    db.session.delete(video)
    db.session.commit()
    flash('Video deleted', 'info')
    return redirect(url_for('videos'))


# ==================== SETTINGS ROUTES ====================

@app.route('/settings', methods=['GET', 'POST'])
@login_required
def settings():
    if request.method == 'POST':
        current_user.insurance_company = request.form.get('insurance_company', '').strip()
        current_user.policy_number = request.form.get('policy_number', '').strip()
        try:
            current_user.coverage_amount = float(request.form.get('coverage_amount', 0) or 0)
        except ValueError:
            pass
        
        db.session.commit()
        flash('Settings saved!', 'success')
        return redirect(url_for('settings'))
    
    return render_template('settings.html')


# ==================== EXPORT ROUTES ====================

@app.route('/export')
@login_required
def export_inventory():
    """Generate a summary for insurance claims"""
    rooms = current_user.rooms.all()
    items = current_user.items.all()
    
    return render_template('export.html', 
                         rooms=rooms, 
                         items=items,
                         total_value=current_user.total_value,
                         export_date=datetime.utcnow())


# ==================== API ROUTES ====================

@app.route('/api/stats')
@login_required
def api_stats():
    """API endpoint for dashboard stats"""
    return jsonify({
        'total_value': current_user.total_value,
        'item_count': current_user.item_count,
        'room_count': current_user.rooms.count(),
        'video_count': current_user.videos.count(),
        'coverage_amount': current_user.coverage_amount or 0,
        'coverage_gap': max(0, current_user.total_value - (current_user.coverage_amount or 0))
    })


# ==================== STATIC FILES ====================

@app.route('/uploads/<path:filename>')
@login_required
def uploaded_file(filename):
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)


# ==================== ERROR HANDLERS ====================

@app.errorhandler(404)
def not_found_error(error):
    return render_template('404.html'), 404


@app.errorhandler(500)
def internal_error(error):
    db.session.rollback()
    return render_template('500.html'), 500


# ==================== CLI COMMANDS ====================

@app.cli.command('init-db')
def init_db():
    """Initialize the database"""
    db.create_all()
    print('Database initialized!')


# ==================== INIT ====================

# Initialize database on startup
with app.app_context():
    ensure_upload_dirs()
    db.create_all()

# ==================== MAIN ====================

if __name__ == '__main__':
    import os
    port = int(os.environ.get('PORT', 5050))
    debug = os.environ.get('FLASK_ENV') != 'production'
    app.run(debug=debug, host='0.0.0.0', port=port)

