#!/usr/bin/env python3
"""
Seed script for NiceHouse RD database with sample data.
Run this script after running migrations to populate the database with realistic test data.

Usage:
    python scripts/seed_data.py [--environment=development] [--clear-existing]
"""

import asyncio
import os
import sys
import argparse
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
import random
from decimal import Decimal
import hashlib

# Add the parent directory to the Python path to import app modules
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text, select
from app.database import get_db_session
from app.config import get_settings

class NiceHouseDRSeeder:
    """Seed the NiceHouse RD database with comprehensive test data."""
    
    def __init__(self, clear_existing: bool = False):
        self.clear_existing = clear_existing
        self.settings = get_settings()
        
        # Sample data collections
        self.property_titles = [
            "Casa de lujo en Piantini", "Apartamento moderno en Bella Vista",
            "Villa con piscina en Casa de Campo", "Penthouse en Naco",
            "Casa familiar en Los Cacicazgos", "Apartamento nuevo en Evaristo Morales",
            "Villa frente al mar en Las Terrenas", "Casa de playa en Bavaro",
            "Apartamento en Torre Premium", "Casa colonial renovada",
            "Duplex con jardín", "Estudio en zona turística",
            "Casa de campo con terreno", "Apartamento con vista al mar",
            "Villa en condominio cerrado", "Casa comercial en zona prime",
            "Apartamento tipo loft", "Casa con piscina y jardín",
            "Penthouse con terraza", "Villa estilo mediterráneo"
        ]
        
        self.property_descriptions = [
            "Propiedad excepcional con acabados de primera calidad y ubicación privilegiada.",
            "Espacios amplios y modernos con excelente iluminación natural.",
            "Diseño contemporáneo con todas las comodidades para una vida de lujo.",
            "Ubicada en zona residencial exclusiva con fácil acceso a servicios.",
            "Perfecta para familias que buscan tranquilidad y seguridad.",
            "Inversión ideal en zona de alta plusvalía y crecimiento sostenido.",
            "Vista panorámica espectacular y privacidad total.",
            "A pocos minutos de centros comerciales y restaurantes de calidad.",
            "Arquitectura única que combina estilo y funcionalidad.",
            "Entorno natural privilegiado con jardines y áreas verdes."
        ]
        
        self.user_names = [
            ("Carlos", "Rodríguez", "carlos.rodriguez@email.com"),
            ("María", "González", "maria.gonzalez@email.com"),
            ("José", "Martínez", "jose.martinez@email.com"),
            ("Ana", "López", "ana.lopez@email.com"),
            ("Miguel", "Pérez", "miguel.perez@email.com"),
            ("Carmen", "Sánchez", "carmen.sanchez@email.com"),
            ("Roberto", "García", "roberto.garcia@email.com"),
            ("Elena", "Jiménez", "elena.jimenez@email.com"),
            ("Fernando", "Ruiz", "fernando.ruiz@email.com"),
            ("Patricia", "Herrera", "patricia.herrera@email.com"),
            ("Ricardo", "Morales", "ricardo.morales@email.com"),
            ("Isabel", "Vargas", "isabel.vargas@email.com"),
            ("Antonio", "Castro", "antonio.castro@email.com"),
            ("Lucía", "Ramos", "lucia.ramos@email.com"),
            ("Francisco", "Torres", "francisco.torres@email.com")
        ]
        
    async def run_seed(self):
        """Main seeding process."""
        print(f"🌱 Starting NiceHouse RD database seeding...")
        print(f"📊 Environment: {self.settings.environment}")
        print(f"🗃️  Database: {self.settings.database.name}")
        
        if self.clear_existing:
            await self._clear_existing_data()
        
        async with get_db_session() as db:
            try:
                # Check if provinces data exists (from migration)
                result = await db.execute(text("SELECT COUNT(*) FROM dominican_provinces"))
                province_count = result.scalar()
                
                if province_count == 0:
                    print("❌ No provinces found. Please run migrations first.")
                    return False
                
                print(f"✅ Found {province_count} provinces in database")
                
                # Seed data in order
                users_created = await self._seed_users(db)
                properties_created = await self._seed_properties(db, users_created)
                await self._seed_property_images(db, properties_created)
                await self._seed_property_virtual_tours(db, properties_created)
                await self._seed_property_favorites(db, users_created, properties_created)
                await self._seed_property_views(db, users_created, properties_created)
                await self._seed_property_inquiries(db, users_created, properties_created)
                await self._seed_property_tours(db, users_created, properties_created)
                
                await db.commit()
                print("✅ Database seeding completed successfully!")
                return True
                
            except Exception as e:
                await db.rollback()
                print(f"❌ Seeding failed: {e}")
                raise
    
    async def _clear_existing_data(self):
        """Clear existing data if requested."""
        print("🧹 Clearing existing data...")
        
        async with get_db_session() as db:
            # Clear in reverse dependency order
            clear_queries = [
                "DELETE FROM property_tours",
                "DELETE FROM property_inquiries", 
                "DELETE FROM property_views",
                "DELETE FROM property_favorites",
                "DELETE FROM property_documents",
                "DELETE FROM property_virtual_tours",
                "DELETE FROM property_images",
                "DELETE FROM property_amenities",
                "DELETE FROM property_details",
                "DELETE FROM properties",
                "DELETE FROM user_profiles",
                "DELETE FROM users WHERE email LIKE '%@email.com'",  # Only test users
            ]
            
            for query in clear_queries:
                await db.execute(text(query))
            
            await db.commit()
            print("✅ Existing data cleared")
    
    async def _seed_users(self, db: AsyncSession) -> List[str]:
        """Create sample users with profiles."""
        print("👥 Creating sample users...")
        
        user_ids = []
        
        for i, (first_name, last_name, email) in enumerate(self.user_names):
            # Create user
            user_id = f"gen_uuid()"  # Will be replaced by actual UUID in query
            role = random.choice(['agente', 'propietario', 'comprador'] if i < 10 else ['comprador', 'inquilino'])
            
            # Generate phone number
            area_codes = ['809', '829', '849']
            phone = f"{random.choice(area_codes)}{random.randint(2000000, 9999999)}"
            
            await db.execute(text(f"""
                INSERT INTO users (
                    email, first_name, last_name, phone, role, is_active, is_verified, 
                    preferred_language, timezone, created_at
                ) VALUES (
                    '{email}', '{first_name}', '{last_name}', '{phone}', '{role}', 
                    true, {random.choice([True, False])}, 'es', 'America/Santo_Domingo', NOW()
                ) RETURNING id
            """))
            
            # Get the created user ID
            result = await db.execute(text(f"SELECT id FROM users WHERE email = '{email}'"))
            user_id = str(result.scalar())
            user_ids.append(user_id)
            
            # Create user profile
            province_id = random.randint(1, 32)  # Random province
            
            # Generate some profile data based on role
            if role == 'agente':
                license_num = f"RE{random.randint(10000, 99999)}"
                agency_name = random.choice([
                    "Inmobiliaria Premium RD", "Realty Solutions", "Dominican Properties", 
                    "Elite Real Estate", "Caribbean Homes", "Tropical Realty"
                ])
                years_exp = random.randint(2, 15)
                commission = random.choice([3.0, 3.5, 4.0, 4.5, 5.0])
                
                await db.execute(text(f"""
                    INSERT INTO user_profiles (
                        user_id, occupation, company, license_number, agency_name, 
                        years_experience, commission_rate, languages_spoken, 
                        specializations, email_notifications, sms_notifications
                    ) VALUES (
                        '{user_id}', 'Agente Inmobiliario', '{agency_name}', '{license_num}', 
                        '{agency_name}', {years_exp}, {commission}, ARRAY['es', 'en'],
                        ARRAY['residential', 'luxury', 'commercial'], true, true
                    )
                """))
                
            elif role in ['comprador', 'inquilino']:
                budget_min = random.choice([50000, 100000, 200000, 300000, 500000])
                budget_max = budget_min * random.uniform(1.5, 3.0)
                bedrooms = random.choice([1, 2, 3, 4])
                
                await db.execute(text(f"""
                    INSERT INTO user_profiles (
                        user_id, budget_min, budget_max, preferred_bedrooms,
                        preferred_property_types, financing_needed, 
                        email_notifications, property_alerts
                    ) VALUES (
                        '{user_id}', {int(budget_min)}, {int(budget_max)}, {bedrooms},
                        ARRAY['apartamento', 'casa'], {random.choice([True, False])}, 
                        true, true
                    )
                """))
            else:
                # Property owner
                await db.execute(text(f"""
                    INSERT INTO user_profiles (
                        user_id, occupation, email_notifications
                    ) VALUES (
                        '{user_id}', 'Propietario', true
                    )
                """))
        
        print(f"✅ Created {len(user_ids)} users with profiles")
        return user_ids
    
    async def _seed_properties(self, db: AsyncSession, user_ids: List[str]) -> List[str]:
        """Create sample properties."""
        print("🏠 Creating sample properties...")
        
        property_ids = []
        
        # Get sectors for realistic locations
        result = await db.execute(text("""
            SELECT s.id, s.name, s.center_point, s.socioeconomic_level, m.name as municipality
            FROM popular_sectors s 
            JOIN dominican_municipalities m ON s.municipality_id = m.id 
            LIMIT 30
        """))
        sectors = result.fetchall()
        
        if not sectors:
            print("❌ No sectors found. Cannot create properties.")
            return []
        
        # Create 50 sample properties
        for i in range(50):
            sector = random.choice(sectors)
            title = random.choice(self.property_titles)
            description = random.choice(self.property_descriptions)
            
            # Property characteristics based on socioeconomic level
            if sector.socioeconomic_level == 'alto':
                prop_type = random.choice(['villa', 'penthouse', 'casa'])
                price_base = random.randint(300000, 2000000)
                bedrooms = random.choice([3, 4, 5, 6])
                bathrooms = random.choice([3.0, 3.5, 4.0, 5.0])
                built_area = random.randint(200, 800)
            elif sector.socioeconomic_level == 'medio_alto':
                prop_type = random.choice(['apartamento', 'casa', 'duplex'])
                price_base = random.randint(150000, 500000)
                bedrooms = random.choice([2, 3, 4])
                bathrooms = random.choice([2.0, 2.5, 3.0])
                built_area = random.randint(120, 300)
            else:
                prop_type = random.choice(['apartamento', 'casa', 'estudio'])
                price_base = random.randint(50000, 200000)
                bedrooms = random.choice([1, 2, 3])
                bathrooms = random.choice([1.0, 1.5, 2.0])
                built_area = random.randint(60, 150)
            
            # Convert price to DOP (approximate rate: 1 USD = 58 DOP)
            price_dop = price_base * 58
            
            transaction_type = random.choice(['venta', 'alquiler', 'venta_alquiler'])
            monthly_rent = int(price_dop * 0.008) if transaction_type in ['alquiler', 'venta_alquiler'] else None
            
            owner_id = random.choice(user_ids)
            agent_id = random.choice(user_ids) if random.random() < 0.7 else None
            
            # Generate coordinates near sector center with some randomness
            lat = sector.center_point.y + random.uniform(-0.01, 0.01)
            lng = sector.center_point.x + random.uniform(-0.01, 0.01)
            
            address = f"Calle {random.randint(1, 50)}, {sector.name}, {sector.municipality}"
            
            # Create slug from title
            slug = title.lower().replace(' ', '-').replace('ñ', 'n') + f"-{i+1}"
            
            year_built = random.randint(1990, 2023) if random.random() < 0.8 else None
            parking = random.choice([0, 1, 2, 3, 4])
            
            await db.execute(text(f"""
                INSERT INTO properties (
                    title, slug, description, property_type, transaction_type, status,
                    owner_id, agent_id, price, monthly_rent, currency, bedrooms, bathrooms,
                    parking_spaces, built_area, year_built, location, address, neighborhood,
                    city, province, country, is_published, featured, priority, created_at
                ) VALUES (
                    '{title}', '{slug}', '{description}', '{prop_type}', '{transaction_type}', 'disponible',
                    '{owner_id}', {f"'{agent_id}'" if agent_id else 'NULL'}, {price_dop}, 
                    {monthly_rent if monthly_rent else 'NULL'}, 'DOP', {bedrooms}, {bathrooms},
                    {parking}, {built_area}, {year_built if year_built else 'NULL'}, 
                    ST_SetSRID(ST_MakePoint({lng}, {lat}), 4326), '{address}', '{sector.name}',
                    '{sector.municipality}', 'Santo Domingo', 'DO', true, {random.random() < 0.2}, 
                    {random.randint(0, 10)}, NOW()
                ) RETURNING id
            """))
            
            # Get created property ID
            result = await db.execute(text(f"SELECT id FROM properties WHERE slug = '{slug}'"))
            property_id = str(result.scalar())
            property_ids.append(property_id)
            
            # Create property details for some properties
            if random.random() < 0.6:
                await self._create_property_details(db, property_id)
                
            # Create property amenities for some properties  
            if random.random() < 0.4:
                await self._create_property_amenities(db, property_id)
        
        print(f"✅ Created {len(property_ids)} properties")
        return property_ids
    
    async def _create_property_details(self, db: AsyncSession, property_id: str):
        """Create detailed property information."""
        details = {
            'kitchen_type': random.choice(['americana', 'cerrada', 'office']),
            'ceiling_height': round(random.uniform(2.5, 3.5), 2),
            'flooring_living': random.choice(['porcelanato', 'ceramica', 'marmol', 'madera']),
            'natural_lighting': random.choice(['excelente', 'buena', 'regular']),
            'cross_ventilation': random.choice([True, False]),
            'dining_room': random.choice([True, False]),
            'home_office': random.choice([True, False]),
            'maid_room': random.choice([True, False]),
            'storage_room': random.choice([True, False]),
            'balcony_area': random.randint(5, 30) if random.random() < 0.5 else None,
            'garden_area': random.randint(20, 200) if random.random() < 0.3 else None,
        }
        
        columns = ', '.join(details.keys())
        values = ', '.join([
            f"'{v}'" if isinstance(v, str) else str(v) if v is not None else 'NULL' 
            for v in details.values()
        ])
        
        await db.execute(text(f"""
            INSERT INTO property_details (property_id, {columns})
            VALUES ('{property_id}', {values})
        """))
    
    async def _create_property_amenities(self, db: AsyncSession, property_id: str):
        """Create property amenities."""
        amenities = {
            'swimming_pool': random.choice([True, False]),
            'gym_fitness': random.choice([True, False]),
            'security_24h': random.choice([True, False]),
            'gated_community': random.choice([True, False]),
            'backup_generator': random.choice([True, False]),
            'gardens': random.choice([True, False]),
            'party_room': random.choice([True, False]),
            'playground': random.choice([True, False]),
            'tennis_court': random.choice([True, False]),
            'basketball_court': random.choice([True, False]),
        }
        
        columns = ', '.join(amenities.keys())
        values = ', '.join([str(v).lower() for v in amenities.values()])
        
        await db.execute(text(f"""
            INSERT INTO property_amenities (property_id, {columns})
            VALUES ('{property_id}', {values})
        """))
    
    async def _seed_property_images(self, db: AsyncSession, property_ids: List[str]):
        """Create sample property images."""
        print("📷 Creating property images...")
        
        image_count = 0
        for property_id in property_ids[:20]:  # Add images to first 20 properties
            num_images = random.randint(3, 8)
            
            for i in range(num_images):
                image_type = random.choice([
                    'exterior', 'interior', 'kitchen', 'bedroom', 'bathroom', 
                    'living_room', 'garden', 'view'
                ])
                
                filename = f"property_{property_id}_{image_type}_{i+1}.jpg"
                file_path = f"/images/properties/{property_id}/{filename}"
                
                await db.execute(text(f"""
                    INSERT INTO property_images (
                        property_id, filename, original_filename, file_path, file_size,
                        mime_type, file_extension, width, height, image_type, status,
                        is_primary, is_public, sort_order, created_at
                    ) VALUES (
                        '{property_id}', '{filename}', '{filename}', '{file_path}', 
                        {random.randint(500000, 2000000)}, 'image/jpeg', 'jpg',
                        {random.choice([1200, 1600, 1920])}, {random.choice([800, 1200, 1080])},
                        '{image_type}', 'ready', {i == 0}, true, {i}, NOW()
                    )
                """))
                image_count += 1
        
        print(f"✅ Created {image_count} property images")
    
    async def _seed_property_virtual_tours(self, db: AsyncSession, property_ids: List[str]):
        """Create sample virtual tours."""
        print("🎥 Creating virtual tours...")
        
        tour_count = 0
        for property_id in random.sample(property_ids, min(10, len(property_ids))):
            tour_type = random.choice(['360_photo', 'video_walkthrough', '360_video'])
            title = f"Tour Virtual - Propiedad {property_id[:8]}"
            
            await db.execute(text(f"""
                INSERT INTO property_virtual_tours (
                    property_id, title, tour_type, external_url, status, is_public,
                    view_count, created_at
                ) VALUES (
                    '{property_id}', '{title}', '{tour_type}', 
                    'https://example-tours.com/tour-{property_id}', 'ready', true,
                    {random.randint(0, 500)}, NOW()
                )
            """))
            tour_count += 1
        
        print(f"✅ Created {tour_count} virtual tours")
    
    async def _seed_property_favorites(self, db: AsyncSession, user_ids: List[str], property_ids: List[str]):
        """Create sample property favorites."""
        print("❤️ Creating property favorites...")
        
        favorite_count = 0
        for user_id in user_ids:
            # Each user favorites 2-8 properties
            num_favorites = random.randint(2, 8)
            user_favorites = random.sample(property_ids, min(num_favorites, len(property_ids)))
            
            for property_id in user_favorites:
                notes = random.choice([
                    "Me gusta la ubicación", "Perfecto para mi familia", 
                    "Buen precio", "Excelente inversión", None, None
                ])
                
                await db.execute(text(f"""
                    INSERT INTO property_favorites (
                        user_id, property_id, notes, rating, notify_price_change,
                        price_when_favorited, created_at
                    ) VALUES (
                        '{user_id}', '{property_id}', {f"'{notes}'" if notes else 'NULL'}, 
                        {random.choice([None, 3, 4, 5])}, {random.choice([True, False])},
                        NULL, NOW() - INTERVAL '{random.randint(1, 90)} days'
                    )
                """))
                favorite_count += 1
        
        print(f"✅ Created {favorite_count} property favorites")
    
    async def _seed_property_views(self, db: AsyncSession, user_ids: List[str], property_ids: List[str]):
        """Create sample property views for analytics."""
        print("👀 Creating property views...")
        
        view_count = 0
        devices = ['mobile', 'tablet', 'desktop']
        countries = ['DO', 'US', 'CA', 'ES', 'PR']
        
        # Generate views over the last 90 days
        for _ in range(500):  # Create 500 random views
            property_id = random.choice(property_ids)
            user_id = random.choice(user_ids) if random.random() < 0.7 else None
            
            created_at = datetime.now() - timedelta(days=random.randint(0, 90))
            
            await db.execute(text(f"""
                INSERT INTO property_views (
                    property_id, user_id, device_type, country, view_duration,
                    scrolled_percentage, bounce, returned_visitor, is_bot,
                    images_viewed, contact_form_opened, favorited_property,
                    created_at
                ) VALUES (
                    '{property_id}', {f"'{user_id}'" if user_id else 'NULL'}, 
                    '{random.choice(devices)}', '{random.choice(countries)}',
                    {random.randint(15, 300)}, {random.randint(20, 100)},
                    {random.choice([True, False])}, {random.choice([True, False])}, false,
                    {random.randint(1, 10)}, {random.choice([True, False])}, 
                    {random.choice([True, False])}, '{created_at}'
                )
            """))
            view_count += 1
        
        print(f"✅ Created {view_count} property views")
    
    async def _seed_property_inquiries(self, db: AsyncSession, user_ids: List[str], property_ids: List[str]):
        """Create sample property inquiries."""
        print("📧 Creating property inquiries...")
        
        inquiry_count = 0
        inquiry_messages = [
            "Estoy interesado en esta propiedad. ¿Podríamos coordinar una visita?",
            "Me gustaría obtener más información sobre esta propiedad.",
            "¿Está disponible para visita este fin de semana?",
            "¿El precio es negociable? Estoy muy interesado.",
            "¿Incluye muebles? ¿Cuáles son los gastos adicionales?",
            "¿Pueden enviarme más fotos del interior?",
            "Me interesa para inversión. ¿Pueden asesorarme?"
        ]
        
        for _ in range(75):  # Create 75 inquiries
            property_id = random.choice(property_ids)
            inquirer_id = random.choice(user_ids)
            message = random.choice(inquiry_messages)
            
            status = random.choice([
                'nuevo', 'contactado', 'interesado', 'visita_programada', 
                'negociando', 'cerrado', 'perdido'
            ])
            
            created_at = datetime.now() - timedelta(days=random.randint(0, 30))
            
            await db.execute(text(f"""
                INSERT INTO property_inquiries (
                    property_id, inquirer_id, message, inquiry_type, status,
                    preferred_contact_method, budget_min, budget_max,
                    financing_needed, timeline, created_at
                ) VALUES (
                    '{property_id}', '{inquirer_id}', '{message}', 
                    '{random.choice(['general', 'viewing', 'financing'])}', '{status}',
                    '{random.choice(['email', 'phone', 'whatsapp'])}',
                    {random.choice([None, 100000, 200000, 500000])},
                    {random.choice([None, 300000, 500000, 1000000])},
                    {random.choice([True, False])}, 
                    '{random.choice(['immediate', '1-3_months', '3-6_months'])}',
                    '{created_at}'
                )
            """))
            inquiry_count += 1
        
        print(f"✅ Created {inquiry_count} property inquiries")
    
    async def _seed_property_tours(self, db: AsyncSession, user_ids: List[str], property_ids: List[str]):
        """Create sample property tours."""
        print("🏃 Creating property tours...")
        
        tour_count = 0
        
        for _ in range(30):  # Create 30 tours
            property_id = random.choice(property_ids)
            visitor_id = random.choice(user_ids)
            agent_id = random.choice(user_ids)
            
            # Schedule tours from 1 day ago to 30 days in the future
            days_offset = random.randint(-1, 30)
            scheduled_date = datetime.now() + timedelta(days=days_offset)
            
            status = 'completada' if days_offset < 0 else random.choice([
                'confirmada', 'solicitada', 'reagendada'
            ])
            
            await db.execute(text(f"""
                INSERT INTO property_tours (
                    property_id, visitor_id, agent_id, scheduled_date, duration_minutes,
                    tour_type, group_size, status, visitor_interest_level,
                    lead_quality, created_at
                ) VALUES (
                    '{property_id}', '{visitor_id}', '{agent_id}', '{scheduled_date}',
                    {random.choice([30, 45, 60])}, '{random.choice(['in_person', 'virtual'])}',
                    {random.randint(1, 4)}, '{status}', 
                    {f"'{random.choice(['very_high', 'high', 'medium', 'low'])}'" if status == 'completada' else 'NULL'},
                    {f"'{random.choice(['hot', 'warm', 'cold'])}'" if status == 'completada' else 'NULL'},
                    '{scheduled_date - timedelta(days=random.randint(1, 7))}'
                )
            """))
            tour_count += 1
        
        print(f"✅ Created {tour_count} property tours")

async def main():
    """Main function to run the seeder."""
    parser = argparse.ArgumentParser(description='Seed NiceHouse RD database')
    parser.add_argument('--environment', default='development', 
                       help='Environment to seed (development/staging)')
    parser.add_argument('--clear-existing', action='store_true',
                       help='Clear existing test data before seeding')
    
    args = parser.parse_args()
    
    # Safety check for production
    settings = get_settings()
    if settings.environment == 'production' and not args.environment == 'production':
        print("❌ Cannot seed production database without explicit --environment=production flag")
        return False
    
    seeder = NiceHouseDRSeeder(clear_existing=args.clear_existing)
    success = await seeder.run_seed()
    
    if success:
        print("\n🎉 Database seeding completed successfully!")
        print("📊 Summary:")
        print("   • Users with profiles created")
        print("   • Properties with details and amenities")
        print("   • Property images and virtual tours") 
        print("   • User interactions (favorites, views, inquiries)")
        print("   • Scheduled property tours")
        print("\n🚀 Your NiceHouse RD database is ready for development!")
    else:
        print("\n❌ Seeding failed. Check the logs above for details.")
        return False

if __name__ == "__main__":
    asyncio.run(main())