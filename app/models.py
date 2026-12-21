from sqlalchemy import String, Integer, Float, Boolean, ForeignKey, Text, DateTime, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship
from datetime import datetime, timezone
from .db import Base

class User(Base):
    __tablename__='users'
    id: Mapped[int]=mapped_column(primary_key=True)
    email: Mapped[str|None]=mapped_column(String, unique=True, nullable=True)
    password_hash: Mapped[str|None]=mapped_column(String, nullable=True)
    city: Mapped[str]=mapped_column(String, default='Bengaluru')
    diet: Mapped[str]=mapped_column(String, default='veg')
    allergens: Mapped[list]=mapped_column(JSON, default=list)
    budget: Mapped[int]=mapped_column(Integer, default=500)
    address: Mapped[str]=mapped_column(String, default='')

class Restaurant(Base):
    __tablename__='restaurants'
    id: Mapped[str]=mapped_column(String, primary_key=True)
    name: Mapped[str]=mapped_column(String)
    city: Mapped[str]=mapped_column(String,index=True)
    cuisine: Mapped[str]=mapped_column(String)
    description: Mapped[str]=mapped_column(Text, default='')
    lat: Mapped[float]=mapped_column(Float, default=0)
    lng: Mapped[float]=mapped_column(Float, default=0)
    rating: Mapped[float]=mapped_column(Float, default=0)
    open_hours: Mapped[str]=mapped_column(String, default='')
    is_open: Mapped[bool]=mapped_column(Boolean, default=True)
    price_band: Mapped[int]=mapped_column(Integer, default=2)

class Dish(Base):
    __tablename__='dishes'
    id: Mapped[str]=mapped_column(String, primary_key=True)
    restaurant_id: Mapped[str]=mapped_column(ForeignKey('restaurants.id'),index=True)
    name: Mapped[str]=mapped_column(String)
    veg_type: Mapped[str]=mapped_column(String,index=True)
    jain_friendly: Mapped[bool]=mapped_column(Boolean,default=False)
    spice_level: Mapped[int]=mapped_column(Integer,default=1)
    allergens: Mapped[list]=mapped_column(JSON,default=list)
    price: Mapped[int]=mapped_column(Integer)
    prep_minutes: Mapped[int]=mapped_column(Integer,default=15)
    rating: Mapped[float]=mapped_column(Float,default=0)

class CartItem(Base):
    __tablename__='cart_items'
    id: Mapped[int]=mapped_column(primary_key=True)
    user_id: Mapped[int]=mapped_column(ForeignKey('users.id'),index=True)
    dish_id: Mapped[str]=mapped_column(ForeignKey('dishes.id'))
    quantity: Mapped[int]=mapped_column(Integer,default=1)

class Order(Base):
    __tablename__='orders'
    id: Mapped[int]=mapped_column(primary_key=True)
    user_id: Mapped[int]=mapped_column(ForeignKey('users.id'),index=True)
    status: Mapped[str]=mapped_column(String,default='PLACED')
    total: Mapped[int]=mapped_column(Integer)
    items: Mapped[list]=mapped_column(JSON)
    created_at: Mapped[datetime]=mapped_column(DateTime,default=lambda:datetime.now(timezone.utc))

class Confirmation(Base):
    __tablename__='confirmations'
    id: Mapped[str]=mapped_column(String,primary_key=True)
    user_id: Mapped[int]=mapped_column(ForeignKey('users.id'),index=True)
    cart_fingerprint: Mapped[str]=mapped_column(String)
    expires_at: Mapped[datetime]=mapped_column(DateTime)
    used: Mapped[bool]=mapped_column(Boolean,default=False)
