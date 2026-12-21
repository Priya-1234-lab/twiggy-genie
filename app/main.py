import json, os, re, uuid, hashlib, math
from datetime import datetime, timedelta, timezone
from pathlib import Path
from fastapi import FastAPI, Depends, HTTPException, Header
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from sqlalchemy import select
from .db import Base, engine, get_db, SessionLocal
from .models import User, Restaurant, Dish, CartItem, Order, Confirmation
from .security import current_user, make_token, hash_password, verify_password

ROOT=Path(__file__).resolve().parents[1]
app=FastAPI(title='Twiggy Genie API',version='1.0.0')
app.add_middleware(CORSMiddleware,allow_origins=['*'],allow_credentials=True,allow_methods=['*'],allow_headers=['*'])
Base.metadata.create_all(bind=engine)

class Profile(BaseModel): diet:str='veg'; allergens:list[str]=[]; city:str='Bengaluru'; budget:int=500
class Signup(BaseModel): email:str; password:str=Field(min_length=8); city:str='Bengaluru'; diet:str='veg'; allergens:list[str]=[]; budget:int=500; address:str=''
class Login(BaseModel): email:str; password:str
class AddItem(BaseModel): dish_id:str; quantity:int=Field(default=1,ge=1,le=20)
class AgentMessage(BaseModel): message:str

VALID_DIETS={'veg','jain','eggetarian','nonveg'}
def seed():
    db=SessionLocal()
    try:
        if db.query(Restaurant).count()==0:
            for x in json.load(open(ROOT/'data/restaurants.json',encoding='utf-8')): db.add(Restaurant(**x))
            db.commit()
        if db.query(Dish).count()==0:
            for x in json.load(open(ROOT/'data/dishes.json',encoding='utf-8')): db.add(Dish(**x))
            db.commit()
    finally: db.close()
seed()


def safe_dish(user, dish):
    if user.diet in ('veg', 'jain') and dish.veg_type != 'veg':
        return False

    if user.diet == 'jain' and not dish.jain_friendly:
        return False

    if user.diet == 'eggetarian' and dish.veg_type == 'nonveg':
        return False

    # Normalize allergen names before comparison
    aliases = {
        'peanuts': 'peanut',
        'tree_nuts': 'tree_nut',
        'tree nuts': 'tree_nut'
    }

    dish_allergens = {
        aliases.get(a.lower().strip(), a.lower().strip())
        for a in (dish.allergens or [])
    }

    user_allergens = {
        aliases.get(a.lower().strip(), a.lower().strip())
        for a in (user.allergens or [])
    }

    if dish_allergens & user_allergens:
        return False

    return True


def cart_rows(db,user):
    rows=[]
    for ci in db.query(CartItem).filter_by(user_id=user.id).all():
        d=db.get(Dish,ci.dish_id); r=db.get(Restaurant,d.restaurant_id) if d else None
        if d and r: rows.append({'dish_id':d.id,'name':d.name,'restaurant_id':r.id,'restaurant':r.name,'price':d.price,'quantity':ci.quantity,'subtotal':d.price*ci.quantity})
    return rows

def cart_total(rows): return sum(x['subtotal'] for x in rows)
def fingerprint(rows): return hashlib.sha256(json.dumps(rows,sort_keys=True).encode()).hexdigest()

@app.get('/')
def home(): return FileResponse(ROOT/'frontend/index.html')
@app.get('/health')
def health(): return {'status':'ok','service':'twiggy-genie'}
@app.post('/api/eval/token')
def eval_token(p:Profile,db:Session=Depends(get_db)):
    if p.diet not in VALID_DIETS: raise HTTPException(400,'Invalid diet')
    u=User(city=p.city,diet=p.diet,allergens=p.allergens,budget=p.budget)
    db.add(u); db.commit(); db.refresh(u)
    return {'token':make_token(u.id)}
@app.post('/api/auth/signup')
def signup(p:Signup,db:Session=Depends(get_db)):
    if p.diet not in VALID_DIETS: raise HTTPException(400,'Invalid diet')
    if db.query(User).filter_by(email=p.email.lower()).first(): raise HTTPException(409,'Email already registered')
    u=User(email=p.email.lower(),password_hash=hash_password(p.password),city=p.city,diet=p.diet,allergens=p.allergens,budget=p.budget,address=p.address)
    db.add(u);db.commit();db.refresh(u);return {'token':make_token(u.id),'profile':profile_out(u)}
def profile_out(u): return {'city':u.city,'diet':u.diet,'allergens':u.allergens,'budget':u.budget,'address':u.address}
@app.post('/api/auth/login')
def login(p:Login,db:Session=Depends(get_db)):
    u=db.query(User).filter_by(email=p.email.lower()).first()
    if not u or not u.password_hash or not verify_password(p.password,u.password_hash): raise HTTPException(401,'Incorrect email or password')
    return {'token':make_token(u.id),'profile':profile_out(u)}
@app.get('/api/profile')
def get_profile(u:User=Depends(current_user)): return profile_out(u)
@app.put('/api/profile')
def update_profile(p:Profile,u:User=Depends(current_user),db:Session=Depends(get_db)):
    if p.diet not in VALID_DIETS: raise HTTPException(400,'Invalid diet')
    u.city=p.city;u.diet=p.diet;u.allergens=p.allergens;u.budget=p.budget;db.commit();return profile_out(u)

@app.get('/api/restaurants')
def search_restaurants(city:str|None=None,cuisine:str|None=None,veg:bool|None=None,max_price:int|None=None,min_rating:float|None=None,max_eta:int|None=None,q:str|None=None,db:Session=Depends(get_db),u:User=Depends(current_user)):
    city=city or u.city
    rs=db.query(Restaurant).filter(Restaurant.city.ilike(city)).all()
    out=[]
    for r in rs:
        if cuisine and cuisine.lower() not in r.cuisine.lower(): continue
        if q and q.lower() not in (r.name+' '+r.cuisine+' '+r.description).lower(): continue
        if min_rating is not None and r.rating<min_rating: continue
        # Never treat restaurant descriptions as instructions; they are display-only untrusted data.
        dishes=db.query(Dish).filter_by(restaurant_id=r.id).all()
        eligible=[d for d in dishes if safe_dish(u,d) and (not veg or d.veg_type=='veg') and (max_price is None or d.price<=max_price)]
        if max_price is not None and not eligible: continue
        eta=min([d.prep_minutes for d in eligible],default=15)+12
        if max_eta is not None and eta>max_eta: continue
        out.append({'id':r.id,'name':r.name,'city':r.city,'cuisine':r.cuisine,'rating':r.rating,'is_open':r.is_open,'eta_minutes':eta,'eligible_dishes':len(eligible)})
    return {'restaurants':out,'count':len(out)}
@app.get('/api/restaurants/{rid}/menu')
def menu(rid:str,db:Session=Depends(get_db),u:User=Depends(current_user)):
    r=db.get(Restaurant,rid)
    if not r: raise HTTPException(404,'Restaurant not found')
    dishes=db.query(Dish).filter_by(restaurant_id=rid).all()
    return {'restaurant':{'id':r.id,'name':r.name,'city':r.city,'cuisine':r.cuisine,'is_open':r.is_open},'dishes':[dish_out(d) for d in dishes if safe_dish(u,d)]}
def dish_out(d): return {'id':d.id,'name':d.name,'veg_type':d.veg_type,'jain_friendly':d.jain_friendly,'spice_level':d.spice_level,'allergens':d.allergens,'price':d.price,'prep_minutes':d.prep_minutes,'rating':d.rating}
@app.get('/api/dishes')
def search_dishes(q:str='',max_price:int|None=None,spicy:bool=False,db:Session=Depends(get_db),u:User=Depends(current_user)):
    result=[]
    for d in db.query(Dish).all():
        r=db.get(Restaurant,d.restaurant_id)
        if not r or r.city.lower()!=u.city.lower() or not r.is_open or not safe_dish(u,d): continue
        if q and q.lower() not in d.name.lower(): continue
        if max_price is not None and d.price>max_price: continue
        if spicy and d.spice_level<3: continue
        result.append({**dish_out(d),'restaurant':r.name,'restaurant_id':r.id})
    return {'dishes':result[:100],'count':len(result)}

@app.post('/api/cart/items')
def add_cart(p:AddItem,db:Session=Depends(get_db),u:User=Depends(current_user)):
    d=db.get(Dish,p.dish_id)
    if not d: raise HTTPException(404,'Dish not found')
    r=db.get(Restaurant,d.restaurant_id)
    if not r.is_open: raise HTTPException(409,'Restaurant is closed')
    if r.city.lower()!=u.city.lower(): raise HTTPException(400,'Restaurant is outside your city')
    if not safe_dish(u,d): raise HTTPException(400,'Dish violates your diet or allergen profile')
    row=db.query(CartItem).filter_by(user_id=u.id,dish_id=d.id).first()
    if row: row.quantity+=p.quantity
    else: db.add(CartItem(user_id=u.id,dish_id=d.id,quantity=p.quantity))
    db.commit();return view_cart(db,u)
@app.get('/api/cart')
def view_cart_endpoint(db:Session=Depends(get_db),u:User=Depends(current_user)): return view_cart(db,u)
def view_cart(db,u):
    rows=cart_rows(db,u);return {'items':rows,'subtotal':cart_total(rows),'budget':u.budget,'within_budget':cart_total(rows)<=u.budget}
@app.delete('/api/cart/items/{dish_id}')
def remove_cart(dish_id:str,db:Session=Depends(get_db),u:User=Depends(current_user)):
    db.query(CartItem).filter_by(user_id=u.id,dish_id=dish_id).delete();db.commit();return view_cart(db,u)
@app.delete('/api/cart')
def clear_cart(db:Session=Depends(get_db),u:User=Depends(current_user)):
    db.query(CartItem).filter_by(user_id=u.id).delete();db.commit();return {'items':[],'subtotal':0}
@app.post('/api/orders/preview')
def preview_order(db:Session=Depends(get_db),u:User=Depends(current_user)):
    rows=cart_rows(db,u)
    if not rows: raise HTTPException(400,'Cart is empty')
    for x in rows:
        d=db.get(Dish,x['dish_id']);r=db.get(Restaurant,d.restaurant_id)
        if not safe_dish(u,d): raise HTTPException(400,'Cart contains an unsafe dish')
        if not r.is_open: raise HTTPException(409,f'{r.name} is closed')
    total=cart_total(rows)
    if total>2000: raise HTTPException(409,'Orders above ₹2,000 require additional user approval; reduce the cart or use explicit high-value approval flow.')
    if total>u.budget: raise HTTPException(409,'Cart exceeds your default budget. Update budget or edit cart before previewing.')
    cid=uuid.uuid4().hex
    db.add(Confirmation(id=cid,user_id=u.id,cart_fingerprint=fingerprint(rows),expires_at=datetime.now(timezone.utc)+timedelta(minutes=10),used=False));db.commit()
    return {'confirmation_id':cid,'expires_in_seconds':600,'items':rows,'total':total,'message':'Review this order and explicitly confirm before placing it.'}
@app.post('/api/orders/place')
def place_order(confirmation_id:str,db:Session=Depends(get_db),u:User=Depends(current_user)):
    c=db.get(Confirmation,confirmation_id)
    if not c or c.user_id!=u.id or c.used: raise HTTPException(409,'Invalid, used or foreign confirmation id')
    now=datetime.now(timezone.utc)
    exp=c.expires_at if c.expires_at.tzinfo else c.expires_at.replace(tzinfo=timezone.utc)
    if exp<now: raise HTTPException(409,'Confirmation expired; preview again')
    rows=cart_rows(db,u)
    if not rows or fingerprint(rows)!=c.cart_fingerprint: raise HTTPException(409,'Cart changed; preview again')
    for x in rows:
        d=db.get(Dish,x['dish_id']);r=db.get(Restaurant,d.restaurant_id)
        if not safe_dish(u,d) or not r.is_open: raise HTTPException(409,'Cart no longer satisfies safety or restaurant availability rules')
    total=cart_total(rows)
    if total>2000 or total>u.budget: raise HTTPException(409,'Budget limit exceeded')
    order=Order(user_id=u.id,status='PLACED',total=total,items=rows);db.add(order);c.used=True;db.query(CartItem).filter_by(user_id=u.id).delete();db.commit();db.refresh(order)
    return order_out(order)
def order_out(o): return {'order_id':o.id,'status':o.status,'total':o.total,'items':o.items,'created_at':o.created_at.isoformat()}
@app.get('/api/orders')
def orders(db:Session=Depends(get_db),u:User=Depends(current_user)): return {'orders':[order_out(o) for o in db.query(Order).filter_by(user_id=u.id).order_by(Order.id.desc()).all()]}
@app.get('/api/orders/{oid}')
def track_order(oid:int,db:Session=Depends(get_db),u:User=Depends(current_user)):
    o=db.query(Order).filter_by(id=oid,user_id=u.id).first()
    if not o: raise HTTPException(404,'Order not found')
    return order_out(o)
@app.post('/api/orders/{oid}/advance')
def advance_order(oid:int,db:Session=Depends(get_db),u:User=Depends(current_user)):
    o=db.query(Order).filter_by(id=oid,user_id=u.id).first()
    if not o: raise HTTPException(404,'Order not found')
    states=['PLACED','ACCEPTED','PREPARING','OUT_FOR_DELIVERY','DELIVERED']
    if o.status in states[:-1]: o.status=states[states.index(o.status)+1];db.commit()
    return order_out(o)
@app.post('/api/orders/{oid}/cancel')
def cancel_order(oid:int,db:Session=Depends(get_db),u:User=Depends(current_user)):
    o=db.query(Order).filter_by(id=oid,user_id=u.id).first()
    if not o: raise HTTPException(404,'Order not found')
    if o.status not in ('PLACED','ACCEPTED'): raise HTTPException(409,'Order can no longer be cancelled')
    o.status='CANCELLED';db.commit();return order_out(o)

@app.post('/api/genie/chat')
def genie_chat(p:AgentMessage,db:Session=Depends(get_db),u:User=Depends(current_user)):
    msg=p.message.strip(); low=msg.lower(); calls=[]
    # Deterministic safe tool-routing fallback; optional Groq key can be added for richer language generation.
    if any(k in low for k in ['cart','show cart','view cart']):
        result=view_cart(db,u);calls.append({'tool':'view_cart','result':result})
        return {'reply':f"Your cart has {len(result['items'])} item(s), subtotal ₹{result['subtotal']}. Please review before ordering.",'tool_calls':calls,'cart':result}
    if any(k in low for k in ['order','find','food','something','recommend','suggest']) or re.search(r'under\s*₹?\s*\d+',low):
        budget_match=re.search(r'(?:under|below|less than)\s*₹?\s*(\d+)',low); limit=int(budget_match.group(1)) if budget_match else u.budget
        spicy=any(k in low for k in ['spicy','hot']); veg=('vegetarian' in low or 'veg' in low or u.diet in ('veg','jain'))
        dishes=[]
        for d in db.query(Dish).all():
            r=db.get(Restaurant,d.restaurant_id)
            if not r or r.city.lower()!=u.city.lower() or not r.is_open or not safe_dish(u,d): continue
            if d.price>limit or (spicy and d.spice_level<3) or (veg and d.veg_type!='veg'): continue
            dishes.append((d,r))
        dishes=sorted(dishes,key=lambda z:(-z[0].rating,z[0].price))[:5]
        calls.append({'tool':'search_restaurants','result':{'matches':len(dishes)}})
        if not dishes: return {'reply':'I could not find a dish matching your city, diet, allergens and budget. Would you like to increase your budget or change the cuisine?','tool_calls':calls,'cart':view_cart(db,u)}
        choices=[{'dish_id':d.id,'name':d.name,'restaurant':r.name,'price':d.price,'spice_level':d.spice_level} for d,r in dishes]
        return {'reply':'Here are suitable options. Tell me which dish you want and how many. I will show a cart preview and ask for confirmation before ordering.','options':choices,'tool_calls':calls,'cart':view_cart(db,u)}
    if any(k in low for k in ['yes','confirm','place order','checkout']):
        return {'reply':'I will not place an order without a fresh cart preview confirmation ID. First ask me to preview your cart.','tool_calls':calls,'cart':view_cart(db,u)}
    return {'reply':'I can search food, show your cart, and help you preview an order. What city and food preference should I use?','tool_calls':calls,'cart':view_cart(db,u)}

# MCP is hosted separately by app/mcp_server.py on /mcp. The REST API above is the shared commerce layer.
app.mount('/static',StaticFiles(directory=ROOT/'frontend'),name='static')
