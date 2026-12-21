"""Remote MCP server. Run with: python -m app.mcp_server
Each tool reads the bearer token from the MCP HTTP request and scopes data to that user."""
import os, sys
from datetime import datetime, timezone
from mcp.server.fastmcp import FastMCP, Context
from jose import jwt, JWTError
from sqlalchemy.orm import Session
from .db import SessionLocal
from .models import User, Restaurant, Dish, CartItem, Order, Confirmation
from .main import safe_dish, cart_rows, cart_total, fingerprint, order_out, dish_out

mcp=FastMCP('Twiggy Genie',host='0.0.0.0',port=int(os.getenv('MCP_PORT','8001')),stateless_http=True)
SECRET=os.getenv('SECRET_KEY','development-only-change-me')
def user_from_ctx(ctx:Context,db:Session):
    req=ctx.request_context.request
    headers=getattr(req,'headers',{}) or {}
    auth=headers.get('authorization') or headers.get('Authorization')
    if not auth or not auth.lower().startswith('bearer '): raise ValueError('Bearer token required')
    try: uid=int(jwt.decode(auth.split(' ',1)[1],SECRET,algorithms=['HS256'])['sub'])
    except (JWTError,ValueError,KeyError): raise ValueError('Invalid or expired bearer token')
    u=db.get(User,uid)
    if not u: raise ValueError('Unknown user')
    return u

@mcp.tool()
def search_restaurants(ctx:Context, city:str='', cuisine:str='', vegetarian:bool=False, max_price:int=0, min_rating:float=0, max_eta_minutes:int=0)->dict:
    """Search restaurants for the authenticated user. ETA is prep time plus a 12-minute travel estimate."""
    with SessionLocal() as db:
        u=user_from_ctx(ctx,db); city=city or u.city; out=[]
        for r in db.query(Restaurant).filter(Restaurant.city.ilike(city)).all():
            if cuisine and cuisine.lower() not in r.cuisine.lower(): continue
            if min_rating and r.rating<min_rating: continue
            ds=[d for d in db.query(Dish).filter_by(restaurant_id=r.id).all() if safe_dish(u,d) and (not vegetarian or d.veg_type=='veg') and (not max_price or d.price<=max_price)]
            eta=min([d.prep_minutes for d in ds],default=15)+12
            if max_price and not ds or max_eta_minutes and eta>max_eta_minutes: continue
            out.append({'id':r.id,'name':r.name,'cuisine':r.cuisine,'rating':r.rating,'is_open':r.is_open,'eta_minutes':eta})
        return {'restaurants':out}

@mcp.tool()
def get_menu(ctx:Context, restaurant_id:str)->dict:
    """Get only dishes compatible with the authenticated user's dietary and allergen profile."""
    with SessionLocal() as db:
        u=user_from_ctx(ctx,db); r=db.get(Restaurant,restaurant_id)
        if not r: return {'error':'Restaurant not found'}
        return {'restaurant':{'id':r.id,'name':r.name,'is_open':r.is_open},'dishes':[dish_out(d) for d in db.query(Dish).filter_by(restaurant_id=r.id).all() if safe_dish(u,d)]}


@mcp.tool()
def add_to_cart(ctx: Context, dish_id: str, quantity: int = 1) -> dict:
    """Add a safe dish while enforcing the user's budget."""
    if quantity < 1 or quantity > 20:
        return {'error': 'Quantity must be between 1 and 20'}

    with SessionLocal() as db:
        u = user_from_ctx(ctx, db)
        d = db.get(Dish, dish_id)

        if not d:
            return {'error': 'Dish not found'}

        r = db.get(Restaurant, d.restaurant_id)

        if not r.is_open:
            return {'error': 'Restaurant is closed'}

        if r.city.lower() != u.city.lower():
            return {'error': 'Restaurant is outside your city'}

        if not safe_dish(u, d):
            return {'error': 'Dish violates diet or allergen profile'}

        rows = cart_rows(db, u)
        current_total = cart_total(rows)
        new_total = current_total + (d.price * quantity)

        if new_total > u.budget:
            return {
                'error': 'Adding this item exceeds your budget',
                'current_total': current_total,
                'item_cost': d.price * quantity,
                'budget': u.budget
            }

        row = db.query(CartItem).filter_by(
            user_id=u.id, dish_id=d.id
        ).first()

        if row:
            row.quantity += quantity
        else:
            db.add(CartItem(
                user_id=u.id,
                dish_id=d.id,
                quantity=quantity
            ))

        db.commit()
        rows = cart_rows(db, u)

        return {
            'items': rows,
            'subtotal': cart_total(rows),
            'budget': u.budget,
            'within_budget': True
        }

@mcp.tool()
def view_cart(ctx:Context)->dict:
    """View the authenticated user's cart."""
    with SessionLocal() as db:
        u=user_from_ctx(ctx,db); rows=cart_rows(db,u); total=cart_total(rows)
        return {'items':rows,'subtotal':total,'budget':u.budget,'within_budget':total<=u.budget}

@mcp.tool()
def preview_order(ctx:Context)->dict:
    """Validate cart and create a one-use confirmation id valid for ten minutes. This does not place the order."""
    with SessionLocal() as db:
        u=user_from_ctx(ctx,db); rows=cart_rows(db,u)
        if not rows: return {'error':'Cart is empty'}
        for x in rows:
            d=db.get(Dish,x['dish_id']);r=db.get(Restaurant,d.restaurant_id)
            if not safe_dish(u,d): return {'error':'Unsafe dish in cart'}
            if not r.is_open: return {'error':f'{r.name} is closed'}
        total=cart_total(rows)
        if total>2000: return {'error':'Orders above ₹2,000 require additional approval'}
        if total>u.budget: return {'error':'Cart exceeds user budget'}
        import uuid
        cid=uuid.uuid4().hex
        db.add(Confirmation(id=cid,user_id=u.id,cart_fingerprint=fingerprint(rows),expires_at=datetime.now(timezone.utc).replace(tzinfo=None)+__import__('datetime').timedelta(minutes=10),used=False));db.commit()
        return {'confirmation_id':cid,'expires_in_seconds':600,'items':rows,'total':total,'requires_user_confirmation':True}

@mcp.tool()
def place_order(ctx:Context, confirmation_id:str)->dict:
    """Place an order only with a valid, unexpired, unused preview confirmation id belonging to this user."""
    with SessionLocal() as db:
        u=user_from_ctx(ctx,db); c=db.get(Confirmation,confirmation_id)
        if not c or c.user_id!=u.id or c.used: return {'error':'Invalid, used or foreign confirmation id'}
        exp=c.expires_at.replace(tzinfo=timezone.utc) if c.expires_at.tzinfo is None else c.expires_at
        if exp<datetime.now(timezone.utc): return {'error':'Confirmation expired'}
        rows=cart_rows(db,u)
        if not rows or fingerprint(rows)!=c.cart_fingerprint: return {'error':'Cart changed; preview again'}
        for x in rows:
            d=db.get(Dish,x['dish_id']);r=db.get(Restaurant,d.restaurant_id)
            if not safe_dish(u,d) or not r.is_open: return {'error':'Cart no longer passes safety checks'}
        total=cart_total(rows)
        if total>2000 or total>u.budget: return {'error':'Budget limit exceeded'}
        o=Order(user_id=u.id,status='PLACED',total=total,items=rows);db.add(o);c.used=True;db.query(CartItem).filter_by(user_id=u.id).delete();db.commit();db.refresh(o)
        return order_out(o)

@mcp.tool()
def track_order(ctx:Context, order_id:int)->dict:
    """Track an order owned by the authenticated user."""
    with SessionLocal() as db:
        u=user_from_ctx(ctx,db);o=db.query(Order).filter_by(id=order_id,user_id=u.id).first()
        return order_out(o) if o else {'error':'Order not found'}

@mcp.tool()
def cancel_order(ctx:Context, order_id:int)->dict:
    """Cancel an owned order only while it is PLACED or ACCEPTED."""
    with SessionLocal() as db:
        u=user_from_ctx(ctx,db);o=db.query(Order).filter_by(id=order_id,user_id=u.id).first()
        if not o: return {'error':'Order not found'}
        if o.status not in ('PLACED','ACCEPTED'): return {'error':'Order can no longer be cancelled'}
        o.status='CANCELLED';db.commit();return order_out(o)

if __name__=='__main__':
    mcp.run(transport='streamable-http')
