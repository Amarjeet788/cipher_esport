-- Create Database if it does not already exist
CREATE DATABASE IF NOT EXISTS cipher_esport;
USE cipher_esport;

-- Users Table
CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(50) NOT NULL,
    email VARCHAR(100) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Teams Table
CREATE TABLE IF NOT EXISTS teams (
    id INT AUTO_INCREMENT PRIMARY KEY,
    team_name VARCHAR(100) NOT NULL,
    captain_id INT,
    game_preference ENUM('PUBG', 'FreeFire') NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (captain_id) REFERENCES users(id) ON DELETE SET NULL
);

-- Tournaments Table (includes room_id and room_pass directly)
CREATE TABLE IF NOT EXISTS tournaments (
    id INT AUTO_INCREMENT PRIMARY KEY,
    title VARCHAR(100) NOT NULL,
    game ENUM('PUBG', 'FreeFire') NOT NULL,
    entry_fee DECIMAL(10, 2) DEFAULT 0.00,
    prize_pool INT,
    max_teams INT NOT NULL,
    start_date DATETIME NOT NULL,
    status ENUM('Upcoming', 'Ongoing', 'Finished') DEFAULT 'Upcoming',
    room_id VARCHAR(100) DEFAULT NULL,
    room_pass VARCHAR(100) DEFAULT NULL
);

-- Tournament Registrations Table
CREATE TABLE IF NOT EXISTS tournament_registrations (
    id INT AUTO_INCREMENT PRIMARY KEY,
    tournament_id INT NOT NULL,
    team_id INT NOT NULL,
    registered_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (tournament_id) REFERENCES tournaments(id) ON DELETE CASCADE,
    FOREIGN KEY (team_id) REFERENCES teams(id) ON DELETE CASCADE,
    CONSTRAINT unique_tournament_team UNIQUE(tournament_id, team_id)
);