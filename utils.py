from datetime import datetime, timezone, timedelta

IST = timezone(timedelta(hours=5, minutes=30))

def format_ist(dt):
    """Format a datetime to IST string."""
    if dt is None:
        return "—"
    if isinstance(dt, str):
        try:
            dt = datetime.fromisoformat(dt)
        except ValueError:
            return dt
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(IST).strftime("%d %b %Y, %I:%M %p")
