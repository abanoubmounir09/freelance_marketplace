
from django.conf import settings
from django.db import models
from decimal import Decimal
from django.core.validators import MinValueValidator
from django.core.exceptions import ValidationError, ObjectDoesNotExist
from django.contrib.auth import get_user_model
# Create your models here.


class Job(models.Model):
	class Status(models.TextChoices):
		DRAFT = "draft", "Draft"
		OPEN = "open", "Open"
		CLOSED = "closed", "Closed"

	client = models.ForeignKey(
		settings.AUTH_USER_MODEL,
		on_delete=models.PROTECT,
		related_name="posted_jobs"
	)
	title = models.CharField(max_length=200)
	description = models.TextField()

	status = models.CharField(
		max_length=10,
		choices=Status.choices,
		default=Status.DRAFT,
	)

	budget = models.DecimalField(
		max_digits=10,
		decimal_places=2,
		null=True,
		blank=True,
		validators=[MinValueValidator(Decimal('0.01'))]
	)

	def clean(self):
		super().clean()

		errors = {}
		if self.status == self.Status.OPEN and (self.budget is None or self.budget <= 0):
			errors["budget"] = "Set a budget before publishing the job."

		if self.client_id is not None:
			user = get_user_model()

			is_client = user.objects.filter(
						id=self.client_id,
						role=user.Role.CLIENT,
						).exists()
			
			if not is_client:
				errors["client"] = "The job owner must have the Client role."

		if errors:
			raise ValidationError(errors)
		
	def __str__(self):
		return self.title

#ref link 
# job.client              # The user who owns this job
# sara.posted_jobs.all()   # All jobs belonging to Sara


class Proposal(models.Model):

	class Status(models.TextChoices):
		PENDING = "pending", "Pending"
		ACCEPTED = "accepted", "Accepted"
		REJECTED = "rejected", "Rejected"

	job = models.ForeignKey(
		Job,
		on_delete=models.PROTECT,
		related_name="proposals"
	)

	freelancer = models.ForeignKey(
		settings.AUTH_USER_MODEL,
		on_delete=models.PROTECT,
		related_name="submitted_proposals"
	)

	cover_letter = models.TextField()

	proposed_price = models.DecimalField(
		max_digits=10,
		decimal_places=2,
		validators=[MinValueValidator(Decimal('0.01'))]
	)

	created_at = models.DateTimeField(auto_now_add=True)

	status = models.CharField(
		max_length=10,
		choices=Status.choices,
		default=Status.PENDING,
	)

	class Meta:
		constraints = [
			models.UniqueConstraint(
				fields=["job", "freelancer"],
				name="unique_proposal_per_job_freelancer",
			),
		]

	def clean(self):
		super().clean()

		User = get_user_model()
		errors = {}

		if self.freelancer_id is not None:
			is_freelancer = User.objects.filter(
				pk=self.freelancer_id,
				role = User.Role.FREELANCER,
			).exists()

			if not is_freelancer:
				errors["freelancer"] = (
					"Only freelancers can submit proposals."
				)


		if self._state.adding and self.job_id is not None:
			#self._state.adding is True when the instance is being created (not yet saved to the database).
			# This check ensures that we only validate the job status when creating a new proposal, not when updating an existing one.
			is_open = Job.objects.filter(
				pk=self.job_id,
				status=Job.Status.OPEN,
			).exists()

			if not is_open:
				errors["job"] = (
					"You can only apply to an open job."
				)

		if errors:
			raise ValidationError(errors)

	def __str__(self):
		return  f"Proposal {self.pk} for job {self.job_id}"
	



class Order(models.Model):
	class Status(models.TextChoices):
		IN_PROGRESS = "in_progress", "In progress"
		DELIVERED = "delivered", "Delivered"
		COMPLETED = "completed", "Completed"

	proposal = models.OneToOneField(Proposal, on_delete=models.PROTECT, related_name="order")
	agreed_price = models.DecimalField(max_digits=10, decimal_places=2)
	status = models.CharField(
		max_length=20,
		choices=Status.choices,
		default=Status.IN_PROGRESS 
	)
	created_at = models.DateTimeField(auto_now_add=True)


