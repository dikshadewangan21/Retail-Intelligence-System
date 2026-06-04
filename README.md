# Retail Intelligence System

## Overview

Retail Intelligence System is an AI-powered customer behavior analytics platform that transforms CCTV footage into actionable business intelligence.

The system uses Computer Vision, Real-Time Analytics, Heatmaps, and AI Insights to help retail stores understand customer behavior and optimize store performance.

---

## Features

* YOLOv8 Person Detection
* Multi-Person Tracking
* Entry Analytics
* Zone Analytics
* Purchase Analytics
* Heatmap Generation
* AI Insights Engine
* FastAPI Backend
* SQLite Database
* Streamlit Dashboard

---

## System Architecture

CCTV Cameras
→ YOLO Detection
→ Multi-Person Tracking
→ Event Engine
→ SQLite Database
→ FastAPI APIs
→ Analytics Engine
→ Streamlit Dashboard
→ AI Insights & Heatmaps

---

## Project Structure

backend/ - APIs and database logic

vision/ - detection, tracking and analytics modules

dashboard/ - Streamlit dashboard

data/ - layouts, videos and database

docker/ - deployment containers

---

## Tech Stack

* Python
* YOLOv8
* OpenCV
* FastAPI
* SQLite
* Streamlit
* Docker

---

## Installation

Install dependencies:

pip install -r requirements.txt

---

## Docker Support

The project includes Docker configuration files for containerized deployment.

### Docker Components

* Dockerfile.backend
* Dockerfile.frontend

### Build Backend Image

```bash
docker build -f docker/Dockerfile.backend -t retail-backend .
```

### Build Dashboard Image

```bash
docker build -f docker/Dockerfile.frontend -t retail-dashboard .
```

### Future Deployment

The system can be deployed using Docker containers for:

* Cloud Hosting
* Multi-Store Deployments
* Scalable Production Environments
* Edge Analytics Deployments

## Run Backend

uvicorn backend.main:app --reload

Backend URL:

http://127.0.0.1:8000

---

## Run Dashboard

streamlit run dashboard/app.py

Dashboard URL:

http://localhost:8501

---

## Key Analytics

* Visitor Count
* Entry Count
* Purchase Count
* Zone Popularity
* Conversion Funnel
* Visitor Heatmaps
* AI Recommendations

---

## Future Scope

* Cross-Camera ReID
* POS Integration
* Staff vs Customer Classification
* Multi-Store Analytics
* Predictive Retail Analytics
* Cloud Deployment
* Demand Forecasting

---

## Author

Diksha Dewangan
B.Tech CSE
