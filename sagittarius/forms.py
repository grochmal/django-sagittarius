from django import forms

import urllib

class SearchForm(forms.Form):
    QUERY_WIDGET = forms.TextInput(attrs={'size':'60'})
    query        = forms.CharField(max_length=60, widget=QUERY_WIDGET)
    search_title = forms.BooleanField(initial=True,  label='Search Title')
    search_body  = forms.BooleanField(initial=True,  label='Search Content')
    search_tag   = forms.BooleanField(initial=False, label='Search Tags')
    search_case  = forms.BooleanField(initial=False, label='Case Sensitive')

    def clean_query(self):
        if not self.cleaned_data['query']:
            raise forms.ValidationError('You must input a query')
        return self.cleaned_data['query']

    def as_url_args(self):
        # will this be needed?
        return urllib.urlencode(self.cleaned_data)

