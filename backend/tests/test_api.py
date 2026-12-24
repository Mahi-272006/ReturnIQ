import os
os.environ['DATABASE_URL'] = 'sqlite:///test.db'  # keeps test data out of PostgreSQL

from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)
SAMPLE = {'age': 28, 'is_male': 0, 'premier': 0, 'shipping_country': 'Country_G',
          'product_type': 'productType_B', 'brand': 'Brand_K', 'price': 30, 'discount': 15}

def test_predict():
    r = client.post('/api/v1/predict', json=SAMPLE)
    assert r.status_code == 200
    body = r.json()
    assert 0 <= body['probability'] <= 1
    assert body['risk'] in ['low', 'medium', 'high']
    assert len(body['factors']) == 5

def test_missing_details_still_predicts():
    assert client.post('/api/v1/predict', json={}).status_code == 200

def test_bad_input_is_rejected():
    assert client.post('/api/v1/predict', json={'age': 'abc'}).status_code == 422

def test_pages_have_data():
    for url in ['/api/v1/dashboard/overview', '/api/v1/analytics/products',
                '/api/v1/returns/reasons', '/api/v1/analytics/financial-impact']:
        assert client.get(url).status_code == 200, url