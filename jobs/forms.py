


from django import forms

from .models import Job, Proposal


class JobForm(forms.ModelForm):
    class Meta:
        model = Job
        fields = ['title', 'description', 'budget']


class ProposalForm(forms.ModelForm):
    class Meta:
        model = Proposal
        fields = ["cover_letter", "proposed_price"]
        """
        1-add url 
        2- add view get init proposal form and add user  and job from requestd job id
        3-form propsal tempalate
        """