# Toll Plate Recognition System

A Flask-based vehicle number plate recognition system for toll monitoring.

## Features

- Live webcam video streaming
- License plate detection using YOLO
- Plate text extraction using EasyOCR
- SQLite database logging
- Blacklist checking
- Web dashboard for recent toll logs

## Tech Stack

- Python
- Flask
- OpenCV
- Ultralytics YOLO
- EasyOCR
- SQLite
- HTML templates

## Project Structure

```text
toll-plate-recognition/
├── main.py
├── best.pt
├── toll_system.db
├── templates/
│   └── index.html
├── requirements.txt
└── README.md