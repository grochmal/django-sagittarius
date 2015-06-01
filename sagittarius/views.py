from django.shortcuts import render, render_to_response, get_object_or_404
from django.views.generic import TemplateView , RedirectView \
                               , DetailView   , ListView \
                               , FormView
from django.core.urlresolvers import reverse
from django.http import Http404, HttpResponseForbidden
from django.core.exceptions import ObjectDoesNotExist
from django.contrib.sites.models import Site

from sagittarius.models import Section, ArticleEntry, LinkEntry
from sagittarius.forms import SearchForm

class Error400View(TemplateView):
    template_name = 'sagittarius/400.html'
class Error403View(TemplateView):
    template_name = 'sagittarius/403.html'
class Error404View(TemplateView):
    template_name = 'sagittarius/404.html'
class Error500View(TemplateView):
    template_name = 'sagittarius/500.html'

#class SagittariusDetailView(DetailView):
#    pass

#class SagittariusListView(ListView):
#    pass

class SectionView(ListView):
    template_name       = 'sagittarius/section.html'
    context_object_name = 'article_list'
    paginate_by         = 2

    def get_queryset(self):
        self.section = get_object_or_404(Section, slug=self.kwargs['section'])
        return ArticleEntry.live.filter(section=self.section)

    def get_context_data(self, **kwargs):
        context = super(SectionView, self).get_context_data(**kwargs)
        context['section'] = self.section
        return context

class ArticleView(DetailView):
    template_name       = 'sagittarius/article.html'
    context_object_name = 'article'

    def get_object(self):  # otherwise we would need to pass the PK
        self.site    = Site.objects.get_current()
        print self.kwargs['section'], self.kwargs['article']
        self.section = get_object_or_404(Section, slug=self.kwargs['section'])
        self.article = get_object_or_404( ArticleEntry
                                        , site=self.site
                                        , status=ArticleEntry.LIVE_STATUS
                                        , section=self.section
                                        , slug=self.kwargs['article'] )
        return self.article

class LinkView(RedirectView):
    permanent    = False
    query_string = False

    def get_redirect_url(self, *args, **kwargs):
        link = get_object_or_404(LinkEntry, slug=kwargs['link'])
        return link.link

class TagView(RedirectView):
    pass

class SearchView(FormView):
    template_name = 'sagittarius/search.html'

    def post(self, request, *args, **kwargs):
        return HttpResponseForbidden()

    def put(self, request, *args, **kwargs):
        return HttpResponseForbidden()

    def get(self, request, *args, **kwargs):
        self.results = None
        form = SearchForm(self.request.GET)
        if form.is_valid():
            # TODO some clever searching
            self.results = ArticleEntry.live.all()
        return self.render_to_response(self.get_context_data(form=form))

    def get_context_data(self, **kwargs):
        context = super(SearchView, self).get_context_data(**kwargs)
        context['article_list'] = self.results
        return context

class FeedView(ListView):
    queryset            = ArticleEntry.live.all()
    template_name       = 'sagittarius/feed.atom'
    context_object_name = 'articles'

    def get_context_data(self, **kwargs):
        context = super(FeedView, self).get_context_data(**kwargs)
        try:
            latest  = ArticleEntry.live.latest('mod_date')
        except ObjectDoesNotExist:
            raise Http404
        context['last_updated'] = latest.mod_date
        return context

class NewsView(ListView):
    template_name       = 'sagittarius/news.html'
    context_object_name = 'article_list'

    def get_queryset(self):
        return ArticleEntry.live.order_by('-mod_date')[:6]

