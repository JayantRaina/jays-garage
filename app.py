from flask import Flask, render_template, request, redirect, url_for, jsonify
from config import Config
from models.models import db, DiecastItem
from utils.image_fetch import download_image_from_url, save_uploaded_image
from datetime import date, datetime
from collections import defaultdict
import os

BRAND_LIST = [
    "Hot Wheels", "Matchbox", "Tomica", "Majorette", "AutoArt",
    "Maisto", "Bburago", "Kyosho", "Minichamps", "Greenlight", "Other"
]

def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    db.init_app(app)

    with app.app_context():
        os.makedirs(os.path.join(app.root_path, "database"), exist_ok=True)
        os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
        db.create_all()

    def get_stats(items):
        total_purchase = sum(i.purchase_price or 0 for i in items)
        total_market = sum(i.market_price or 0 for i in items)
        profit_loss = total_market - total_purchase
        return {
            "count": len(items),
            "total_purchase": round(total_purchase, 2),
            "total_market": round(total_market, 2),
            "profit_loss": round(profit_loss, 2),
        }

    def parse_date(d):
        try:
            return datetime.strptime(d, "%Y-%m-%d")
        except Exception:
            return None

    def sort_items(items, sort_key):
        if sort_key == "expensive":
            return sorted(items, key=lambda i: i.purchase_price or 0, reverse=True)
        if sort_key == "cheapest":
            return sorted(items, key=lambda i: i.purchase_price or 0)
        if sort_key == "profit":
            return sorted(items, key=lambda i: (i.market_price or 0) - (i.purchase_price or 0), reverse=True)
        if sort_key == "loss":
            return sorted(items, key=lambda i: (i.market_price or 0) - (i.purchase_price or 0))
        if sort_key == "newest":
            return sorted(items, key=lambda i: i.created_at, reverse=True)
        return items

    # ---------- pages ----------
    @app.route("/")
    def dashboard():
        owned = DiecastItem.query.filter_by(category="owned", is_sold=False).all()
        sold = DiecastItem.query.filter_by(category="owned", is_sold=True).all()
        stats = get_stats(owned)
        realized_pl = round(sum((i.sold_price or 0) - (i.purchase_price or 0) for i in sold), 2)
        recent = DiecastItem.query.order_by(DiecastItem.created_at.desc()).limit(6).all()

        chart_labels = [i.name for i in owned]
        chart_purchase = [i.purchase_price or 0 for i in owned]
        chart_market = [i.market_price or 0 for i in owned]

        monthly_expense = defaultdict(float)
        monthly_realized = defaultdict(float)

        for i in owned + sold:
            d = parse_date(i.purchase_date)
            if d:
                key = d.strftime("%Y-%m")
                monthly_expense[key] += i.purchase_price or 0

        for i in sold:
            d = parse_date(i.sold_date)
            if d:
                key = d.strftime("%Y-%m")
                monthly_realized[key] += (i.sold_price or 0) - (i.purchase_price or 0)

        all_months = sorted(set(monthly_expense.keys()) | set(monthly_realized.keys()))
        month_labels = all_months
        month_expense_data = [round(monthly_expense[m], 2) for m in all_months]
        month_profit_data = [round(monthly_realized[m], 2) for m in all_months]

        return render_template(
            "dashboard.html",
            stats=stats,
            recent=recent,
            realized_pl=realized_pl,
            chart_labels=chart_labels,
            chart_purchase=chart_purchase,
            chart_market=chart_market,
            month_labels=month_labels,
            month_expense_data=month_expense_data,
            month_profit_data=month_profit_data,
        )

    @app.route("/collection")
    def collection():
        all_items = DiecastItem.query.filter_by(category="owned").order_by(DiecastItem.created_at.desc()).all()
        active_items = [i for i in all_items if not i.is_sold]
        sold_items = [i for i in all_items if i.is_sold]

        brand_filter = request.args.get("brand", "")
        sort_key = request.args.get("sort", "newest")

        if brand_filter:
            active_items = [i for i in active_items if i.brand == brand_filter]

        active_items = sort_items(active_items, sort_key)
        stats = get_stats(active_items)

        brands_in_use = sorted(set(i.brand for i in all_items if i.brand))

        return render_template(
            "collection.html",
            items=active_items,
            sold_items=sold_items,
            stats=stats,
            brands_in_use=brands_in_use,
            current_brand=brand_filter,
            current_sort=sort_key,
        )

    @app.route("/wishlist")
    def wishlist():
        items = DiecastItem.query.filter_by(category="wishlist").order_by(DiecastItem.created_at.desc()).all()
        return render_template("wishlist.html", items=items)

    @app.route("/preorders")
    def preorders():
        all_items = DiecastItem.query.filter_by(category="preorder").order_by(DiecastItem.created_at.desc()).all()
        pending = [i for i in all_items if not i.is_fulfilled]
        fulfilled = [i for i in all_items if i.is_fulfilled]
        return render_template("preorders.html", items=pending, fulfilled_items=fulfilled)

    @app.route("/add", methods=["GET", "POST"])
    def add_item():
        if request.method == "POST":
            image_path = None
            image_url = request.form.get("image_url", "").strip()
            uploaded_file = request.files.get("image_file")

            if uploaded_file and uploaded_file.filename:
                image_path = save_uploaded_image(uploaded_file, app.config["UPLOAD_FOLDER"])
            elif image_url:
                image_path = download_image_from_url(image_url, app.config["UPLOAD_FOLDER"])

            brand = request.form.get("brand")
            if brand == "Other":
                brand = request.form.get("brand_other", "").strip() or "Other"

            item = DiecastItem(
                name=request.form.get("name"),
                brand=brand,
                scale=request.form.get("scale"),
                category=request.form.get("category", "owned"),
                condition=request.form.get("condition", "mint"),
                purchase_price=float(request.form.get("purchase_price") or 0),
                market_price=float(request.form.get("market_price") or 0),
                purchase_date=request.form.get("purchase_date"),
                release_date=request.form.get("release_date"),
                notes=request.form.get("notes"),
                image_path=image_path,
            )
            db.session.add(item)
            db.session.commit()
            return redirect(url_for(item.category if item.category != "owned" else "collection"))

        return render_template("add_item.html", brand_list=BRAND_LIST)

    @app.route("/item/<int:item_id>/edit", methods=["GET", "POST"])
    def edit_item(item_id):
        item = DiecastItem.query.get_or_404(item_id)

        if request.method == "POST":
            image_url = request.form.get("image_url", "").strip()
            uploaded_file = request.files.get("image_file")

            if uploaded_file and uploaded_file.filename:
                new_path = save_uploaded_image(uploaded_file, app.config["UPLOAD_FOLDER"])
                if new_path:
                    item.image_path = new_path
            elif image_url:
                new_path = download_image_from_url(image_url, app.config["UPLOAD_FOLDER"])
                if new_path:
                    item.image_path = new_path

            brand = request.form.get("brand")
            if brand == "Other":
                brand = request.form.get("brand_other", "").strip() or "Other"

            item.name = request.form.get("name")
            item.brand = brand
            item.scale = request.form.get("scale")
            item.category = request.form.get("category", item.category)
            item.condition = request.form.get("condition", item.condition)
            item.purchase_price = float(request.form.get("purchase_price") or 0)
            item.market_price = float(request.form.get("market_price") or 0)
            item.purchase_date = request.form.get("purchase_date")
            item.release_date = request.form.get("release_date")
            item.notes = request.form.get("notes")

            db.session.commit()
            return redirect(url_for(item.category if item.category != "owned" else "collection"))

        return render_template("edit_item.html", item=item, brand_list=BRAND_LIST)

    @app.route("/item/<int:item_id>/delete", methods=["POST"])
    def delete_item(item_id):
        item = DiecastItem.query.get_or_404(item_id)
        category = item.category
        db.session.delete(item)
        db.session.commit()
        return redirect(url_for(category if category != "owned" else "collection"))

    @app.route("/item/<int:item_id>/mark_sold", methods=["POST"])
    def mark_sold(item_id):
        item = DiecastItem.query.get_or_404(item_id)
        item.is_sold = True
        item.sold_price = float(request.form.get("sold_price") or item.market_price)
        item.sold_date = request.form.get("sold_date") or str(date.today())
        db.session.commit()
        return redirect(url_for("collection"))

    @app.route("/item/<int:item_id>/unsell", methods=["POST"])
    def unsell_item(item_id):
        item = DiecastItem.query.get_or_404(item_id)
        item.is_sold = False
        item.sold_price = None
        item.sold_date = None
        db.session.commit()
        return redirect(url_for("collection"))

    @app.route("/item/<int:item_id>/mark_fulfilled", methods=["POST"])
    def mark_fulfilled(item_id):
        item = DiecastItem.query.get_or_404(item_id)
        item.is_fulfilled = True
        item.category = "owned"
        if not item.purchase_date:
            item.purchase_date = str(date.today())
        db.session.commit()
        return redirect(url_for("preorders"))

    return app


if __name__ == "__main__":
    app = create_app()
    app.run(debug=True, port=5000, host="0.0.0.0")