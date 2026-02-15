import os
from fastapi import APIRouter, Depends
from fastapi.responses import HTMLResponse, JSONResponse
from sqlalchemy.orm import Session
import pandas as pd
import matplotlib.pyplot as plt
from io import BytesIO

from database import get_db
from models import Booking

router = APIRouter(prefix="/admin", tags=["admin"])

IMG_DIR = os.path.join("static", "admin")
os.makedirs(IMG_DIR, exist_ok=True)

def bookings_to_df(bookings):
    rows = []
    for b in bookings:
        duration = None
        if getattr(b, "start_time", None) is not None and getattr(b, "end_time", None) is not None:
            duration = (b.end_time - b.start_time).total_seconds() / 3600.0
        rows.append({
            "id": b.id,
            "room_id": getattr(b, "room_id", None),
            "user_id": getattr(b, "user_id", None),
            "start_time": b.start_time,
            "end_time": b.end_time,
            "duration_hours": duration,
        })
    df = pd.DataFrame(rows)
    if not df.empty:
        df["start_time"] = pd.to_datetime(df["start_time"])
        df["end_time"] = pd.to_datetime(df["end_time"])
    return df

def save_plot(fig, name):
    path = os.path.join(IMG_DIR, name)
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)
    return path

@router.get("/dashboard", response_class=HTMLResponse)
def dashboard(db: Session = Depends(get_db)):
    bookings = db.query(Booking).all()
    df = bookings_to_df(bookings)

    plots_html = ""
    stats_html = ""

    if not df.empty:
        df["date"] = df["start_time"].dt.date

        per_day = df.groupby("date").size().sort_index()
        fig1, ax1 = plt.subplots(figsize=(8,4))
        per_day.plot(kind="bar", ax=ax1, color="#4c77a3")
        ax1.set_title("Бронирования по дням")
        ax1.set_xlabel("Дата")
        ax1.set_ylabel("Количество")
        save_path1 = save_plot(fig1, "bookings_per_day.png")

        popular = df.groupby("room_id").size().sort_values(ascending=False)
        fig2, ax2 = plt.subplots(figsize=(8,4))
        popular.plot(kind="bar", ax=ax2, color="#f39c12")
        ax2.set_title("Популярные номера (top 10)")
        ax2.set_xlabel("Room ID")
        ax2.set_ylabel("Бронирования")
        save_path2 = save_plot(fig2, "popular_rooms.png")

        avg_duration = df["duration_hours"].mean()
        fig3, ax3 = plt.subplots(figsize=(8,4))
        if not df["duration_hours"].isna().all():
            df.groupby("date")["duration_hours"].mean().plot(ax=ax3, marker="o")
            ax3.set_title("Средняя длительность бронирования по дням (часы)")
            ax3.set_ylabel("Часы")
            save_path3 = save_plot(fig3, "avg_duration.png")
            plots_html = f"""
            <div><img src="/static/admin/bookings_per_day.png" alt="bookings per day" style="max-width:100%;"></div>
            <div><img src="/static/admin/popular_rooms.png" alt="popular rooms" style="max-width:100%;"></div>
            <div><img src="/static/admin/avg_duration.png" alt="avg duration" style="max-width:100%;"></div>
            """
        else:
            plots_html = ""

        total_bookings = len(df)
        most_popular = popular.index[0] if not popular.empty else None
        stats_html = f"""
        <h2>Краткая статистика</h2>
        <ul>
            <li>Всего бронирований: {total_bookings}</li>
            <li>Самый популярный номер: {most_popular}</li>
            <li>Средняя длительность бронирования: {avg_duration:.2f} ч</li>
        </ul>
        """
    else:
        stats_html = "<p>Нет данных по бронированиям за выбранный период.</p>"

    html = f"""
    <html>
      <head><meta charset="utf-8"/><title>Admin Dashboard</title></head>
      <body>
        <h1>Admin Dashboard</h1>
        {stats_html}
        {plots_html}
      </body>
    </html>
    """
    return HTMLResponse(content=html)
