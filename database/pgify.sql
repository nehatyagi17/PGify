CREATE DATABASE IF NOT EXISTS pgify;
USE pgify;

CREATE TABLE users (
  id INT AUTO_INCREMENT PRIMARY KEY,
  name VARCHAR(100) NOT NULL,
  email VARCHAR(150) UNIQUE NOT NULL,
  password_hash VARCHAR(255) NOT NULL,
  role ENUM('student','owner','admin') NOT NULL,
  phone VARCHAR(15),
  gender ENUM('male','female','other'),
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE pgs (
  id INT AUTO_INCREMENT PRIMARY KEY,
  owner_id INT NOT NULL,
  name VARCHAR(150) NOT NULL,
  address TEXT NOT NULL,
  city VARCHAR(100) NOT NULL,
  latitude DECIMAL(10,8),
  longitude DECIMAL(11,8),
  description TEXT,
  gender_allowed ENUM('male','female','both') NOT NULL,
  rent_min INT NOT NULL,
  rent_max INT NOT NULL,
  amenities JSON,
  images JSON,
  is_approved BOOLEAN DEFAULT FALSE,
  rating FLOAT DEFAULT 0.0,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (owner_id) REFERENCES users(id)
);

CREATE TABLE rooms (
  id INT AUTO_INCREMENT PRIMARY KEY,
  pg_id INT NOT NULL,
  room_number VARCHAR(20) NOT NULL,
  capacity INT NOT NULL,
  occupied INT DEFAULT 0,
  rent INT NOT NULL,
  amenities JSON,
  status ENUM('available','occupied','maintenance') DEFAULT 'available',
  FOREIGN KEY (pg_id) REFERENCES pgs(id) ON DELETE CASCADE
);

CREATE TABLE bookings (
  id INT AUTO_INCREMENT PRIMARY KEY,
  student_id INT NOT NULL,
  room_id INT NOT NULL,
  pg_id INT NOT NULL,
  status ENUM('pending','approved','rejected','cancelled') DEFAULT 'pending',
  applied_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  approved_at TIMESTAMP NULL,
  move_in_date DATE,
  FOREIGN KEY (student_id) REFERENCES users(id) ON DELETE CASCADE,
  FOREIGN KEY (room_id) REFERENCES rooms(id) ON DELETE CASCADE,
  FOREIGN KEY (pg_id) REFERENCES pgs(id) ON DELETE CASCADE
);

CREATE TABLE payments (
  id INT AUTO_INCREMENT PRIMARY KEY,
  booking_id INT NOT NULL,
  student_id INT NOT NULL,
  amount INT NOT NULL,
  month INT NOT NULL,
  year INT NOT NULL,
  status ENUM('paid','pending') DEFAULT 'pending',
  receipt_number VARCHAR(50) UNIQUE,
  paid_at TIMESTAMP NULL,
  FOREIGN KEY (booking_id) REFERENCES bookings(id) ON DELETE CASCADE,
  FOREIGN KEY (student_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE TABLE complaints (
  id INT AUTO_INCREMENT PRIMARY KEY,
  student_id INT NOT NULL,
  pg_id INT NOT NULL,
  title VARCHAR(200) NOT NULL,
  description TEXT NOT NULL,
  status ENUM('open','in_progress','resolved') DEFAULT 'open',
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  resolved_at TIMESTAMP NULL,
  FOREIGN KEY (student_id) REFERENCES users(id) ON DELETE CASCADE,
  FOREIGN KEY (pg_id) REFERENCES pgs(id) ON DELETE CASCADE
);

CREATE TABLE reviews (
  id INT AUTO_INCREMENT PRIMARY KEY,
  student_id INT NOT NULL,
  pg_id INT NOT NULL,
  rating INT CHECK(rating BETWEEN 1 AND 5),
  comment TEXT,
  sentiment ENUM('positive','neutral','negative') DEFAULT 'neutral',
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (student_id) REFERENCES users(id) ON DELETE CASCADE,
  FOREIGN KEY (pg_id) REFERENCES pgs(id) ON DELETE CASCADE
);


-- Seed admin user — password is 'Admin@123'
-- Hash generated with: python -c "from flask_bcrypt import Bcrypt; print(Bcrypt().generate_password_hash('Admin@123').decode())"
INSERT INTO users (name, email, password_hash, role, phone, gender) 
VALUES ('Admin User', 'admin@pgify.com', '$2b$12$0YhivaTg9mWBMkUMbgRKKejwGO9HBF8.j1paiya38iZXVchcSfBE.', 'admin', '0000000000', 'other')
ON DUPLICATE KEY UPDATE id=id;

-- Seed a demo student — password is 'Admin@123'
INSERT INTO users (name, email, password_hash, role, phone, gender)
VALUES ('Demo Student', 'student@pgify.com', '$2b$12$0YhivaTg9mWBMkUMbgRKKejwGO9HBF8.j1paiya38iZXVchcSfBE.', 'student', '9876543210', 'male')
ON DUPLICATE KEY UPDATE id=id;

-- Seed a demo owner — password is 'Admin@123'
INSERT INTO users (name, email, password_hash, role, phone, gender)
VALUES ('Demo Owner', 'owner@pgify.com', '$2b$12$0YhivaTg9mWBMkUMbgRKKejwGO9HBF8.j1paiya38iZXVchcSfBE.', 'owner', '9123456789', 'female')
ON DUPLICATE KEY UPDATE id=id;
