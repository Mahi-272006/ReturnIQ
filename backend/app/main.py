from pathlib import Path
import json, joblib, numpy as np, pandas as pd, xgboost as xgb
from fastapi import FastAPI
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.database import engine, Prediction

# Load the saved model files once, when the server starts
ART = Path(__file__).resolve().parents[2] / 'ml' / 'artifacts'
p = joblib.load(ART / 'preprocessor.joblib')
prep, cols = p['prep'], p['num'] + p['cat']
model = xgb.XGBClassifier()
model.load_model(ART / 'xgb_tuned.json')
config = json.loads((ART / 'model_config.json').read_text())
labels = joblib.load(ART / 'feature_labels.joblib')

# Past return history of customers and variants
history = pd.read_parquet(ART / 'history.parquet')
prior = history['isReturned'].mean()
stats = {key: history.groupby(key)['isReturned'].agg(['sum', 'count'])
         for key in ['hash(customerId)', 'hash(variantID)']}

# Data for product analytics
events = pd.read_parquet(ART / 'fit.parquet',
    columns=['hash(variantID)', 'productType', 'brandDesc', 'isReturned'])
events['variant'] = events['hash(variantID)'].astype(str)


def past(key, value):
    table = stats[key]
    if value is None or int(value) not in table.index:
        s, n = 0, 0
    else:
        s, n = table.loc[int(value)]
    return n, (s + 10 * prior) / (n + 10)


class Purchase(BaseModel):
    customer_id: str | None = None
    variant_id: str | None = None
    age: int | None = None
    is_male: int | None = None
    premier: int | None = None
    shipping_country: str | None = None
    product_type: str | None = None
    brand: str | None = None
    price: float | None = None
    discount: float | None = None


app = FastAPI(title='ReturnIQ')


@app.post('/api/v1/predict')
def predict(x: Purchase):
    c_n, c_rate = past('hash(customerId)', x.customer_id)
    v_n, v_rate = past('hash(variantID)', x.variant_id)
    row = {'age': x.age, 'isMale': x.is_male, 'premier': x.premier,
           'shippingCountry': x.shipping_country, 'productType': x.product_type,
           'brandDesc': x.brand, 'avgGbpPrice': x.price, 'avgDiscountValue': x.discount,
           'has_customer': int(x.is_male is not None),
           'has_product': int(x.product_type is not None),
           'customer_past_count': c_n, 'customer_past_rate': c_rate,
           'variant_past_count': v_n, 'variant_past_rate': v_rate}
    df = pd.DataFrame([{k: np.nan if v is None else v for k, v in row.items()}])
    X = prep.transform(df[cols])
    prob = float(model.predict_proba(X)[0, 1])

    # SHAP values, with one-hot columns added back together
    contribs = model.get_booster().predict(
        xgb.DMatrix(X), pred_contribs=True,
        iteration_range=(0, model.best_iteration + 1))[0][:-1]
    totals = {}
    for name, value in zip(prep.get_feature_names_out(), contribs):
        col = (name[5:] if name.startswith('num__')
               else next(c for c in p['cat'] if name.startswith(f'cat__{c}_')))
        totals[col] = totals.get(col, 0) + float(value)
    top = sorted(totals.items(), key=lambda t: -abs(t[1]))[:5]

    risk = ('low' if prob < config['low_below']
            else 'high' if prob >= config['high_from'] else 'medium')
    result = {'probability': round(prob, 4), 'risk': risk,
              'factors': [{'factor': labels.get(f, f),
                           'direction': 'increases risk' if v > 0 else 'decreases risk',
                           'strength': round(abs(v), 3)} for f, v in top]}

    with Session(engine) as db:
        db.add(Prediction(inputs=x.model_dump(), **result))
        db.commit()
    return result


@app.get('/api/v1/predictions')
def list_predictions():
    with Session(engine) as db:
        rows = db.scalars(select(Prediction).order_by(Prediction.id.desc()).limit(20))
        return [{'id': r.id, 'created_at': r.created_at, 'probability': r.probability,
                 'risk': r.risk, 'inputs': r.inputs} for r in rows]


@app.get('/api/v1/dashboard/overview')
def overview():
    with Session(engine) as db:
        rows = db.scalars(select(Prediction).order_by(Prediction.id.desc())).all()
        return {
            'total': len(rows),
            'average': sum(r.probability for r in rows) / len(rows) if rows else 0,
            'risk': {k: sum(r.risk == k for r in rows) for k in ['low', 'medium', 'high']},
            'recent': [{'id': r.id, 'probability': r.probability, 'risk': r.risk}
                       for r in rows[:10]]}


@app.get('/api/v1/analytics/products')
def product_analytics(by: str = 'productType'):
    if by not in ['productType', 'brandDesc', 'variant']:
        by = 'productType'
    g = events.groupby(by)['isReturned'].agg(['count', 'mean'])
    g = g[g['count'] >= 30]
    n, rate, z = g['count'], g['mean'], 1.96
    g['lower'] = ((rate + z*z/(2*n) - z*np.sqrt(rate*(1-rate)/n + z*z/(4*n*n)))
                  / (1 + z*z/n))
    overall = float(events['isReturned'].mean())
    top = g.sort_values('lower', ascending=False).head(15)
    return {'overall': overall, 'rows': [
        {'name': str(i), 'sales': int(r['count']), 'rate': float(r['mean']),
         'flag': bool(r['lower'] > overall)} for i, r in top.iterrows()]}


@app.get('/api/v1/returns/reasons')
def return_reasons():
    share = pd.read_csv(ART / 'reasons_by_type.csv', index_col=0)
    return {str(t): [{'code': c, 'share': round(float(v) * 100, 1)}
                     for c, v in row.items()]
            for t, row in share.iterrows()}
@app.get('/api/v1/analytics/financial-impact')
def financial_impact():
    share = pd.read_csv(ART / 'reasons_by_type.csv', index_col=0)
    overall = float(events['isReturned'].mean())
    g = events.groupby('productType')['isReturned'].agg(['count', 'sum', 'mean'])
    z = 1.96
    rows = []
    for name, r in g.iterrows():
        n, rate = r['count'], r['mean']
        lower = ((rate + z*z/(2*n) - z*np.sqrt(rate*(1-rate)/n + z*z/(4*n*n)))
                 / (1 + z*z/n))
        if n >= 30 and lower > overall:
            code = str(share.loc[name].idxmax()) if name in share.index else 'unknown'
            rows.append({'name': str(name), 'rate': float(rate),
                         'excess': int(r['sum'] - overall * n), 'code': code})
    rows.sort(key=lambda x: -x['excess'])
    return {'purchases': int(len(events)), 'returns': int(events['isReturned'].sum()),
            'overall': overall, 'rows': rows}

@app.get('/api/v1/explainability/global')
def global_importance():
    s = pd.read_csv(ART / 'shap_importance.csv', index_col=0).iloc[:, 0]
    return [{'feature': labels.get(f, f), 'impact': round(float(v), 3)}
            for f, v in s.sort_values(ascending=False).items()]


@app.get('/api/v1/examples')
def examples():
    result = {}
    for name, key in [('customer_id', 'hash(customerId)'), ('variant_id', 'hash(variantID)')]:
        result[name] = str(stats[key]['count'].idxmax())
    return result


@app.get('/api/v1/analytics/regions')
def regions():
    df = pd.read_parquet(ART / 'fit.parquet', columns=['shippingCountry', 'isReturned'])
    g = df.groupby('shippingCountry')['isReturned'].agg(['count', 'mean'])
    return [{'country': str(i), 'sales': int(r['count']), 'rate': round(float(r['mean']) * 100, 1)}
            for i, r in g.iterrows()]


from app.extras import build_router
app.include_router(build_router(predict, Purchase))
