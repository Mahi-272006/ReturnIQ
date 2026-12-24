
import io, os, re
from pathlib import Path
import numpy as np
import pandas as pd
from fastapi import APIRouter, Body, Header, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.database import engine, Prediction

ART = Path(__file__).resolve().parents[2] / 'ml' / 'artifacts'
BASELINE = 0.553  # return rate in the training data
MAX_ROWS = 500


def build_router(predict, Purchase):
    router = APIRouter(prefix='/api/v1')

    @router.post('/predict/batch')
    def batch(data: bytes = Body(..., media_type='text/csv'),
              x_admin_key: str = Header('')):
        key = os.environ.get('ADMIN_KEY')
        if key and x_admin_key != key:
            raise HTTPException(401, 'Wrong or missing admin key')
        try:
            df = pd.read_csv(io.BytesIO(data), dtype=str)
        except Exception:
            raise HTTPException(400, 'This file is not a readable CSV')
        if not set(df.columns) & set(Purchase.model_fields):
            raise HTTPException(400, 'No recognised column names')
        if len(df) > MAX_ROWS:
            raise HTTPException(400, f'Upload at most {MAX_ROWS} rows')
        results = []
        for i, row in enumerate(df.to_dict('records'), start=1):
            values = {k: v for k, v in row.items() if pd.notna(v)}
            try:
                for name in ['customer_id', 'variant_id']:
                    if name in values and not re.fullmatch(r'-?\d+', values[name]):
                        raise ValueError(name)
                out = predict(Purchase(**values))
                results.append({'row': i, 'probability': out['probability'],
                                'risk': out['risk']})
            except ValueError:
                results.append({'row': i, 'probability': None, 'risk': 'invalid row'})
        return results

    @router.get('/monitoring')
    def monitoring():
        with Session(engine) as db:
            rows = db.scalars(select(Prediction)).all()
        days = {}
        for r in rows:
            days.setdefault(str(r.created_at)[:10], []).append(r.probability)
        average = sum(r.probability for r in rows) / len(rows) if rows else 0
        return {'total': len(rows), 'average': average, 'baseline': BASELINE,
                'drift': len(rows) >= 30 and abs(average - BASELINE) > 0.1,
                'daily': [{'day': d, 'average': round(sum(v) / len(v) * 100, 1)}
                          for d, v in sorted(days.items())]}

    @router.get('/analytics/anomalies')
    def anomalies():
        df = pd.read_parquet(ART / 'fit.parquet',
                             columns=['hash(variantID)', 'productType', 'isReturned'])
        usual = df.groupby('productType')['isReturned'].mean()
        g = df.groupby(['hash(variantID)', 'productType'])['isReturned'].agg(['count', 'mean'])
        g = g[g['count'] >= 30].reset_index()
        p = g['productType'].map(usual)
        g['usual'] = p
        g['z'] = (g['mean'] - p) / np.sqrt(p * (1 - p) / g['count'])
        top = g[g['z'] > 4].sort_values('z', ascending=False).head(15)
        return [{'variant': str(r['hash(variantID)']), 'type': r['productType'],
                 'sales': int(r['count']), 'rate': float(r['mean']),
                 'usual': float(r['usual'])} for r in top.to_dict('records')]

    return router
