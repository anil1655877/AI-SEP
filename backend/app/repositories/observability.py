from app.repositories.base import BaseRepository
from app.models.observability import Metric, AlertRule, Incident, TraceSpan, CentralLog, Dashboard

class MetricRepository(BaseRepository):
    model = Metric

class AlertRuleRepository(BaseRepository):
    model = AlertRule

class IncidentRepository(BaseRepository):
    model = Incident

class TraceSpanRepository(BaseRepository):
    model = TraceSpan

class CentralLogRepository(BaseRepository):
    model = CentralLog

class DashboardRepository(BaseRepository):
    model = Dashboard
