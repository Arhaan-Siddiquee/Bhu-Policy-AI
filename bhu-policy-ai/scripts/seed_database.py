"""Database Seeding Script for BhuPolicy AI."""

import asyncio
import os
import sys
import uuid
from datetime import datetime, timezone

# Add backend directory to sys.path
backend_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "backend"))
sys.path.insert(0, backend_dir)

from sqlalchemy import select
from app.core.database import async_session_maker, init_db
from app.core.security import hash_password
from app.models.user import User, UserRole
from app.models.workspace import ResearchWorkspace
from app.models.geo import AdministrativeArea, AreaLevel, Indicator, IndicatorObservation, ValidationStatus
from app.models.data_source import DataSource, SourceCategory, IntegrationMethod, SourceStatus

INDIAN_STATES = [
    {"name": "Maharashtra", "code": "MH", "lat": 19.7515, "lon": 75.7139, "cadastral_rate": 97.2, "ror_rate": 99.1},
    {"name": "Madhya Pradesh", "code": "MP", "lat": 22.9734, "lon": 78.6569, "cadastral_rate": 96.2, "ror_rate": 98.8},
    {"name": "Karnataka", "code": "KA", "lat": 15.3173, "lon": 75.7139, "cadastral_rate": 96.2, "ror_rate": 99.4},
    {"name": "Gujarat", "code": "GJ", "lat": 22.2587, "lon": 71.1924, "cadastral_rate": 95.0, "ror_rate": 99.2},
    {"name": "Tamil Nadu", "code": "TN", "lat": 11.1271, "lon": 78.6569, "cadastral_rate": 93.9, "ror_rate": 97.8},
    {"name": "Andhra Pradesh", "code": "AP", "lat": 15.9129, "lon": 79.7400, "cadastral_rate": 91.1, "ror_rate": 96.5},
    {"name": "Rajasthan", "code": "RJ", "lat": 27.0238, "lon": 74.2179, "cadastral_rate": 90.1, "ror_rate": 95.2},
    {"name": "Uttar Pradesh", "code": "UP", "lat": 26.8467, "lon": 80.9462, "cadastral_rate": 89.3, "ror_rate": 97.4},
    {"name": "Odisha", "code": "OD", "lat": 20.9517, "lon": 85.0985, "cadastral_rate": 87.1, "ror_rate": 92.1},
    {"name": "West Bengal", "code": "WB", "lat": 22.9868, "lon": 87.8550, "cadastral_rate": 86.0, "ror_rate": 93.0},
    {"name": "Bihar", "code": "BR", "lat": 25.0961, "lon": 85.3131, "cadastral_rate": 80.7, "ror_rate": 88.4},
    {"name": "Haryana", "code": "HR", "lat": 29.0588, "lon": 76.0856, "cadastral_rate": 96.3, "ror_rate": 99.5},
    {"name": "Punjab", "code": "PB", "lat": 31.1471, "lon": 75.3412, "cadastral_rate": 94.8, "ror_rate": 98.9},
    {"name": "Telangana", "code": "TG", "lat": 18.1124, "lon": 79.0193, "cadastral_rate": 94.2, "ror_rate": 97.1},
    {"name": "Kerala", "code": "KL", "lat": 10.8505, "lon": 76.2711, "cadastral_rate": 90.6, "ror_rate": 94.8},
    {"name": "Assam", "code": "AS", "lat": 26.2006, "lon": 92.9376, "cadastral_rate": 74.5, "ror_rate": 82.0},
    {"name": "Jharkhand", "code": "JH", "lat": 23.6102, "lon": 85.2799, "cadastral_rate": 70.5, "ror_rate": 79.2},
    {"name": "Himachal Pradesh", "code": "HP", "lat": 31.1048, "lon": 77.1734, "cadastral_rate": 91.1, "ror_rate": 95.0},
    {"name": "Uttarakhand", "code": "UK", "lat": 30.0668, "lon": 79.0193, "cadastral_rate": 85.7, "ror_rate": 91.3},
    {"name": "Chhattisgarh", "code": "CG", "lat": 21.2787, "lon": 81.8661, "cadastral_rate": 88.9, "ror_rate": 94.1},
]


async def seed_data():
    print("Initializing database tables...")
    await init_db()

    async with async_session_maker() as db:
        # 1. Admin User
        user_stmt = select(User).where(User.email == "admin@bhupolicy.gov.in")
        res = await db.execute(user_stmt)
        admin = res.scalar_one_or_none()

        if not admin:
            admin = User(
                email="admin@bhupolicy.gov.in",
                full_name="Lead Land Policy Architect",
                hashed_password=hash_password("admin123"),
                role=UserRole.admin,
                is_active=True,
            )
            db.add(admin)
            await db.flush()
            print("Created default admin: admin@bhupolicy.gov.in / admin123")

            # Default workspace
            ws = ResearchWorkspace(
                user_id=admin.id,
                name="National Land Governance & DILRMP Workspace",
                description="Central repository for DILRMP progress reports, state land audits, and geospatial layers.",
                is_default=True,
            )
            db.add(ws)
            await db.flush()

        # 2. Indicators
        ind1_stmt = select(Indicator).where(Indicator.name == "Cadastral Map Digitization Rate (%)")
        res1 = await db.execute(ind1_stmt)
        ind_cadastral = res1.scalar_one_or_none()

        if not ind_cadastral:
            ind_cadastral = Indicator(
                name="Cadastral Map Digitization Rate (%)",
                description="Percentage of revenue village cadastral maps vectorized into GIS spatial format.",
                unit="%",
                category="Cadastral & Spatial",
                source="DILRMP MIS, Department of Land Resources (2023-24)",
            )
            db.add(ind_cadastral)

        ind2_stmt = select(Indicator).where(Indicator.name == "Record of Rights (RoR) Computerization (%)")
        res2 = await db.execute(ind2_stmt)
        ind_ror = res2.scalar_one_or_none()

        if not ind_ror:
            ind_ror = Indicator(
                name="Record of Rights (RoR) Computerization (%)",
                description="Percentage of rural villages with fully computerized Record of Rights.",
                unit="%",
                category="Land Records",
                source="DILRMP MIS Physical Progress Report",
            )
            db.add(ind_ror)

        await db.flush()

        # 3. Administrative Areas & Observations
        for sdata in INDIAN_STATES:
            area_stmt = select(AdministrativeArea).where(AdministrativeArea.name == sdata["name"])
            area_res = await db.execute(area_stmt)
            area = area_res.scalar_one_or_none()

            if not area:
                area = AdministrativeArea(
                    name=sdata["name"],
                    name_normalized=sdata["name"].lower().strip(),
                    level=AreaLevel.state,
                    code=sdata["code"],
                    centroid_lat=sdata["lat"],
                    centroid_lon=sdata["lon"],
                    geometry_geojson={
                        "type": "Point",
                        "coordinates": [sdata["lon"], sdata["lat"]],
                    },
                    properties_json={"state_code": sdata["code"]},
                )
                db.add(area)
                await db.flush()

            # Add observation for Cadastral Rate
            obs1 = IndicatorObservation(
                indicator_id=ind_cadastral.id,
                area_id=area.id,
                value=sdata["cadastral_rate"],
                reporting_period="2023-24",
                reporting_year=2024,
                source="DILRMP MIS Annual Report",
                validation_status=ValidationStatus.validated,
            )
            db.add(obs1)

            # Add observation for RoR Rate
            obs2 = IndicatorObservation(
                indicator_id=ind_ror.id,
                area_id=area.id,
                value=sdata["ror_rate"],
                reporting_period="2023-24",
                reporting_year=2024,
                source="DILRMP MIS Annual Report",
                validation_status=ValidationStatus.validated,
            )
            db.add(obs2)

        await db.commit()
        print("Database successfully seeded with 20 Indian states and validated DILRMP indicator observations!")


if __name__ == "__main__":
    asyncio.run(seed_data())
