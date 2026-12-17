import pytest
from django.contrib.auth import get_user_model
from django.template import Context, Template, TemplateSyntaxError
from django.test import RequestFactory

from core.context_processors import navigation

pytestmark = pytest.mark.django_db


def render(source, **context):
    return Template("{% load ui %}" + source).render(Context(context))


def test_icon_is_decorative_by_default():
    html = render('{% icon "phone" "size-4" %}')
    assert html.startswith("<svg ")
    assert 'class="size-4"' in html
    assert 'aria-hidden="true"' in html


def test_icon_with_label_is_announced():
    html = render('{% icon "linkedin" "size-4" "LinkedIn" %}')
    assert 'role="img"' in html
    assert 'aria-label="LinkedIn"' in html
    assert "aria-hidden" not in html


@pytest.mark.parametrize("name", ["does-not-exist", "../settings"])
def test_icon_rejects_unknown_or_unsafe_names(name):
    with pytest.raises(TemplateSyntaxError):
        render("{% icon name %}", name=name)


def test_tel_href_strips_formatting():
    assert render("{{ n|tel_href }}", n="+254 722 225 225") == "tel:+254722225225"
    assert render("{{ n|tel_href }}", n="") == ""


@pytest.mark.parametrize(
    ("path", "current"),
    [("/", "Home"), ("/insights/some-article/", "Insights"), ("/contact/", "Contact")],
)
def test_navigation_marks_current_section(path, current):
    items = navigation(RequestFactory().get(path))["nav_items"]
    assert [item["label"] for item in items if item["current"]] == [current]


def test_base_layout_renders_header_footer_and_skip_link(client, settings):
    settings.STYLEGUIDE_PUBLIC = True
    body = client.get("/styleguide/").content.decode()
    assert 'href="#main"' in body
    assert 'aria-label="Main"' in body
    assert 'id="mobile-menu"' in body
    assert "Pamstech House, 5th Floor" in body  # footer address from site settings
    assert 'href="tel:+254722225225"' in body
    assert "css/site.css" in body


def test_styleguide_hidden_from_public(client, settings):
    settings.DEBUG = False
    settings.STYLEGUIDE_PUBLIC = False
    assert client.get("/styleguide/").status_code == 404


def test_styleguide_visible_to_staff(client, settings):
    settings.DEBUG = False
    settings.STYLEGUIDE_PUBLIC = False
    staff = get_user_model().objects.create_user("editor", password="x" * 16, is_staff=True)
    client.force_login(staff)
    response = client.get("/styleguide/")
    assert response.status_code == 200
    assert response["X-Robots-Tag"] == "noindex, nofollow"


def test_unknown_page_uses_branded_404(client, settings):
    settings.DEBUG = False
    response = client.get("/practice-areas/")
    assert response.status_code == 404
    assert "not on the record" in response.content.decode()


def test_no_template_comment_leaks_into_html(client, settings):
    settings.STYLEGUIDE_PUBLIC = True
    for url in ["/", "/styleguide/"]:
        body = client.get(url).content.decode()
        assert "{#" not in body and "{%" not in body, url
