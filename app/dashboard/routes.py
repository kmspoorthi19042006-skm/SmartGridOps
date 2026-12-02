from datetime import date, timedelta
from app.energy.tariffs import calculate_bill

from flask import Blueprint, render_template
from flask_login import login_required, current_user

from app.models import Reading, Appliance
from app.extensions import db

dashboard = Blueprint("dashboard", __name__)


@dashboard.route("/")
@login_required
def home():
    today = date.today()
    month_start = today.replace(day=1)

    previous_month_end = month_start - timedelta(days=1)
    previous_month_start = previous_month_end.replace(day=1)

    monthly_readings = Reading.query.filter(
        Reading.user_id == current_user.id,
        Reading.reading_date >= month_start,
        Reading.reading_date <= today
    ).all()

    monthly_consumption = sum(
        reading.consumption_kwh for reading in monthly_readings
    )

    previous_readings = Reading.query.filter(
        Reading.user_id == current_user.id,
        Reading.reading_date >= previous_month_start,
        Reading.reading_date <= previous_month_end
    ).all()

    previous_consumption = sum(
        reading.consumption_kwh for reading in previous_readings
    )

    weekly_labels = []
    weekly_data = []

    for days_ago in range(6, -1, -1):
        target_date = today - timedelta(days=days_ago)

        daily_readings = Reading.query.filter_by(
            user_id=current_user.id,
            reading_date=target_date
        ).all()

        daily_total = sum(
            reading.consumption_kwh for reading in daily_readings
        )

        weekly_labels.append(target_date.strftime("%a"))
        weekly_data.append(round(daily_total, 2))

    appliance_count = Appliance.query.filter_by(
        user_id=current_user.id
    ).count()

    average_daily = monthly_consumption / today.day if today.day else 0
    estimated_bill = calculate_bill(monthly_consumption)  
    if previous_consumption > 0:
        consumption_change = (
            (monthly_consumption - previous_consumption)
            / previous_consumption
        ) * 100
    else:
        consumption_change = 0

    recent_readings = Reading.query.filter_by(
        user_id=current_user.id
    ).order_by(
        Reading.reading_date.desc(),
        Reading.id.desc()
    ).limit(5).all()

    reading_count = Reading.query.filter_by(
        user_id=current_user.id
    ).count()

    return render_template(
        "dashboard.html",
        user=current_user,
        monthly_consumption=round(monthly_consumption, 2),
        previous_consumption=round(previous_consumption, 2),
        consumption_change=round(consumption_change, 1),
        average_daily=round(average_daily, 2),
        estimated_bill=round(estimated_bill, 2),
        appliance_count=appliance_count,
        reading_count=reading_count,
        weekly_labels=weekly_labels,
        weekly_data=weekly_data,
        recent_readings=recent_readings
    )


@dashboard.route("/admin")
@login_required
def admin():
    from sqlalchemy import func
    from app.models import User

    if not current_user.is_admin:
        return "Access denied: Admin privileges required.", 403

    total_users = User.query.count()
    total_appliances = Appliance.query.count()

    total_consumption = db.session.query(
        func.coalesce(func.sum(Reading.consumption_kwh), 0)
    ).scalar()

    recent_users = User.query.order_by(
        User.created_at.desc()
    ).limit(10).all()

    return render_template(
        "admin.html",
        total_users=total_users,
        total_appliances=total_appliances,
        total_consumption=round(total_consumption, 2),
        recent_users=recent_users
    )
