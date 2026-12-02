from datetime import date

from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user

from app.extensions import db
from app.models import Appliance, Reading

energy = Blueprint("energy", __name__)


@energy.route("/appliances")
@login_required
def appliances():
    user_appliances = Appliance.query.filter_by(
        user_id=current_user.id
    ).order_by(Appliance.name.asc()).all()

    total_power = sum(
        appliance.rated_power_watts or 0
        for appliance in user_appliances
    )

    return render_template(
        "appliances.html",
        appliances=user_appliances,
        total_power=round(total_power, 2)
    )


@energy.route("/appliances/add", methods=["GET", "POST"])
@login_required
def add_appliance():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        category = request.form.get("category", "").strip()
        power = request.form.get("rated_power_watts", "").strip()

        if not name or not category:
            flash("Please provide the appliance name and category.", "error")
            return redirect(url_for("energy.add_appliance"))

        try:
            rated_power = float(power) if power else None

            if rated_power is not None and rated_power <= 0:
                raise ValueError

        except ValueError:
            flash("Please enter a valid positive power rating.", "error")
            return redirect(url_for("energy.add_appliance"))

        appliance = Appliance(
            name=name,
            category=category,
            rated_power_watts=rated_power,
            user_id=current_user.id
        )

        db.session.add(appliance)
        db.session.commit()

        flash("Appliance added successfully.", "success")
        return redirect(url_for("energy.appliances"))

    return render_template("add_appliance.html")


@energy.route("/readings", methods=["GET", "POST"])
@login_required
def readings():
    user_appliances = Appliance.query.filter_by(
        user_id=current_user.id
    ).order_by(Appliance.name.asc()).all()

    if request.method == "POST":
        reading_value = request.form.get("consumption_kwh", "").strip()
        reading_date = request.form.get("reading_date", "").strip()
        appliance_id = request.form.get("appliance_id", "").strip()

        try:
            consumption = float(reading_value)
            recorded_date = date.fromisoformat(reading_date)

            if (
                consumption <= 0
                or not consumption < float("inf")
                or recorded_date > date.today()
            ):
                raise ValueError

        except (ValueError, TypeError):
            flash("Enter a valid positive consumption and date.", "error")
            return redirect(url_for("energy.readings"))

        appliance = None

        if appliance_id:
            appliance = Appliance.query.filter_by(
                id=appliance_id,
                user_id=current_user.id
            ).first()

            if not appliance:
                flash("Invalid appliance selection.", "error")
                return redirect(url_for("energy.readings"))

        reading = Reading(
            consumption_kwh=consumption,
            reading_date=recorded_date,
            user_id=current_user.id,
            appliance_id=appliance.id if appliance else None
        )

        db.session.add(reading)
        db.session.commit()

        flash("Electricity reading saved successfully.", "success")
        return redirect(url_for("energy.readings"))

    all_readings = Reading.query.filter_by(
        user_id=current_user.id
    ).order_by(
        Reading.reading_date.desc(),
        Reading.id.desc()
    ).all()

    return render_template(
        "readings.html",
        appliances=user_appliances,
        readings=all_readings,
        today=date.today().isoformat()
    )


@energy.route("/readings/delete/<int:reading_id>", methods=["POST"])
@login_required
def delete_reading(reading_id):
    reading = Reading.query.filter_by(
        id=reading_id,
        user_id=current_user.id
    ).first_or_404()

    db.session.delete(reading)
    db.session.commit()

    flash("Reading deleted successfully.", "success")
    return redirect(url_for("energy.readings"))


@energy.route("/reports")
@login_required
def reports():
    from datetime import timedelta
    from collections import defaultdict

    today = date.today()
    start_date = today - timedelta(days=29)

    records = Reading.query.filter(
        Reading.user_id == current_user.id,
        Reading.reading_date >= start_date,
        Reading.reading_date <= today
    ).order_by(Reading.reading_date.asc()).all()

    daily_totals = defaultdict(float)

    for record in records:
        daily_totals[record.reading_date] += record.consumption_kwh

    daily_data = [
        {
            "date": recorded_date,
            "consumption": round(consumption, 2)
        }
        for recorded_date, consumption in sorted(daily_totals.items())
    ]

    recorded_days = len(daily_data)

    total_consumption = sum(
        item["consumption"] for item in daily_data
    )

    average_consumption = (
        total_consumption / recorded_days
        if recorded_days else 0
    )

    highest_day = max(
        daily_data,
        key=lambda item: item["consumption"],
        default=None
    )

    threshold = average_consumption * 1.20

    high_usage_days = [
        item for item in daily_data
        if average_consumption > 0
        and item["consumption"] > threshold
    ]

    return render_template(
        "reports.html",
        daily_data=daily_data,
        total_consumption=round(total_consumption, 2),
        average_consumption=round(average_consumption, 2),
        highest_day=highest_day,
        high_usage_days=high_usage_days,
        recorded_days=recorded_days,
        start_date=start_date,
        today=today
    )
