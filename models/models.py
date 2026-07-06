from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

db = SQLAlchemy()

class DiecastItem(db.Model):
    __tablename__ = "diecast_items"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), nullable=False)
    brand = db.Column(db.String(100))
    scale = db.Column(db.String(20))
    category = db.Column(db.String(20), nullable=False, default="owned")
    # category values: 'owned', 'wishlist', 'preorder'

    purchase_price = db.Column(db.Float, default=0.0)
    market_price = db.Column(db.Float, default=0.0)

    purchase_date = db.Column(db.String(20))
    release_date = db.Column(db.String(20))

    notes = db.Column(db.Text)
    image_path = db.Column(db.String(300))

    is_sold = db.Column(db.Boolean, default=False)
    sold_price = db.Column(db.Float)
    sold_date = db.Column(db.String(20))

    condition = db.Column(db.String(20), default="mint")   # 'mint' or 'loose'
    is_fulfilled = db.Column(db.Boolean, default=False)      # for preorders

    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "brand": self.brand,
            "scale": self.scale,
            "category": self.category,
            "purchase_price": self.purchase_price,
            "market_price": self.market_price,
            "purchase_date": self.purchase_date,
            "release_date": self.release_date,
            "notes": self.notes,
            "image_path": self.image_path,
            "is_sold": self.is_sold,
            "sold_price": self.sold_price,
            "sold_date": self.sold_date,
            "condition": self.condition,
            "is_fulfilled": self.is_fulfilled,
        }