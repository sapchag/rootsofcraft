from fastapi import FastAPI

from app.api.v1 import auth, admin, programs, materials, stats, catalog, storefront

app = FastAPI(
    title="Корни ремесла — Платформа",
    version="0.2.0",
    description="REST API цифровой образовательной платформы «Корни ремесла»",
)

app.include_router(auth.router)
app.include_router(admin.router)
app.include_router(programs.router)
app.include_router(materials.router)
app.include_router(stats.router)
app.include_router(catalog.router)
app.include_router(storefront.router)


@app.get("/health")
def health():
    return {"status": "ok"}