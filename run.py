import uvicorn
from app.config import settings
if __name__ == "__main__":
    print("=" * 55)
    print(f"  🚀  {settings.APP_NAME}  v{settings.APP_VERSION}")
    print("=" * 55)
    print(f"  📡  Mode      : {'SIMULATOR' if settings.USE_SIMULATOR else 'LIVE CAPTURE'}")
    print(f"  📊  Dashboard : http://127.0.0.1:8000/dashboard")
    print(f"  ❤️   Health    : http://127.0.0.1:8000/health")
    print("=" * 55)
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,          
        log_level="info",
    )
