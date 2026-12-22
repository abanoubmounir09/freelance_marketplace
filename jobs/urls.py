

from django.urls import path

from . import views

app_name="jobs"


urlpatterns = [
    path("", views.job_list, name="job_list"),
    path("create/", views.job_create, name="job_create"),
    path("<int:pk>/", views.job_detail, name="job_detail"),
    path("<int:pk>/edit/", views.job_edit, name="job_edit"),
    path("<int:pk>/publish/", views.job_publish, name="job_publish"),
    path("mine/", views.my_jobs, name="my_jobs"),

    path("<int:pk>/proposals/",views.job_proposals,name="job_proposals"),
    path("<int:pk>/proposals/<int:proposal_pk>/accept/",views.proposal_accept,name="proposal_accept",),

    #freelanceer
    path("my-proposals/",views.my_proposals,name="my_proposals"),
    path("<int:pk>/apply/", views.proposal_create, name="proposal_create"),

    #freelancer and client orders
    path("orders/", views.my_orders, name="my_orders"),

    #order
    path("orders/<int:pk>/", views.order_detail, name="order_detail"),
]