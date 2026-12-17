"""Data for the dashboard home page (Unfold DASHBOARD_CALLBACK)."""

import datetime
import json

from django.db.models import Count, Q
from django.db.models.functions import TruncWeek
from django.template.defaultfilters import pluralize
from django.urls import reverse
from django.utils import timezone

from firm.models import PracticeArea
from insights.models import Insight
from leads.models import Enquiry, ProfileDownload, Subscriber

WEEKS = 12

# Dataset-level overrides of Unfold's chart defaults: side-by-side, square bars.
BAR_STYLE = {"grouped": True, "maxBarThickness": 10, "borderRadius": 0, "displayYAxis": True}

# Brand colours for charts (match the public site tokens).
MERLOT = "oklch(0.38 0.14 21)"
GOLD = "oklch(0.75 0.12 85)"


def new_enquiries_badge(request):
    count = Enquiry.objects.filter(status=Enquiry.Status.NEW).count()
    return count or None


def _change(current, previous):
    if not previous:
        return None
    return round((current - previous) / previous * 100)


def _weekly_counts(queryset, start):
    rows = (
        queryset.filter(created_at__gte=start)
        .annotate(week=TruncWeek("created_at"))
        .values("week")
        .annotate(total=Count("id"))
    )
    return {row["week"].date() if hasattr(row["week"], "date") else row["week"]: row["total"] for row in rows}


def _kpis(now):
    week_ago, fortnight_ago, month_ago = (now - datetime.timedelta(days=d) for d in (7, 14, 30))
    enquiries = Enquiry.objects.aggregate(
        this_week=Count("id", filter=Q(created_at__gte=week_ago)),
        last_week=Count("id", filter=Q(created_at__gte=fortnight_ago, created_at__lt=week_ago)),
        open=Count("id", filter=~Q(status=Enquiry.Status.CLOSED)),
    )
    insights = Insight.objects.aggregate(
        published=Count("id", filter=Q(status=Insight.Status.PUBLISHED, published_at__lte=now)),
        in_review=Count("id", filter=Q(status=Insight.Status.IN_REVIEW)),
        drafts=Count("id", filter=Q(status=Insight.Status.DRAFT)),
    )
    return [
        {
            "title": "New enquiries (7 days)",
            "value": enquiries["this_week"],
            "change": _change(enquiries["this_week"], enquiries["last_week"]),
            "footer": f"{enquiries['open']} open in total",
            "href": reverse("admin:leads_enquiry_changelist"),
            "perm": "leads.view_enquiry",
        },
        {
            "title": "Profile downloads (30 days)",
            "value": ProfileDownload.objects.filter(created_at__gte=month_ago).count(),
            "footer": "Firm profile requests",
            "href": reverse("admin:leads_profiledownload_changelist"),
            "perm": "leads.view_profiledownload",
        },
        {
            "title": "Confirmed subscribers",
            "value": Subscriber.objects.filter(status=Subscriber.Status.CONFIRMED).count(),
            "footer": "Insights newsletter",
            "href": reverse("admin:leads_subscriber_changelist"),
            "perm": "leads.view_subscriber",
        },
        {
            "title": "Published insights",
            "value": insights["published"],
            "footer": f"{insights['in_review']} in review · {insights['drafts']} draft{pluralize(insights['drafts'])}",
            "href": reverse("admin:insights_insight_changelist"),
            "perm": "insights.view_insight",
        },
    ]


def _activity_chart(now):
    this_monday = (now - datetime.timedelta(days=now.weekday())).date()
    weeks = [this_monday - datetime.timedelta(weeks=n) for n in reversed(range(WEEKS))]
    start = timezone.make_aware(datetime.datetime.combine(weeks[0], datetime.time.min))
    enquiries = _weekly_counts(Enquiry.objects.all(), start)
    downloads = _weekly_counts(ProfileDownload.objects.all(), start)
    return json.dumps(
        {
            "labels": [week.strftime("%-d %b") for week in weeks],
            "datasets": [
                {
                    **BAR_STYLE,
                    "label": "Enquiries",
                    "data": [enquiries.get(w, 0) for w in weeks],
                    "backgroundColor": MERLOT,
                },
                {
                    **BAR_STYLE,
                    "label": "Profile downloads",
                    "data": [downloads.get(w, 0) for w in weeks],
                    "backgroundColor": GOLD,
                },
            ],
        }
    )


def _practice_breakdown(now):
    """Published insights per practice area, as rows for a proportional bar list."""
    areas = list(
        PracticeArea.objects.annotate(
            published=Count(
                "insights",
                filter=Q(insights__status=Insight.Status.PUBLISHED, insights__published_at__lte=now),
            )
        )
        .filter(published__gt=0)
        .order_by("-published", "name")[:8]
    )
    top = max((area.published for area in areas), default=0)
    return [{"name": area.name, "count": area.published, "pct": round(area.published * 100 / top)} for area in areas]


def dashboard_callback(request, context):
    now = timezone.now()
    user = request.user
    context.update(
        {
            "kpis": [kpi for kpi in _kpis(now) if user.has_perm(kpi["perm"])],
            "activity_chart": _activity_chart(now),
            "practice_breakdown": _practice_breakdown(now),
            "unassigned_enquiries": Enquiry.objects.filter(assigned_to__isnull=True)
            .exclude(status=Enquiry.Status.CLOSED)
            .select_related("practice_area")[:6],
            "in_review": Insight.objects.filter(status=Insight.Status.IN_REVIEW).order_by("-updated_at")[:6],
            "scheduled": Insight.objects.scheduled().order_by("published_at")[:6],
            "can_view_leads": user.has_perm("leads.view_enquiry"),
            "can_view_insights": user.has_perm("insights.view_insight"),
            "can_add_insight": user.has_perm("insights.add_insight"),
        }
    )
    return context
