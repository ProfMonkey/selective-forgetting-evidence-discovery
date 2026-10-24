"""Strict structured-second development codec; no natural language date guessing."""
from datetime import datetime,date,timedelta,timezone
from zoneinfo import ZoneInfo

class TimeUnjudged(ValueError):pass


def instant(raw,zone=None,fold=None):
    if raw is None:return {'time_status':'UNKNOWN','utc_tick':None,'original':None}
    if 'T' not in raw:raise TimeUnjudged('DATE_IS_NOT_INSTANT')
    value=datetime.fromisoformat(raw.replace('Z','+00:00'))
    if value.microsecond:raise TimeUnjudged('SUBSECOND_OUTSIDE_DECLARED_SECOND_DOMAIN')
    if value.tzinfo is None:
        if zone is None:raise TimeUnjudged('MISSING_TIMEZONE')
        tz=ZoneInfo(zone);possible=[]
        for choice in (0,1):
            candidate=value.replace(tzinfo=tz,fold=choice)
            back=candidate.astimezone(timezone.utc).astimezone(tz)
            if back.replace(tzinfo=None)==value and (fold is None or choice==fold):
                if candidate.utcoffset() not in [v.utcoffset() for v in possible]:possible.append(candidate)
        if len(possible)!=1:raise TimeUnjudged('DST_AMBIGUOUS_OR_NONEXISTENT')
        value=possible[0]
    utc=value.astimezone(timezone.utc)
    return {'time_status':'KNOWN','utc_tick':int(utc.timestamp()),'utc':utc.isoformat(),'original':raw,'zone':zone,'precision':'second'}


def date_interval(first,last,zone):
    # Inclusive calendar dates become next local midnight, not fixed +24h UTC.
    a=date.fromisoformat(first);b=date.fromisoformat(last)
    if a>b:raise ValueError('DATE_ORDER')
    lo=instant(a.isoformat()+'T00:00:00',zone)['utc_tick']
    hi=instant((b+timedelta(days=1)).isoformat()+'T00:00:00',zone)['utc_tick']
    return {'start':lo,'end':hi,'bounds':'[)','original_start_date':first,'original_end_date_inclusive':last,'zone':zone}


def closed_ticks(start,end,declared_resolution):
    if declared_resolution!='second' or type(start) is not int or type(end) is not int or start>end:
        raise TimeUnjudged('UNDECLARED_OR_INVALID_DISCRETE_DOMAIN')
    return start,end+1


def fact_fields(kind,*,start=None,end=None,zone=None,fold=None):
    """Public typed input to canonical half-open seconds; preserve original in manifest.
    Explicit None bounds require kind='unbounded'; missing interval bounds are unknown.
    No target interpretation is inferred from text.
    """
    if kind=='unknown':return {'time_kind':'unknown','start':0,'end':1}
    if kind=='timeless':return {'time_kind':'timeless','start':0,'end':1}
    if kind=='instant':
        t=instant(start,zone,fold)
        if t['time_status']!='KNOWN':raise TimeUnjudged('UNKNOWN_TARGET_TIME')
        return {'time_kind':'interval','start':t['utc_tick'],'end':t['utc_tick']+1}
    if kind=='calendar_date':
        if zone is None:raise TimeUnjudged('MISSING_TIMEZONE')
        v=date_interval(start,end or start,zone)
        return {'time_kind':'interval','start':v['start'],'end':v['end']}
    if kind not in ('interval','unbounded'):raise TimeUnjudged('UNAUTHORIZED_TIME_KIND')
    if kind=='interval' and (start is None or end is None):raise TimeUnjudged('MISSING_INTERVAL_BOUND_NOT_INFINITY')
    if any(x is not None and type(x) is not int for x in (start,end)):raise TimeUnjudged('UTC_SECOND_BOUND_REQUIRED')
    if start is not None and end is not None and start>=end:raise TimeUnjudged('HALF_OPEN_INTERVAL')
    return {'time_kind':'interval','start':start,'end':end}
