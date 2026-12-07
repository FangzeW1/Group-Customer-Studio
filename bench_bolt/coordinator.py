"""Coordinator views backed by the shared inquiry service."""

from flask import abort, flash, redirect, render_template, request, url_for

from .inquiries import (
    ACCEPTED,
    ALLOWED_TRANSITIONS,
    COMPLETED,
    DECLINED,
    PENDING_REVIEW,
    PREFERRED_DAY_LABEL,
    InquiryNotFoundError,
    InquiryValidationError,
    FollowUpNotAllowedError,
    InvalidTransitionError,
    get_inquiry,
    list_inquiries,
    update_status,
    set_follow_up,
)

from .inquiry_views import inquiries

NEXT_STEPS = {
    PENDING_REVIEW: "Review the saved details and decide whether the shop can take the job.",
    ACCEPTED: (
        "Complete the repair, then mark this inquiry Completed. "
        "Acceptance does not reserve a time or incur a charge."
    ),
    DECLINED: "This inquiry is closed. The shop will not take the job.",
    COMPLETED: "This inquiry is closed. Staff recorded that the repair is finished.",
}

ACTION_LABELS = {
    ACCEPTED: "Accept inquiry",
    DECLINED: "Decline inquiry",
    COMPLETED: "Mark completed",
}


def render_detail(inquiry, *, error=None):
    return render_template(
        "inquiry_detail.html",
        inquiry=inquiry,
        preferred_day_label=PREFERRED_DAY_LABEL,
        next_step=NEXT_STEPS[inquiry["status"]],
        allowed_transitions=ALLOWED_TRANSITIONS[inquiry["status"]],
        action_labels=ACTION_LABELS,
        error=error,
    )


@inquiries.get("/inquiries")
def queue():
    # The service preserves creation order; the views never keep a separate copy.
    return render_template(
        "inquiry_queue.html",
        inquiries=list_inquiries(),
        preferred_day_label=PREFERRED_DAY_LABEL,
    )


@inquiries.get("/inquiries/<int:inquiry_id>")
def detail(inquiry_id):
    inquiry = get_inquiry(inquiry_id)
    if inquiry is None:
        abort(404)
    return render_detail(inquiry)


@inquiries.post("/inquiries/<int:inquiry_id>/status")
def change_status(inquiry_id):
    try:
        inquiry = update_status(inquiry_id, request.form.get("status"))
    except InquiryNotFoundError:
        abort(404)
    except InvalidTransitionError:
        # A second coordinator tab may have changed the record. Show its current
        # saved status, and let the service reject stale or forged transitions.
        inquiry = get_inquiry(inquiry_id)
        if inquiry is None:
            abort(404)
        return render_detail(
            inquiry,
            error="That status change is not allowed. Review the current status and choose an available action.",
        ), 409
    flash(f"Inquiry #{inquiry_id} updated to {inquiry['status']}.", "success")
    return redirect(url_for("inquiries.detail", inquiry_id=inquiry_id), code=303)


@inquiries.post("/inquiries/<int:inquiry_id>/follow-up")
def change_follow_up(inquiry_id):
    submitted = request.form.get("needs_follow_up")
    value = {"true": True, "false": False}.get(submitted)
    try:
        set_follow_up(inquiry_id, value)
    except InquiryNotFoundError:
        abort(404)
    except (FollowUpNotAllowedError, InquiryValidationError) as error:
        inquiry = get_inquiry(inquiry_id)
        if inquiry is None:
            abort(404)
        forbidden = isinstance(error, FollowUpNotAllowedError)
        message = (
            "Follow-up can only be changed while Pending review."
            if forbidden else error.errors["needs_follow_up"]
        )
        return render_detail(inquiry, error=message), 409 if forbidden else 422
    flash(f"Inquiry #{inquiry_id} follow-up updated.", "success")
    return redirect(url_for("inquiries.detail", inquiry_id=inquiry_id), code=303)
