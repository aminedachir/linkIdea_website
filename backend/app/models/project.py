from sqlalchemy import CheckConstraint, Index, func

from ..extensions import db


class ProjectStage:
    """Stage values follow the taxonomy already used by the frontend (taxonomy.stages)."""
    IDEA = "idea"
    PROTOTYPE = "prototype"
    MVP = "mvp"
    GROWTH = "growth"
    ALL = (IDEA, PROTOTYPE, MVP, GROWTH)


class ProjectStatus:
    """Review status (ARCHITECTURE.md): new projects wait for admin review."""
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    HIDDEN = "hidden"
    ALL = (PENDING, APPROVED, REJECTED, HIDDEN)


class ContactRequestStatus:
    PENDING = "pending"
    ACCEPTED = "accepted"
    DECLINED = "declined"
    ALL = (PENDING, ACCEPTED, DECLINED)


class Project(db.Model):
    __tablename__ = "projects"
    __table_args__ = (
        CheckConstraint("amount_required >= 0", name="ck_projects_amount_required_nonneg"),
        CheckConstraint("status IN ('pending', 'approved', 'rejected', 'hidden')", name="ck_projects_status"),
        CheckConstraint("stage IN ('idea', 'prototype', 'mvp', 'growth')", name="ck_projects_stage"),
        Index("ix_projects_status_created_at", "status", "created_at"),
    )

    id = db.Column(db.Integer, primary_key=True)
    owner_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    # RESTRICT: a category that still has projects cannot be deleted by accident.
    category_id = db.Column(db.Integer, db.ForeignKey("categories.id", ondelete="RESTRICT"), nullable=False, index=True)
    title = db.Column(db.String(200), nullable=False)
    summary = db.Column(db.String(500), nullable=False)
    description = db.Column(db.Text, nullable=False)
    stage = db.Column(db.String(20), nullable=False)
    amount_required = db.Column(db.Numeric(14, 2), nullable=False)
    expected_value = db.Column(db.Numeric(14, 2))
    location = db.Column(db.String(150))
    business_model = db.Column(db.Text)
    status = db.Column(db.String(20), nullable=False, default=ProjectStatus.PENDING, server_default=ProjectStatus.PENDING)
    rejection_reason = db.Column(db.Text)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, server_default=func.now())

    owner = db.relationship("User", backref=db.backref("projects", passive_deletes=True))
    category = db.relationship("Category")

    def __repr__(self):
        return f"<Project {self.id} {self.status} owner={self.owner_id}>"


class SavedProject(db.Model):
    """A project bookmarked by a user. Composite primary key: one row per (user, project)."""

    __tablename__ = "saved_projects"
    __table_args__ = (Index("ix_saved_projects_project_id", "project_id"),)

    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    project_id = db.Column(db.Integer, db.ForeignKey("projects.id", ondelete="CASCADE"), primary_key=True)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, server_default=func.now())

    user = db.relationship("User")
    project = db.relationship("Project")

    def __repr__(self):
        return f"<SavedProject user={self.user_id} project={self.project_id}>"


class ContactRequest(db.Model):
    __tablename__ = "contact_requests"
    __table_args__ = (
        CheckConstraint("status IN ('pending', 'accepted', 'declined')", name="ck_contact_requests_status"),
        CheckConstraint("sender_id <> recipient_id", name="ck_contact_requests_not_self"),
        CheckConstraint("length(trim(message)) > 0", name="ck_contact_requests_message_not_blank"),
        Index("ix_contact_requests_recipient_status", "recipient_id", "status"),
    )

    id = db.Column(db.Integer, primary_key=True)
    sender_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    recipient_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    # The request may reference a project; if that project is deleted the request is kept.
    project_id = db.Column(db.Integer, db.ForeignKey("projects.id", ondelete="SET NULL"), index=True)
    message = db.Column(db.Text, nullable=False)
    status = db.Column(
        db.String(20), nullable=False, default=ContactRequestStatus.PENDING, server_default=ContactRequestStatus.PENDING
    )
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, server_default=func.now())

    sender = db.relationship("User", foreign_keys=[sender_id])
    recipient = db.relationship("User", foreign_keys=[recipient_id])
    project = db.relationship("Project")

    def __repr__(self):
        return f"<ContactRequest {self.id} {self.sender_id}->{self.recipient_id}>"
