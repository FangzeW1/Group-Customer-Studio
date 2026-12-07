from flask import Blueprint, render_template, request, redirect, url_for

from .inquiries import create_inquiry, InquiryValidationError, PREFERRED_DAY_LABEL

inquiries = Blueprint("inquiries", __name__)


@inquiries.get("/inquiries/new")
def new():
    return render_template(
        "new_inquiry.html",
        preferred_day_label=PREFERRED_DAY_LABEL,
        errors={},
        form_data={},
    )
@inquiries.post("/inquiries")
def create():
    try:
        inquiry = create_inquiry(
            rider_label=request.form.get("rider_label"),
            bike_type=request.form.get("bike_type"),
            problem_description=request.form.get("problem_description"),
            preferred_day=request.form.get("preferred_day") or None,
        )
    except InquiryValidationError as error:
        return (
            render_template(
                "new_inquiry.html",
                preferred_day_label=PREFERRED_DAY_LABEL,
                errors=error.errors,
                form_data=request.form,
            ),
            422,
        )

    return redirect(
        url_for("inquiries.detail", inquiry_id=inquiry["id"]),
        code=303,
    )
