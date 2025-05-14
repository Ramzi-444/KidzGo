# KiD Backend

A robust Django-based backend service for the KiD platform, providing APIs for user management, bookings, reviews, and more.

## 🌐 Production Environment

The backend is currently deployed on DigitalOcean and accessible at:

- Production URL: [https://kidzgo.duckdns.org](https://kidzgo.duckdns.org)

## 🚀 Features

- User Authentication and Authorization
- Booking Management System
- Review System
- Media Handling
- Provider Management
- Children Profile Management
- RESTful API Architecture
- Swagger/OpenAPI Documentation

## 🛠️ Tech Stack

- **Framework**: Django 5.2
- **REST Framework**: Django REST Framework
- **Authentication**: django-allauth, dj-rest-auth
- **Database**: PostgreSQL
- **API Documentation**: drf-yasg (Swagger/OpenAPI)
- **Containerization**: Docker
- **Web Server**: Nginx
- **WSGI Server**: Gunicorn

## 📋 Prerequisites

- Python 3.8+
- PostgreSQL
- Docker and Docker Compose (for containerized deployment)
- Virtual Environment (recommended)

## 🚀 Getting Started

### Local Development Setup

1. **Clone the repository**

   ```bash
   git clone <repository-url>
   cd backend
   ```

2. **Set up virtual environment**

   ```bash
   # Create virtual environment
   python -m venv env

   # Activate virtual environment
   # On macOS/Linux:
   source env/bin/activate
   # On Windows:
   .\env\Scripts\activate
   ```

3. **Install dependencies**

   ```bash
   pip install -r requirements.txt
   ```

4. **Set up environment variables**
   Create a `.env` file in the root directory:

   ```bash
   # Copy example env file (if exists)
   cp .env.example .env

   # Or create new .env file with these variables:
   DEBUG=True
   SECRET_KEY=your-secret-key-here
   DATABASE_URL=postgresql://postgres:postgres@localhost:5432/kidzgo
   ALLOWED_HOSTS=localhost,127.0.0.1
   ```

5. **Set up PostgreSQL database**

   ```bash
   # Install PostgreSQL if not already installed
   # On macOS with Homebrew:
   brew install postgresql
   brew services start postgresql

   # Create database
   createdb kidzgo
   ```

6. **Run migrations**

   ```bash
   python manage.py migrate
   ```

7. **Create superuser (optional)**

   ```bash
   python manage.py createsuperuser
   ```

8. **Run the development server**

   ```bash
   python manage.py runserver
   ```

   The server will be available at http://localhost:8000

9. **Access API documentation**
   - Swagger UI: http://localhost:8000/swagger/
   - ReDoc: http://localhost:8000/redoc/

### Common Development Commands

```bash
# Run tests
python manage.py test

# Create new migrations
python manage.py makemigrations

# Apply migrations
python manage.py migrate

# Collect static files
python manage.py collectstatic

# Create a new app
python manage.py startapp app_name
```

## 🐳 Docker Deployment

To deploy the application using Docker:

```bash
# Build and start the containers
docker-compose up --build

# To run in detached mode (background)
docker-compose up -d

# To stop the containers
docker-compose down
```

### Production Deployment (DigitalOcean)

The application is deployed on DigitalOcean using Docker containers. For detailed deployment instructions, please refer to `docker-deployment.md`.

## 📚 API Documentation

Once the server is running, you can access the API documentation at:

- Swagger UI: `http://localhost:8000/swagger/`
- ReDoc: `http://localhost:8000/redoc/`

## 📁 Project Structure

```
backend/
├── bookings/         # Booking management
├── children/         # Children profile management
├── kidzgo/          # Main project configuration
├── media/           # Media files
├── providers/       # Provider management
├── reviews/         # Review system
├── services/        # Business logic services
├── staticfiles/     # Static files
├── templates/       # HTML templates
├── users/           # User management
├── nginx/           # Nginx configuration
└── docs/            # Documentation
```

## 🔒 Security

- JWT-based authentication
- CORS configuration
- Secure password hashing
- Environment variable management
- Production security checklist available in `production_checklist.md`
