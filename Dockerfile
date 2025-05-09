FROM python:3.13-slim

# Set environment variables
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
# Add user for security
ENV APP_USER=appuser
ENV APP_HOME=/app

# Set work directory
WORKDIR $APP_HOME

# Create a non-root user and switch to it
RUN addgroup --system $APP_USER && \
    adduser --system --ingroup $APP_USER $APP_USER

# Install dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libpq-dev \
    netcat-openbsd \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy project
COPY --chown=$APP_USER:$APP_USER . .

# Collect static files
RUN mkdir -p $APP_HOME/staticfiles $APP_HOME/media && \
    chown -R $APP_USER:$APP_USER $APP_HOME/staticfiles $APP_HOME/media

# Change to non-root user
USER $APP_USER

# Run gunicorn
CMD ["gunicorn", "--bind", "0.0.0.0:8000", "kidzgo.wsgi:application"] 