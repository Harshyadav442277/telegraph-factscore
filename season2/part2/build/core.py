"""Shared-core rows: the last 170 rows of each training file. The specialised runs use the remainder (spec.jsonl)."""
from common import *
I = ['WEATHER_FORECAST_VERIFY', 'EVENT_OUTCOME_RESOLUTION', 'ENTITY_EXTRACTION', 'SEMANTIC_SIMILARITY', 'RETURN_POLICY_VERIFY', 'FARE_RULE_VERIFY', 'CARRIER_SERVICEABILITY', 'SHIP_RATE_ETA', 'VULNERABILITY_TRIAGE', 'COMMERCE_PURCHASE_VERIFY', 'TRAVEL_DISRUPTION', 'SLA_COMPLIANCE', 'SENSOR_TELEMETRY_VERIFY', 'CODE_GENERATION', 'CODE_PATCH_VERIFY']
if __name__ == '__main__':
    r = random.Random(4); out = []
    for i in I: x = open(OUT / i / 'train.jsonl', encoding='utf-8').read().splitlines(True); out += x[-170:]; (OUT / i / 'spec.jsonl').write_text(''.join(x[:-170]), encoding='utf-8')
    r.shuffle(out); (OUT / 'CORE').mkdir(exist_ok=True); (OUT / 'CORE/train.jsonl').write_text(''.join(out), encoding='utf-8'); print(len(out))
