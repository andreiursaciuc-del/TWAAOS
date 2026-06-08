# TWAAOS-SIC

`TWAAOS-SIC` este o platforma web pentru gestionarea centralizata a evenimentelor universitare. Aplicatia a fost dezvoltata ca proiect full-stack, folosind `FastAPI` pentru backend, `React + Vite` pentru frontend, `SQLite` pentru persistenta si `Docker / Docker Compose` pentru rulare containerizata.

Acest document este gandit ca ghid complet pentru:

- intelegerea rapida a proiectului;
- rularea aplicatiei de catre un evaluator sau cadru didactic;
- testarea principalelor fluxuri pe roluri;
- intelegerea componentelor tehnice importante.

## 1. Scopul proiectului

Scopul aplicatiei este sa ofere un punct unic de acces pentru evenimente universitare, astfel incat:

- studentii sa poata descoperi, filtra, urmari si accesa evenimente relevante;
- organizerii sa poata crea si administra evenimente, participanti si materiale;
- administratorii sa poata valida evenimentele si gestiona conturile de organizator.

Aplicatia a fost construita in jurul a trei roluri:

- `student`
- `organizer`
- `admin`

## 2. Ce gaseste un evaluator in aplicatie

Pentru o persoana care vrea sa porneasca rapid proiectul si sa vada ce functioneaza, cele mai importante lucruri sunt:

- login Google pentru `student`, restrictionat la `student.usv.ro`;
- login local pentru `organizer` si `admin`;
- listare publica a evenimentelor in `lista` si `calendar`;
- filtrare, sortare si combinare `AND / OR` a criteriilor;
- inscriere / renuntare la inscriere;
- feedback si rating dupa eveniment;
- dashboard separat pentru `organizer`;
- consola separata pentru `admin`;
- statistici, materiale si management de participanti pentru organizer;
- validare evenimente si administrare organizeri pentru admin.

## 3. Functionalitati implementate

### 3.1 Student

Implementat:

- autentificare Google OAuth;
- vizualizare publica evenimente in format `lista`;
- vizualizare publica evenimente in format `calendar`;
- cautare dupa text;
- filtre dupa:
  - facultate;
  - categorie;
  - locatie;
  - organizator;
  - modalitate de participare;
  - interval temporal;
  - intrare libera;
  - necesita inscriere;
  - existenta codului QR;
- combinare filtre cu `AND` si `OR`;
- sortare dupa:
  - data;
  - titlu;
  - categorie;
  - locatie;
  - facultate;
- adaugare eveniment in Google Calendar;
- export `.ics`;
- inscriere la eveniment;
- anulare inscriere;
- promovare automata din `waitlist`;
- feedback/rating dupa incheierea evenimentului;
- notificari si remindere in aplicatie;
- bilet QR pentru participant confirmat;
- recomandari personalizate;
- analiza sentimentelor pentru feedback.

### 3.2 Organizer

Implementat:

- autentificare locala cu email si parola;
- dashboard separat in frontend;
- creare, editare si stergere evenimente;
- vizualizare evenimente proprii;
- statistici generale si pe eveniment;
- management participanti;
- export participanti in CSV;
- `check-in` participant;
- upload, listare, descarcare si stergere materiale;
- trimiterea unui eveniment in `pending` la creare;
- retrimiterea in `pending` la editare, daca evenimentul fusese aprobat anterior.

### 3.3 Admin

Implementat:

- autentificare locala cu email si parola;
- consola separata in frontend;
- listare organizeri;
- creare organizer;
- editare organizer;
- activare / dezactivare organizer;
- listare evenimente `pending`;
- aprobare / respingere evenimente;
- rapoarte administrative generale.

## 4. Arhitectura aplicatiei

Aplicatia urmeaza o arhitectura clasica client-server.

- `Frontend`: React + Vite
- `Backend`: FastAPI
- `Baza de date`: SQLite
- `ORM`: SQLAlchemy
- `Containerizare`: Docker / Docker Compose

### 4.1 Flux general

1. Frontend-ul afiseaza evenimentele publice si interfetele de autentificare.
2. Backend-ul expune endpoint-uri REST pentru autentificare, evenimente, feedback, inscrieri, recomandari si administrare.
3. Datele sunt persistate in SQLite.
4. Autentificarea foloseste sesiuni prin cookie pe backend.

### 4.2 Structura proiectului

```text
TWaos/
├── backend/
│   ├── app/
│   │   ├── api/
│   │   ├── core/
│   │   ├── db/
│   │   ├── models/
│   │   ├── schemas/
│   │   ├── services/
│   │   └── main.py
│   ├── data/sqlite/
│   ├── docs/
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── App.jsx
│   │   ├── main.jsx
│   │   └── styles.css
│   ├── Dockerfile
│   ├── package.json
│   └── vite.config.js
├── docker-compose.yml
└── README.md
```

## 5. Stack tehnologic

### Backend

- `Python 3`
- `FastAPI`
- `SQLAlchemy`
- `Pydantic`
- `SessionMiddleware`
- `google-auth`

### Frontend

- `React`
- `Vite`
- `CSS custom`

### Persistenta

- `SQLite`

### Tooling / DevOps

- `Docker`
- `Docker Compose`
- `pdoc` pentru documentatie automata Python

## 6. Modelul de date

### 6.1 User

Reprezinta utilizatorii platformei.

Campuri esentiale:

- `id`
- `email`
- `full_name`
- `password_hash`
- `google_sub`
- `role`
- `faculty`
- `is_active`
- `created_at`
- `updated_at`

Roluri:

- `student`
- `organizer`
- `admin`

### 6.2 Event

Reprezinta un eveniment universitar.

Campuri esentiale:

- `id`
- `title`
- `description`
- `start_at`
- `end_at`
- `faculty`
- `category`
- `location`
- `participation_mode`
- `capacity`
- `is_free_entry`
- `registration_url`
- `qr_code_url`
- `sponsors`
- `materials_url`
- `organizer_id`
- `status`
- `is_published`
- `created_at`
- `updated_at`

Statusuri:

- `pending`
- `approved`
- `rejected`

### 6.3 Enrollment

Leaga studentii de evenimente.

Campuri esentiale:

- `id`
- `user_id`
- `event_id`
- `status`
- `registered_at`
- `attendance_checked_at`

Statusuri:

- `registered`
- `waitlisted`
- `cancelled`
- `attended`

### 6.4 Feedback

Retine ratingul si comentariul oferit de student dupa eveniment.

Campuri esentiale:

- `id`
- `user_id`
- `event_id`
- `rating`
- `comment`
- `created_at`
- `updated_at`

### 6.5 EventMaterial

Retine fisierele incarcate de organizer pentru un eveniment.

Campuri esentiale:

- `id`
- `event_id`
- `file_name`
- `stored_name`
- `content_type`
- `file_size`
- `created_at`

## 7. Autentificare si control acces

### 7.1 Student

Studentii folosesc `Google OAuth`.

Reguli importante:

- loginul este initiat de backend;
- parola utilizatorului nu este introdusa in aplicatia noastra;
- este acceptat doar domeniul `student.usv.ro`;
- la primul login, utilizatorul este creat automat in baza de date cu rolul `student`.

### 7.2 Organizer si Admin

`Organizer` si `Admin` folosesc autentificare locala:

- email
- parola

Parolele sunt stocate hash-uit.

### 7.3 Separarea pe roluri in frontend

Interfata a fost separata astfel:

- `student` are zona de navigare si interactiune cu evenimentele;
- `organizer` are un dashboard separat pentru CRUD, participanti, materiale si statistici;
- `admin` are o consola separata pentru rapoarte, validare si conturi de organizer.

### 7.4 Separarea pe roluri in backend

Accesul la endpoint-uri este controlat prin dependinte FastAPI:

- `require_student`
- `require_organizer`
- `require_admin`

## 8. Endpoint-uri principale

### Autentificare

- `GET /api/auth/google/login`
- `GET /api/auth/google/callback`
- `GET /api/auth/config`
- `POST /api/auth/login`
- `GET /api/auth/me`
- `POST /api/auth/logout`

### Evenimente

- `GET /api/events`
- `GET /api/events/{event_id}`
- `POST /api/events`
- `PUT /api/events/{event_id}`
- `DELETE /api/events/{event_id}`
- `GET /api/events/mine`
- `GET /api/events/stats/overview`
- `GET /api/events/{event_id}/stats`
- `GET /api/events/{event_id}/calendar/google`
- `GET /api/events/{event_id}/calendar.ics`

### Feedback

- `GET /api/events/{event_id}/feedback`
- `POST /api/events/{event_id}/feedback`
- `GET /api/events/{event_id}/feedback/sentiment`

### Inscrieri

- `GET /api/events/{event_id}/enrollment`
- `POST /api/events/{event_id}/enroll`
- `POST /api/events/{event_id}/cancel`
- `GET /api/events/{event_id}/participants`
- `GET /api/events/{event_id}/participants/export`
- `POST /api/events/{event_id}/participants/{enrollment_id}/check-in`
- `GET /api/events/{event_id}/ticket`

### Materiale

- `GET /api/events/{event_id}/materials`
- `POST /api/events/{event_id}/materials`
- `GET /api/events/{event_id}/materials/{material_id}/download`
- `DELETE /api/events/{event_id}/materials/{material_id}`

### Notificari si recomandari

- `GET /api/notifications/reminders`
- `GET /api/recommendations`

### Administrare

- `GET /api/admin/organizers`
- `POST /api/admin/organizers`
- `PUT /api/admin/organizers/{organizer_id}`
- `GET /api/admin/events/pending`
- `POST /api/admin/events/{event_id}/approve`
- `POST /api/admin/events/{event_id}/reject`
- `GET /api/admin/reports`

## 9. Date demo si conturi implicite

La pornirea backend-ului sunt create automat:

- un cont `admin`;
- un cont `organizer`;
- evenimente demo;
- feedback demo pentru un eveniment trecut.

### Conturi locale de test

```text
admin@twaaos-sic.ro / Admin123!
organizer@twaaos-sic.ro / Organizer123!
```

### Cont student

Pentru `student` este necesar un cont Google din domeniul:

```text
student.usv.ro
```

## 10. Cerinte pentru rulare

### 10.1 Varianta recomandata pentru un evaluator

Pentru un profesor sau evaluator, varianta cea mai simpla este:

- `backend` pornit local pe `127.0.0.1:8001`
- `frontend` pornit local pe `127.0.0.1:5174`

Aceasta este varianta folosita cel mai des in dezvoltare si testare.

### 10.2 Software necesar

- `Python 3.12+`
- `Node.js 18+`
- `npm`
- optional: `Docker Desktop`

## 11. Configurarea fisierului `.env`

In directorul [backend](D:/Gherman/TWaos/backend), se creeaza un fisier `.env` pornind de la [backend/.env.example](D:/Gherman/TWaos/backend/.env.example).

Exemplu:

```env
APP_NAME=TWAAOS-SIC API
APP_ENV=development
DATABASE_URL=sqlite:///./data/sqlite/twaaos.db
FRONTEND_URL=http://127.0.0.1:5174
FRONTEND_ORIGINS=http://localhost:5173,http://127.0.0.1:5173,http://localhost:5174,http://127.0.0.1:5174
SESSION_SECRET_KEY=replace-with-a-random-secret
GOOGLE_CLIENT_ID=your-google-client-id.apps.googleusercontent.com
GOOGLE_CLIENT_SECRET=your-google-client-secret
GOOGLE_REDIRECT_URI=http://127.0.0.1:8001/api/auth/google/callback
GOOGLE_HOSTED_DOMAIN=student.usv.ro
SEED_ADMIN_EMAIL=admin@twaaos-sic.ro
SEED_ADMIN_PASSWORD=Admin123!
SEED_ADMIN_FULL_NAME=Platform Administrator
SEED_ORGANIZER_EMAIL=organizer@twaaos-sic.ro
SEED_ORGANIZER_PASSWORD=Organizer123!
SEED_ORGANIZER_FULL_NAME=Default Organizer
```

### Observatie importanta despre Google OAuth

Pentru loginul studentului, in Google Cloud Console trebuie configurat exact redirect URI-ul folosit la rulare.

Pentru rulare locala manuala:

```text
http://127.0.0.1:8001/api/auth/google/callback
```

Pentru rulare prin Docker:

```text
http://localhost:8000/api/auth/google/callback
```

Daca `GOOGLE_CLIENT_ID` si `GOOGLE_CLIENT_SECRET` lipsesc, aplicatia va continua sa functioneze pentru `admin` si `organizer`, dar loginul Google pentru student nu va fi disponibil.

## 12. Rulare locala pas cu pas

### 12.1 Backend

Din directorul [backend](D:/Gherman/TWaos/backend):

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m uvicorn app.main:app --host 127.0.0.1 --port 8001
```

### 12.2 Frontend

Din directorul [frontend](D:/Gherman/TWaos/frontend):

```powershell
npm install
$env:VITE_API_URL="http://127.0.0.1:8001"
npm.cmd run dev -- --host 127.0.0.1 --port 5174
```

### 12.3 Adrese utile

- frontend: `http://127.0.0.1:5174`
- backend: `http://127.0.0.1:8001`
- Swagger: `http://127.0.0.1:8001/docs`
- health check: `http://127.0.0.1:8001/health`

## 13. Rulare cu Docker

Din radacina proiectului:

```powershell
docker compose up --build
```

Adrese implicite:

- frontend: `http://localhost:5173`
- backend: `http://localhost:8000`
- Swagger: `http://localhost:8000/docs`

Persistenta SQLite este montata prin volumul:

- `sqlite_data`

## 14. Cum poate fi testata rapid aplicatia

Aceasta sectiune este importanta pentru un profesor sau evaluator care vrea sa verifice proiectul rapid.

### 14.1 Test rapid pentru `organizer`

1. Deschide frontend-ul la `http://127.0.0.1:5174`.
2. Login cu:
   - `organizer@twaaos-sic.ro`
   - `Organizer123!`
3. In dashboard-ul organizer:
   - creeaza un eveniment nou;
   - editeaza evenimentul;
   - selecteaza evenimentul pentru a vedea statistici;
   - incarca un material;
   - exporta participantii in CSV.

Rezultat asteptat:

- evenimentul nou apare in lista de evenimente proprii;
- statusul este `pending`;
- se pot vedea statisticile si panourile de management.

### 14.2 Test rapid pentru `admin`

1. Logout din organizer.
2. Login cu:
   - `admin@twaaos-sic.ro`
   - `Admin123!`
3. In consola admin:
   - deschide tab-ul `Conturi organizer`;
   - creeaza un organizer nou;
   - deschide tab-ul `Validare evenimente`;
   - aproba evenimentul creat anterior;
   - deschide tab-ul `Rapoarte`.

Rezultat asteptat:

- organizerul nou apare in lista;
- evenimentul `pending` poate fi aprobat;
- rapoartele se incarca fara erori.

### 14.3 Test rapid pentru `student`

1. Foloseste un cont Google din `student.usv.ro`.
2. Dupa login:
   - verifica lista publica de evenimente;
   - incearca filtrele;
   - deschide un eveniment aprobat;
   - inscrie-te la un eveniment viitor;
   - descarca `.ics` sau deschide Google Calendar;
   - testeaza feedback-ul pe evenimentul trecut `Retro proiecte studentesti`.

Rezultat asteptat:

- studentul se poate autentifica prin Google;
- evenimentele aprobate apar public;
- inscrierea functioneaza;
- feedback-ul este permis doar pentru evenimente incheiate.

## 15. Reguli de business importante

Exemple de reguli deja implementate:

- evenimentele publice trebuie sa fie `approved` si `is_published = true`;
- un organizer nou creat nu publica direct evenimente in productie;
- studentul nu se poate inscrie la un eveniment incheiat;
- studentul nu poate trimite feedback inainte de finalizarea evenimentului;
- studentul nu se poate inscrie de doua ori activ la acelasi eveniment;
- anularea inscrierii elibereaza locul;
- primul student din `waitlist` este promovat automat cand se elibereaza un loc;
- doar participantii confirmati pot deschide biletul QR;
- organizerul poate face `check-in` participantilor confirmati.

## 16. Documentatie automata Python

Documentatia automata generata din codul Python se afla in:

- [backend/docs](D:/Gherman/TWaos/backend/docs)

Fisierul principal este:

- [backend/docs/index.html](D:/Gherman/TWaos/backend/docs/index.html)

Aceasta documentatie a fost generata cu `pdoc`.

## 17. Limitari curente

Desi aplicatia este functionala pentru demo si evaluare, exista cateva limitari:

- notificarea pe email nu este implementata;
- reminderele sunt in-app, nu push;
- baza de date este `SQLite`, potrivita pentru demo, nu pentru productie la scara mare;
- loginul studentului depinde de configurarea reala a Google OAuth;
- fisierele materiale sunt stocate local, nu intr-un object storage dedicat;
- aplicatia nu are inca un sistem complet de observabilitate sau telemetry enterprise.

## 18. Posibile extinderi

Directii naturale de dezvoltare:

- migrare la `PostgreSQL`;
- email reminders;
- notificari push;
- moderare mai avansata pe evenimente;
- dashboard-uri analitice mai bogate;
- integrare cu servicii institutionale suplimentare;
- recomandari bazate pe modele mai avansate;
- extinderea biletelor QR cu scanare live la check-in.

## 19. Rezumat pentru evaluator

Daca profesorul vrea sa inteleaga proiectul in 2 minute, esentialul este:

- proiectul ruleaza ca aplicatie web full-stack;
- exista 3 roluri: `student`, `organizer`, `admin`;
- `organizer` si `admin` au conturi locale demo;
- `student` foloseste Google OAuth;
- evenimentele trec prin fluxul `create -> pending -> approve -> public`;
- proiectul demonstreaza cerintele majore de autentificare, administrare, inscriere si validare.

## 20. Concluzie

`TWAAOS-SIC` este in forma actuala un prototip functional avansat pentru gestionarea evenimentelor universitare. Aplicatia acopera fluxuri importante pentru studenti, organizatori si administratori si este suficient de stabila pentru demonstratie, testare si evaluare academica.

Din perspectiva unui evaluator, proiectul poate fi pornit local, testat pe roluri si analizat atat la nivel de functionalitate, cat si la nivel de arhitectura software.
