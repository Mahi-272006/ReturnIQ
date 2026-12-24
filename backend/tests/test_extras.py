
import os
os.environ['DATABASE_URL'] = 'sqlite:///test.db'
os.environ['ADMIN_KEY'] = ''

from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)
CSV = {'Content-Type': 'text/csv'}

def test_batch():
    r = client.post('/api/v1/predict/batch', headers=CSV, content='age,price\n28,30\nabc,30\n')
    assert r.status_code == 200
    assert r.json()[0]['probability'] is not None
    assert r.json()[1]['risk'] == 'invalid row'

def test_batch_needs_key_when_set(monkeypatch):
    monkeypatch.setenv('ADMIN_KEY', 'secret')
    r = client.post('/api/v1/predict/batch', headers=CSV, content='age\n28\n')
    assert r.status_code == 401

def test_operations_data():
    assert client.get('/api/v1/monitoring').status_code == 200
    assert client.get('/api/v1/analytics/anomalies').status_code == 200
