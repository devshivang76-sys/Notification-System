# Notification System

A full-stack notification management system built with Django REST Framework, SQLite/PostgreSQL, and a browser frontend hosted with Vercel-compatible static HTML/CSS/JavaScript.

The system supports separate templates for:

- WhatsApp
- Email
- Web Push

It includes login and logout triggers, an admin dashboard, per-channel on/off controls, template editing, test sends, and per-user notification preferences.

## Live URLs

- Frontend: https://notification-system-frontend-one.vercel.app
- Backend: https://notification-system-ycyc.onrender.com
- Admin page: https://notification-system-frontend-one.vercel.app/admin.html
- API root: https://notification-system-ycyc.onrender.com/api/

Live URLs and credentials should be updated if new deployments are created.

## Features

### Authentication

- User registration
- User login and logout
- Django session authentication
- Staff-only admin login
- CSRF protection

### Admin Dashboard

- Login and logout trigger rows
- WhatsApp, Email, and Web Push columns
- Create or edit templates for each channel
- Turn each template on or off
- Send test notifications
- View registered users
- Turn Email, Web Push, and WhatsApp delivery on or off per user

### Notification Channels

- **Email:** Brevo API
- **Web Push:** Browser Push API with VAPID
- **WhatsApp:** Meta WhatsApp Cloud API or Twilio WhatsApp

### Supported Triggers

- `login`
- `logout`

## Project Structure

```text
notification_system/
├── manage.py
├── Procfile
├── requirements.txt
├── db.sqlite3
├── project/
│   ├── settings.py
│   ├── urls.py
│   ├── wsgi.py
│   └── .env
└── myapp/
    ├── models.py
    ├── serializers.py
    ├── views.py
    ├── urls.py
    ├── frontend/
    │   ├── index.html
    │   ├── register.html
    │   ├── admin.html
    │   └── service-worker.js
    ├── migrations/
    └── services/
        ├── email_service.py
        ├── webpush_service.py
        └── whatsapp_service.py
```

## Local Setup

### 1. Create and activate a virtual environment

Windows PowerShell:

```powershell
python -m venv myvenv
.\myvenv\Scripts\Activate.ps1
```

### 2. Install dependencies

```powershell
pip install -r requirements.txt
```

### 3. Configure environment variables

Create `project/.env` and configure the variables listed below. Do not commit real secrets.

### 4. Run migrations

```powershell
python manage.py migrate
```

### 5. Create an admin account

```powershell
python manage.py createsuperuser
```

The account must have `is_staff=True` and `is_active=True` to use the admin dashboard.

To change an existing password:

```powershell
python manage.py changepassword admin1
```

### 6. Start the backend

```powershell
python manage.py runserver
```

Backend: `http://127.0.0.1:8000`

### 7. Start the frontend

Open the `myapp/frontend` directory with Live Server or another static server:

```text
http://127.0.0.1:5500/index.html
```

Admin page:

```text
http://127.0.0.1:5500/admin.html
```

## Environment Variables

### Django

```env
DJANGO_SECRET_KEY=replace-with-a-long-random-secret
DEBUG=True

# Use SQLite locally
USE_POSTGRES=False

# PostgreSQL for Render or other hosted deployments
DB_NAME=notification_system
DB_USER=postgres
DB_PASSWORD=replace-me
DB_HOST=localhost
DB_PORT=5432

RENDER_EXTERNAL_HOSTNAME=your-render-hostname.onrender.com
```

`settings.py` automatically uses SQLite when PostgreSQL is not enabled or no external database host is supplied.

For Render, set `DEBUG=False`, `USE_POSTGRES=True`, and provide database values. Also set `RENDER_EXTERNAL_HOSTNAME` to the service hostname without `https://`.

### Brevo Email

```env
BREVO_API_KEY=your-brevo-api-key
BREVO_FROM_EMAIL=verified-sender@example.com
```

The sender must be verified in Brevo. Brevo may authorize specific source IP addresses. If a `401 unauthorized IP` response appears, add the machine or Render IP to the Brevo authorized IP settings.

### Web Push

```env
VAPID_SUBJECT=mailto:your-email@example.com
```

The VAPID private key must be stored as `vapid_private.pem` in the project root. The browser also needs the matching public VAPID key in `index.html`.

To generate a new key pair:

```powershell
python -m py_vapid --application-server-key
```

Keep the private key secret and never expose it in frontend code.

### WhatsApp Provider Selection

```env
WHATSAPP_PROVIDER=twilio
```

Supported values:

- `twilio`
- `meta` — WhatsApp Cloud API

## WhatsApp Cloud API Setup

The backend contains support for the Meta WhatsApp Cloud API. This implementation uses the provider value `meta`.

### 1. Create a Meta developer account

Open Meta for Developers and create or select an app.

Add the **WhatsApp** product to the app and open the WhatsApp setup page.

### 2. Complete the WhatsApp Cloud setup

The WhatsApp Cloud account must provide:

- Permanent or temporary access token
- Phone number ID
- WhatsApp Business Account ID
- Test or recipient phone number

Sandbox and trial account restrictions vary by region and account verification status.

### 3. Configure environment variables

```env
WHATSAPP_PROVIDER=meta
WHATSAPP_ACCESS_TOKEN=your-meta-access-token
WHATSAPP_PHONE_NUMBER_ID=your-phone-number-id
WHATSAPP_BUSINESS_ACCOUNT_ID=your-business-account-id
WHATSAPP_TEST_PHONE=countrycodeplusphonenumber
WHATSAPP_TEMPLATE_NAME=optional_approved_template_name
WHATSAPP_TEMPLATE_LANGUAGE=en_US
WHATSAPP_GRAPH_API_VERSION=v21.0
```

Phone numbers should contain digits only. For example:

```text
917906551048
```

Do not include `+`, spaces, or dashes.

### 4. Cloud API behavior

If `WHATSAPP_TEMPLATE_NAME` is blank, the backend sends a Cloud API text message:

```json
{
  "messaging_product": "whatsapp",
  "to": "917906551048",
  "type": "text",
  "text": {
    "preview_url": false,
    "body": "Saved notification template text"
  }
}
```

If `WHATSAPP_TEMPLATE_NAME` is configured, the backend sends an approved WhatsApp template message.

Meta requires approved templates for messages outside an active customer support/session window. Template rules and approval availability depend on the Meta account and business verification status.

### 5. Restricted-account limitation

A restricted, trial, sandbox, or unverified Meta account may not allow:

- Custom message templates
- General business verification
- Adding or sending to arbitrary recipients
- Production phone numbers

For a restricted account, use the available test number, sandbox recipient, or approved template. If account restrictions prevent use of WhatsApp Cloud API, Twilio can be used as an alternative provider, but Twilio trial/sandbox accounts may also require approved Content SIDs.

## Twilio WhatsApp Alternative

```env
WHATSAPP_PROVIDER=twilio
TWILIO_ACCOUNT_SID=your-account-sid
TWILIO_AUTH_TOKEN=your-auth-token
TWILIO_WHATSAPP_FROM=whatsapp:+14155238886
TWILIO_WHATSAPP_TO=917906551048

TWILIO_CONTENT_SID=optional-template-content-sid
TWILIO_CONTENT_VARIABLES=
TWILIO_LOGIN_CONTENT_SID=optional-login-template-sid
TWILIO_LOGOUT_CONTENT_SID=optional-logout-template-sid
```

Twilio sandbox users must join the sandbox before receiving messages. Trial/sandbox restrictions may add a sandbox prefix and may require a `ContentSid` instead of a plain message body.

The backend prefers `TWILIO_LOGIN_CONTENT_SID` or `TWILIO_LOGOUT_CONTENT_SID` when supplied by the caller. Otherwise it uses `TWILIO_CONTENT_SID` and replaces template variable `1` with the saved notification content. If no Content SID is configured, Twilio receives the saved text as the message body.

Twilio credentials and free sandbox delivery do not replace WhatsApp business verification requirements for production use.

## API Endpoints

| Method | Endpoint | Access | Purpose |
|---|---|---|---|
| POST | `/api/register/` | Public | Create a user |
| POST | `/api/login/` | Public | Login user and fire login notifications |
| POST | `/api/logout/` | Public | Logout user and fire logout notifications |
| GET | `/api/csrf/` | Public | Get CSRF token |
| POST | `/api/admin-login/` | Public | Staff/admin login |
| POST | `/api/admin-logout/` | Staff | End admin session |
| GET/POST/PATCH/DELETE | `/api/triggers/` | Staff | Manage triggers |
| GET/POST/PATCH/DELETE | `/api/templates/` | Staff | Manage channel templates |
| GET | `/api/admin/users/` | Staff | List users and preferences |
| PATCH | `/api/admin/users/<id>/preferences/` | Staff | Change per-user channel preferences |
| POST | `/api/save-push-subscription/` | Authenticated user | Save web push subscription |
| GET | `/api/test-email/` | Public in current project | Send test email |
| GET | `/api/test-web-push/` | Public in current project | Send test web push |
| GET | `/api/test-whatsapp/` | Public in current project | Send test WhatsApp |

For production, test endpoints and user-facing endpoints should be reviewed and protected according to the final deployment requirements.

## Template Placeholders

Saved notification templates support these placeholders:

```text
{{username}}
{{email}}
{{first_name}}
{{last_name}}
```

Example:

```text
Hello {{first_name}}, you logged in successfully.
```

Email uses `subject` and `content`. Web Push uses `subject` as the browser title and `content` as the message. WhatsApp uses `content` as the message text or template variable value.

## Web Push Setup

1. Open the user page.
2. Log in.
3. Click **Enable Notifications**.
4. Allow browser notification permission.
5. The browser stores the push subscription against the Django user.
6. Use **Send Test Notification** or perform login/logout to send a push notification.

Web Push requires HTTPS in deployed environments. It usually works on `localhost` for development.

## Render Deployment

1. Push the Django project to GitHub.
2. Create a Render Web Service.
3. Connect the repository.
4. Set the build command:

```text
pip install -r requirements.txt
```

Set the start command:

```text
gunicorn project.wsgi:application
```

5. Add environment variables from this README.
6. Set `DEBUG=False`.
7. Set `USE_POSTGRES=True` for a hosted PostgreSQL database.
8. Run migrations in the Render Shell:

```text
python manage.py migrate
python manage.py createsuperuser
```

The `Procfile` is already configured for Gunicorn:

```text
web: gunicorn project.wsgi:application
```

After deployment, add the Render hostname to `CORS_ALLOWED_ORIGINS`, `CSRF_TRUSTED_ORIGINS`, and `ALLOWED_HOSTS` only if a new frontend/backend hostname is used.

## Vercel Deployment

The `myapp/frontend` files can be deployed as static files.

If deployed from the repository root:

1. Set Vercel project root to `myapp/frontend`.
2. Configure framework preset as **Other** or **Static**.
3. Keep `index.html`, `register.html`, `admin.html`, and `service-worker.js` in the deployed output.
4. Update `API_URL` in the frontend JavaScript if the backend URL changes.
5. Add the Vercel hostname to Django CORS and CSRF trusted origins.

Vercel must use HTTPS. Browser Push and secure cookies also depend on HTTPS.

## Security

Before submission or deployment:

- Remove secrets from the repository and Git history.
- Rotate any API keys or passwords already committed.
- Add `project/.env` to `.gitignore`.
- Do not commit `db.sqlite3` if it contains real user data.
- Do not commit `vapid_private.pem`.
- Use separate credentials for local and production environments.
- Rotate Twilio, Brevo, and Meta credentials whenever they may have been exposed.

## Troubleshooting

### Admin login returns 403

The account exists but is not staff. Run:

```powershell
python manage.py shell
```

```python
from django.contrib.auth.models import User
user = User.objects.get(username="admin1")
user.is_staff = True
user.is_active = True
user.save()
```

### Admin login returns 400

The username or password is incorrect.

Reset the password:

```powershell
python manage.py changepassword admin1
```

### Email returns 401

Authorize the source IP in Brevo and verify the sender address.

### WhatsApp delivery fails

Check:

- `WHATSAPP_PROVIDER` is `twilio` or `meta`
- The recipient is a valid digits-only phone number
- Meta token and phone number ID are valid
- Meta templates are approved
- Twilio sandbox recipient has joined
- Twilio Content SID is valid if configured

### Web Push does not appear

Check:

- Browser notification permission is granted
- VAPID public/private keys match
- `vapid_private.pem` exists
- HTTPS or localhost is used
- Service Worker is registered
- Push subscription is saved for the logged-in user

## Testing

Run Django checks:

```powershell
python manage.py check
```

Run migrations:

```powershell
python manage.py migrate
```

Run tests:

```powershell
python manage.py test
```

## Submission Checklist

- GitHub repository is public or shared
- Backend deployed on Render
- Frontend deployed on Vercel
- Admin account created on the deployed database
- Brevo sender verified
- Test Web Push subscription created
- Login and logout triggers tested
- WhatsApp provider selected and tested
- `.env`, private keys, database with real users, and API secrets are excluded from Git
- README includes setup, environment variables, deployment, and provider configuration
