from datetime import date, datetime, timedelta, timezone
from uuid import UUID, uuid5

from sqlalchemy import func, select
from werkzeug.security import generate_password_hash

from backend.marketplace.auth import (
    ADDITIONAL_OWNER_IDS,
    OTHER_USER_ID,
    OWNER_ID,
    RENTER_ID,
)
from backend.marketplace.extensions import db
from backend.marketplace.models import (
    Asset,
    Category,
    Rental,
    RentalRequest,
    Review,
    User,
)


SEED_NAMESPACE = UUID("94ef0710-8842-47b6-8992-ae91886920b0")
DEMO_PASSWORD = "RentMate-Demo-2026!"

CATEGORIES = (
    "Cameras",
    "Laptops",
    "Vehicles",
    "Drones",
    "Projectors",
    "Camping Equipment",
    "Tools",
    "Musical Instruments",
    "Gaming Equipment",
    "Sports Equipment",
)

DEMO_USERS = (
    (OWNER_ID, "Demo Owner One", "owner1@rentmate.invalid"),
    (RENTER_ID, "Demo Owner Two", "owner2@rentmate.invalid"),
    (OTHER_USER_ID, "Demo Owner Three", "owner3@rentmate.invalid"),
    (ADDITIONAL_OWNER_IDS[0], "Demo Owner Four", "owner4@rentmate.invalid"),
    (ADDITIONAL_OWNER_IDS[1], "Demo Owner Five", "owner5@rentmate.invalid"),
    (ADDITIONAL_OWNER_IDS[2], "Demo Owner Six", "owner6@rentmate.invalid"),
    (ADDITIONAL_OWNER_IDS[3], "Demo Owner Seven", "owner7@rentmate.invalid"),
    (ADDITIONAL_OWNER_IDS[4], "Demo Owner Eight", "owner8@rentmate.invalid"),
)

ASSET_SPECS = (
    ("Cameras", "Canon EOS R50", "Mirrorless camera with standard lens.", 250000, 1000000),
    ("Cameras", "Sony Alpha a6400", "Compact camera for photo and video.", 300000, 1200000),
    ("Cameras", "Nikon Z fc", "Mirrorless camera with a 16-50mm lens.", 280000, 1000000),
    ("Laptops", "MacBook Air M2", "13-inch laptop for study and office work.", 350000, 2000000),
    ("Laptops", "Dell XPS 13", "Lightweight laptop with a high-resolution display.", 320000, 1800000),
    ("Laptops", "Lenovo ThinkPad X1", "Business laptop suitable for mobile work.", 300000, 1500000),
    ("Vehicles", "Honda Vision Scooter", "Automatic scooter for local travel.", 180000, 1000000),
    ("Vehicles", "Yamaha Grande", "Automatic scooter with comfortable seating.", 200000, 1200000),
    ("Vehicles", "Honda Air Blade", "Scooter suitable for daily commuting.", 220000, 1500000),
    ("Drones", "DJI Mini 4 Pro", "Compact camera drone with controller.", 400000, 2000000),
    ("Drones", "DJI Air 3", "Dual-camera drone for outdoor filming.", 550000, 2500000),
    ("Drones", "DJI Mini 3", "Lightweight drone for travel photography.", 300000, 1500000),
    ("Projectors", "Epson CO-FH02", "Full HD projector for presentations and movies.", 350000, 1500000),
    ("Projectors", "BenQ TH575", "Full HD projector with low-latency mode.", 400000, 1800000),
    ("Projectors", "ViewSonic PA503W", "Portable projector for meeting rooms.", 250000, 1000000),
    ("Camping Equipment", "Naturehike Cloud Up 3", "Three-person tent for hiking and camping.", 120000, 500000),
    ("Camping Equipment", "Coleman Sundome 4", "Four-person tent for family camping.", 150000, 600000),
    ("Camping Equipment", "Camping Stove Set", "Portable stove with cookware set.", 80000, 300000),
    ("Tools", "Bosch GSB 18V Drill", "Cordless drill for home projects.", 100000, 500000),
    ("Tools", "Makita Circular Saw", "Circular saw for wood cutting tasks.", 150000, 700000),
    ("Tools", "DeWalt Impact Driver", "Cordless impact driver with battery.", 120000, 600000),
    ("Musical Instruments", "Yamaha P-125 Keyboard", "Digital piano with sustain pedal.", 250000, 1200000),
    ("Musical Instruments", "Fender Player Stratocaster", "Electric guitar with gig bag.", 300000, 1500000),
    ("Musical Instruments", "Roland TD-07 Drum Kit", "Electronic drum kit with headphones.", 350000, 1800000),
    ("Gaming Equipment", "PlayStation 5", "Console with one controller.", 200000, 1500000),
    ("Gaming Equipment", "Nintendo Switch OLED", "Handheld console with dock.", 150000, 1000000),
    ("Gaming Equipment", "Xbox Series X", "Console with one wireless controller.", 200000, 1500000),
    ("Sports Equipment", "Trek Marlin Mountain Bike", "Mountain bike for trail and city rides.", 180000, 1000000),
    ("Sports Equipment", "Yonex Badminton Set", "Two rackets with shuttlecocks.", 70000, 300000),
    ("Sports Equipment", "Adjustable Dumbbell Set", "Adjustable dumbbells for home workouts.", 90000, 400000),
)


# (item, renter email, start, end, status, reviews as (type, rating, comment)).
# All periods are in the past, so they never block new rental requests.
RENTAL_SPECS = (
    (
        "Canon EOS R50", "owner2@rentmate.invalid",
        date(2026, 10, 5), date(2026, 10, 8), "COMPLETED",
        (
            ("ITEM", 5, "Máy đẹp, pin tốt, chụp rất nét."),
            ("OWNER", 5, "Chủ đồ nhiệt tình, giao đúng hẹn."),
        ),
    ),
    (
        "Canon EOS R50", "owner3@rentmate.invalid",
        date(2026, 11, 2), date(2026, 11, 4), "COMPLETED",
        (("ITEM", 4, "Máy ổn, ống kính hơi bám bụi."),),
    ),
    (
        "DJI Mini 4 Pro", "owner1@rentmate.invalid",
        date(2026, 11, 10), date(2026, 11, 12), "COMPLETED",
        (("ITEM", 5, "Bay ổn định, quay video đẹp."),),
    ),
    # Completed but not reviewed yet: the renter can review it in a demo.
    (
        "PlayStation 5", "owner2@rentmate.invalid",
        date(2026, 11, 20), date(2026, 11, 22), "COMPLETED", (),
    ),
    # Still CONFIRMED: the owner can complete it in a demo.
    (
        "Canon EOS R50", "owner2@rentmate.invalid",
        date(2026, 12, 1), date(2026, 12, 3), "CONFIRMED", (),
    ),
)


def _stable_id(kind, value):
    return str(uuid5(SEED_NAMESPACE, f"{kind}:{value}"))


def _get_or_add_categories():
    categories = {}
    created = 0

    for name in CATEGORIES:
        category = db.session.scalar(
            select(Category).where(func.lower(Category.name) == name.casefold())
        )
        if category is None:
            category = Category(
                category_id=_stable_id("category", name.casefold()),
                name=name,
            )
            db.session.add(category)
            db.session.flush()
            created += 1
        categories[name] = category

    return categories, created


def _get_or_add_demo_users():
    owner_ids = []
    created = 0

    for user_id, full_name, email in DEMO_USERS:
        user = db.session.get(User, user_id)
        email_user = db.session.scalar(
            select(User).where(func.lower(User.email) == email.casefold())
        )

        if user is not None or email_user is not None:
            if user is not None and user.email.casefold() == email.casefold():
                owner_ids.append(user.user_id)
            continue

        user = User(
            user_id=user_id,
            full_name=full_name,
            email=email,
            role="USER",
        )
        user.password_hash = generate_password_hash(DEMO_PASSWORD)
        db.session.add(user)
        db.session.flush()
        owner_ids.append(user.user_id)
        created += 1

    return owner_ids, created


def _add_demo_rentals():
    rentals_created = 0
    reviews_created = 0

    for item_name, email, start, end, status, reviews in RENTAL_SPECS:
        asset = db.session.get(Asset, _stable_id("asset", item_name.casefold()))
        renter = db.session.scalar(
            select(User).where(func.lower(User.email) == email)
        )
        key = f"{item_name.casefold()}:{email}:{start.isoformat()}"
        rental_id = _stable_id("rental", key)

        if (
            asset is None
            or renter is None
            or asset.owner_id == renter.user_id
            or db.session.get(Rental, rental_id) is not None
        ):
            continue

        created_at = datetime.combine(
            start - timedelta(days=3), datetime.min.time(), timezone.utc
        )
        request_id = _stable_id("rental-request", key)
        db.session.add(RentalRequest(
            request_id=request_id,
            asset_id=asset.asset_id,
            renter_id=renter.user_id,
            start_date=start,
            end_date=end,
            status="APPROVED",
            message="",
            created_at=created_at,
            updated_at=created_at,
        ))
        db.session.flush()
        db.session.add(Rental(
            rental_id=rental_id,
            request_id=request_id,
            asset_id=asset.asset_id,
            renter_id=renter.user_id,
            owner_id=asset.owner_id,
            start_date=start,
            end_date=end,
            status=status,
            created_at=created_at,
            updated_at=created_at,
        ))
        db.session.flush()
        rentals_created += 1

        for review_type, rating, comment in reviews:
            is_item = review_type == "ITEM"
            db.session.add(Review(
                review_id=_stable_id("review", f"{key}:{review_type}"),
                rental_id=rental_id,
                reviewer_id=renter.user_id,
                target_asset_id=asset.asset_id if is_item else None,
                target_user_id=None if is_item else asset.owner_id,
                review_type=review_type,
                rating=rating,
                comment=comment,
                created_at=datetime.combine(
                    end + timedelta(days=1), datetime.min.time(), timezone.utc
                ),
            ))
            reviews_created += 1

    return rentals_created, reviews_created


def seed_marketplace():
    with db.session.begin():
        categories, categories_created = _get_or_add_categories()
        owner_ids, users_created = _get_or_add_demo_users()

        if len(owner_ids) < 5:
            raise RuntimeError(
                "At least five available demo owners are required to seed assets"
            )

        assets_created = 0
        seed_time = datetime(2026, 1, 1, tzinfo=timezone.utc)
        for index, (category_name, name, description, price, deposit) in enumerate(
            ASSET_SPECS
        ):
            asset_id = _stable_id("asset", name.casefold())
            owner_id = owner_ids[index % len(owner_ids)]

            if db.session.get(Asset, asset_id) is not None:
                continue

            duplicate = db.session.scalar(
                select(Asset).where(
                    Asset.owner_id == owner_id,
                    func.lower(Asset.name) == name.casefold(),
                )
            )
            if duplicate is not None:
                continue

            asset = Asset(
                asset_id=asset_id,
                owner_id=owner_id,
                category_id=categories[category_name].category_id,
                name=name,
                description=description,
                price_per_day=price,
                deposit=deposit,
                status="ACTIVE",
                created_at=seed_time + timedelta(days=index),
                updated_at=seed_time + timedelta(days=index),
            )
            db.session.add(asset)
            assets_created += 1

        db.session.flush()
        rentals_created, reviews_created = _add_demo_rentals()

    return {
        "users_created": users_created,
        "categories_created": categories_created,
        "assets_created": assets_created,
        "rentals_created": rentals_created,
        "reviews_created": reviews_created,
    }
