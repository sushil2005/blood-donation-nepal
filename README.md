# 🩸 Blood Donation Nepal

> A full-stack blood donation platform designed to connect blood donors with people in need across Nepal.

[![Python](https://img.shields.io/badge/Python-3.x-blue?logo=python)](https://www.python.org/)
[![Flask](https://img.shields.io/badge/Flask-Web%20Framework-black?logo=flask)](https://flask.palletsprojects.com/)
[![MySQL](https://img.shields.io/badge/MySQL-Database-orange?logo=mysql)](https://www.mysql.com/)
[![HTML5](https://img.shields.io/badge/HTML5-Markup-orange?logo=html5)](https://developer.mozilla.org/en-US/docs/Web/HTML)
[![CSS3](https://img.shields.io/badge/CSS3-Styling-blue?logo=css3)](https://developer.mozilla.org/en-US/docs/Web/CSS)

---

## 📌 About The Project

**Blood Donation Nepal** is a web-based blood donation platform built to make it easier for people to find suitable blood donors.

The system allows users to create accounts, register as blood donors, search for donors based on blood group and district, send contact messages, and upload blood-test reports for automated OCR-based analysis.

The project is designed with a focus on simplicity, accessibility, and practical healthcare-related use cases.

---

## ✨ Features

### 👤 User Authentication

* User registration and login
* Secure password hashing
* Duplicate email validation
* Session-based authentication
* Logout functionality
* Login/Signup navigation state

### 🩸 Donor Management

* Register as a blood donor
* Store donor information
* Search donors by:

  * Blood group
  * District
* Return matching donors dynamically

### 🔎 Blood Donor Search

Users can search for available donors according to their required:

* Blood group
* District

If no matching donor is available, the system returns an empty result instead of displaying incorrect information.

### 🧪 Blood-Test OCR

Users can upload blood-test report images.

The system uses **Tesseract OCR** to extract information such as:

* Hemoglobin (Hb)
* WBC
* RBC

Based on the extracted information, the system can provide basic diet and exercise recommendations.

> OCR accuracy depends on image quality, font, lighting, and report formatting. Clear scanned reports provide better results.

### 📩 Contact System

Users can submit messages through the contact system.

The submitted messages are stored in the MySQL database.

---

## 🛠️ Tech Stack

| Technology    | Purpose                    |
| ------------- | -------------------------- |
| Python        | Backend programming        |
| Flask         | Web framework              |
| MySQL         | Database                   |
| HTML5         | Frontend structure         |
| CSS3          | Frontend styling           |
| JavaScript    | Client-side functionality  |
| Tesseract OCR | Blood-test text extraction |
| Pytesseract   | Python OCR integration     |
| Vercel        | Deployment option          |

---

## 📂 Project Structure

```text
blood-donation-nepal/
│
├── public/
│   ├── app.py
│   ├── requirements.txt
│   ├── vercel.json
│   ├── schema.sql
│   ├── .env.example
│   │
│   ├── templates/
│   │   ├── index.html
│   │   ├── login.html
│   │   └── signup.html
│   │
│   ├── static/
│   │   └── images/
│   │       ├── logo.png
│   │       └── bg.png
│   │
│   └── uploads/
│       └── # Local development only
│
├── .gitignore
└── README.md
```

---

## 🗄️ Database

The application uses **MySQL**.

Main database entities include:

* Users
* Donors
* Contact Messages

The database schema is provided in:

```text
schema.sql
```

---

## 🚀 Local Installation

### 1. Clone the repository

```bash
git clone https://github.com/YOUR-USERNAME/blood-donation-nepal.git
```

```bash
cd blood-donation-nepal
```

### 2. Install Python dependencies

```bash
pip install -r requirements.txt
```

### 3. Create the MySQL database

Import the provided schema:

```bash
mysql -u root -p < schema.sql
```

You can also import `schema.sql` using **phpMyAdmin**.

### 4. Configure environment variables

Create a `.env` file based on:

```text
.env.example
```

Example:

```env
SECRET_KEY=your-secret-key

DB_HOST=localhost
DB_USER=root
DB_PASSWORD=your-password
DB_NAME=your-database
DB_SSL=false
```

> Never commit your real `.env` file to GitHub.

### 5. Run the application

```bash
python app.py
```

The application will be available at:

```text
http://localhost:3000
```

---

## 🔐 Security

Sensitive configuration is handled through environment variables.

The following files should **not** be committed:

```text
.env
```

Uploaded blood-test images are intended for local development unless external cloud storage is configured.

---

## 🌐 Deployment

The application can be deployed using platforms such as:

* Vercel
* Render
* Railway

### ⚠️ Vercel Considerations

Vercel's Python environment is serverless, so several changes are required for production deployment.

#### Database

A local XAMPP/MySQL database cannot be accessed from Vercel.

Use a hosted MySQL database such as:

* PlanetScale
* Railway
* Aiven

Configure these environment variables in Vercel:

```text
DB_HOST
DB_USER
DB_PASSWORD
DB_NAME
DB_SSL
SECRET_KEY
```

#### OCR

Tesseract requires a system-level binary.

Because the Tesseract binary is not normally available in the Vercel runtime, OCR functionality may not work there.

For production OCR, consider:

* OCR.space
* Google Cloud Vision
* Another hosted OCR service

Alternatively, deploy the Flask application on a platform where system packages can be installed, such as Render or Railway.

#### File Uploads

Serverless environments do not provide persistent local storage.

For production image storage, consider:

* Cloudinary
* Amazon S3
* Another object-storage provider

---

## 🔌 Application Routes

| Method   | Route             | Purpose                                 |
| -------- | ----------------- | --------------------------------------- |
| GET      | `/`               | Home page                               |
| GET      | `/login`          | Login page                              |
| GET      | `/signup`         | Signup page                             |
| POST     | `/register`       | Register user                           |
| POST     | `/login`          | Authenticate user                       |
| GET      | `/logout`         | Logout                                  |
| POST     | `/register_donor` | Register donor                          |
| GET/POST | `/find_donor`     | Search donors                           |
| POST     | `/submit_contact` | Submit contact message                  |
| POST     | `/upload`         | Upload blood-test image and process OCR |

---

## 🧪 Tested Functionality

The following functionality has been tested locally:

* Home, login, and signup pages
* Static image loading
* User registration
* Password hashing
* Duplicate email validation
* User login/logout
* Session persistence
* Donor registration
* Donor search by district and blood group
* Contact message submission
* Blood-test image upload
* OCR-based blood-test extraction
* Diet and exercise recommendation generation

---

## 🎯 Future Improvements

Potential improvements for future versions include:

* 📍 Location-based donor search
* 🔔 Emergency blood request notifications
* 📱 Mobile-responsive improvements
* 🗺️ Map-based donor discovery
* 📧 Email notifications
* 🔐 Two-factor authentication
* ☁️ Cloud image storage
* 🤖 Improved medical-report OCR
* 👨‍⚕️ Doctor/admin dashboard
* 📊 Blood donation analytics
* 🌐 Nepali language support

---

## ⚠️ Medical Disclaimer

The blood-test analysis feature is intended for educational and informational purposes only.

OCR results may contain errors, and the generated recommendations should not be considered a medical diagnosis or a replacement for professional medical advice.

Users should consult a qualified healthcare professional for medical decisions.

---

## 👨‍💻 Author

**Sushil Gaire**

This project was developed as a practical full-stack web application focused on improving access to blood donation services.

---

## ⭐ Support

If you find this project useful, consider giving the repository a ⭐ on GitHub.

Contributions, suggestions, and improvements are welcome.

---

**Made with ❤️ for Nepal 🇳🇵**
