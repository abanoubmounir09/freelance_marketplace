
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST
from django.core.exceptions import PermissionDenied, ValidationError
from django.shortcuts import redirect
from django.shortcuts import render,get_object_or_404
from django.contrib import messages
from django.db import IntegrityError, transaction
from django.db.models import Q

from .forms import JobForm, ProposalForm
from .models import Job, Proposal, Order
from django.http import Http404
# Create your views here.



def job_list(request):
    jobs = Job.objects.filter(status=Job.Status.OPEN,).order_by("-id")

    return render(request,
                "jobs/job_list.html",
                {"jobs": jobs}
                )


def job_detail(request, pk):
    job = get_object_or_404(Job, pk=pk)

    if job.status != "open":
        is_owner = job.client_id == request.user.id
        is_hired = Proposal.objects.filter(
            job=job, freelancer_id=request.user.id, status="accepted"
        ).exists()
        if not (is_owner or is_hired):
            raise Http404
    
    return render(
        request,
        "jobs/job_detail.html",
        {"job": job},
    )


@login_required
def job_create(request):
    User = get_user_model()
    
    if request.user.role != User.Role.CLIENT:
        raise PermissionDenied("Only clients can create jobs.")
    
    job = Job(client=request.user)

    if request.method == "POST":
        form = JobForm(request.POST, instance=job)

        if form.is_valid():
            form.save()
            return redirect("jobs:my_jobs")
        
    else:
        form = JobForm(instance=job)
    
    return render(request, "jobs/job_form.html", {"form": form})



@login_required
def my_jobs(request):
    User = get_user_model()

    if request.user.role != User.Role.CLIENT:
        raise PermissionDenied("Only clients can access this page.")

    jobs = Job.objects.filter(client=request.user).order_by("-id")

    return render(request, "jobs/my_jobs.html", {"jobs": jobs})

@login_required
def job_edit(request, pk):
    User = get_user_model()

    if request.user.role != User.Role.CLIENT:
        raise PermissionDenied("Only clients can edit jobs.")
    
    job = get_object_or_404(Job,pk=pk,client=request.user,status=Job.Status.DRAFT)

    if request.method == "POST":
        form = JobForm(request.POST, instance=job)

        if form.is_valid():
            form.save()
            return redirect("jobs:my_jobs")
        
    else:
        form = JobForm(instance=job)
    
    return render(request, "jobs/job_form.html", {"form": form})


@login_required
@require_POST
def job_publish(request, pk):
    User = get_user_model()

    if request.user.role != User.Role.CLIENT:
        raise PermissionDenied("Only clients can publish jobs.")
    
    job = get_object_or_404(Job,
                            pk=pk, 
                            client=request.user,
                            status=Job.Status.DRAFT
                            )
    
    job.status = Job.Status.OPEN

    try:
        job.full_clean()
    except ValidationError as error:
        for message in error.messages:
            messages.error(request, message)
        return redirect("jobs:my_jobs")
    
    job.save(update_fields=["status"])
    messages.success(request,  "Your job is now published.")

    return redirect("jobs:my_jobs")



@login_required
def proposal_create(request, pk):
    User = get_user_model()

    if request.user.role != User.Role.FREELANCER:
        raise PermissionDenied("Only freelancers can submit proposals.")
    
    job = get_object_or_404(
        Job, 
        pk=pk, 
        status=Job.Status.OPEN
        )

    existing = Proposal.objects.filter(
        job=job,
        freelancer=request.user,
    )

    if existing.exists():
        messages.info(request, "You already applied to this job.")
        return redirect("jobs:job_detail", pk=job.pk)
    
    proposal = Proposal(job=job, freelancer=request.user)

    if request.method == "POST":
        form = ProposalForm(request.POST, instance=proposal)

        if form.is_valid():
            try:
                with transaction.atomic():
                    form.save()
            except IntegrityError:
                if existing.exists():
                    form.add_error(
                        None,
                        "You already applied to this job......",
                    )
                else:
                    raise
            else:
                messages.success(request, "Your proposal was submitted.")
                return redirect("jobs:job_detail", pk=job.pk)
    else:
        form = ProposalForm(instance=proposal)

    return render(
        request,
        "jobs/proposal_form.html",
        {"form": form, "job": job},
    )




@login_required
def job_proposals(request, pk):
    User = get_user_model()

    if request.user.role != User.Role.CLIENT:
        raise PermissionDenied("Only clients can view proposals.")
    
    job = get_object_or_404(
        Job,
        pk=pk,
        client=request.user,
        # status = Job.Status.OPEN
    )

    proposals = job.proposals.select_related("freelancer").order_by("-created_at")

    return render(
        request,
        "jobs/job_proposals.html",
        {"job": job, "proposals": proposals},
    )



@login_required
def my_proposals(request):
    User = get_user_model()

    if request.user.role != User.Role.FREELANCER:
        raise PermissionDenied("Only freelancers can view their proposals.")
    

    proposals = Proposal.objects.filter(
        freelancer=request.user
    ).select_related("job").order_by("-created_at")


    return render (
        request,
        "jobs/my_proposals.html",
        {"proposals": proposals},
        )


@login_required
@require_POST
def proposal_accept(request, pk, proposal_pk):
    User = get_user_model()

    if request.user.role != User.Role.CLIENT:
        raise PermissionDenied("Only clients can accept proposals.")

    with transaction.atomic():
        job = get_object_or_404(
            Job.objects.select_for_update(),
            pk=pk,
            client=request.user,
        )

        proposal = get_object_or_404(
            Proposal,
            pk=proposal_pk,
            job=job,
        )

        if (
            job.status != Job.Status.OPEN
            or proposal.status != Proposal.Status.PENDING
            or job.proposals.filter(
                status=Proposal.Status.ACCEPTED
            ).exists()
        ):
            messages.error(
                request,
                "This proposal cannot be accepted.",
            )
            return redirect("jobs:job_proposals", pk=job.pk)

        proposal.status = Proposal.Status.ACCEPTED
        proposal.save(update_fields=["status"])

        order = Order.objects.create(
            proposal=proposal,
            agreed_price=proposal.proposed_price,
        )

        job.proposals.filter(
            status=Proposal.Status.PENDING,
        ).exclude(pk=proposal.pk).update(
            status=Proposal.Status.REJECTED,
        )

        job.status = Job.Status.CLOSED
        job.save(update_fields=["status"])

    messages.success(request, "Proposal accepted.")
    return redirect("jobs:job_proposals", pk=job.pk)


def _orders_for(user):
    return Order.objects.filter(
        Q(proposal__job__client=user)
        | Q(proposal__freelancer=user)
    )


@login_required
def my_orders(request):
    orders = (
        _orders_for(request.user)
        .select_related("proposal__job")
        .order_by("-created_at")
    )
    return render(request, "jobs/my_orders.html", {"orders": orders})

@login_required
def order_detail(request, pk):
    orders = _orders_for(request.user).select_related(
        "proposal__job__client",
        "proposal__freelancer",
    )
    order = get_object_or_404(orders, pk=pk)
    return render(request, "jobs/order_detail.html", {"order": order})