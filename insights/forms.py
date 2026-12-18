from django import forms
from django.db.models import Q

from firm.models import PracticeArea, Sector

from .models import Insight


class InsightFilterForm(forms.Form):
    """Filters for the Insights index, read from the query string.

    Unknown or invalid values are ignored rather than reported: these come
    from links and bookmarks, so the page should always render.
    """

    type = forms.ChoiceField(required=False, choices=[("", "All"), *Insight.Type.choices], widget=forms.RadioSelect)
    area = forms.ModelChoiceField(
        required=False, queryset=PracticeArea.objects.none(), to_field_name="slug", empty_label="All practice areas"
    )
    sector = forms.ModelChoiceField(
        required=False, queryset=Sector.objects.none(), to_field_name="slug", empty_label="All sectors"
    )
    q = forms.CharField(required=False, max_length=100, strip=True)

    FIELDS = ("type", "area", "sector", "q")

    def __init__(self, data=None, *, type_choices=None, **kwargs):
        # Keep only the filter keys, so ?page=2 etc. never count as filtering.
        data = {key: data.get(key, "") for key in self.FIELDS} if data is not None else None
        super().__init__(data, **kwargs)
        self.fields["area"].queryset = PracticeArea.objects.active()
        self.fields["sector"].queryset = Sector.objects.active()
        if type_choices is not None:
            self.fields["type"].choices = [("", "All"), *type_choices]
        for name in ("area", "sector"):
            self.fields[name].widget.attrs["class"] = "field-input"
        self.fields["q"].widget.attrs.update(
            {"class": "field-input pl-11", "type": "search", "placeholder": "Search insights", "autocomplete": "off"}
        )

    @property
    def filters(self):
        if not self.is_bound:
            return {}
        self.is_valid()  # an invalid value is dropped; the valid ones still apply
        return {name: value for name, value in self.cleaned_data.items() if value}

    def apply(self, queryset):
        filters = self.filters
        if kind := filters.get("type"):
            queryset = queryset.filter(type=kind)
        if area := filters.get("area"):
            queryset = queryset.filter(practice_areas=area)
        if sector := filters.get("sector"):
            queryset = queryset.filter(sectors=sector)
        if text := filters.get("q"):
            queryset = queryset.filter(
                Q(title__icontains=text)
                | Q(excerpt__icontains=text)
                | Q(body__icontains=text)
                | Q(tags__name__icontains=text)
            )
        return queryset.distinct() if filters else queryset
