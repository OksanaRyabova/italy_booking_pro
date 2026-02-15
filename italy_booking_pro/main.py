from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
import admin  

app = FastAPI()

app.mount("/static", StaticFiles(directory="static"), name="static")

app.include_router(admin.router)

from fastapi import FastAPI, Depends, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from typing import List
import models, schemas, auth, database
from database import engine, get_db

models.Base.metadata.create_all(bind=engine)

app = FastAPI(title="Italy Booking Pro")

@app.post("/register", response_model=schemas.UserOut)
def register(user: schemas.UserCreate, db: Session = Depends(get_db)):
    db_user = db.query(models.User).filter(models.User.email == user.email).first()
    if db_user:
        raise HTTPException(status_code=400, detail="Email уже занят")
    new_user = models.User(email=user.email, hashed_password=auth.hash_password(user.password))
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return new_user

@app.get("/rooms", response_model=List[schemas.RoomOut])
def get_rooms(db: Session = Depends(get_db)):
    return db.query(models.Room).all()

@app.post("/bookings")
def create_booking(booking: schemas.BookingCreate, db: Session = Depends(get_db)):
    new_booking = models.Booking(
        room_id=booking.room_id,
        start_time=booking.start_time,
        end_time=booking.end_time,
        user_id=1
    )
    db.add(new_booking)
    db.commit()
    
    voucher_path = generate_voucher(new_booking.id, new_booking.room_id, new_booking.start_time, new_booking.end_time)
    print(f"Voucher created at: {voucher_path}")
    return {"message": "Ура! Комната забронирована."}

@app.get("/")
def read_root():
    return FileResponse("static/index.html")

app.mount("/static", StaticFiles(directory="static"), name="static")
