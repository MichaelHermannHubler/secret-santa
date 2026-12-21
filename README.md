# Secret Santa Organizer

A Docker-based web application for organizing Secret Santa gift exchanges.

**Available on Docker Hub:** `docker pull michaelhermannhubler/secret-santa`

*This project was created using AI assistance.*

## Features

- **Web Registration**: Participants can register their name and email through a simple web interface
- **Random Assignment**: Generate random Secret Santa assignments via web interface or CLI command. By default the draw may form several separate rings (e.g. two people gifting each other); tick "Single ring" (or pass `--single-ring`) to link everyone in one chain
- **Gift Wishes**: Participants can list things they like and things they would rather not get. Their Secret Santa sees these on the website and in the assignment email
- **Assignment Exclusions**: Participants can set one-way exclusions during registration or update them from the assignment page
- **Participant Management**: Admins can remove registered participants; existing assignments are cleared and must be generated again
- **Email Notifications**: Send assignment emails as a separate step after the draw. Send to everyone, only to people not yet notified, or to one person; resend at any time. The admin panel shows who has been notified and which emails failed
- **Assignment Viewing**: Participants can view their assignments on the website
- **Multi-language**: English, German, Dutch and (just for fun) Denglisch. The language follows the browser setting and can be changed with the switcher at the top of each page. Emails are sent in the language each participant registered with
- **Data Persistence**: All data is stored in JSON files and persists across container restarts
- **Security**: Password protection for assignment generation, duplicate email prevention, and self-assignment prevention

## Quick Start

### Option 1: Pull from Docker Hub (Recommended)

```bash
docker pull michaelhermannhubler/secret-santa:latest
docker run -d -p 5000:5000 -v $(pwd)/data:/app/data michaelhermannhubler/secret-santa:latest
```

### Option 2: Build from Source

```bash
docker build -t secret-santa .
docker run -d -p 5000:5000 -v $(pwd)/data:/app/data secret-santa
```

### 2. Access the Web Interface

Open your browser and go to: `http://localhost:5000`

### 3. Register Participants

Participants can register by entering their name and email on the homepage. During registration they can choose who they should not draw; they can update these one-way preferences later from "My Assignment".

### 4. Configure Email (Optional)

To enable email notifications, edit `data/config.json`:

```json
{
  "smtp_server": "smtp.gmail.com",
  "smtp_port": 587,
  "email": "your-email@gmail.com",
  "password": "your-app-password",
  "admin_password": "your-secure-password"
}
```

**Note**: For Gmail, you'll need to use an [App Password](https://support.google.com/accounts/answer/185833) instead of your regular password.

### 5. Generate Assignments and Send Emails

Once all participants have registered, draw the pairs and then send the emails. These are two separate steps, so you can send the emails whenever you are ready and resend them later.

#### Option A: Via Web Interface (Recommended)

1. Click on "Admin Panel - Generate Assignments" link on the homepage
2. Enter the admin password (default: `admin123`)
3. Optionally tick "Single ring" so everyone forms one chain instead of several separate rings
4. Click "Generate Assignments". No emails are sent yet
5. In "Send Emails", click "Send to everyone not yet notified"

The participant list shows each person's email status (sent, failed or not sent yet) with a button to send or resend to that person only. "Send to everyone not yet notified" retries just the ones that failed; "Resend to everyone" sends again to all.

#### Option B: Via CLI Command

```bash
# Draw the pairs and email everyone in one go
docker exec <container-id> python assign.py --password admin123

# Draw the pairs only
docker exec <container-id> python assign.py --password admin123 --skip-email

# Draw one single ring through everyone (combine with --skip-email as needed)
docker exec <container-id> python assign.py --password admin123 --single-ring --skip-email

# Send emails for the existing pairs (no new draw)
docker exec <container-id> python assign.py --password admin123 --send-only
docker exec <container-id> python assign.py --password admin123 --send-only --unsent-only
docker exec <container-id> python assign.py --password admin123 --send-only --to alice@example.com
```

The `--send-only` commands exit with status 1 if any email failed.

**Important**: Change the default password (`admin123`) by editing `data/config.json` before generating assignments.

## Languages

The interface and the emails are available in English, German and Dutch, plus **Denglisch**, a joke mix of half German and half English with deliberate spelling and grammar errors. Visitors get their browser's language and can switch with the links at the top of every page. Denglisch is never picked automatically; you have to choose it. Each participant's email is sent in the language they used to register.

To change the fallback language for browsers that ask for none of the three, set `DEFAULT_LANGUAGE` (`en`, `de` or `nl`):

```bash
docker run -d -p 5000:5000 -e DEFAULT_LANGUAGE=de -v $(pwd)/data:/app/data michaelhermannhubler/secret-santa:latest
```

Translations live in `translations/<lang>/LC_MESSAGES/messages.po`.

## File Structure

```
secret-santa/
├── app.py              # Flask application
├── assign.py           # CLI script for generating assignments and sending emails
├── requirements.txt    # Python dependencies
├── Dockerfile          # Docker configuration
├── babel.cfg           # Translation string extraction config
├── translations/       # German, Dutch and Denglisch translation catalogs (.po)
├── templates/          # HTML templates
│   ├── index.html
│   ├── my_assignment.html
│   └── admin.html
├── static/
│   └── css/
│       └── style.css
└── data/               # Data directory (created at runtime)
    ├── participants.json
    ├── assignments.json
    └── config.json
```

## API Endpoints

- `GET /` - Homepage with registration form
- `POST /register` - Register a new participant
- `GET /my-assignment` - Page to check your assignment
- `POST /check-assignment` - Check assignment by email
- `POST /participant/exclusions` - Read or update a participant's own preferences (gift wishes and directed exclusions)
- `GET /language/<code>` - Switch the interface language (`en`, `de`, `nl`, `en_DE`)
- `GET /admin` - Admin panel for generating assignments
- `POST /admin/participants/remove` - Remove a participant and clear assignments (requires admin authentication)
- `POST /generate-assignments` - Generate assignments without sending emails. Optional JSON `{"single_ring": true}` links everyone in one ring (requires admin authentication)
- `POST /admin/emails/send` - Send assignment emails: JSON `{}` for everyone, `{"only_unsent": true}` for those not yet notified, or `{"email": "..."}` for one person (requires admin authentication)

## Data Storage

All data is stored in JSON files in the `data/` directory:

- `participants.json` - List of registered participants
- `assignments.json` - Generated assignments (email → giftee mapping) and each person's email delivery status
- `config.json` - Configuration (SMTP settings, admin password, and participant assignment exclusions)

## Security Features

- **Duplicate Email Prevention**: Prevents registering the same email twice
- **Self-Assignment Prevention**: Ensures no one is assigned to gift themselves
- **Password Protection**: Assignment generation requires admin password
- **Email Validation**: Basic email format validation

## Troubleshooting

### Email Not Sending

1. Check that `data/config.json` has correct SMTP settings
2. For Gmail, ensure you're using an App Password, not your regular password
3. Check container logs: `docker logs <container-id>`
4. The admin panel shows the error for each failed email. Fix the settings, then click "Send to everyone not yet notified" (or run `assign.py --send-only --unsent-only`) to retry only those

### Assignments Already Exist

- **CLI**: The script will prompt you before regenerating assignments
- **Web Interface**: A warning will be shown, but you can proceed to regenerate (this will overwrite existing assignments)
- You can also manually delete `data/assignments.json` if needed

### Port Already in Use

Change the port mapping: `docker run -d -p 8080:5000 ...` and access at `http://localhost:8080`

## License

MIT License
