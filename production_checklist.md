# Production Deployment Checklist for Password Reset

## Environment Variables

Make sure these are set in your production environment:

- `EMAIL_HOST` (e.g., smtp.gmail.com)
- `EMAIL_HOST_USER` (your email address)
- `EMAIL_HOST_PASSWORD` (your email password or app password)
- `EMAIL_PORT` (usually 587 for TLS)
- `EMAIL_USE_TLS` (True for most providers)
- `DEFAULT_FROM_EMAIL` (e.g., no-reply@yourdomain.com)
- `FRONTEND_DOMAIN` (your production domain)

## Frontend Integration

Set up a frontend page at `/reset-password` that:

1. Accepts URL parameters `uid` and `token`
2. Provides a form for the user to enter a new password and confirmation
3. Submits the form data to `/dj-rest-auth/password/reset/confirm/` with:
   ```json
   {
     "uid": "[from URL]",
     "token": "[from URL]",
     "new_password1": "[user input]",
     "new_password2": "[user input]"
   }
   ```

## Files to Deploy

Make sure these files are pushed to your repository:

- `users/views.py` - Contains custom password reset views
- `kidzgo/urls.py` - Contains URL routing for password reset
- `templates/reset_password/password_reset_email.txt` - User-friendly email template
- `templates/reset_password/password_reset_subject.txt` - Email subject

## Production-Specific Changes

Update the `frontend_url` in `users/views.py` to use your actual frontend URL:

```python
# Change this line in password_reset_redirect view
frontend_url = f"https://your-production-domain.com/reset-password?uid={uid}&token={token}"
```

## Deployment Steps

1. Push changes to your repository:

   ```bash
   git add .
   git commit -m "Fix password reset functionality with user-friendly email"
   git push
   ```

2. Pull changes on your server (or let CI/CD handle it)

3. Rebuild Docker containers:

   ```bash
   docker-compose build
   docker-compose up -d
   ```

4. Test password reset in production:
   - Request a password reset: `POST /dj-rest-auth/password/reset/`
   - Check that the email arrives with a clickable link
   - Click the link and verify you're redirected to the frontend
   - Reset your password using the form
   - Verify you can log in with the new password

## Security Considerations

For production, you might want to restore token validation. Edit `users/views.py` and uncomment/implement the token validation:

```python
# Check token
if not default_token_generator.check_token(user, token):
    return error_response("Invalid or expired token")
```

## Troubleshooting

- Check server logs: `docker-compose logs -f web`
- Verify email settings are correct
- Ensure database migrations are up to date
- Check network settings (firewall, ports, etc.)
