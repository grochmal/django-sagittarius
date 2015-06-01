from django.db import models
from django.contrib.auth.models import User
from django.contrib.sites.models import Site
from django.core.urlresolvers import reverse

import datetime
from sagittarius.util import md2html, make_content
from django.conf import settings

class SiteContext(models.Model):
    site      = models.OneToOneField( Site
                                    , primary_key=True
                                    , related_name='context' )
    author    = models.CharField(max_length=30)
    copyright = models.CharField( max_length=60
                                , help_text='the copyright attribution' )
    logo      = models.TextField(help_text="html allowed")
    motd      = models.TextField(help_text="message of the day (html)")
    news      = models.TextField(help_text="excerpt for the main page (html)")

    def __unicode__(self):
        return self.site.name

    def get_absolute_url(self):
        return reverse('sagittarius_news')

    class Meta:
        ordering = ['site']

class Section(models.Model):
    title       = models.CharField( max_length=20
                                  , help_text='Max 20 characters' )
    slug        = models.SlugField( unique=True
                                  , help_text='To build the title' )
    description = models.TextField()
    priority    = models.PositiveSmallIntegerField(default=0)

    def live_articles(self):
        '''Hack to filter articles on status directly'''
        from sagittarius.models import ArticleEntry
        return self.articles.filter(status=ArticleEntry.LIVE_STATUS)

    def __unicode__(self):
        return self.title

    def get_absolute_url(self):
        return reverse('sagittarius_section', kwargs={'section':self.slug})

    class Meta:
        ordering = ['-priority', 'title']

class Tag(models.Model):
    slug        = models.SlugField( verbose_name='The Tag'
                                  , unique=True, help_text='no spaces')
    description = models.TextField()

    def __unicode__(self):
        return self.slug

    def get_absolute_url(self):
        return reverse('sagittarius_tag', kwargs={'tag':self.slug})

    class Meta:
        ordering = ['slug']

class BaseEntry(models.Model):
    slug       = models.SlugField(help_text='To build the URL')
    priority   = models.PositiveSmallIntegerField(default=0)
    featured   = models.BooleanField(default=False)
    menu_entry = models.CharField( max_length=20
                                 , help_text='Short entry (max 20 chars)' )

    def __unicode__(self):
        return self.menu_entry

    class Meta:
        abstract = True

class LinkEntry(BaseEntry):
    section = models.ForeignKey(Section,   related_name='links')
    site    = models.ManyToManyField(Site, related_name='links')
    link    = models.URLField(unique=True)

    def get_absolute_url(self):
        return reverse('sagittarius_link', kwargs={'link':self.slug})

    class Meta:
        verbose_name        = 'Link'
        verbose_name_plural = 'Links'
        ordering            = ['-priority', 'menu_entry']

class ArticleQuerySet(models.query.QuerySet):
    def live(self):
        site = Site.objects.get_current()
        return self.filter(site=site, status=self.model.LIVE_STATUS)

class ArticleManagerAll(models.Manager):
    '''Hack to allow filtering for live objects in templates'''
    use_for_related_fields = True

    def get_queryset(self):
        return ArticleQuerySet(self.model)

    def live(self, *args, **kwargs):
        return self.get_queryset().live(*args, **kwargs)

class LiveArticleManager(models.Manager):
    '''Only live articles and the correct ones for the current site'''
    def get_queryset(self):
        site = Site.objects.get_current()
        qs   = super(LiveArticleManager, self).get_queryset()
        return qs.filter(site=site, status=self.model.LIVE_STATUS)

class ArticleEntry(BaseEntry):
    LIVE_STATUS      = 1
    DRAFT_STATUS     = 2
    PROTECTED_STATUS = 3
    STATUS_CHOICES = ( ( LIVE_STATUS      , 'Live'   )
                     , ( DRAFT_STATUS     , 'Draft'  )
                     , ( PROTECTED_STATUS , 'Hidden' )
                     )
    author       = models.ForeignKey(User,      related_name='articles')
    section      = models.ForeignKey(Section,   related_name='articles')
    site         = models.ManyToManyField(Site, related_name='articles')
    tags         = models.ManyToManyField(Tag,  related_name='articles')
    title        = models.CharField( max_length=250
                                   , help_text='Max 250 characters' )
    excerpt      = models.TextField(help_text='For search results (markdown)')
    body         = models.TextField(help_text='markdown')
    excerpt_html = models.TextField(editable=False, blank=True)
    body_html    = models.TextField(editable=False, blank=True)
    content_html = models.TextField(editable=False, blank=True)
    pub_date     = models.DateTimeField(help_text='Added automatically')
    mod_date     = models.DateTimeField(editable=False)
    status       = models.PositiveSmallIntegerField( choices=STATUS_CHOICES
                                                   , default=DRAFT_STATUS   )

    objects = ArticleManagerAll()
    live    = LiveArticleManager()

    def save(self, force_inset=False, force_update=False):
        self.body_html    = md2html(body)
        self.excerpt_html = md2html(excerpt)
        self.content_html = make_content(body)
        self.mod_date     = datetime.datetime.now()
        if not self.pk is None and self.pub_date is None:
            self.pub_date = self.mod_date
        if not LIVE_STATUS == self.status:
            self.featured = False
        if not self.featured:
            self.priority = 0
        super(ArticleEntry, self).save(force_insert, force_update)

    def get_absolute_url(self):
        return reverse( 'sagittarius_article'
                      , kwargs={ 'article' : self.slug
                               , 'section' : self.section.slug })

    class Meta:
        verbose_name        = 'Article'
        verbose_name_plural = 'Articles'
        ordering            = ['-priority', 'title', '-mod_date']
        unique_together     = ['section', 'slug']

class AlternateEntry(models.Model):
    slug = models.SlugField(help_text='To build the URL')

    def get_absolute_url(self):
        return "%ssagittarius/%s/%s/" % settings.MEDIA_URL \
                                      , self.article.slug, self.slug
    def __unicode__(self):
        return self.article + ' | ' + self.slug

    class Meta:
        abstract = True

class MediaEntry(AlternateEntry):
    article  = models.ForeignKey(ArticleEntry, related_name='media')
    org_name = models.CharField('Original Name', max_length=80)

    class Meta:
        verbose_name        = 'Article Media'
        verbose_name_plural = 'Article Media'
        ordering            = ['slug']
        unique_together     = ['article', 'slug']

class FormatEntry(AlternateEntry):
    article = models.ForeignKey(ArticleEntry, related_name='formats')
    format  = models.CharField(max_length=30)

    class Meta:
        verbose_name        = 'Alternate Format'
        verbose_name_plural = 'Alternate Formats'
        ordering            = ['slug']
        unique_together     = ['article', 'slug']

