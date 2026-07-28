-- Create Database if it does not already exist
CREATE DATABASE IF NOT EXISTS cipher_esport;
USE cipher_esport;

-- Users Table
CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(50) NOT NULL,
    email VARCHAR(100) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    is_admin TINYINT(1) NOT NULL DEFAULT 0,
    freefire_ign VARCHAR(100) DEFAULT NULL,
    pubg_ign VARCHAR(100) DEFAULT NULL,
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
    mode ENUM('solo', 'duo', 'squad') NOT NULL DEFAULT 'solo',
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

-- Matches Table
CREATE TABLE IF NOT EXISTS matches (
    id INT AUTO_INCREMENT PRIMARY KEY,
    title VARCHAR(100) NOT NULL,
    game ENUM('PUBG', 'FreeFire') NOT NULL,
    mode ENUM('solo', 'duo', 'squad') NOT NULL,
    entry_fee DECIMAL(10, 2) DEFAULT 0.00,
    max_participants INT NOT NULL,
    start_date DATETIME NOT NULL,
    status ENUM('Upcoming', 'Ongoing', 'Finished') DEFAULT 'Upcoming',
    room_id VARCHAR(100) DEFAULT NULL,
    room_pass VARCHAR(100) DEFAULT NULL
);

-- Match Registrations Table
CREATE TABLE IF NOT EXISTS match_registrations (
    id INT AUTO_INCREMENT PRIMARY KEY,
    match_id INT NOT NULL,
    mode ENUM('solo', 'duo', 'squad') NOT NULL,
    team_name VARCHAR(100) DEFAULT NULL,
    player_ign VARCHAR(100) NOT NULL,
    player_slot INT NOT NULL DEFAULT 1,
    registered_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (match_id) REFERENCES matches(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS support_tickets (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    subject VARCHAR(255) NOT NULL,
    description TEXT NOT NULL,
    status ENUM('Open', 'In Progress', 'Closed') DEFAULT 'Open',
    reported_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    resolved_at TIMESTAMP NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id)
);

CREATE TABLE IF NOT EXISTS support_ticket_replies (
    id INT AUTO_INCREMENT PRIMARY KEY,
    ticket_id INT NOT NULL,
    user_id INT NOT NULL,
    message TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (ticket_id) REFERENCES support_tickets(id) ON DELETE CASCADE,
    FOREIGN KEY (user_id) REFERENCES users(id)
);
