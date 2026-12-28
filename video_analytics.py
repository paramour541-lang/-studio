"""Validation and aggregation of factual platform-export metrics only."""
from __future__ import annotations
import hashlib
from datetime import datetime, timezone
from typing import Any

NUMERIC_FIELDS = {
    'views': int, 'reach': int, 'average_watch_seconds': float,
    'completion_rate_pct': float, 'likes': int, 'comments': int,
    'shares': int, 'saves': int, 'profile_visits': int,
    'link_clicks': int, 'orders': int, 'revenue': float,
}
REQUIRED = ('platform', 'post_id', 'post_url', 'measured_at', 'source_type')
ALLOWED_SOURCES = {'platform_export', 'platform_api'}


def _number(value: Any, converter, field: str):
    if value is None or value == '':
        return None
    try:
        result = converter(value)
    except (TypeError, ValueError):
        raise ValueError(f'{field} must be a numeric value from platform analytics')
    if result < 0:
        raise ValueError(f'{field} cannot be negative')
    if field == 'completion_rate_pct' and result > 100:
        raise ValueError('completion_rate_pct must be between 0 and 100')
    return result


def normalize_rows(rows: list[dict], source_file: str | None = None) -> list[dict]:
    if not isinstance(rows, list) or not rows:
        raise ValueError('Provide at least one row exported from a platform analytics report')
    normalized=[]
    for index, row in enumerate(rows, 1):
        if not isinstance(row, dict):
            raise ValueError(f'Row {index} must be an object')
        missing=[key for key in REQUIRED if not row.get(key)]
        if missing:
            raise ValueError(f'Row {index} is missing required fields: {", ".join(missing)}')
        if row['source_type'] not in ALLOWED_SOURCES:
            raise ValueError(f'Row {index}: source_type must be platform_export or platform_api')
        try:
            measured=datetime.fromisoformat(str(row['measured_at']).replace('Z','+00:00'))
        except ValueError:
            raise ValueError(f'Row {index}: measured_at must be an ISO date/time')
        if measured.tzinfo is None:
            raise ValueError(f'Row {index}: measured_at must include a timezone')
        item={
            'platform': str(row['platform']).strip(),
            'post_id': str(row['post_id']).strip(),
            'post_url': str(row['post_url']).strip(),
            'published_at': row.get('published_at') or None,
            'measured_at': measured.astimezone(timezone.utc).isoformat(),
            'source_type': row['source_type'],
            'source_file': source_file or row.get('source_file'),
            'portrait_id': row.get('portrait_id') or None,
            'pain_code': row.get('pain_code') or None,
            'product_id': row.get('product_id') or None,
            'strategy_id': row.get('strategy_id') or None,
            'creative_version': row.get('creative_version') or None,
            'currency': row.get('currency') or None,
            'attribution_window_days': _number(row.get('attribution_window_days'), int, 'attribution_window_days'),
            'raw_metrics': row.get('raw_metrics') if isinstance(row.get('raw_metrics'), dict) else {},
        }
        if not item['platform'] or not item['post_id'] or not item['post_url'].startswith(('https://','http://')):
            raise ValueError(f'Row {index}: platform, post_id and a valid post_url are required')
        for field, converter in NUMERIC_FIELDS.items():
            item[field]=_number(row.get(field), converter, field)
        stable='|'.join([item['platform'],item['post_id'],item['measured_at'],item['source_type']])
        item['id']=hashlib.sha256(stable.encode()).hexdigest()
        normalized.append(item)
    return normalized


def summarize(rows: list[dict]) -> dict:
    """Return descriptive aggregates; never infer causal effects or fill missing metrics."""
    if not rows:
        return {'records':0,'groups':[],'note':'No imported platform metrics yet.'}
    groups={}
    for row in rows:
        key=(row.get('platform'),row.get('product_id'),row.get('strategy_id'),row.get('creative_version'))
        groups.setdefault(key,[]).append(row)
    result=[]
    for (platform,product_id,strategy_id,version), items in groups.items():
        agg={'platform':platform,'product_id':product_id,'strategy_id':strategy_id,'creative_version':version,'records':len(items)}
        for field in ('views','reach','likes','comments','shares','saves','profile_visits','link_clicks','orders','revenue'):
            vals=[r[field] for r in items if r.get(field) is not None]
            agg[field+'_sum']=sum(vals) if vals else None
        for field in ('average_watch_seconds','completion_rate_pct'):
            vals=[r[field] for r in items if r.get(field) is not None]
            agg[field+'_mean']=round(sum(vals)/len(vals),3) if vals else None
        result.append(agg)
    return {'records':len(rows),'groups':result,'note':'Aggregates are descriptive. Compare only similar platforms, publication windows, objectives and formats; correlation is not proof of causation.'}


def validate_change_proposal(payload: dict) -> dict:
    required=('title','evidence_summary','proposed_change','expected_effect','validation_plan')
    if not isinstance(payload,dict):
        raise ValueError('Proposal must be an object')
    missing=[k for k in required if not str(payload.get(k,'')).strip()]
    if missing:
        raise ValueError('Missing proposal fields: '+', '.join(missing))
    ids=payload.get('metric_record_ids',[])
    if not isinstance(ids,list) or any(not isinstance(x,str) for x in ids):
        raise ValueError('metric_record_ids must be a list of IDs')
    return {k:payload[k] for k in required} | {
        'metric_record_ids':ids,
        'status':'pending_user_approval',
        'created_at':datetime.now(timezone.utc).isoformat(),
    }
