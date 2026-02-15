from pydantic import BaseModel
from datetime import datetime
from typing import List, Optional

class UserCreate(BaseModel):
    email: str
    password: str

class UserOut(BaseModel):
    id: int
    email: str
    class Config: from_attributes = True

class RoomCreate(BaseModel):
    name: str
    desc: str

class RoomOut(RoomCreate):
    id: int
    class Config: from_attributes = True

class BookingCreate(BaseModel):
    room_id: int
    start_time: datetime
    end_time: datetime
