import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

class Config:
    # Database Configuration
    MYSQL_HOST = os.getenv('MYSQL_HOST', 'localhost')
    MYSQL_USER = os.getenv('MYSQL_USER', 'root')
    MYSQL_PASSWORD = os.getenv('MYSQL_PASSWORD', '')
    MYSQL_DB = os.getenv('MYSQL_DB', 'pgify')
    
    # JWT Configuration
    JWT_SECRET_KEY = os.getenv('JWT_SECRET_KEY', 'pgify_super_secret_2024')
    # Store JWT in cookies
    JWT_TOKEN_LOCATION = ['cookies']
    # If True, cookies will only be sent over https (set to False for development on localhost)
    JWT_COOKIE_SECURE = False
    # Cross-Site Request Forgery (CSRF) protection
    JWT_COOKIE_CSRF_PROTECT = False  # Disabled for dev; enable in production with HTTPS
    
    # Third Party APIs
    CLOUDINARY_CLOUD_NAME = os.getenv('CLOUDINARY_CLOUD_NAME')
    CLOUDINARY_API_KEY = os.getenv('CLOUDINARY_API_KEY')
    CLOUDINARY_API_SECRET = os.getenv('CLOUDINARY_API_SECRET')
    GOOGLE_MAPS_API_KEY = os.getenv('GOOGLE_MAPS_API_KEY')
