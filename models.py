from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime

db = SQLAlchemy()


class User(UserMixin, db.Model):
    """User account for the app"""
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Insurance info
    insurance_company = db.Column(db.String(100))
    policy_number = db.Column(db.String(50))
    coverage_amount = db.Column(db.Float, default=0.0)
    
    # Relationships
    rooms = db.relationship('Room', backref='owner', lazy='dynamic', cascade='all, delete-orphan')
    items = db.relationship('Item', backref='owner', lazy='dynamic', cascade='all, delete-orphan')
    videos = db.relationship('WalkthroughVideo', backref='owner', lazy='dynamic', cascade='all, delete-orphan')
    
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        return check_password_hash(self.password_hash, password)
    
    @property
    def total_value(self):
        """Calculate total value of all items"""
        return sum(item.value for item in self.items if item.value)
    
    @property
    def item_count(self):
        return self.items.count()


class Room(db.Model):
    """Room or location in the home"""
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text)
    floor = db.Column(db.String(50))  # e.g., "Ground Floor", "Basement"
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    items = db.relationship('Item', backref='room', lazy='dynamic', cascade='all, delete-orphan')
    videos = db.relationship('WalkthroughVideo', backref='room', lazy='dynamic')
    
    @property
    def total_value(self):
        return sum(item.value for item in self.items if item.value)
    
    @property
    def item_count(self):
        return self.items.count()


class Item(db.Model):
    """Individual item/possession"""
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    room_id = db.Column(db.Integer, db.ForeignKey('room.id'), nullable=False)
    
    name = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    category = db.Column(db.String(50))  # Electronics, Furniture, Jewelry, etc.
    brand = db.Column(db.String(100))
    model = db.Column(db.String(100))
    serial_number = db.Column(db.String(100))
    
    # Value & Purchase info
    value = db.Column(db.Float, default=0.0)
    purchase_date = db.Column(db.Date)
    purchase_price = db.Column(db.Float)
    
    # Warranty info
    warranty_expires = db.Column(db.Date)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    photos = db.relationship('ItemPhoto', backref='item', lazy='dynamic', cascade='all, delete-orphan')
    receipts = db.relationship('Receipt', backref='item', lazy='dynamic', cascade='all, delete-orphan')


# Item categories
ITEM_CATEGORIES = [
    'Electronics',
    'Furniture',
    'Appliances',
    'Jewelry & Watches',
    'Clothing & Accessories',
    'Art & Collectibles',
    'Sports & Outdoor',
    'Tools & Equipment',
    'Musical Instruments',
    'Books & Media',
    'Kitchen & Dining',
    'Bedding & Linens',
    'Home Decor',
    'Vehicles & Parts',
    'Other'
]


class ItemPhoto(db.Model):
    """Photo of an item"""
    id = db.Column(db.Integer, primary_key=True)
    item_id = db.Column(db.Integer, db.ForeignKey('item.id'), nullable=False)
    filename = db.Column(db.String(255), nullable=False)
    original_filename = db.Column(db.String(255))
    caption = db.Column(db.String(200))
    is_primary = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class Receipt(db.Model):
    """Receipt or invoice for an item"""
    id = db.Column(db.Integer, primary_key=True)
    item_id = db.Column(db.Integer, db.ForeignKey('item.id'), nullable=False)
    filename = db.Column(db.String(255), nullable=False)
    original_filename = db.Column(db.String(255))
    receipt_date = db.Column(db.Date)
    store_name = db.Column(db.String(100))
    amount = db.Column(db.Float)
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class WalkthroughVideo(db.Model):
    """Video walkthrough of a room or entire home"""
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    room_id = db.Column(db.Integer, db.ForeignKey('room.id'), nullable=True)  # Null = whole home
    
    filename = db.Column(db.String(255), nullable=False)
    original_filename = db.Column(db.String(255))
    title = db.Column(db.String(200))
    description = db.Column(db.Text)
    duration_seconds = db.Column(db.Integer)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    @property
    def is_whole_home(self):
        return self.room_id is None

