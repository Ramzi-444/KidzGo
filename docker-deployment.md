# Docker Deployment Guide for KidzGo

This guide explains how to deploy the KidzGo Django application using Docker and Docker Compose.

## Prerequisites

- Docker and Docker Compose installed on your server
- Git to clone the repository

## Setup

1. **Clone the repository**

```bash
git clone <repository-url>
cd kidzgo
```

2. **Create a .env file**

Create a `.env` file in the project root with the following content (replace the placeholder values):

```
# Django settings
SECRET_KEY=your-secret-key-here
DEBUG=False
ALLOWED_HOSTS=localhost,127.0.0.1,your-domain.com

# Database settings
DB_NAME=kidzgo
DB_USER=postgres
DB_PASSWORD=your-db-password
DB_HOST=db
DB_PORT=5432

# Postgres environment variables for Docker
POSTGRES_USER=postgres
POSTGRES_PASSWORD=your-db-password
POSTGRES_DB=kidzgo
```

3. **Build and start the services**

```bash
docker-compose up --build -d
```

4. **Create a superuser (admin)**

```bash
docker-compose exec web python manage.py createsuperuser
```

5. **Access the application**

The application will be available at: http://your-server-ip

The admin panel can be accessed at: http://your-server-ip/admin

## Useful Commands

- **View logs**

  ```bash
  docker-compose logs -f
  ```

- **Stop services**

  ```bash
  docker-compose down
  ```

- **Restart services**

  ```bash
  docker-compose restart
  ```

- **Run Django migrations**

  ```bash
  docker-compose exec web python manage.py migrate
  ```

- **Collect static files**
  ```bash
  docker-compose exec web python manage.py collectstatic --noinput
  ```

## Production Considerations

1. Set up a proper domain name and configure SSL/TLS using Let's Encrypt
2. Update the ALLOWED_HOSTS in the .env file
3. Set EMAIL\_\* settings in the Django settings for proper email functionality
4. Consider setting up regular database backups
5. Implement proper monitoring and logging
6. Set DEBUG=False in production

## Troubleshooting

- **Database connection issues**: Make sure the DB credentials in the .env file match the values in docker-compose.yml
- **Static files not loading**: Check the volumes in docker-compose.yml and nginx configuration
- **Nginx errors**: Check the nginx logs with `docker-compose logs nginx`
