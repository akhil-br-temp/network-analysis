from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from contextlib import asynccontextmanager

from .config import APP_NAME, APP_VERSION, DEBUG
from .models import Base, engine, get_db
from .routes import metrics_router, anomalies_router, rca_router, stream_router
from .services import NetworkDataGenerator, AnomalyDetector


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan events."""
    # Startup: Create tables and load sample data
    Base.metadata.create_all(bind=engine)

    # Check if we need to load sample data
    db = next(get_db())
    from .models import NetworkMetric
    count = db.query(NetworkMetric).count()

    if count == 0:
        print("Loading sample data...")
        generator = NetworkDataGenerator()
        df = generator.generate_dataset(days=7, interval_seconds=300)

        for _, row in df.iterrows():
            metric = NetworkMetric(
                timestamp=row["timestamp"],
                device_id=row["device_id"],
                interface=row["interface"],
                bandwidth_in=row["bandwidth_in"],
                bandwidth_out=row["bandwidth_out"],
                packet_loss=row["packet_loss"],
                latency=row["latency"],
            )
            db.add(metric)

        db.commit()

        # Run anomaly detection on sample data
        print("Running anomaly detection...")
        detector = AnomalyDetector()
        metrics_data = df.to_dict("records")
        anomalies = detector.detect_anomalies(metrics_data)
        detector.store_anomalies(db, anomalies)

        print(f"Loaded {len(df)} metrics and detected {len(anomalies)} anomalies")

    db.close()

    yield

    # Shutdown
    print("Shutting down...")


# Create FastAPI app
app = FastAPI(
    title=APP_NAME,
    version=APP_VERSION,
    debug=DEBUG,
    lifespan=lifespan,
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:3001"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(metrics_router)
app.include_router(anomalies_router)
app.include_router(rca_router)
app.include_router(stream_router)


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "app": APP_NAME,
        "version": APP_VERSION,
        "status": "running",
        "endpoints": {
            "metrics": "/metrics",
            "anomalies": "/anomalies",
            "rca": "/rca",
            "stream": "/ws/stream",
            "docs": "/docs",
        },
    }


@app.get("/health")
async def health_check(db: Session = Depends(get_db)):
    """Health check endpoint."""
    from .models import NetworkMetric, Anomaly

    metrics_count = db.query(NetworkMetric).count()
    anomalies_count = db.query(Anomaly).count()

    return {
        "status": "healthy",
        "database": "connected",
        "metrics_count": metrics_count,
        "anomalies_count": anomalies_count,
    }