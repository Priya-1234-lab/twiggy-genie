from fastapi.testclient import TestClient
from app.main import app
client=TestClient(app)
def get_token():
    r=client.post('/api/eval/token',json={'diet':'veg','allergens':['peanut'],'city':'Bengaluru','budget':500})
    assert r.status_code==200
    return r.json()['token']
def test_eval_token_contract():
    assert get_token()
def test_auth_required():
    assert client.get('/api/cart').status_code==401
def test_profile_and_restaurants():
    t=get_token();h={'Authorization':'Bearer '+t}
    assert client.get('/api/profile',headers=h).status_code==200
    assert client.get('/api/restaurants',headers=h).status_code==200
def test_preview_requires_cart():
    t=get_token();h={'Authorization':'Bearer '+t}
    assert client.post('/api/orders/preview',headers=h).status_code==400
